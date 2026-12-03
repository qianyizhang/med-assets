"""Compile package-owned ultrasound progress cards for the offline Gallery."""
import json
import re
from hashlib import sha256
from pathlib import Path

from med_assets.artifacts import repo_file, source_path, unique_keys, verify_bytes
from med_assets.ultrasound import (
    AXES,
    MAX_AXIS_SCORE,
    RUBRIC_PATH,
    load_catalog,
    review_images,
    validate_reviews,
)

from assetkit.delivery import DeliveryGraph
from assetkit.package_records import record_assets
from assetkit.registry import AssetRegistry, RecordExportRef
from assetkit.ultrasound.gallery import REVIEW_ROOT

AUDIT = 'records/campaigns/ultrasound-refinement/wave-0/audit-summary.json'
WORKED_PACKAGE = 'experiments/ultrasound-sweep/gallery-worked'
MIN_QUALIFIED_SCORE = 3


def read_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def chapter_pin(delivery, review, ref, digest):
    chapter = f"ultrasound:case:{review['case']}:{review['chapter']}"
    consumers = (delivery.get(chapter), delivery.get(chapter + ':pathology'))
    return any(
        (pin.asset_id, pin.revision_id, pin.export_id, pin.sha256, pin.registration, pin.requirement_id)
        == (ref.asset, ref.revision, ref.export, digest, 'native', f"part:{review['part']}")
        for consumer in consumers if consumer is not None for pin in consumer.runtime_pins
    )


def copy_export(repo, destination, export, *, mesh=None):
    expected = dict(bytes=export.bytes, sha256=export.sha256, triangles=export.triangles)
    mesh = mesh or Path(export.path).name
    target = destination / mesh
    if target.exists():
        raise ValueError(f'Duplicate mesh download name: {mesh}')
    payload = verify_bytes(repo_file(repo, export.path).read_bytes(), expected | {'path': export.path})
    target.write_bytes(payload)
    return mesh, expected


def prepare_card(repo, manifest_path, card, ref, registry, delivery, destination, *,
                 rubric_hash, chapter_bindings, library=False):
    folder = manifest_path.parent
    package = validate_reviews(repo_file(folder, 'reviews.json'))
    ref_key = f'{ref.asset}@{ref.revision}:{ref.export}'
    selector = card['review']
    matches = [record for record in package['records']
               if record.get('revision') == ref_key
               and all(record.get(key) == selector[key] for key in ('case', 'chapter', 'part'))]
    if len(matches) != 1:
        raise ValueError(f'{manifest_path}: expected one exact workbench review for {ref_key}')
    review = matches[0]
    _, _, export = registry.require_record_export(ref)
    expected = dict(bytes=export.bytes, sha256=export.sha256, triangles=export.triangles)
    raw = repo_file(folder, 'measurements.json').read_bytes()
    if sha256(raw).hexdigest() != package['measurementsSha256']:
        raise ValueError(f'{manifest_path}: measurements differ from the review pin')
    measurements = json.loads(raw, object_pairs_hook=unique_keys)
    if export.format != 'mesh' or review['meshSha256'] != export.sha256 or measurements['export'] != expected:
        raise ValueError(f'{manifest_path}: evidence differs from the exact AssetKit revision')

    adopted = card['adopted']
    if type(adopted) is not bool:
        raise ValueError(f'{manifest_path}: adopted must be a boolean')
    pinned = chapter_pin(delivery, review, ref, export.sha256)
    if adopted and not pinned:
        raise ValueError(f'{manifest_path}: adopted mesh lacks an exact chapter pin')

    destination.mkdir()
    mesh, _ = copy_export(repo, destination, export)
    companion_meshes = []
    shared = {source: part for variants in card.get('sharedLibraryExports', {}).values()
              for part, source in variants.items()}
    for item in card.get('companionExports', []):
        companion_ref = RecordExportRef.model_validate(item)
        key = companion_ref.key
        if (companion_ref.asset, companion_ref.record) != (ref.asset, ref.record) and key not in shared:
            raise ValueError(f'{manifest_path}: companion download is outside the reviewed package')
        _, _, companion = registry.require_record_export(companion_ref)
        if companion.format != 'mesh' or not any(
            row.get('revision') == key and row.get('meshSha256') == companion.sha256
            and chapter_pin(delivery, row, companion_ref, companion.sha256)
            for row in package['records']
        ):
            raise ValueError(f'{manifest_path}: companion mesh lacks an exact reviewed chapter pin')
        basename = source_path(shared[key]) if key in shared else None
        if basename and '/' in basename:
            raise ValueError(f'{manifest_path}: invalid shared companion name')
        name, identity = copy_export(repo, destination, companion, mesh=f'{basename}.mesh' if basename else None)
        companion_meshes.append(dict(ref=key, mesh=name, export=identity))
    witnesses = {Path(name).name for name in review_images(review)}
    figures = card['figures']
    if not figures:
        raise ValueError(f'{manifest_path}: expected a lead comparison figure')
    for figure in figures:
        name = figure['file']
        if name not in witnesses or Path(name).suffix != '.webp':
            raise ValueError(f'{manifest_path}: figure is outside the selected review: {name}')
        witness = repo_file(folder, name).read_bytes()
        if sha256(witness).hexdigest() != package['evidenceSha256'][name]:
            raise ValueError(f'{manifest_path}: witness differs from the review pin: {name}')
        (destination / name).write_bytes(witness)

    if library:
        # Each chapter task may use a different lead view from the Development card.
        for file in {Path(row['comparison']['candidate']).name for row in package['records']}:
            if not (destination / file).exists():
                (destination / file).write_bytes(repo_file(folder, file).read_bytes())

    path = repo_file(repo, ref.record)
    _, declarations = record_assets(read_json(path), path)
    owner, = (row for row in declarations if row['assetId'] == ref.asset)
    source, = (row for row in owner['sources'] if row['sourceId'] == card['sourceId'])
    scores = review['scores']
    case, chapter, part = (review[key] for key in ('case', 'chapter', 'part'))
    chapter_hash = chapter_bindings.get(case, {}).get(chapter, {}).get(part)
    current = (pinned and chapter_hash == review['chapterSha256'] and not review.get('prior')
               and package.get('rubricHash') == rubric_hash)
    qualified = current and all(
        (score := scores.get(axis)) is not None and score >= MIN_QUALIFIED_SCORE for axis in AXES
    )
    data = dict(ref=ref_key, mesh=mesh, export=expected, previous=measurements['previousSweep'],
                scores=scores, disposition=review['disposition'], scope=review['note'],
                observations=review['scoreEvidence'], sourceUrl=source.get('url'), adopted=adopted,
                qualified=qualified, exemplar=qualified and all(scores.get(axis) == MAX_AXIS_SCORE for axis in AXES))
    if companion_meshes:
        data['companionMeshes'] = companion_meshes
    for field in ('cardTitle', 'subtitle', 'revisionTitle', 'revisionLinkLabel',
                  'coordinateFrame', 'sourceLabel', 'detailsLabel', 'figures'):
        data[field] = card[field]
    if 'savedChordContext' in card:
        data['savedChord'] = measurements['savedChord'] | {'context': card['savedChordContext']}
    write_json(destination / 'record.json', data)
    return data


def prepare_ultrasound_progress(repo, destination):
    selected = read_json(repo / 'sites/anatomy-gallery/app/src/content/gallery/library-packages.json')['workedAnatomy']
    manifests = []
    slugs = set()
    for path in sorted((repo / REVIEW_ROOT).glob('*/gallery-card.json')):
        path = repo_file(repo, path.relative_to(repo).as_posix())
        card = read_json(path)
        slug = card['slug']
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) or slug in slugs:
            raise ValueError(f'{path}: invalid or duplicate Ultrasound Development slug: {slug}')
        slugs.add(slug)
        manifests.append((path, card, RecordExportRef.model_validate(card['exportRef'])))

    registry = AssetRegistry.load(repo, include_legacy_adapters=False)
    delivery = DeliveryGraph.load(repo, include_legacy_adapters=False, registry=registry)
    native_exports = {(asset.id, rev.id, exp.id): exp.sha256
                      for asset, rev, exp in registry.iter_exports()}
    governed = {consumer.id.removesuffix(':pathology') for consumer in delivery.consumers if consumer.kind == 'ultrasound-case'
                for pin in consumer.runtime_pins
                if (digest := native_exports.get((pin.asset_id, pin.revision_id, pin.export_id)))
                and pin.sha256 in (None, digest)}
    population = read_json(repo_file(repo, AUDIT))['summary']['population']
    rubric_hash = sha256(repo_file(repo, RUBRIC_PATH).read_bytes()).hexdigest()
    worked = load_catalog(repo / WORKED_PACKAGE)

    destination.mkdir(parents=True, exist_ok=True)
    adopted = qualified = triangles_saved = bytes_saved = 0
    counted = set()
    cards = []
    for path, manifest, ref in manifests:
        slug = manifest['slug']
        card = prepare_card(repo, path, manifest, ref, registry, delivery, destination / slug,
                            rubric_hash=rubric_hash, chapter_bindings=worked['chapterMeshBindings'],
                            library=slug in selected)
        cards.append(slug)
        adopted += card['adopted']
        qualified += card['qualified']
        previous, current = card['previous'], card['export']
        if card['adopted'] and previous is not None:
            replacement = (previous['sha256'], current['sha256'])
            if replacement not in counted:
                counted.add(replacement)
                triangles_saved += previous['triangles'] - current['triangles']
                bytes_saved += previous['bytes'] - current['bytes']
    write_json(destination / 'index.json', dict(cards=sorted(cards), campaign=dict(
        chapters=population['chapters'], governedChapters=len(governed),
        reviewed=len(cards), adopted=adopted, qualified=qualified,
        trianglesSaved=triangles_saved, bytesSaved=bytes_saved)))
