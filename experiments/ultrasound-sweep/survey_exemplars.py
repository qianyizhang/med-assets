"""Bind worked survey chapters to their separately registered teaching subjects."""

from html import escape
from urllib.parse import urlencode
from pathlib import Path

from assetkit.ultrasound.exemplars import bind_consumer as bind_consumer, configure_exemplars


REPO = Path(__file__).resolve().parents[2]
CASES = Path(__file__).with_name('cases')


def configure(destination, tours, evidence):
    return configure_exemplars(REPO, destination, tours, evidence)


def companion_html(chapter):
    return sweep_companion_html(chapter) + pathology_html(chapter)


def pathology_html(chapter):
    if (scene := chapter.get('pathology')) is None:
        return ''
    label = 'Authored teaching anatomy · interactive 3D'
    url = escape('../../pathology/index.html?' + urlencode({'scene': scene['sceneSha256']}), quote=True)
    return (f'<details class="ct-exemplar pathology-exemplar"><summary>{label}</summary>'
            f'<p>{escape(scene["observation"])}</p>'
            f'<iframe loading="lazy" title="{label}" data-src="{url}"></iframe></details>')


def sweep_companion_html(chapter):
    exemplar = chapter.get('exemplar')
    if exemplar is None:
        return ''
    query = urlencode({'sweep': exemplar['sweep'], 'frame': exemplar['frame'], 'embed': 1, 'layout': 'probe-scan'})
    if exemplar.get('referenceKind') == 'modeled':
        label = 'Modeled reference anatomy · separate scene'
    else:
        label = escape(f"CT anatomy · {exemplar['subject']} · separate subject")
    url = escape('../../index.html?' + query, quote=True)
    return (f'<details class="ct-exemplar"><summary>{label}</summary><p>{escape(exemplar["observation"])}</p>'
            f'<iframe loading="lazy" title="{label}" data-src="{url}"></iframe></details>')
