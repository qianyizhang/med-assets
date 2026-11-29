import React, { useEffect, useRef, useState } from 'react';
import catalog from './teaching-inputs/ultrasound-discovery.json';
import visits from './teaching-inputs/ultrasound-worked.json';
import { Heading, Link, Missing } from './GalleryUI.jsx';
import { exportPath, familyId, meshUrl, sweepStop } from './sweep-library.js';
import { progressMediaUrl } from './UltrasoundDevelopment.jsx';
import { ultrasoundCollection, ultrasoundDevelopment } from './ultrasound-data.js';

const { tours, references } = catalog;
const assets = { ...catalog.assets, ...catalog.workedAssets };
const groups = [...new Set(tours.map(tour => tour.group))];
const examFamilies = [...new Set(visits.map(visit => visit.family))];
const byOwner = new Map();
for (const model of Object.values(assets)) {
  const id = familyId(catalog, model.asset);
  if (!byOwner.has(id)) byOwner.set(id, []);
  byOwner.get(id).push(model);
}

function FrameLinks({ tour, current }) {
  return <ul className="ga-sweep-stops">{tour.stops.map(stop => <li key={stop.id}>
    <Link to={sweepStop(tour, stop)} aria-current={stop.id === current ? 'page' : undefined}>{stop.label}</Link>
  </li>)}</ul>;
}

export function WorkedCollection() {
  return <section aria-labelledby="worked-exams">
    <h2 id="worked-exams">Worked exams</h2>
    <div className="ga-worked-groups">{examFamilies.map(family => <details key={family} className="ga-collection-link">
      <summary>{family}</summary>
      <ul>{visits.filter(visit => visit.family === family).map(visit =>
        <li key={visit.id}><a href={'/ultrasound-player/worked/' + visit.route}>{visit.title} →</a></li>
      )}</ul>
    </details>)}</div>
  </section>;
}

export function SweepCollection() {
  return <section aria-label="Standalone sweeps">
    <h2>Standalone sweeps</h2>
    <div className="ga-sweep-groups">{groups.map(group => <details key={group} className="ga-collection-link">
      <summary>{group}</summary>
      {tours.filter(tour => tour.group === group).map(tour => <section key={tour.id}>
        <h3>{tour.title}</h3><FrameLinks tour={tour} />
      </section>)}
    </details>)}</div>
    <details className="ga-collection-link"><summary>Separate studies and source material</summary>
      <p>The standalone adult echo and bilateral carotid studies have separate interactive measurements and cine packages.</p>
      <p>The survey and focused breast duct trials exceeded the mesh budget at the required outline accuracy. Their baseline ducts remain sweep context. The private, age-unspecified fetal study stays local.</p>
      <p>Probe placements, fitted body surfaces and unpinned scene parts stay with their acquisition. Noncommercial acquired comparisons retain their source citation and terms here.</p>
    </details>
  </section>;
}

function Reference({ record }) {
  return <p><a href={record.url}>{record.title}</a> · {record.credit} · <a href={record.licenseUrl}>{record.license}</a>
    {record.disposition && ' · Source only'}<br />{record.note}</p>;
}

function Player({ tour, stop }) {
  const player = useRef(null);
  const [frame, setFrame] = useState(stop.frame);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    function follow(event) {
      if (event.origin !== location.origin || event.source !== player.current?.contentWindow ||
          event.data?.type !== 'sweep-status') return;
      if (Number.isInteger(event.data.frame)) setFrame(event.data.frame);
      if (event.data.status === 'error') setFailed(true);
    }
    window.addEventListener('message', follow);
    return () => window.removeEventListener('message', follow);
  }, []);
  const named = tour.stops.find(item => item.frame === frame);
  const comparisonIds = named ? [named.reference] : tour.stops.map(item => item.reference);
  const sourceIds = new Set([...comparisonIds, ...tour.landmarks]);
  return <>
    <iframe title={tour.title} className="ga-sweep-player" ref={player}
      src={'/ultrasound-player/index.html?embed=1&sweep=' + tour.id + '&frame=' + stop.frame} />
    {failed && <p role="status">The sweep could not load. Choose another named view or return to the collection.</p>}
    <details className="ga-collection-link ga-sweep-details"><summary>Acquired comparison and reuse terms</summary>
      <p>Frame {frame} · {named?.label ?? 'Transition between named views'}</p>
      {[...sourceIds].map(id => <Reference key={id} record={references[id]} />)}
    </details>
  </>;
}

export function DiscoverySweep({ id, frameId }) {
  const tour = tours.find(tour => tour.id === id);
  const stop = frameId ? tour?.stops.find(stop => stop.id === frameId) : tour?.stops[0];
  if (!stop) return <Missing />;
  return <>
    <Link to={ultrasoundCollection}>← Ultrasound Anatomy</Link>
    <Heading title={tour.title}>{tour.group} · Opens at {stop.label}</Heading>
    <nav aria-label="Named keyframes"><FrameLinks tour={tour} current={stop.id} /></nav>
    <Player key={id + '/' + stop.id} tour={tour} stop={stop} />
    <section className="ga-collection-link ga-sweep-details"><h2>Reusable anatomy in this sweep</h2>
      <p>{tour.note}</p><p><a href="/ultrasound-player/credits.txt">Source credits and license notices</a></p><ul>{tour.exports.map(key => <li key={key}>
        <Link to={exportPath(catalog, assets[key])}>{assets[key].port} · {assets[key].revision}</Link>
      </li>)}</ul>
    </section>
  </>;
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
  const uses = tours.filter(tour => tour.exports.includes(model.asset + '@' + model.revision + ':' + model.port));
  return <>
    <Link to="library">← Asset Library</Link>
    <Heading title={model.title}>{model.revision} · {model.port} · {model.status}</Heading>
    <p><code className="ga-progress-hash">{model.asset}@{model.revision}:{model.port}</code></p>
    <p><a href={meshUrl(model)} download={model.path.split('/').at(-1)}>Download exact packed mesh</a> · {model.bytes.toLocaleString()} bytes</p>
    <p>SHA-256 <code className="ga-progress-hash">{model.sha256}</code></p>
    {model.workedUses && <section className="ga-collection-link ga-ultrasound-progress"><h2>Worked chapters using this export</h2>
      {model.workedUses.map(use => <section key={use.case + '/' + use.chapter}>
        <h3><a href={use.url}>{use.visit} · {use.chapter}</a></h3>
        {use.review ? <>
          <p>{use.review.task}</p>
          <details><summary>Independent review · {use.review.reviewedOn}</summary>
            <figure><img src={progressMediaUrl(model.reviewSlug, use.review.figure.file)} alt={use.review.figure.label} loading="lazy" />
              <figcaption>{use.review.figure.caption}</figcaption></figure>
            <p>{use.review.reviewer} · {use.review.note}</p>
            <dl>{Object.entries({ fidelity: 'Fidelity', form: 'Form and surface', readability: 'Teaching readability', economy: 'Mesh economy' }).map(([id, label]) =>
              <React.Fragment key={id}><dt>{label} · {use.review.scores[id]}/4</dt><dd>{use.review.scoreEvidence[id]}</dd></React.Fragment>)}</dl>
          </details>
        </> : <p>Awaiting a review for this chapter and export.</p>}
      </section>)}
      <p><Link to="rubric">Rating rubric</Link> · <Link to={ultrasoundDevelopment + '/' + model.reviewSlug}>Package downloads</Link></p>
    </section>}
    {uses.length > 0 && <section className="ga-collection-link"><h2>Sweeps using this export</h2>
      {uses.map(tour => <section key={tour.id}><h3>{tour.title}</h3><FrameLinks tour={tour} /></section>)}
    </section>}
    <details className="ga-collection-link ga-sweep-details" open><summary>Sources and reuse terms</summary>
      <p><a href="/ultrasound-player/credits.txt">Source credits and license notices</a></p>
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
