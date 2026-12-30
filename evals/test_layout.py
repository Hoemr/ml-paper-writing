"""Synthetic single- and double-column PDFs. No author files or TeX needed."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from paper_checks import layout

try:
    import pymupdf as fitz
except ImportError:
    fitz = None


LINE = "A sentence about the effect of feature groups"
LONG = LINE + " on held-out data with a common test distribution"


def write(page, x, y, text):
    page.insert_text((x, y), text, fontsize=10)


@unittest.skipUnless(fitz, "PyMuPDF is required for rendering tests")
class LayoutTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.pdf = Path(directory.name) / "trial.pdf"
        self.doc = fitz.open()
        self.addCleanup(self.doc.close)
        self.page = self.doc.new_page()

    def scan(self, **config):
        self.doc.save(self.pdf)
        return layout.check(self.pdf, config)

    def test_blank_scan_missing_and_invalid(self):
        self.doc.new_page().insert_image((40, 40, 400, 500), stream=self.page_image())
        self.scan()
        for path in [self.pdf, None, self.pdf.with_suffix(".missing")]:
            self.assertEqual({v[0] for v in layout.check(path, {}).values()}, {"missing"})
        self.pdf.write_bytes(b"")
        self.assertEqual(layout.check(self.pdf, {})["tails"][0], "missing")

    def page_image(self):
        image = fitz.Pixmap(fitz.csRGB, (0, 0, 32, 32), False)
        image.clear_with(128)
        return image.tobytes()

    def test_two_columns(self):
        for x, gap, tail in [(55, 72, "results."), (308, 48, "new data.")]:
            for y in [95, 107, 119, 131 + gap, 143 + gap]:
                write(self.page, x, y, LINE)
            write(self.page, x, 131, tail)
        result = self.scan()
        self.assertEqual(result["tails"][0], "review")
        self.assertEqual(len(result["tails"][2]), 2)
        self.assertIn("左栏基线间距 72.0 pt", result["spacing"][2][0])
        self.assertIn("右栏基线间距 48.0 pt", result["spacing"][2][1])
        self.assertEqual(result["isolates"][0], "pass")
        strict = layout.check(self.pdf, {"spacing": {"gap_lines": 5}})
        self.assertEqual(len(strict["spacing"][2]), 1)

    def test_word_cutoff_follows_target_lower_bound(self):
        write(self.page, 55, 90, LINE)
        write(self.page, 55, 102, "classification loss.")
        self.assertEqual(self.scan()["tails"][0], "review")
        narrower = layout.check(self.pdf, {"tails": {"target": [0.32, 0.85]}})
        self.assertEqual(narrower["tails"][0], "pass")

    def test_short_phrase_before_display_is_not_a_sentence_ending(self):
        for y, phrase in [(90, "functions,"), (150, "multiplier"), (210, "results.")]:
            write(self.page, 55, y, LONG)
            write(self.page, 55, y + 12, phrase)
            write(self.page, 200, y + 32, "x = 2")
        tails = self.scan()["tails"][2]
        self.assertEqual(len(tails), 3)
        self.assertIn("公式前短尾候选", tails[0])
        self.assertIn("公式前短尾候选", tails[1])
        self.assertIn("段尾短行候选", tails[2])

    def test_single_column_break_and_overflow(self):
        for y in [669, 681, 715]:
            write(self.page, 65, y, LONG)
        page = self.doc.new_page()
        write(page, 65, 83, "remaining.")
        for y in [109, 121, 133]:
            write(page, 65, y, LONG)
        page = self.doc.new_page()
        write(page, 65, 83, "conclusions.")
        result = self.scan()
        self.assertIn("单栏", result["tails"][2][0])
        self.assertIn("底部疑似段首孤行", str(result["isolates"][2]))
        self.assertIn("顶部疑似续段孤行", str(result["isolates"][2]))
        self.assertIn("溢出 1 行", str(result["isolates"][2]))

    def test_exclude_non_prose_and_filled_gaps(self):
        page = self.page
        for y in [84, 96, 196, 208, 268]:
            write(page, 58, y, LONG + ".")
        page.draw_rect((61, 113, 435, 164), color=None, fill=(0.6, 0.8, 0.9))
        write(page, 58, 181, "Figure 1.")
        write(page, 58, 225, "sum = total.")
        write(page, 58, 239, "Table 1.")
        write(page, 58, 252, "1.20")
        write(page, 58, 285, "References")
        write(page, 58, 297, "citation.")
        write(page, 58, 824, "footer.")
        self.assertEqual({v[0] for v in self.scan().values()}, {"pass"})


if __name__ == "__main__":
    unittest.main()
