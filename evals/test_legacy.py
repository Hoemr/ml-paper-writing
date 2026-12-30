"""CLI regression tests. Run with python -m unittest discover -s evals."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FIND = SCRIPTS / "bestpaper/find_exemplars.py"
DRAFT = SCRIPTS / "bestpaper/check_draft.py"
LINT = SCRIPTS / "lint_style.py"


class Legacy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paper = self.write(
            "intro.tex", r"\section{Introduction}Our model estimates the local odds."
        )

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def cli(self, status, *args):
        p = subprocess.run(
            [sys.executable, "-B", *args],
            cwd=self.root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.assertEqual(status, p.returncode, p.stdout)
        self.assertNotIn("Traceback", p.stdout)
        return p.stdout

    def test_sparse_type(self):
        for function in ("credit", "contribution"):
            out = self.cli(0, FIND, "--para", function, "--type", "L1", "-n", "3")
            rows = [line for line in out.splitlines() if line.startswith(f"[{function} · ")]
            self.assertEqual(len(rows), 3)
            self.assertIn("· L1 ·", rows[0])
            self.assertEqual(len({r.split("] ")[1].split(" · ")[0] for r in rows}), 3)
            self.assertIn("expanding", out)
            self.assertIn("showing 3", out)

    def test_sample_limits(self):
        for n in ("0", "1"):
            out = self.cli(0, FIND, "--para", "credit", "--type", "L1", "-n", n)
            self.assertEqual(out.count("[credit · "), 1)
            self.assertNotIn("expanding", out)
        self.assertIn("showing 4", self.cli(0, FIND, "--para", "credit", "-n", "0"))
        self.assertIn("showing 4", self.cli(0, FIND, "--para", "gap", "--type", "L1", "-n", "0"))
        self.assertIn("showing 2", self.cli(0, FIND, "--para", "advantage", "--type", "L1", "-n", "3"))
        self.assertIn("showing 2", self.cli(0, FIND, "--para", "method", "--type", "L1", "-n", "3"))
        self.cli(2, FIND, "--para", "gap", "--type", "L1", "-n", "1")
        self.cli(2, FIND, "--para", "credit", "--type", "L1", "--motivation", "absent", "-n", "3")
        for flag in ("--para", "--phrases"):
            self.cli(2, FIND, flag, "unavailable")
            self.cli(0, FIND, flag, "list")
        self.cli(2, FIND, "unavailable")

    def test_no_prose(self):
        paths = [
            self.write("empty.txt", ""),
            self.write("title.md", "# Abstract\n## Introduction"),
            self.write("intro.tex", "\\section{Introduction}\\label{intro}\n% comment"),
            self.write(
                "main.tex", r"\documentclass{article}\begin{document}\input{intro}\end{document}"
            ),
            self.write("empty.tex", r"\begin{abstract}\end{abstract}"),
            self.write("title.tex", r"\title{A Study of X}\maketitle"),
        ]
        out = self.cli(1, DRAFT, *paths)
        self.assertEqual(out.count("no checkable prose"), len(paths))
        self.assertNotIn("OK:", out)

    def test_semantic_cues(self):
        draft = self.write(
            "intro.tex",
            r"""\section{Introduction}
We conjecture that the residual vanishes.
Convergence does not imply identifiability.
\paragraph{Contributions.} We derive a finite bound.""",
        )
        out = self.cli(0, DRAFT, draft)
        self.assertIn("WARN", out)
        self.assertIn("conjectures", out)
        self.assertIn("non-implication", out)
        self.assertIn("contribution headings", out)
        self.cli(1, DRAFT, self.write("bad.tex", "Although it converges, but the estimate is biased."))

    def test_missing_files(self):
        self.cli(2, DRAFT, "missing.tex")
        for flag in ([], ["--bib"], ["--log"]):
            self.assertIn("missing", self.cli(2, LINT, self.paper, *flag, "missing.tex"))
        self.cli(0, LINT, self.paper, "--bib", self.write("refs.bib", ""))

    def test_logs(self):
        for warning in (
            "LaTeX Warning: Reference 'fig:a' on page 1 undefined on input line 9.",
            "Package natbib Warning: Citation \x60key' on page 1 undefined on input line 12.",
            "LaTeX Warning: There were undefined references.",
        ):
            self.assertIn(
                "log-undefined", self.cli(1, LINT, self.paper, "--log", self.write("main.log", warning))
            )
        for box, status in (("Overfull", 1), ("Underfull", 0)):
            self.cli(
                status, LINT, self.paper, "--log", self.write("main.log", box + r" \hbox at line 1")
            )


if __name__ == "__main__":
    unittest.main()
