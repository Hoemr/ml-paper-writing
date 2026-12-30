"""Exercise TeX checks on already expanded sources, without a TeX installation."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from paper_checks import presentation


def check(text, **config):
    def loc(at):
        return "paper.tex:" + str(text.count("\n", 0, at) + 1)

    return presentation.check(text, loc, config)


class PresentationTest(unittest.TestCase):
    def test_absent(self):
        result = check("A plain document.")
        self.assertEqual(set(result), {"equations", "symbols", "tables", "algorithm", "figure1"})
        self.assertTrue(all(v[0] == "na" for v in result.values()))

    def test_short_display_only(self):
        tex = r"""\Cref{eq:x,eq:y}.
\begin{equation}\label{eq:x}x=2\end{equation}
\begin{align}y=3\label{eq:y}\end{align}
\[x+y=5\]
$$x-y=-1$$
\begin{align*}a&=b\\c&=d\end{align*}
\(z=3\) \$2"""
        status, _, details = check(tex)["equations"]
        self.assertEqual(status, "review")
        self.assertEqual(len(details), 2)
        self.assertIn("paper.tex:4", details[0])
        self.assertIn("x-y", details[1])

    def test_symbol_offsets_and_possible_conflict(self):
        tex = r"""\newcommand{\foo}{$x$}
\begin{document}
Let $x$ denote an observation, and $\theta$ the parameter.
Set \(\vx = \mathbb{R}\).
Let $x$ denote the number of epochs.
\[\text{abc}=\lambda\]"""
        status, _, details = check(tex, symbols={"ignore": [r"\lambda"]})["symbols"]
        self.assertEqual(status, "review")
        self.assertEqual(len(details), 4)
        self.assertIn("paper.tex:3", details[0])
        self.assertIn("paper.tex:5", details[0])
        self.assertIn(r"\vx", details[2])
        self.assertIn(r"\mathbb{R}", details[3])

    def test_math_commands_are_not_variables(self):
        tex = r"\begin{align}x_i&=\sum_{j} y_j\\x_{i}&=\prod_k z_k\pm2\end{align}"
        _, _, details = check(tex)["symbols"]
        names = [item.split("符号 ")[1].split(" 首见")[0] for item in details]
        self.assertEqual(names, ["x_i", "j", "y_j", "k", "z_k"])

    def test_algorithm(self):
        tex = r"""\begin{algorithm*}
\begin{algorithmic}
\STATE $x\gets y$
\STATE Do many things at once.
\end{algorithmic}
\end{algorithm*}"""
        status, _, details = check(tex, algorithm={"budget": 1, "max_words": 3})["algorithm"]
        self.assertEqual(status, "review")
        self.assertEqual(len(details), 1)
        for word in ("跨栏", "超过", "第 2 行"):
            self.assertIn(word, details[0])

    def test_table_scope(self):
        ordinary = r"\begin{table}\caption{Notation} $a$&1\\ $b$&2\\\end{table}"
        self.assertEqual(check(ordinary)["tables"][0], "na")
        tex = (
            ordinary
            + r"""
\begin{table*}
\caption{Comparison}\label{tab:main}
Method & Score\\
Base & \underline{1.0}\\
\rowcolor{gray!10}\ours{} & $\mathbf{2.0}$\\
\end{table*}"""
        )
        cfg = {"ours": [r"\ours"], "main_labels": ["tab:main"]}
        status, _, details = check(tex, tables=cfg)["tables"]
        self.assertEqual(status, "review")
        self.assertEqual(len(details), 1)
        for word in ("粗体标记涉及 1", "下划线标记涉及 1", "gray!10"):
            self.assertIn(word, details[0])
        self.assertEqual(check(ordinary, tables=cfg)["tables"][0], "missing")

    def test_absent_style(self):
        tex = r"\begin{table}\caption{Main results}Method & Score\\ Ours & 3.2\\\end{table}"
        status, _, details = check(tex, tables={"ours": ["Ours"]})["tables"]
        self.assertEqual(status, "review")
        for word in ("未见数值行下划线", "未见数值行粗体", "未见浅色"):
            self.assertIn(word, details[0])

    def test_caption_does_not_style_the_data(self):
        tex = r"""\begin{table}\caption{Main results of \textbf{Ours}}
Method & Error\\ A & 7.2\\ B & 8.4\\\end{table}"""
        _, _, details = check(tex, tables={"ours": ["Ours"]})["tables"]
        self.assertIn("未识别自有方法行", details[0])
        self.assertIn("未见数值行粗体", details[0])

    def test_rank_primary_values_and_ties(self):
        tex = r"""\begin{table}\caption{Scores}\label{tab:main}
\begin{tabular}{lrrr}\toprule Method & Error & Note & Accuracy\\
\midrule A & $\mathbf{.2}\pm 0.3$ & -- & \uline{80\%}\\
B & \underline{0.30 ± 0.1} & ref & \textbf{92\%}\\
C & $\underline{0.3}\pm 0.05$ & ref & 71\%\\
\bottomrule\end{tabular}\end{table}"""
        cfg = {"directions": {"tab:main": ["min", "skip", "max"]}}
        status, _, details = check(tex, tables=cfg)["tables"]
        self.assertEqual(status, "review")
        self.assertEqual(len(details), 3)
        self.assertIn("最佳 A=0.2", details[1])
        self.assertIn("次佳 B=0.30", details[1])
        self.assertIn("次佳 C=0.3", details[1])
        self.assertIn("最佳 B=92%", details[2])
        self.assertIn("次佳 A=80%", details[2])
        self.assertNotIn("标记待核", "".join(details))

    def test_wrong_or_missing_marks(self):
        tex = r"""\begin{table}\label{tab:a}
Method & Loss\\ A & $1\pm\mathbf{0.2}$\\ B & \textbf{2}\\ C & \underline{3}\\
\end{table}"""
        cfg = {"directions": {"tab:a": ["min"]}}
        status, _, details = check(tex, tables=cfg)["tables"]
        self.assertEqual(status, "fail")
        self.assertIn("最佳 A=1（实际无标记，应为粗体", details[1])
        self.assertIn("次佳 B=2（实际粗体，应为下划线", details[1])
        self.assertIn("其他 C=3（实际下划线，应为无标记", details[1])

    def test_swap_is_proven_only_in_simple_declared_columns(self):
        tex = r"""\begin{table}\label{tab:a}
\begin{tabular}{lr}Method & Loss\\
A & \underline{0.2}\\
\rowcolor{gray!10}Mine (ours) & \textbf{0.6}\\
\end{tabular}\end{table}"""
        cfg = {"directions": {"tab:a": ["min"]}, "ours": ["mine"]}
        status, _, details = check(tex, tables=cfg)["tables"]
        self.assertEqual(status, "fail")
        self.assertIn("gray!10", details[0])
        for other in (
            tex.replace("0.2", "0.6"),
            tex.replace("A &", "Oracle &"),
            tex.replace("0.2", r"0.2\%"),
            tex.replace("textbf", "best"),
            tex.replace("{lr}", r"{l>{\bfseries}r}"),
        ):
            with self.subTest(other=other):
                self.assertEqual(check(other, tables=cfg)["tables"][0], "review")
        self.assertEqual(check(tex, tables={"directions": {"tab:a": ["max"]}})["tables"][0], "review")

    def test_complex_table_never_ranks_across_groups(self):
        tex = r"""\begin{table}\label{tab:a}
Method & Loss\\ A & 1\\ B & 2\\ \midrule C & 3\\ D & 4\\
\end{table}"""
        cfg = {"directions": {"tab:a": ["min"]}}
        status, _, details = check(tex, tables=cfg)["tables"]
        self.assertEqual(status, "review")
        self.assertIn("未自动排名", details[1])
        self.assertNotIn("标记待核", details[1])

    def test_figure_keeps_caption_and_resource(self):
        tex = r"""\begin{figure}\caption*{Unnumbered}\end{figure}
\begin{figure*}
\includegraphics[width=\linewidth]{a.pdf}
\caption[Short]{\textbf{A.} Compare $x_i$ and $y_i$.}
\end{figure*}
\begin{figure}\includegraphics{b.pdf}\end{figure}"""
        status, _, details = check(tex)["figure1"]
        self.assertEqual(status, "review")
        self.assertIn("Compare", details[0])
        self.assertIn("paper.tex:3", details[1])
        self.assertIn("a.pdf", details[1])
        self.assertNotIn("b.pdf", "".join(details))


if __name__ == "__main__":
    unittest.main()
