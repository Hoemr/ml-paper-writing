"""Per-object evidence tests. No external compiler or network access."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from paper_checks import displays
from paper_checks.source import Source

TABLE = r"""\begin{table*}
\caption[Mine (ours)]{\textbf{Mine (ours)}. MSE $\downarrow$.}
\label{tab:a}\begin{tabular}{lrr}
Method & MSE $\downarrow$ & Accuracy $\uparrow$\\
Other & 1 & 0.4\\
\rowcolor{gray!10}Mine (ours) & 0.5 & 0.8\\
\end{tabular}\end{table*}"""
FIG = r"""\begin{figure}
\includegraphics[width=\linewidth]{a.pdf}
\caption{Mine (ours). MSE ↓}\label{fig:a}
\end{figure}"""
METRICS = {
    "err": {"name": "MSE", "direction": "min"},
    "acc": {"name": "Accuracy", "direction": "max"},
    "cov": {"name": "Coverage", "direction": "target", "target": 0.9},
    "ov": {"name": "Overlap", "direction": "descriptive"},
}


def run(tex, records, artwork=None, **config):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "paper.tex"
        path.write_text(tex, encoding="utf-8")
        source = Source(path)
        source.art_text = artwork or {}
        cfg = {"display_marker": "(ours)", "ours": ["Mine", "Ours", r"\ours"], **config}
        return displays.check(source, None, cfg, {"displays": records, "metrics": METRICS})


def entry(*metrics, role="comparison", ours=True, **kw):
    return {"metrics": list(metrics), "role": role, "ours": ours, **kw}


class DisplaysTest(unittest.TestCase):
    def test_table_label_not_caption_or_shading(self):
        records = {"tab:a": entry("err", "acc")}
        self.assertEqual(run(TABLE, records)[0], "pass")
        bad = TABLE.replace("Mine (ours) &", "Mine &")
        status, _, details = run(bad, records)
        self.assertEqual(status, "fail")
        self.assertIn("(ours)", details[0])
        self.assertEqual(run(bad.replace("Other &", "Other (ours) &"), records)[0], "fail")
        self.assertEqual(run(bad.replace("Mine &", r"\ours &"), records)[0], "review")
        self.assertEqual(
            run(bad.replace("Mine &", "Mine [本文] &"), records, display_marker="[本文]")[0], "pass"
        )

    def test_direction_per_metric_and_per_table(self):
        records = {"tab:a": entry("err", "acc")}
        for variant in (
            TABLE.replace(r"MSE $\downarrow$ &", "MSE &"),
            TABLE.replace(r"\uparrow", "↓"),
            TABLE.replace("Accuracy", "MSE ↑ Accuracy"),
        ):
            with self.subTest(variant=variant):
                self.assertEqual(run(variant, records)[0], "fail")
        self.assertEqual(run(TABLE.replace("MSE", "RMSE"), records)[0], "review")
        self.assertEqual(run(TABLE.replace(r"\downarrow", r"\lowerbetter"), records)[0], "review")

    def test_target_and_description(self):
        records = {"tab:a": entry("cov", "ov")}
        sample = (
            TABLE.replace(r"MSE $\downarrow$", "Coverage (closer to 90% is better)")
            .replace(r"Accuracy $\uparrow$", "Overlap")
            .replace("90%", r"90\%")
        )
        self.assertEqual(run(sample, records)[0], "pass")
        self.assertEqual(run(sample.replace("90", "95"), records)[0], "review")
        self.assertEqual(run(sample.replace("closer", "↑"), records)[0], "fail")
        self.assertEqual(run(sample.replace("Overlap", "Overlap ↑"), records)[0], "review")

    def test_unregistered_and_absent(self):
        self.assertEqual(run("No floats.", {})[0], "na")
        self.assertEqual(run(TABLE, {})[0], "review")
        self.assertEqual(run(r"\includegraphics{b}", {})[0], "review")
        self.assertEqual(run(TABLE, {"tab:b": entry("err")})[0], "missing")
        self.assertEqual(run(TABLE, {"tab:a": entry("bad")})[0], "missing")
        self.assertEqual(run(TABLE, {"tab:a": entry("err", ablation=True)})[0], "review")
        self.assertEqual(run(TABLE + TABLE, {"tab:a": entry("err")})[0], "fail")

    def test_data_example_exempt(self):
        self.assertEqual(run(FIG, {"fig:a": entry(role="data", ours=False)})[0], "pass")

    def test_art_is_local_and_cannot_borrow_from_caption(self):
        records = {"fig:a": entry("err"), "fig:b": entry("err")}
        tex = FIG + r"\appendix" + FIG.replace("fig:a", "fig:b").replace("a.pdf", "b.png")
        status, _, details = run(tex, records, {"a.pdf": "Mine (ours)\nMSE ↓"})
        self.assertEqual(status, "review")
        items = "\n".join(d for d in details if "fig:b" in d)
        for word in ("b.png", "未在", "未定位指标名"):
            self.assertIn(word, items)
        self.assertNotIn("见 (ours)。", items)
        self.assertEqual(run(tex, records, {"a.pdf": "Mine (ours)\nMSE ↑"})[0], "fail")

    def test_shared_legend(self):
        tex = FIG.replace(r"\caption", r"\includegraphics{legend.pdf}\caption")
        art = {"a.pdf": "Accuracy ↑\nMSE ↓", "legend.pdf": "Mine (ours)"}
        status, _, items = run(tex, {"fig:a": entry("err", "acc")}, art)
        self.assertEqual(status, "review")
        self.assertIn("见 (ours)。Mine", "\n".join(items))
        self.assertNotIn("未见方向", "\n".join(items))

    def test_nested_caption_does_not_label_an_unrelated_panel(self):
        tex = FIG.replace(r"\includegraphics", r"\subcaption{Model \textbf{(ours)}}\includegraphics")
        status, _, items = run(tex, {"fig:a": entry("err")}, {"a.pdf": "Mine\nMSE \ue014P ↓"})
        self.assertEqual(status, "review")
        self.assertIn("未在方法行", "\n".join(items))
        self.assertIn("[pass] err", "\n".join(items))

    def test_target_in_shared_legend_needs_axis_review(self):
        art = {"a.pdf": "Mine (ours)\nCoverage\nTruth (closer is better)"}
        status, _, items = run(FIG, {"fig:a": entry("cov")}, art)
        self.assertEqual(status, "review")
        self.assertIn("共享真值图例", "\n".join(items))

    def test_table_assignment_without_project(self):
        status, _, items = run(TABLE.replace("Mine (ours) &", "Mine &"), {}, ours=["Mine"])
        self.assertEqual(status, "fail")
        self.assertIn("未登记", "\n".join(items))


if __name__ == "__main__":
    unittest.main()
