"""Resolve the repository's retained navigation links; no media-byte claim."""
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
NAVIGATION_DOCS = (
    'README.md', 'AGENTS.md', 'CONTRIBUTING.md', 'GLOSSARY.md',
    *(path.relative_to(ROOT).as_posix() for path in sorted((ROOT / 'docs').rglob('*.md'))),
    'src/assetkit/README.md', 'src/assetkit/DESIGN.md', 'src/assetkit/GLOSSARY.md',
    'sites/assetkit/README.md', 'sites/anatomy-gallery/README.md', 'sites/workbench/README.md',
    'sites/workbench/validation/README.md', 'experiments/ultrasound-sweep/volumetric/README.md',
    'packages/contracts/README.md', 'packages/ultrasound-runtime/README.md', 'packages/review-deck/README.md',
    'lessons/body-systems/README.md', 'lessons/ultrasound-anatomy/README.md', 'lessons/bio-os/README.md',
    'reviews/README.md', 'reviews/ultrasound/README.md', 'records/work-items/backlog.md',
    'models/pregnancy_mid_ultrasound/README.md', 'reviews/testes/2026-10-30-native-epididymis/README.md',
    'sources/README.md', 'transport/README.md',
    'experiments/ultrasound-sweep/README.md', 'experiments/ultrasound-sweep/cases/README.md',
    'experiments/ultrasound-sweep/carotid-survey/README.md',
)


class DirectoryNavigation(unittest.TestCase):
    def test_relative_links_and_fragments_resolve(self):
        for name in NAVIGATION_DOCS:
            doc = ROOT / name
            for link in LINK.findall(doc.read_text()):
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                target = doc.parent / unquote(url.path) if url.path else doc
                with self.subTest(doc=name, link=link):
                    self.assertTrue(target.exists(), link)
                    if url.fragment:
                        if target.is_dir():
                            target = target / 'README.md'
                        headings = re.findall(r'^#{2,6} (.+)$', target.read_text(), re.MULTILINE)
                        anchors = {re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings}
                        self.assertIn(url.fragment, anchors)


if __name__ == '__main__':
    unittest.main()
