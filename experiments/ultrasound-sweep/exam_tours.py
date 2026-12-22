"""Assemble the playable visit pages and their adjacent worked material."""
from html import escape
from pathlib import Path
import shutil
from urllib.parse import urlencode

from aaa_tours import write_aaa_tours
from exam_sweep import sweep_page
from survey_exemplars import companion_html
from tour_timeline import timeline_controls
from assetkit.ultrasound.cases import evidence_index as evidence_index
from assetkit.ultrasound.runtime import runtime_file

REPO = Path(__file__).resolve().parents[2]


def tour_path(record):
    return f"tours/{record['family']}/{record['id']}.html"


def evidence_url(page, chapter):
    query = urlencode({'chapter': chapter['id'], 'frame': chapter['evidenceFrame']})
    return f'{page}?{query}#exam'


def exam_page(record, family_title, chapters):
    key = record['id']
    title = escape(record['title'])
    panels = []
    findings = []
    sections = []
    for chapter in chapters:
        chapter_id = chapter['id']
        heading = escape(chapter['title'])
        observation = escape(chapter['observation'])
        frame = chapter['evidenceFrame']
        href = escape(evidence_url(key + '.html', chapter))
        measure = escape(chapter.get('measurement') or '')
        sections.append(dict(id=chapter_id, sweep=chapter_id, label=chapter['title'],
                             start=0, end=chapter['frames'] - 1))
        source = f' data-source-sweep="{escape(chapter['sourceSweep'], quote=True)}"' if 'sourceSweep' in chapter else ''
        panels.append(f'''<section class="chapter" id="{escape(chapter_id)}" hidden
          data-view-image="{escape(chapter['viewImage'])}" data-evidence-frame="{frame}"{source}>
          <div><h2>{heading}</h2><p>{observation}</p></div>
          <div class="evidence"><a href="{href}">Show saved frame</a></div>{companion_html(chapter)}</section>''')
        findings.append(f'<li><a href="{href}">{heading}</a> · {measure or observation}</li>')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Ultrasound tour</title><link rel="stylesheet" href="../../study.css">
<link rel="stylesheet" href="../../composed-tour/tour.css"><script defer src="../../composed-tour/tour.js"></script></head>
<body><header class="mast"><div class="bar"><nav aria-label="Breadcrumb">
<a class="caseLink" href="../../index.html">Ultrasound anatomy</a>
<a class="caseLink" href="../index.html#{record['family']}">Tours</a>
<span>{escape(family_title)}</span></nav></div></header>
<main><header class="introduction"><h1>{title}</h1><p><strong>Referral</strong> {escape(record['indication'])}</p>
<p><a href="../../cases/{key}.html">Worked views and acquired comparisons</a> · <a href="#impression">Impression and report</a></p></header>
<section id="exam" aria-label="Acquisitions">{timeline_controls(sections, acquisition_picker=True)}
<p id="tourProgress" class="sr" role="status"></p>{''.join(panels)}
<div id="player" data-sweep-url="{key}-sweep.html" data-sweep-chapter-param="chapter" data-case-player></div>
<noscript><p>Enable JavaScript to play the acquisitions. The <a href="../../cases/{key}.html">worked case</a> includes the saved views.</p></noscript>
<p class="standaloneLink"><a id="openSweep">Open standalone sweep</a></p></section>
<section class="reading" id="impression"><h2>Impression</h2><p>{escape(record['impression'])}</p>
<h3 id="evidence">Acquisition evidence</h3><ol id="reportEvidence">{''.join(findings)}</ol>
<h3>Limits</h3><p>{escape(record['limitations'])}</p></section>
</main></body></html>
'''


def write_exam_tours(destination, root, grouped, families, catalog, evidence, shared_aaa=False):
    tours = destination / 'tours'
    tours.mkdir(exist_ok=True)
    for filename in ('case-sweep.js', 'case-sweep.css'):
        shutil.copyfile(runtime_file(REPO, f'tours/{filename}'), tours / filename)
    for family, records in grouped.items():
        name, owner, _ = families[family]
        modules = sorted((root / owner).glob('playable*.js'))
        if not (root / owner / 'playable.js').is_file():
            raise ValueError(f'Missing acquisition module: {owner}')
        for module in modules:
            shutil.copyfile(module, destination / 'cases' / owner / module.name)
        if family == 'aaa':
            write_aaa_tours(destination, records, evidence, shared_aaa=shared_aaa)
        else:
            family_dir = tours / family
            family_dir.mkdir(exist_ok=True)
            for record in records:
                key = record['id']
                (family_dir / (key + '.html')).write_text(exam_page(record, name, evidence[key]))
                (family_dir / (key + '-sweep.html')).write_text(sweep_page(record, owner, name))
    (tours / 'index.html').write_text(catalog)
