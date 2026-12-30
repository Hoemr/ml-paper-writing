"""Print-layout candidates and the PDF evidence required to accept them."""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_paper
from paper_checks import typesetting
from paper_checks.source import Source


class TypesettingTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / "main.tex"
        self.out = self.root / "audit"

    def inspect(self, text):
        self.main.write_text(text, encoding="utf-8")
        return typesetting.check(Source(self.main))

    def audit(self, *options):
        args = verify_paper.parser().parse_args(
            [
                str(self.main),
                "--only",
                ",".join(typesetting.RULES),
                "--out",
                str(self.out),
                *options,
            ]
        )
        with contextlib.redirect_stdout(io.StringIO()):
            return verify_paper.run(args)

    def test_objects_and_source_locations(self):
        (self.root / "part.tex").write_text(
            r"""% \texttt{ignored}
\begin{figure*}\includegraphics[width=.9\textwidth]{plot}\label{fig:r}\end{figure*}
\begin{tikzpicture}diagram\end{tikzpicture}
\includegraphics{example}
\texttt{nonbreakableIdentifier123456789}
\verb|\texttt{skip}|"""
        )
        rows = self.inspect(r"\input{part}")
        figures = rows["figure_layout"][2]
        self.assertEqual(len(figures), 3)
        self.assertIn("part.tex:2", figures[0])
        self.assertIn("fig:r", figures[0])
        self.assertIn(r".9\textwidth", figures[0])
        self.assertEqual(len(rows["texttt"][2]), 1)
        self.assertIn("part.tex:5", rows["texttt"][2][0])
        self.assertIn("长串", rows["texttt"][2][0])
        self.assertEqual(self.audit(), 2)

    def test_appendix_fonts_scaling_and_grouped_headers(self):
        rows = self.inspect(r"""
\begin{table}\small\begin{tabular}{ll}A & B\end{tabular}\end{table}
\appendix
\begin{table*}\footnotesize\resizebox{\linewidth}{!}{
\begin{tabular}{lrr} & \multicolumn{2}{c}{Metrics}\\
\cmidrule(lr){2-3}A & B & C\end{tabular}}\end{table*}
\begin{longtable}{ll}\multicolumn{2}{c}{Group}\\ A&B\end{longtable}
""")
        state, _, details = rows["table_layout"]
        self.assertEqual(state, "review")
        self.assertEqual(len(details), 6)
        self.assertNotIn("cmidrule", details[0])
        self.assertIn("缩放", details[1])
        self.assertIn("2-3", details[2])
        self.assertIn("宜用", details[4])
        self.assertIn(r"\footnotesize", details[5])
        self.assertIn(r"\small", details[5])

    def test_tags_breaks_and_alignment(self):
        rows = self.inspect(r"""
Inline $a=b$ and \[x=y\] and $$u=v$$.
\begin{equation}x=y\end{equation}
\begin{align*}a &= b+c \\ &\quad {}+d\end{align*}
\begin{gather}x=y+ \notag \\ z\end{gather}
\[x=y\tag{T}\]
""")
        details = rows["equation_layout"][2]
        self.assertEqual(len(details), 4)
        self.assertIn("编号", details[0])
        self.assertNotIn("编号", details[1])
        self.assertNotIn("拆项", details[1])
        self.assertIn("未见 &", details[2])
        self.assertIn("拆项", details[2])
        self.assertIn("编号", details[3])

    def test_local_table_size_and_header_layers(self):
        rows = self.inspect(r"""
\begin{table}\small\begin{tabular}{lrrrr}
\cmidrule{2-4}\cmidrule(lr){4-5} X & A & B & C & D\\
Y & {\scriptsize mix} & 1 & 2 & 3\end{tabular}\end{table}
\begin{table}\small\begin{tabular}{lrrrr}
\cmidrule{2-5}\morecmidrules\cmidrule{2-3}\cmidrule{4-5}
X & A & B & C & D\end{tabular}\end{table}
""")
        details = rows["table_layout"][2]
        self.assertEqual(len(details), 4)
        self.assertIn("表内", details[0])
        self.assertIn("重叠", details[1])
        self.assertNotIn("重叠", details[3])

    def test_internal_breaks_and_partial_alignment(self):
        rows = self.inspect(r"""
\[A=\begin{bmatrix}1&2\\3&4\end{bmatrix}\]
\begin{equation}B=\begin{cases}1 & x>0\\0 & x\leq0\end{cases}\end{equation}
\begin{align*}X &= Y \\ + Z\end{align*}
\begin{align}x=y \notag\end{align}
\begin{align}a =& b \\ c =& d\end{align}
""")
        details = rows["equation_layout"][2]
        self.assertEqual(len(details), 3)
        self.assertIn("编号", details[0])
        self.assertNotIn("对齐", details[0])
        self.assertIn("第 2 行未见 &", details[1])
        self.assertIn("关系符后", details[2])

    def test_absent_objects(self):
        rows = self.inspect(r"Plain text. \verb|\texttt{abc}| $x+y$ \[z=0\]")
        self.assertEqual({row[0] for row in rows.values()}, {"na"})

    @unittest.skipUnless(
        find_spec("pymupdf") and shutil.which("pdflatex"), "needs pdfLaTeX and PyMuPDF"
    )
    def test_rendered_evidence(self):
        self.inspect(r"""\documentclass{article}
\usepackage{amsmath,booktabs}
\begin{document}
Read \texttt{src/\allowbreak model.py} for details.
\begin{figure}[h]\centering\rule{\linewidth}{4pt}\caption{Reference bar.}\end{figure}
\begin{table}[h]\small
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrr@{}}
\toprule & \multicolumn{2}{c}{Metrics}\\
\cmidrule(lr){2-3} Model & A & B\\ \bottomrule
\end{tabular*}\end{table}
\begin{align} y &= x + a \notag\\ &\quad {}+ b. \end{align}
\end{document}""")
        subprocess.run(
            ["pdflatex", "-no-shell-escape", "-halt-on-error", "main.tex"],
            cwd=self.root,
            check=True,
            stdout=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        self.assertEqual(self.audit(), 3)
        form = json.loads((self.out / "review-template.json").read_text())
        self.assertEqual(set(form["decisions"]), set(typesetting.RULES))
        examples = {
            "figure_layout": ["参考条两端与正文齐平"],
            "table_layout": ["表线与正文齐平，表体同字号", "短横线覆盖指标列 2 和 3"],
            "equation_layout": ["第二行加号与项同行，编号独占右侧空间"],
            "texttt": ["文件名完整，前后词距正常"],
        }
        for key, row in form["decisions"].items():
            self.assertEqual(len(row["coverage"]), len(examples[key]))
            row.update(status="pass", evidence="PDF:1 " + examples[key][0])
            for ident, note in zip(row["coverage"], examples[key]):
                row["coverage"][ident] = "PDF:1 " + note
        review = self.root / "signed.json"
        review.write_text(json.dumps(form))
        self.assertEqual(self.audit("--review", str(review)), 0)
        coverage = form["decisions"]["table_layout"]["coverage"]
        for wrong in ("main.tex:5 只查看了表格源码", "PDF:2 表格字号一致", "PDF:1 已看"):
            coverage[next(iter(coverage))] = wrong
            review.write_text(json.dumps(form))
            with self.assertRaises(ValueError):
                self.audit("--review", str(review))
        coverage.clear()
        review.write_text(json.dumps(form))
        with self.assertRaises(ValueError):
            self.audit("--review", str(review))
        self.main.with_suffix(".pdf").unlink()
        self.assertEqual(self.audit(), 2)


if __name__ == "__main__":
    unittest.main()
