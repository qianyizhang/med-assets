import { REPO_BLOB_ROOT } from '../shared/repository-links.js';
import React, { useRef, useState } from 'react';
import image26Stories from './teaching-inputs/image26-stories.json';
import image26Media from './teaching-inputs/image26-media.json';
import image26Srt from './teaching-inputs/image26-narration.srt?raw';
import { localizeCaptions, readCaptions, vtt } from './archive-captions.js';
import { assetUrl } from './catalog.js';
import { Heading, Link, Missing } from './GalleryUI.jsx';
import { dentalShotsPath } from './SpecialistStills.jsx';

export const image26ArchivePath = 'archive/dental-image26';
const image26Source = REPO_BLOB_ROOT + 'experiments/dental-image26/';
const image26Cues = readCaptions(image26Srt);

const image26Films = [{
  id: 'combined',
  title: 'From condition to treatment',
  cue: 'Watch all five stories in their original sequence.',
  cues: image26Cues,
  file: 'dental-condition-to-treatment.mp4',
}];
let firstCue = 1;
for (const { id, title, condition, procedure, shots, takeaway } of image26Stories.stories) {
  const cueCount = shots.length + 2;
  image26Films.push({
    id, title, cue: condition + ' → ' + procedure, takeaway,
    cues: localizeCaptions(image26Cues, firstCue, cueCount), file: id + '.mp4',
  });
  firstCue += cueCount;
}
for (const film of image26Films) {
  film.asset = image26Media.find((media) => media.name === film.file);
}

function ArchiveLink({ to, title, children }) {
  return (
    <section className="ga-collection-link">
      <Link to={to}>{title} →</Link>
      <p>{children}</p>
    </section>
  );
}

export function Archive() {
  return (
    <>
      <Link to="use-cases">← Use Cases</Link>
      <Heading title="Experiments &amp; Archive">Retained studies and planning records.</Heading>
      <ArchiveLink to="archive/kidney-outline-trial" title="Left kidney outline trial">
        Compare a dashed exterior outline with the equal-scale side-by-side control.
      </ArchiveLink>
      <ArchiveLink to={image26ArchivePath} title="Dental Image 2.6 stories">
        Watch five original generative-media studies and the combined film.
      </ArchiveLink>
      <ArchiveLink to={dentalShotsPath} title="Dental shot studies">
        Compare the original specimen poses with the separately authored caries and gum pocket storyboards.
      </ArchiveLink>
      <Link to="archive/planning">Model Survey · Overlaps and Gaps →</Link>
    </>
  );
}

function FilmPlayer({ film }) {
  const [failed, setFailed] = useState(!film.asset);
  const focusOnRetry = useRef(false);
  const captions = 'data:text/vtt;charset=utf-8,' + encodeURIComponent(vtt(film.cues));
  return (
    <>
      {failed ? (
        <div>
          <p role="status">The retained video is unavailable. The narration and study record are still available.</p>
          {film.asset && <button type="button" onClick={() => {
            focusOnRetry.current = true;
            setFailed(false);
          }}>Retry video</button>}
        </div>
      ) : (
        <video ref={(player) => {
          if (player && focusOnRetry.current) {
            player.focus();
            focusOnRetry.current = false;
          }
        }} className="ga-archive-video" controls
          playsInline preload="metadata" aria-label={film.title} src={assetUrl(film.asset)}
          onError={() => setFailed(true)}>
          <track kind="captions" srcLang="en" label="English narration" src={captions} />
        </video>
      )}
      <details className="ga-film-transcript">
        <summary>Narration transcript</summary>
        {film.cues.map(({ start, text }) => <p key={start}>{text}</p>)}
      </details>
    </>
  );
}

export function Image26Films({ id }) {
  const film = id ? image26Films.find((option) => option.id === id) : image26Films[0];
  if (!film) return <Missing />;
  return (
    <>
      <Link to="archive">← Experiments &amp; Archive</Link>
      <Heading title="Dental Image 2.6 stories">
        2026-11-06 · Five illustrated studies made from 16 native Image 2.6 GIFs and frozen narration.
      </Heading>
      <nav className="ga-tabs" aria-label="Films">
        {image26Films.map((option) => (
          <Link key={option.id} to={image26ArchivePath + '/' + option.id}
            aria-current={option === film ? 'page' : undefined}>
            {option.title}
          </Link>
        ))}
      </nav>
      <h2>{film.title}</h2>
      <p>{film.cue}</p>
      <FilmPlayer key={film.id} film={film} />
      {film.takeaway && <p>{film.takeaway}</p>}
      <h2>Study scope</h2>
      <p>The original GIFs play once in the edit. Separate shots can vary in tooth and gum geometry. Cuts illustrate changes over time. Anatomical identity and measured healing remain unverified.</p>
      <p>Assessment and many clinical substeps are omitted. These generative-media studies have no clinical or anatomy approval. The six films are available through the local preview with the verified teaching backup restored.</p>
      <div className="ga-related">
        <a href={image26Source + 'README.md'}>Experiment, playback evidence and provenance ↗</a>
        <a href={image26Source + 'SCRIPTS.md'}>Original scripts and prompts ↗</a>
      </div>
    </>
  );
}
