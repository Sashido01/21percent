"""Offline regression for the exact public home contract, using the generated HTML."""
from pathlib import Path
import unittest
from check_public_portal import check_home_contract

ROOT = Path(__file__).resolve().parents[1]


class PublicHomeContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = (ROOT / "docs/index.html").read_text(encoding="utf-8")

    def test_generated_home(self):
        check_home_contract(self.home)

    def test_rejects_regressions(self):
        cases = (
            ('<!-- signal-home:start -->', '<!-- removed -->', 'opening SIGNAL ROOM'),
            ('<h1 id="signal-home-title">', '<h2 id="signal-home-title">', 'opening SIGNAL ROOM'),
            ('<h2 id="research-title">Лекции</h2>', '<h1 id="research-title">Лекции</h1>', 'permanent lecture'),
            ('id="research-catalog"', 'id="removed-catalog"', 'permanent lecture'),
            ('data-component="matrix" href="#practice"', 'data-component="matrix" href="#wrong"', 'map destinations'),
            ('id="practice"', 'id="wrong"', 'local map target'),
            ('class="signal-shortcut"', 'class="removed-shortcut"', 'home shortcuts'),
            ('class="signal-mascot-actions"', 'class="removed-actions"', 'MAXIMUS quick actions'),
            ('href="portal/maximus-poster.webp"', 'href="portal/maximus-icon.webp"', 'approved MAXIMUS full-body shortcut'),
            ('data-discover="events" href="#club-events"', 'data-discover="events" href="#missing"', 'discover destinations'),
            ('id="club-events"', 'id="missing-events"', 'discover destinations'),
            ('class="signal-scroll-cue" href="#signal-home-discover"', 'class="signal-scroll-cue" href="#missing"', 'discover destinations'),
            ('src="portal/signal-room/core-concept.webp"', 'src="portal/signal-room/core.svg"', 'approved concept core'),
            ('<a href="#constellation"><span class="nav-label">Главная</span></a>',
             '<a href="#ecosystem"><span class="nav-label">Вселенная</span></a>', 'navigation labels'),
        )
        for old, new, error in cases:
            with self.subTest(error=error, old=old):
                self.assertIn(old, self.home)
                with self.assertRaisesRegex(ValueError, error):
                    check_home_contract(self.home.replace(old, new, 1))


if __name__ == "__main__":
    unittest.main()
