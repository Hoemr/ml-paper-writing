"""Read-only evidence checks with real files and literal TeX."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from paper_checks import project, results
from paper_checks.source import Source, sha

TABLE = r"""\begin{table}\label{tab:a}
\begin{tabular}{lr}
Method & MSE $\downarrow$ \\
\oursrow Method (ours) & $\mathbf{2.00}\pm1.00$ \\
\end{tabular}
\end{table}
The error is 2.00."""
FIG = r"""\begin{figure}
\includegraphics{plot.pdf}\input{formula}
\caption{A sketch and an observation.}\label{fig:1}
\end{figure}"""


class Results(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.csv = self.base / "trials.csv"
        self.csv.write_text("arm,seed,batch,mse,ref\nA,1,32,1,1\nA,2,32,3,6\nB,1,128,0,1\n")
        self.cell = {"label": "tab:a", "row": r"\oursrow", "column": 2}
        self.result = {
            "protocol": "p",
            "metric": "m",
            "source": "trials",
            "where": {"arm": "A"},
            "unit": "seed",
            "n": 2,
            "stat": "mean",
            "digits": 2,
            "uses": [self.cell, {"anchor": "The error is "}],
        }
        self.metric = {"column": "mse", "name": "MSE", "direction": "min"}
        self.project = {
            "sources": {"trials": str(self.csv)},
            "metrics": {"m": self.metric, "a": {"column": "mae", "name": "MAE", "direction": "min"}},
            "protocols": {"p": {"source": "trials", "where": {"batch": 32}}},
            "results": {"test": self.result},
            "displays": {"tab:a": {"metrics": ["m"], "protocol": "p"}},
        }

    def source(self, text):
        tex = self.base / "main.tex"
        tex.write_text(text)
        return Source(tex)

    def run_check(self, text=TABLE):
        return results.check(self.source(text), self.project)

    def test_scope(self):
        for t in (
            "A proof.",
            r"\begin{document}\section{Theory}Theorem 1.\end{document}",
            r"\begin{document}\section{Main Results}Theorem 1. "
            r"\begin{table}Input & $x_2$ \\ \end{table}\end{document}",
        ):
            src = self.source(t)
            self.assertEqual(results.check(src, {})[0], "na")
            self.assertEqual(results.figure_sources(src, {})[0], "na")
        for t in (
            TABLE,
            r"\begin{document}\section{Experiments}Data.\end{document}",
            r"\begin{document}Test accuracy was 92.3.\end{document}",
        ):
            self.assertEqual(results.check(self.source(t), {})[0], "review")
        src = self.source(r"\begin{figure}A plot.\end{figure}")
        self.assertEqual(results.figure_sources(src, {})[0], "review")
        self.assertEqual(results.figure_sources(self.source(FIG), {})[0], "missing")
        bare = self.source(r"\begin{tabular}{lr}M & 2.5\end{tabular}")
        self.assertEqual(results.check(bare, {})[0], "review")

    def test_documented_example(self):
        doc = Path(__file__).resolve().parents[1] / "references/checks/results.md"
        blocks = dict(re.findall(r"```(json|csv)\n(.*?)```", doc.read_text(), re.S))
        self.csv.write_text(blocks["csv"])
        (self.base / "paper.json").write_text(blocks["json"])
        (self.base / "render.py").write_text("raise AssertionError()")
        (self.base / "layout.json").write_text(
            '{"sample_id":21,"split":"test","groups":[[1,3],[2,4]]}'
        )
        (self.base / "figures").mkdir()
        (self.base / "figures/groups.pdf").write_bytes(b"fixture")
        src = self.source(r"""\begin{table}\label{tab:test}
Method A (ours) & $\mathbf{2.00}\pm1.41$ \\
\end{table}
The test error is 2.00.
\begin{figure}\label{fig:groups}
\includegraphics{figures/groups.pdf}
$p(\vx_{1},\vx_{3})/q(\vx_{1},\vx_{3})\cdot p(\vx_{2},\vx_{4})/q(\vx_{2},\vx_{4})$
\end{figure}""")
        files = {}
        facts = project.load(src, self.base / "paper.json", files)
        self.assertEqual(files[str(self.csv.resolve())], sha(self.csv))
        self.assertEqual(results.check(src, facts)[0], "review")
        self.assertEqual(results.figure_sources(src, facts)[0], "review")

    def test_table_and_prose(self):
        status, _, details = self.run_check()
        self.assertEqual(status, "review")
        self.assertIn("重算一致", details[0])
        self.assertEqual(details[0].count("= 2.00"), 2)
        self.assertEqual(self.run_check(TABLE.replace("2.00", "2.10", 1))[0], "fail")
        self.assertEqual(self.run_check(TABLE.replace("is 2", "is 3"))[0], "fail")
        self.assertEqual(self.run_check(TABLE + " The error is 2.00.")[0], "missing")
        self.assertEqual(self.run_check(TABLE.replace(r"1.00$ \\", "1.00$"))[0], "review")
        self.cell["anchor"] = "The error is "
        self.assertEqual(self.run_check()[0], "missing")

    def test_metric_and_protocol(self):
        self.assertEqual(self.run_check(TABLE.replace("MSE", "MAE"))[0], "fail")
        self.result["column"] = "ref"
        self.assertEqual(self.run_check()[0], "fail")
        del self.result["column"]
        self.project["protocols"]["p"]["where"]["batch"] = 128
        self.assertEqual(self.run_check()[0], "fail")
        self.project["protocols"]["p"]["where"] = {}
        self.cell["protocol"] = "p128"
        self.assertEqual(self.run_check()[0], "fail")
        del self.cell["protocol"]
        self.project["displays"]["tab:a"]["metrics"] = ["a"]
        self.assertEqual(self.run_check()[0], "fail")

    def test_statistics(self):
        self.result.update(stat="se", uses=[dict(self.cell, part="error")])
        self.assertEqual(self.run_check()[0], "review")
        self.result["stat"] = "sd"
        self.assertEqual(self.run_check()[0], "fail")
        self.assertEqual(self.run_check(TABLE.replace("1.00", "1.41"))[0], "review")
        self.metric["denominator"] = "ref"
        self.result.update(stat="wins", uses=[self.cell])
        self.assertEqual(self.run_check(TABLE.replace("2.00", "1"))[0], "review")
        self.result["stat"] = "relative_drop"
        self.assertEqual(self.run_check(TABLE.replace("2.00", r"42.86\%"))[0], "review")

    def test_aggregation_order(self):
        self.metric.update(denominator="ref", normalize="before")
        text = TABLE.replace("2.00", "0.75")
        self.assertEqual(self.run_check(text)[0], "review")
        self.metric["normalize"] = "after"
        self.assertEqual(self.run_check(text)[0], "fail")
        self.assertEqual(self.run_check(TABLE.replace("2.00", "0.57"))[0], "review")
        self.csv.write_text(self.csv.read_text().replace("3,6", "3,0"))
        self.metric["normalize"] = "before"
        self.assertEqual(self.run_check(text)[0], "missing")

    def test_integrity(self):
        self.project["protocols"]["p"]["units"] = [2, 3]
        self.assertEqual(self.run_check()[0], "fail")
        self.project["protocols"]["p"]["units"] = [1, 2]
        self.assertEqual(self.run_check()[0], "review")
        self.project["results"]["other"] = self.result
        self.assertEqual(self.run_check()[0], "fail")
        del self.project["results"]["other"]
        self.result["n"] = 3
        self.assertEqual(self.run_check()[0], "fail")
        self.result.update(n=2, unit="arm")
        self.assertEqual(self.run_check()[0], "fail")
        self.result["unit"] = "seed"
        self.project["protocols"]["p"]["sha256"] = sha(self.csv)
        self.csv.write_text(self.csv.read_text() + "\n")
        self.assertEqual(self.run_check()[0], "fail")
        self.csv.unlink()
        self.assertEqual(self.run_check()[0], "missing")

    def test_panels(self):
        plot = self.base / "plot.pdf"
        plot.write_bytes(b"fixture")
        formula = self.base / "formula.tex"
        formula.write_text(r"$p(\vx_{1},\vx_{3})/q(\vx_{1},\vx_{3})$")
        data = self.base / "data.json"
        data.write_text('{"sample":21, "groups":[[1,3]]}')
        self.project["sources"]["sample"] = str(data)
        b = {
            "kind": "model",
            "source": "sample",
            "expect": {"sample": 21},
            "indices": {"field": "groups", "macro": "vx", "repeat": 2},
        }
        fig = {
            "kind": "mixed",
            "source": "trials",
            "asset": "plot.pdf",
            "asset_sha256": sha(plot),
            "panels": {"a": {"kind": "illustration"}, "b": b},
        }
        self.project["figure_sources"] = {"fig:1": fig}

        def check():
            return results.figure_sources(self.source(FIG), self.project)

        status, _, details = check()
        self.assertEqual(status, "review")
        self.assertEqual(len(details), 3)
        self.assertIn("fig:1(b)", details[-1])
        self.assertIn("4 处 vx", details[-1])
        b["source"] = "unknown"
        self.assertEqual(check()[0], "missing")
        b.update(source="sample", expect={"sample": 99})
        self.assertEqual(check()[0], "fail")
        b["expect"] = {"sample": 21}
        fig["asset"] = "alt.pdf"
        self.assertEqual(check()[0], "fail")
        fig["asset"] = "plot.pdf"
        fig["asset_sha256"] = "0" * 64
        self.assertEqual(check()[0], "fail")
        fig["asset_sha256"] = sha(plot)
        fig["kind"] = "illustration"
        self.assertEqual(check()[0], "fail")
        fig["kind"] = "mixed"
        formula.write_text(formula.read_text().replace("3", "2"))
        self.assertEqual(check()[0], "fail")
        del fig["panels"]["b"]
        self.assertEqual(check()[0], "missing")


if __name__ == "__main__":
    unittest.main()
