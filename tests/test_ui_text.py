"""0.9.0a9: labels stay readable at any size (Roy: text ran over on the mini and the iPad)."""
import unittest

from PySide6.QtGui import QFontMetrics, QImage, QPainter
from PySide6.QtWidgets import QApplication

from biome.ui.widgets import fit_text, short_name

APP = QApplication.instance() or QApplication([])


class FitTextTests(unittest.TestCase):
    def test_names_lose_their_bracketed_explanation(self):
        self.assertEqual(short_name("Damping (shorter, darker ring)"), "Damping")
        self.assertEqual(short_name("Tempo"), "Tempo")
        self.assertEqual(short_name("(odd)"), "(odd)")

    def test_text_is_shrunk_then_cut_to_fit_whatever_the_size(self):
        img = QImage(400, 60, QImage.Format_ARGB32)
        p = QPainter(img)
        for px in (10, 14, 20, 40):
            for width in (30, 80, 200):
                text = fit_text(p, "Displacement of hits off the beat", width, px)
                self.assertLessEqual(QFontMetrics(p.font()).horizontalAdvance(text), width + 1, (px, width))
        short = fit_text(p, "Mute", 200, 14)
        self.assertEqual(short, "Mute")
        self.assertEqual(p.font().pixelSize(), 14, "short text keeps its size")
        p.end()


if __name__ == "__main__":
    unittest.main()
