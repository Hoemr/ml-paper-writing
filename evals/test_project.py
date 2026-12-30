"""CLI checks for manuscript-specific facts, visible terms and evidence-bound reviews."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ProjectChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.main = self.root / "main.tex"
        self.main.write_text(r"We define the conditional loss. \label{eq:loss}")
        self.project = self.root / "verification/paper.json"
        self.project.parent.mkdir()
        self.review = self.root / "review.json"
        self.out = self.root / "reports"
        self.record = {
            "name": "conditional loss",
            "role": "objective",
            "defined_at": "eq:loss",
            "aliases": ["CL"],
            "forbidden": ["local penalty"],
        }

    def save(self, **facts):
        self.project.write_text(json.dumps(facts))

    def check(self, expected, scope, decisions=None):
        cmd = [
            sys.executable,
            "-B",
            ROOT / "scripts/verify_paper.py",
            self.main,
            "--only",
            scope,
            "--out",
            self.out,
        ]
        if decisions:
            self.review.write_text(json.dumps(decisions))
            cmd += ["--review", self.review]
        run = subprocess.run(cmd, text=True, capture_output=True)
        self.assertNotIn("Traceback", run.stderr)
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        if not run.stderr:
            return json.loads((self.out / "review-template.json").read_text())

    def test_declared_and_inferred_alias(self):
        self.save(terms={"loss": self.record})
        self.check(3, "expression.terminology")
        self.main.write_text(self.main.read_text() + "\nTable 1 calls this the local penalty.")
        self.check(3, "terms")
        self.check(1, "expression")
        self.main.write_text(r"The conditional loss is used. \label{eq:wrong}")
        self.check(1, "terminology")

    def test_artwork_and_missing_projection(self):
        try:
            import pymupdf
        except ImportError:
            self.skipTest("PyMuPDF required")
        self.main.write_text(
            r"\graphicspath{{art/}}\begin{document}An example. "
            r"\includegraphics{plot}\end{document}"
        )
        (self.root / "art").mkdir()
        self.check(2, "terms")
        with pymupdf.open() as doc:
            doc.new_page().insert_text((60, 60), "Readout and RetiredModel")
            doc.save(self.root / "art/plot.pdf")
        self.check(3, "terms")
        self.save(exclude=["RetiredModel"])
        self.check(1, "terminology")

    def test_scope_and_role(self):
        x = {"tex": "x", "type": "scalar", "role": "sample", "defined_at": "eq:loss"}
        y = dict(x, type="vector", role="embedding")
        self.save(symbols={"x": x, "y": y})
        self.check(1, "symbols")
        self.save(symbols={"x": x, "y": dict(y, scope="appendix")})
        self.check(3, "symbols")
        self.save(terms={"a": self.record, "b": dict(self.record, name="CL", aliases=[])})
        self.check(1, "terminology")

    def test_proofs_and_appendix_exclusions(self):
        self.save(proofs={"thm:a": "app:a"})
        body = (
            r"\begin{theorem}\label{thm:a} A result.\end{theorem}"
            r"Proof of \ref{thm:a} in \ref{app:a}."
            r"\appendix\section{Proofs}\label{app:a}"
            r"\begin{proof}[Proof of \ref{thm:a}] Done.\end{proof}"
        )
        self.main.write_text(body)
        self.check(3, "math.theory")
        self.main.write_text(body.replace(r"in \ref{app:a}", r"in \ref{app:b}"))
        self.check(1, "theory")
        self.main.write_text(body.replace(r"\ref{thm:a}]", r"\ref{thm:b}]"))
        self.check(1, "theory")
        self.main.write_text(body + " An old model, OldNet.")
        self.save(exclude=["OldNet"])
        self.check(1, "terminology")
        self.save(exclude=["Old"])
        self.main.write_text(body + " OldNet.")
        self.check(3, "terminology")

    def test_coverage_checks_item_and_position(self):
        self.main.write_text("A readout in prose.\nA second readout.")
        form = self.check(3, "terms")
        row = form["decisions"]["terms"]
        row.update(status="pass", evidence="main.tex:1-2 准确引用正式名称")
        a, b = row["coverage"]
        row["coverage"][a] = "main.tex:1 原名引述"
        for bad in [
            "",
            "已看",
            "main.tex:1 已看",
            "main.tex:3 引用",
            "PDF:1 位置",
            "#eq:missing 未声明",
            "unknown.csv:4 依据",
        ]:
            row["coverage"][b] = bad
            self.check(2, "terms", form)
        row["coverage"][b] = "main.tex:2 原文中第二次使用该名称"
        self.check(0, "terms", form)
        row["status"] = "na"
        self.check(2, "terms", form)

    def test_csv_bound_to_review(self):
        self.main.write_text("Our estimate equals 0.20.")
        csv = self.root / "runs.csv"
        csv.write_text("estimate\n0.20\n")
        self.save(sources={"data": "../runs.csv"})
        form = self.check(3, "citations")
        row = form["decisions"]["citations"]
        row.update(status="pass", evidence="@data:2 估计值与记录相符")
        row["coverage"]["C1"] = "runs.csv:2 估计值为 0.20"
        self.check(0, "citations", form)
        csv.write_text("estimate\n0.80\n")
        self.check(2, "citations", form)
        csv.unlink()
        self.check(2, "citations")

    def test_external_citation_position(self):
        self.main.write_text(r"An observation \cite{key}.\bibliography{refs}")
        (self.root / "refs.bib").write_text("@article{key,title={Observation}}")
        (self.root / "audit.md").write_text("The cited paper reports the observation on page 7.")
        self.save(sources={"audit": "../audit.md"})
        form = self.check(3, "citations")
        row = form["decisions"]["citations"]
        row.update(status="pass", evidence="main.tex:1 仅一条外部主张")
        for bad in ("已看", "main.tex:1 只有引用", "@audit:9 不存在的行"):
            row["coverage"]["C1"] = bad
            self.check(2, "citations", form)
        row["coverage"]["C1"] = "@audit:1 原文第七页报告对应观察"
        self.check(0, "citations", form)

    def test_invalid_config_and_unknown_dependency(self):
        for value in ('{"exclud":[]}', '{"exclude":[],"exclude":["x"]}', '{"sources":{"s":"x.csv"}}'):
            self.project.write_text(value)
            self.check(2, "terms")


if __name__ == "__main__":
    unittest.main()
