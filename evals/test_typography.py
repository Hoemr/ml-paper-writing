"""Optional local rendering tests. No fonts are installed or downloaded."""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[1] / "references/typography"
FONTS = SAMPLE / "fonts"


@unittest.skipUnless(shutil.which("pdffonts") and shutil.which("pdftotext"), "Requires Poppler")
class Typography(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        search = str(FONTS) + os.pathsep
        self.env = dict(os.environ, MPLBACKEND="Agg", TTFONTS=search, OPENTYPEFONTS=search)

    def execute(self, *args):
        cmd = subprocess.run(args, cwd=self.folder, env=self.env, text=True, capture_output=True)
        self.assertEqual(cmd.returncode, 0, cmd.stdout + cmd.stderr)
        return cmd

    def check_fonts(self, name):
        listing = self.execute("pdffonts", name)
        self.assertNotIn("Mismatch", listing.stderr)
        for weight in ("Regular", "SemiBold"):
            self.assertRegex(listing.stdout, rf"MapleMono-{weight}.*\byes\s+yes\s+yes\b")
        self.assertNotIn("Type 3 ", listing.stdout)
        return self.execute("pdftotext", "-layout", name, "-").stdout

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "Requires Matplotlib")
    def test_plot(self):
        self.execute(sys.executable, "-B", SAMPLE / "plot.py")
        text = self.check_fonts("curves.pdf")
        for label in ("Softplus", "ReLU", "−4"):
            self.assertIn(label, text)

    def check_tex(self, engine):
        fixture = (SAMPLE / "snippet.tex").read_text()
        operators = "0O1Il != -> <="
        fixture = fixture.replace(r"\end{minipage}", r"\par\verb|" + operators + r"|\end{minipage}")
        (self.folder / "example.tex").write_text(fixture)
        self.execute(engine, "-no-shell-escape", "-halt-on-error", "-interaction=batchmode", "example.tex")
        log = (self.folder / "example.log").read_text(errors="replace")
        self.assertNotRegex(log, r"Missing character|Overfull \\[vh]box")
        text = self.check_fonts("example.pdf")
        for token in (operators, "y = np.logaddexp(0, x)", "y = np.maximum(0, x)"):
            self.assertIn(token, re.sub(r"\s+", " ", text))

    @unittest.skipUnless(shutil.which("lualatex"), "Requires LuaLaTeX")
    def test_lua_otf(self):
        self.check_tex("lualatex")

    @unittest.skipUnless(shutil.which("xelatex"), "Requires XeLaTeX")
    def test_xe_ttf(self):
        self.check_tex("xelatex")


if __name__ == "__main__":
    unittest.main()
