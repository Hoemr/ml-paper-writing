"""Regression cases for the structural cues, not judgments about paper quality."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from paper_checks import structure


def assess(text, config=None):
    return structure.check(
        text, lambda offset: "paper.tex:" + str(text.count("\n", 0, offset) + 1), config or {}
    )


INTRO = r"""\section{Introduction}\label{intro}
First.

Second.
\begin{figure*}
\caption{One?}

\end{figure*}

Third.

Fourth.

\emph{Our contributions are threefold.}
\begin{itemize}
\setlength{\itemsep}{2pt}
\item One.
\item Two.
\item Three.
\end{itemize}
"""
BACKGROUND = r"""\section{Background}
\subsection{Problem Setup}
Notation.
\subsection{Related Work}
\paragraph{First} A.
\paragraph{Second} B.
\paragraph{Third} C.
"""
RQ = r"""\section{Experiments}
We compare RQ1 and RQ2.
\subsection{RQ1. Does the method work?}
\paragraph{Answer to RQ1.} Yes.
\subsection{RQ2. What changes?}
\paragraph{Answer to RQ2.} More.
"""


class Structure(unittest.TestCase):
    def test_positive(self):
        rows = assess(INTRO + BACKGROUND + RQ)
        for key in ("contributions", "second_section", "related", "rq"):
            self.assertEqual(rows[key][0], "pass", rows[key])
        self.assertEqual(rows["intro"][0], "review")
        self.assertIn("未识别摘要", rows["intro"][1])
        self.assertIn("paper.tex:2", rows["intro"][2][0])
        self.assertEqual(len(rows["intro"][2]), 4)
        self.assertEqual(rows["theory"][0], "na")

    def test_intro_counts_and_alignment(self):
        extra = INTRO.replace("Fourth.", "Fourth.\n\nFifth.")
        abstract = "\\begin{abstract}Task.\n\nFinding.\\end{abstract}\n"
        for body, n in ((INTRO, 4), (extra, 5)):
            status, _, details = assess(abstract + body)["intro"]
            self.assertEqual(status, "review")
            self.assertEqual(len(details), n + 2)
            self.assertIn("A2 paper.tex:3 Finding.", details)
            self.assertTrue(details[-1].startswith(f"I{n} "))
            self.assertNotIn("threefold", " ".join(details))
            self.assertEqual(assess(body)["contributions"][0], "pass")
        self.assertEqual(assess(extra, {"intro": {"paragraphs": 4}})["intro"][0], "fail")
        self.assertEqual(assess(extra, {"intro": {"paragraphs": 5}})["intro"][0], "review")
        self.assertEqual(assess(INTRO.replace("Fourth.", ""))["intro"][0], "fail")
        self.assertEqual(assess(extra.replace("Fifth.", "Fifth.\n\nSixth."))["intro"][0], "fail")
        self.assertEqual(assess(extra, {"intro": {"paragraphs": [3, 6]}})["intro"][0], "fail")

    def test_contributions(self):
        for bad in (
            INTRO.replace("Two.", ""),
            INTRO.replace(r"\item Two.", ""),
            INTRO + "More text.",
            INTRO.split(r"\begin{itemize}")[0],
        ):
            self.assertEqual(assess(bad)["contributions"][0], "fail")
        self.assertEqual(assess(INTRO.replace("itemize", "enumerate"))["contributions"][0], "pass")

    def test_inline_contributions(self):
        prefix = INTRO.split(r"\emph{Our contributions")[0]
        raw = prefix + "Our contributions are threefold.\nFirst, this.\nSecond, that.\nThird, another."
        self.assertEqual(assess(raw)["intro"][0], "review")
        self.assertEqual(len(assess(raw)["intro"][2]), 4)
        self.assertEqual(assess(raw)["contributions"][0], "pass")
        self.assertNotEqual(assess(raw.replace("Third,", ""))["contributions"][0], "pass")

    def test_related(self):
        separate = assess(
            INTRO
            + BACKGROUND.split("Notation.")[0]
            + BACKGROUND[BACKGROUND.index(r"\subsection{Related") :].replace("subsection", "section")
        )
        self.assertEqual(separate["related"][0], "pass")
        self.assertEqual(separate["second_section"][0], "fail")
        self.assertEqual(assess(INTRO + BACKGROUND.replace("A.", "A?"))["related"][0], "pass")
        self.assertEqual(assess(INTRO + BACKGROUND.replace("{First}", "{Why?}"))["related"][0], "fail")
        self.assertEqual(
            assess(INTRO + BACKGROUND.replace("Problem Setup", "Notation"))["second_section"][0], "fail"
        )
        self.assertEqual(
            assess(INTRO + BACKGROUND.replace(r"\paragraph{Third}", ""))["related"][0], "fail"
        )

    def test_theorems(self):
        thm = r"\begin{thm}A.\end{thm}"
        self.assertEqual(assess(thm * 2)["theory"][0], "pass")
        self.assertEqual(assess(thm * 3)["theory"][0], "review")
        prop = r"\begin{proposition}[Topic]B.\end{proposition}"
        self.assertEqual(assess(prop * 2)["theory"][0], "review")
        rows = assess(thm + r"\appendix" + thm + prop)
        self.assertEqual(rows["theory"][0], "review")
        self.assertEqual(rows["theorem_titles"][0], "fail")
        self.assertEqual(len(rows["theorem_titles"][2]), 1)

    def test_answers(self):
        self.assertEqual(assess(RQ.replace("Answer to RQ2", "Answer to RQ1"))["rq"][0], "fail")
        self.assertEqual(assess(RQ.replace("More.", ""))["rq"][0], "fail")
        self.assertEqual(assess(RQ.replace("Answer to RQ2", "Findings"))["rq"][0], "review")
        self.assertEqual(assess(r"\section{Experiments}No questions.")["rq"][0], "fail")
        self.assertEqual(
            assess(r"\section{实验}\subsection{研究问题一：消融结果？}\paragraph{回答一}提升。")["rq"][
                0
            ],
            "review",
        )

    def test_chinese(self):
        doc = r"""\section{引言}
甲。

乙。

丙。

丁。
本文贡献如下：
\begin{enumerate}\item 甲\item 乙\item 丙\end{enumerate}
\section{预备知识}\subsection{问题设定}定义。
\subsection{相关工作}\subsubsection{甲}甲。\subsubsection{乙}乙。\subsubsection{丙}丙。
\section{实验}\subsection{研究问题一：整体效果如何？}\paragraph{研究问题一的回答}整体有提升。"""
        rows = assess(r"\section*{摘要}同一任务。" + doc)
        self.assertEqual(rows["intro"][0], "review")
        self.assertIn("同一任务", rows["intro"][2][0])
        for key in ("contributions", "second_section", "related", "rq"):
            self.assertEqual(rows[key][0], "pass", rows[key])

    def test_boundaries(self):
        intro = INTRO.replace("First.\n\nSecond.", r"First.\par Second.")
        self.assertEqual(len(assess(intro)["intro"][2]), 4)
        self.assertEqual(assess(INTRO.replace("Three.", "{}"))["contributions"][0], "fail")
        self.assertEqual(assess(r"\section*{Appendix}\begin{theorem}X\end{theorem}")["theory"][0], "na")
        self.assertEqual(assess(r"\end{document}\begin{thm}[X]")["theorem_titles"][0], "na")
        self.assertEqual(assess(RQ.replace("RQ2", "RQ1"))["rq"][0], "review")
        raw = "\\section{Experiments}\nRQ1: Does it work?\nAnswer to RQ1: Yes."
        self.assertEqual(assess(raw)["rq"][0], "pass")


if __name__ == "__main__":
    unittest.main()
