"""Offline CLI regression checks using synthetic sources in disposable directories."""

import json
from importlib.util import find_spec
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from paper_checks.source import Source

ENTRY = r"""\documentclass{article}
\begin{document}
\input{body}
\bibliography{refs}
\end{document}
"""
INTRO = r"""\section{Introduction}
Task and evidence \cite{a}.

Gap.

Method.

Results.

Our contributions are threefold.
\begin{itemize}
\item Construction.
\item Theory.
\item Evaluation.
\end{itemize}

\section{Background}
\subsection{Problem Setup}
Test problem.
\subsection{Related Work}
\paragraph{Examples} Text.
\paragraph{Analysis} Text.
\paragraph{Methods} Text.
"""


class AuthorChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.main = self.write("main.tex", ENTRY)
        self.body = self.write("body.tex", INTRO)
        self.bib = self.write(
            "refs.bib", "@article{a, author={Someone, A.}, year={2025}, title={Examples}}"
        )
        self.pdf = self.path / "main.pdf"
        try:
            import pymupdf

            with pymupdf.open() as doc:
                doc.new_page().insert_text((80, 70), "A test document.")
                doc.save(self.pdf)
        except ImportError:
            self.pdf.write_bytes(b"%PDF-1.7\n%%EOF\n")
        self.log = self.write(
            "main.log", f"Output written on main.pdf (1 page, {self.pdf.stat().st_size} bytes).\n"
        )

    def write(self, name, text):
        f = self.path / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        return f

    def run_check(self, expected, *args):
        cp = subprocess.run(
            [
                sys.executable,
                "-B",
                ROOT / "scripts" / "verify_paper.py",
                self.main,
                "--out",
                self.path / "output",
                *args,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(cp.returncode, expected, cp.stdout + cp.stderr)
        self.assertNotIn("Traceback", cp.stderr)
        if not cp.stderr:
            report = json.loads((self.path / "output" / "report.json").read_text())
            self.assertEqual(report["code"], expected)
            return report["rules"]

    def template(self):
        return json.loads((self.path / "output" / "review-template.json").read_text())

    def test_source_and_location(self):
        self.body.write_text("% ignored\nText. % readout\n\\input{part}\n")
        self.write("part.tex", "Token 1.\nToken 2.\n")
        src = Source(self.main)
        self.assertNotIn("readout", src.text)
        self.assertEqual(src.loc(src.text.index("Token 2")), "part.tex:2")
        self.assertEqual(src.loc(src.text.index("Text.")), "body.tex:2")
        self.write("part.tex", r"\input{body}")
        self.run_check(2, "--only", "terms")

    def test_missing_input(self):
        self.body.unlink()
        self.run_check(2, "--only", "terms")
        self.main.write_text(r"\section{Introduction}")
        self.run_check(2, "--only", "intro")
        self.main.write_text(r"\input{some/unknown}")
        self.run_check(2, "--only", "terms")

    def test_config(self):
        self.run_check(3, "--only", "opening")
        config = json.loads((ROOT / "author-preferences.json").read_text())
        config["groups"]["opening"]["rules"]["intro"]["paragraphs"] = 6
        alt = self.write("other.json", json.dumps(config))
        self.run_check(1, "--rules", alt, "--only", "intro")
        self.run_check(2, "--only", "unknown")
        general = self.run_check(0, "--kind", "other", "--only", "opening,terms")
        self.assertEqual(set(general), {"terms"})

    def test_intro_parameter(self):
        config = json.loads((ROOT / "author-preferences.json").read_text())
        intro = config["groups"]["opening"]["rules"]["intro"]
        self.assertEqual(intro["paragraphs"], [4, 5])
        for val in ([], [0, 5], [4, True], [4, "5"], False, 4.5, "4", None):
            with self.subTest(val=val):
                intro["paragraphs"] = val
                alt = self.write("other.json", json.dumps(config))
                self.run_check(2, "--rules", alt, "--only", "intro")

    def test_intro_requires_alignment(self):
        self.main.write_text(ENTRY.replace(r"\input{body}", r"\input{abstract}\input{body}"))
        self.write("abstract.tex", r"\begin{abstract}Task and finding.\end{abstract}")
        self.body.write_text(INTRO.replace("Method.", "Insight.\n\nMethod."))
        rows = self.run_check(3, "--only", "intro")
        self.assertEqual(rows["intro"]["status"], "review")
        report = (self.path / "output/report.md").read_text()
        self.assertIn("| 摘要 | 引言正文 |", report)
        self.assertIn("A1 abstract.tex:1", report)
        self.assertIn("I5 body.tex:", report)
        form = self.template()
        row = form["decisions"]["intro"]
        fields = row.pop("alignment")
        self.assertEqual(set(fields), {"任务", "缺口", "核心洞察", "方法", "关键证据", "适用边界"})
        row.update(status="pass", evidence="5 段")
        review = self.write("review.json", json.dumps(form))
        self.run_check(2, "--only", "intro", "--review", review)
        row["alignment"] = {k: "A1 与 I1 对应" for k in fields}
        row["alignment"]["关键证据"] = "A1 与 I6"
        review.write_text(json.dumps(form))
        self.run_check(2, "--only", "intro", "--review", review)
        row.update(status="fail", evidence="A1 与 I5 的实验不一致")
        review.write_text(json.dumps(form))
        self.run_check(1, "--only", "intro", "--review", review)
        row.update(status="pass", evidence="对照正文与摘要，见各项段号")
        row["alignment"]["关键证据"] = "A1 与 I5 的结果对应"
        review.write_text(json.dumps(form))
        checked = self.run_check(0, "--only", "intro", "--review", review)
        self.assertEqual(checked["intro"]["alignment"], row["alignment"])

    def test_intro_fragment_without_abstract(self):
        self.main = self.body
        rows = self.run_check(3, "--only", "intro")
        self.assertIn("未识别摘要", rows["intro"]["summary"])
        form = self.template()
        self.assertNotIn("alignment", form["decisions"]["intro"])
        form["decisions"]["intro"].update(status="pass", evidence="4 段")
        review = self.write("review.json", json.dumps(form))
        self.run_check(2, "--only", "intro", "--review", review)

    def test_preserve(self):
        before = self.write(
            "old.tex",
            ENTRY.replace(
                r"\input{body}", r"\section{Introduction}Existing result 68.5\% \cite{a}.\label{old}"
            ),
        )
        self.body.write_text(r"\section{Introduction}New result 98.5\%.")
        rows = self.run_check(3, "--only", "preservation", "--baseline", before)
        details = " ".join(rows["preservation"]["details"])
        for item in ("68.5", "old", "引文键"):
            self.assertIn(item, details)
        self.run_check(2, "--only", "preservation")
        self.run_check(2, "--only", "preservation", "--baseline", self.main)
        self.run_check(0, "--only", "preservation,terms", "--new")

    def test_shared_old_inputs(self):
        other = self.write("old.tex", ENTRY)
        rows = self.run_check(2, "--only", "preservation", "--baseline", other)
        self.assertIn("共用", rows["preservation"]["details"][0])

    def test_terms(self):
        self.body.write_text(r"Readouts as names. \label{readout} %readout")
        rows = self.run_check(3, "--only", "terms")
        self.assertEqual(len(rows["terms"]["details"]), 1)
        self.body.write_text(r"Prediction. \ref{readout} %readout")
        self.run_check(0, "--only", "terms")

    def test_claim_review(self):
        self.body.write_text(
            r"Methods learn on images \cite{a} and see clinical use. Our result follows."
        )
        rows = self.run_check(3, "--only", "citations")
        self.assertTrue(
            any("clinical" in t and "无引文标记" in t for t in rows["citations"]["details"])
        )
        form = self.template()
        row = form["decisions"]["citations"]
        row.update(status="pass", evidence="Lines in fixture")
        review = self.write("review.json", json.dumps(form))
        self.run_check(2, "--only", "citations", "--review", review)
        row.update(status="fail", evidence="No clinical source")
        review.write_text(json.dumps(form))
        self.run_check(1, "--only", "citations", "--review", review)
        self.body.write_text(r"Missing source \cite{z}.")
        self.run_check(1, "--only", "citations")
        self.bib.unlink()
        self.run_check(2, "--only", "citations")

    def test_literature_window(self):
        rows = self.run_check(3, "--only", "literature", "--year", "2026")
        self.assertIn("1 项发表于", rows["literature"]["summary"])
        rows = self.run_check(3, "--only", "literature", "--year", "2030")
        self.assertIn("0 项发表于", rows["literature"]["summary"])

    def test_review_is_versioned(self):
        self.run_check(3, "--only", "contributions")
        form = self.template()
        form["decisions"]["contributions"] = {
            "status": "pass",
            "evidence": "body.tex:10-14 test fixture",
        }
        decision = self.write("review.json", json.dumps(form))
        self.run_check(0, "--only", "contributions", "--review", decision)
        self.run_check(2, "--only", "intro", "--review", decision)
        self.body.write_text(INTRO.replace("Theory.", "Theory and proofs."))
        self.run_check(2, "--only", "contributions", "--review", decision)
        self.body.write_text(INTRO.split("Our contributions")[0])
        self.run_check(1, "--only", "contributions")
        form = self.template()
        form["decisions"]["contributions"] = {"status": "pass", "evidence": "fake"}
        decision.write_text(json.dumps(form))
        self.run_check(2, "--only", "contributions", "--review", decision)

    @unittest.skipUnless(find_spec("pymupdf"), "PDF checks require PyMuPDF")
    def test_build(self):
        self.run_check(0, "--only", "build")
        self.log.write_text(
            self.log.read_text() + "LaTeX Warning: Reference xyz on page 1 undefined.\n"
        )
        self.run_check(1, "--only", "build")
        self.log.unlink()
        self.run_check(2, "--only", "build")
        t = self.pdf.stat().st_mtime + 2
        os.utime(self.body, (t, t))
        self.run_check(2, "--only", "build")

    def test_no_pdf(self):
        self.pdf.unlink()
        self.run_check(2, "--only", "layout")
        self.run_check(2, "--only", "figure1", "--pdf", self.pdf)


if __name__ == "__main__":
    unittest.main()
