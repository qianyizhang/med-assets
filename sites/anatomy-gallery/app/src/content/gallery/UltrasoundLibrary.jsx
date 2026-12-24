import React from 'react';
import catalog from './teaching-inputs/ultrasound-library.json';
import { Heading, Link, Missing } from './GalleryUI.jsx';
import { exportPath, familyId, meshUrl } from './sweep-library.js';

const assets = { ...catalog.assets, ...catalog.workedAssets };
const byOwner = new Map();
for (const model of Object.values(assets)) {
  const id = familyId(catalog, model.asset);
  if (!byOwner.has(id)) byOwner.set(id, []);
  byOwner.get(id).push(model);
}

export function SweepFamilyLinks({ id, row }) {
  const models = byOwner.get(id) ?? [];
  const adaptations = Object.values(assets).filter(model => model.sources.some(source =>
    catalog.families[source.sourceId] === id));
  if (!models.length && !adaptations.length) return null;
  return <section className="ga-collection-link ga-sweep-details"><h2>Ultrasound exports</h2>
    {row && <nav aria-label="Revision history"><ul>{row.history.map(item => <li key={item.library}>
      <Link to={item.library}>{item.revision}</Link></li>)}</ul></nav>}
    <ul>{[...models, ...adaptations].map(model => <li key={model.path}>
      <Link to={exportPath(catalog, model)}>{model.title} · {model.revision} · {model.port}</Link>
    </li>)}</ul>
  </section>;
}

export function SweepRevision({ row, record, digest }) {
  const models = (byOwner.get(row.id) ?? []).filter(model => model.revision === record.revision);
  const model = digest ? models.find(model => model.sha256 === digest) : models[0];
  if (!model) return <Missing />;
  return <>
    <Link to="library">← Asset Library</Link>
    <Heading title={model.title}>{model.revision} · {model.port} · {model.status}</Heading>
    <p><code className="ga-progress-hash">{model.asset}@{model.revision}:{model.port}</code></p>
    <p><a href={meshUrl(model)} download={model.path.split('/').at(-1)}>Download exact packed mesh</a> · {model.bytes.toLocaleString()} bytes</p>
    <p>SHA-256 <code className="ga-progress-hash">{model.sha256}</code></p>
    {model.workedUses && <section className="ga-collection-link ga-ultrasound-progress"><h2>Reviewed chapter uses</h2>
      {model.workedUses.map(use => <section key={use.case + '/' + use.chapter}>
        <h3>{use.visit} · {use.chapter}</h3>
        {use.review ? <>
          <p>{use.review.task}</p>
          <details><summary>Independent review · {use.review.reviewedOn}</summary>
            <figure><img src={use.review.figure.url} alt={use.review.figure.label} loading="lazy" />
              <figcaption>{use.review.figure.caption}</figcaption></figure>
            <p>{use.review.reviewer} · {use.review.note}</p>
            <dl>{Object.entries({ fidelity: 'Fidelity', form: 'Form and surface', readability: 'Teaching readability', economy: 'Mesh economy' }).map(([id, label]) =>
              <React.Fragment key={id}><dt>{label} · {use.review.scores[id]}/4</dt><dd>{use.review.scoreEvidence[id]}</dd></React.Fragment>)}</dl>
          </details>
        </> : <p>Awaiting a review for this chapter and export.</p>}
      </section>)}
      <p><Link to="rubric">Rating rubric</Link></p>
    </section>}
    <details className="ga-collection-link ga-sweep-details" open><summary>Sources and reuse terms</summary>
      <ul>{model.sources.map(source => <li key={source.sourceId}>
        {catalog.families[source.sourceId] ? <Link to={'library/' + catalog.families[source.sourceId]}>{source.title}</Link>
          : source.url ? <a href={source.url}>{source.title}</a> : source.title}
        {' · '}{source.license}<br /><code>{source.sourceId}</code>
        {source.limitations?.length > 0 && <details><summary>Scope of this source</summary>
          <ul>{source.limitations.map(note => <li key={note}>{note}</li>)}</ul>
        </details>}
      </li>)}</ul>
    </details>
    <SweepFamilyLinks id={row.id} row={row} />
  </>;
}

export const isSweepFamily = id => byOwner.has(id);
