"""Offline checks against temporary papers. Only the last test needs pdfLaTeX."""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import finalize_paper as final

try:
    import pymupdf
except ImportError:
    pymupdf = None


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / "main.tex"
        self.pdf = self.root / "main.pdf"
        self.dest = self.root / "approved"
        self.project = self.root / "verification" / "paper.json"
        self.project.parent.mkdir()
        self.main.write_text(
            "\\documentclass{article}\n\\begin{document}\nExample.\n\\end{document}\n"
        )
        self.pdf.write_bytes(b"placeholder")
        self.source = self.root / "candidate.zip"

    def args(self, *extra):
        return final.parser().parse_args([str(self.main), *map(str, extra)])

    def test_full_scope_only(self):
        for flag in ("--rules", "--only", "--list"):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.args(flag, "terms")
        for options in ([], ["--anonymous-checked"]):
            with self.assertRaisesRegex(ValueError, "trust-tex"):
                final.run(self.args("--out", self.dest, *options))
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(final.run(self.args("--out", self.dest, "--trust-tex")), 3)
        self.assertFalse(self.dest.exists())

    def test_unexpected_duplicate_stale_or_linked_inputs(self):
        for name in ("../escape.tex", "review.json", "hook.py", "private.pdf", "main.tex"):
            with self.subTest(name=name), zipfile.ZipFile(self.source, "w") as z:
                z.write(self.main, "main.tex")
                if name == "main.tex":
                    with self.assertWarns(UserWarning):
                        z.writestr(name, b"duplicate")
                else:
                    z.writestr(name, b"extra")
            with self.assertRaises(final.Violation):
                final.run(self.args("--source-zip", self.source, "--check-only"))
        for content in (b"old", self.main.read_bytes()):
            info = zipfile.ZipInfo("main.tex")
            if content != b"old":
                info.external_attr = 0o120777 << 16
            with zipfile.ZipFile(self.source, "w") as z:
                z.writestr(info, content)
            with self.assertRaisesRegex(final.Violation, "不一致"):
                final.run(self.args("--source-zip", self.source, "--check-only"))
        self.assertFalse((self.root / "escape.tex").exists())

    def test_default_config_and_excluded_comments(self):
        final.scan_text("main.tex", "tree", ["TRE"])
        with self.assertRaises(final.Violation):
            final.scan_text("main.tex", "TRE.", ["TRE"])
        self.project.write_text(
            json.dumps({"release": {"files": ["../main.tex"]}, "exclude": ["old model"]})
        )
        with self.main.open("a") as f:
            f.write("% OLD Model\n")
        with self.assertRaisesRegex(final.Violation, "禁入项"):
            final.run(self.args("--check-only"))
        self.project.write_text(json.dumps({"release": {"files": ["../main.tex", "../secret.tex"]}}))
        with self.assertRaisesRegex(final.Violation, "清单"):
            final.run(self.args("--check-only"))

    def test_blindness(self):
        for value in (r"\author{Ada Smith}", "% /Users/alice/data", "author@university.edu"):
            with self.assertRaises(final.Violation):
                final.scan_text("main.tex", value, [], personal=True)

    @unittest.skipUnless(pymupdf, "PyMuPDF unavailable")
    def test_dry_run_and_page_fidelity(self):
        other = self.root / "other.pdf"
        for path, color in [(self.pdf, (1, 0, 0)), (other, (0, 0, 1))]:
            with pymupdf.open() as doc:
                page = doc.new_page()
                page.insert_text((20, 20), "Identical text")
                page.draw_rect((40, 40, 80, 80), fill=color)
                doc.save(path)
        with (
            patch.object(final, "compile_bundle") as compile_bundle,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(final.run(self.args("--check-only", "--out", self.dest)), 0)
            compile_bundle.assert_not_called()
        self.assertFalse(self.dest.exists())
        with self.assertRaisesRegex(final.Violation, "渲染"):
            final.compare_pages(self.pdf, other)
        with pymupdf.open(other) as doc:
            doc[0].insert_text((80, 150), "New text")
            doc.saveIncr()
        with self.assertRaisesRegex(final.Violation, "文字"):
            final.compare_pages(self.pdf, other)
        self.project.write_text(json.dumps({"exclude": ["identical text"]}))
        with self.assertRaisesRegex(final.Violation, "禁入项"):
            final.run(self.args("--check-only"))

    @unittest.skipUnless(pymupdf and shutil.which("pdflatex"), "PyMuPDF and pdfLaTeX required")
    def test_real_publication_then_stale_review(self):
        note = (
            "This document is a private print test of the release script. "
            "The rendered page contains plain text without an empirical claim. "
            "The text repeats so the layout checker has enough lines to inspect. "
            "The note presents no new methods or experiments. "
        )
        self.main.write_text(self.main.read_text().replace("Example.", note * 6))
        subprocess.run(
            ["pdflatex", "-no-shell-escape", "main.tex"],
            cwd=self.root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        self.project.write_text(json.dumps({"release": {"files": ["../main.tex"]}}))
        options = ["--kind", "other", "--new"]
        audit = self.root / "audit"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(final.verify_paper.run(self.args(*options, "--out", audit)), 3)
        form = json.loads((audit / "review-template.json").read_text())
        reasons = {
            "citations": "main.tex:3 仅自述排版测试，无外部论断",
            "literature": "main.tex:3 测试页不讨论同行研究",
            "terminology": "main.tex:3 无模型或方法名，正文只描述排版",
            "tails": "PDF:1 本页单段的末行可读且未截断",
            "isolates": "PDF:1 单页无跨页孤行",
            "spacing": "PDF:1 单段行距一致且无图表",
        }
        for rule, decision in form["decisions"].items():
            decision.update(status="pass", evidence=reasons[rule])
            for item in decision.get("coverage", {}):
                decision["coverage"][item] = reasons[rule]
        review = self.root / "review.json"
        review.write_text(json.dumps(form))
        options += ["--review", review, "--trust-tex", "--anonymous-checked", "--out"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(final.run(self.args(*options, self.dest)), 0)
        receipt = json.loads((self.dest / "receipt.json").read_text())
        self.assertEqual(receipt["outputs"]["paper.pdf"], final.sha(self.pdf))
        self.assertEqual(receipt["fingerprint"], form["fingerprint"])
        with zipfile.ZipFile(self.dest / "source.zip") as z:
            self.assertEqual(z.namelist(), ["main.tex"])
        before = {p.name: final.sha(p) for p in self.dest.iterdir()}
        new = self.root / "new"
        config = self.project.read_bytes()
        self.project.write_text(json.dumps({"exclude": ["withdrawn prototype"]}))
        with self.assertRaisesRegex(ValueError, "已存在"):
            final.run(self.args(*options, self.dest))
        with (
            self.assertRaisesRegex(ValueError, "复核记录"),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            final.run(self.args(*options, new))
        self.assertFalse(new.exists())
        self.project.write_bytes(config)
        verify = final.verify_paper.run

        def changed_after_scan(args):
            code = verify(args)
            args.main.write_text("Changed after full scan.")
            return code

        with (
            patch.object(final.verify_paper, "run", changed_after_scan),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            with self.assertRaisesRegex(final.Violation, "文件发生变化"):
                final.run(self.args(*options, new))
        self.assertFalse(new.exists())
        self.assertEqual(before, {p.name: final.sha(p) for p in self.dest.iterdir()})


if __name__ == "__main__":
    unittest.main()
