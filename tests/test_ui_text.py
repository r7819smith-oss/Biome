"""0.9.0a9: labels stay readable at any size (Roy: text ran over on the mini and the iPad)."""
import unittest

from PySide6.QtGui import QFontMetrics, QImage, QPainter
from PySide6.QtWidgets import QApplication

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent

from biome.ui.widgets import ParamSlider, fit_text, short_name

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


class SwitchTests(unittest.TestCase):
    def test_an_on_off_control_is_a_switch_that_a_tap_flips(self):
        w = ParamSlider("prism.live", "Line in")
        w.switch = True
        w.resize(300, 44)
        w.show_value(0.0, "Off")
        got = []
        w.moved.connect(lambda pid, pos: got.append((pid, pos)))
        tap = QMouseEvent(QEvent.MouseButtonPress, QPointF(20, 10), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
        w.mousePressEvent(tap)
        self.assertEqual(got, [("prism.live", 1.0)])
        w.mousePressEvent(tap)
        self.assertEqual(got[-1], ("prism.live", 0.0))
        self.assertFalse(w.dragging, "nothing to drag")
        image = QImage(300, 44, QImage.Format_ARGB32)
        w.render(image)                                   # paints without errors


if __name__ == "__main__":
    unittest.main()
