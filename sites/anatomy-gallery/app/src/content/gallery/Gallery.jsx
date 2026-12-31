import { rows } from './selected-library.js';
import React, { useEffect, useRef, useState } from 'react';
import {
  route, libraryId, studyId, reviewId, bodyPartsAdrenal, comparePath, bodyPartsReviewPath, assetUrl, byPath, portrait,
  adrenalCandidateBookmark, adrenalStudyBookmark, salivary, airway, staticReviews,
} from './catalog.js';
import { adrenalLesson, adrenalLibrary } from './adrenal-study.js';
import { FDI31_ID } from '../shared/fdi31-download.js';
import { Library, LibrarySearch, Revision, CollectionEntry } from './Library.jsx';
import { libraryAliases, selectExactExport } from './library-view.js';
import { firstForkPath } from './local-models.js';
import guides from './guides.json';
import { UseCases, LessonsIndex, Lesson, GuidesLink } from './UseCases.jsx';
import { ArmLessons } from './ArmLessons.jsx';
import { Systems } from './Systems.jsx';
import { isSweepFamily, SweepFamilyLinks, SweepRevision } from './UltrasoundLibrary.jsx';
import { Compare } from './Compare.jsx';
import { BodyPartsReview } from './BodyPartsReview.jsx';
import { SalivaryLesson, SalivaryReview } from './Salivary.jsx';
import {
  DentalLayers, HeartSlice, OneBreath,
  dentalLayersPath, heartSlicePath, oneBreathPath,
} from './SpecialistStills.jsx';
import { DentalArch } from './DentalArch.jsx';
import { PathwayLesson } from './Pathways.jsx';
import { pathways } from './pathway-data.js';
import { OralSpacesLesson, RegionalLocators } from './Teaching.jsx';
import { oralSpacesPath, ovaryPickupDetail, regionalPath } from './teaching-data.js';
import { SkeletalLesson, skeletalDetail } from './SkeletalLesson.jsx';
import { skeletalPath } from './skeletal-data.js';
import { AirwayLesson, AirwayReview, FirstForkLesson } from './Airway.jsx';
import { StaticReview } from './StaticReviews.jsx';
import { Stage } from './Stage.jsx';
import { Rubric } from './Rubric.jsx';
import { Heading, Link, Missing } from './GalleryUI.jsx';
import './gallery.css';

const compareBookmarks = new Map([
  [adrenalCandidateBookmark.slice(1), '/' + bodyPartsReviewPath],
  [adrenalStudyBookmark.slice(1), '/' + comparePath],
]);

function currentRoute() {
  const fragment = location.hash.slice(1);
  if (fragment) {
    if (compareBookmarks.has(fragment)) return compareBookmarks.get(fragment);
    if (fragment === FDI31_ID) return '/library/' + fragment;
    if (fragment.startsWith('family-')) return '/library/' + fragment.slice('family-'.length);
    return fragment;
  }
  if (location.pathname === '/rubric') return '/rubric';
  return '/';
}

function useRoute() {
  const [url, setUrl] = useState(currentRoute);
  useEffect(() => {
    const follow = () => setUrl(currentRoute());
    window.addEventListener('hashchange', follow);
    return () => window.removeEventListener('hashchange', follow);
  }, []);
  return url;
}

function GalleryHome() {
  return <>
    <LibrarySearch onSearch={(q) => {
      location.hash = route(q ? 'library?' + new URLSearchParams({ q }) : 'library');
    }} />
    <nav className="ga-entrances" aria-label="Explore the Gallery">
      <Link to="library" aria-labelledby="ga-home-library">
        <img src={portrait('updated-iso')} alt="" />
        <div>
          <h2 id="ga-home-library">Asset Library</h2>
          <p>Browse {rows.length} entries. Inspect a model, check its sources or download a specific version.</p>
        </div>
      </Link>
      <Link to="use-cases" aria-labelledby="ga-home-use-cases">
        <img src={assetUrl(byPath.get('lessons/body-systems/display/digestive-s1233-assembly-iso.webp'))} alt="" />
        <div>
          <h2 id="ga-home-use-cases">Use Cases</h2>
          <p>Follow a structure through the body or practice identifying it in a lesson.</p>
        </div>
      </Link>
    </nav>
    <nav className="ga-shortcuts" aria-label="Start a lesson">
      {guides.enabled && <a href="/guides/?from=gallery">Ultrasound Guides</a>}
      <Link to="use-cases/systems">Body Systems</Link>
      <Link to="use-cases/lessons">Lessons</Link>
    </nav>
  </>;
}

function Header({ surface }) {
  return (
    <header className="ga-bar">
      {surface === 'home'
        ? <h1 className="ga-brand">Anatomy Gallery</h1>
        : <Link to="" className="ga-brand">Anatomy Gallery</Link>}
      <nav aria-label="Gallery">
        <Link to="library" aria-current={surface === 'library' ? 'page' : undefined}>
          Asset Library
        </Link>
        <Link
          to="use-cases"
          aria-current={surface === 'use-cases' ? 'page' : undefined}
        >
          Use Cases
        </Link>
        <details className="ga-tools" key={surface}>
          <summary>Tools</summary>
          <div>
            <Link to="compare" aria-current={surface === 'compare' ? 'page' : undefined}>
              Compare
            </Link>
            <Link to="stage" aria-current={surface === 'stage' ? 'page' : undefined}>
              3D Stage
            </Link>
          </div>
        </details>
      </nav>
    </header>
  );
}

export function Gallery() {
  const raw = useRoute();
  const [path, query = ''] = raw.split('?'),
    [surface, id, revision, ...extra] = (path.replace(/^\//, '') || 'home').split('/');
  const pickup = surface === 'use-cases' && id === 'systems' && revision === 'reproductive' &&
    new URLSearchParams(query).get('detail') === ovaryPickupDetail;
  const development = surface === 'use-cases' && id === 'systems' && new URLSearchParams(query).get('view') === 'development';
  const focusPath = [path, pickup && ovaryPickupDetail, development && 'development'].filter(Boolean).join('?');
  const titleRef = useRef(null),
    lastPath = useRef(focusPath);
  useEffect(() => {
    if (lastPath.current !== focusPath) {
      lastPath.current = focusPath;
      const restore = path === '/library' && history.state?.libraryReturn;
      if (restore) {
        const frame = requestAnimationFrame(() => {
          const target = titleRef.current?.querySelector('a[href="' + CSS.escape(restore.href) + '"]');
          target?.focus({ preventScroll: true });
          window.scrollTo(0, restore.y);
        });
        return () => cancelAnimationFrame(frame);
      }
      titleRef.current?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }, [focusPath, path]);
  let page = <Missing />;
  const retired = surface === 'use-cases' && /^(ultrasound(?:-|$)|sweep-)/.test(id)
    || surface === 'compare' && ['teaching-target', 'teaching-refinements'].includes(id);
  if (guides.enabled && retired) {
    page = <>
      <Heading title="This ultrasound view has retired">
        The earlier players and comparison boards are closed. Practice anatomy and probe positioning in Ultrasound Guides.
      </Heading>
      <GuidesLink />
      <p><Link to="library">Browse models in Asset Library</Link></p>
    </>;
  } else if (path.startsWith('/') && !extra.length) {
    const airwayReview = airway.find((record) => record.id === id);
    const staticReview = staticReviews.find((record) => record.id === id);
    if (path === '/') page = <GalleryHome />;
    else if (path === '/use-cases/lessons') page = <LessonsIndex />;
    else if (surface === 'library') {
      const canonical = Object.hasOwn(libraryAliases, id) ? libraryAliases[id] : id;
      const row = rows.find((entry) => entry.id === canonical || entry.aliases?.includes(canonical));
      const home = row?.lessons?.find((entry) => entry.family === id) ?? row?.recommended;
      const record = revision
        ? row?.history.find((entry) => entry.library === 'library/' + canonical + '/' + revision)
        : home ?? row?.history.find((entry) => entry.library === salivary.library || entry.library === row.exactLibrary);
      const selection = new URLSearchParams(query);
      const file = selection.get('file');
      const exact = selectExactExport(record, file, selection.get('export'));
      if (file && !exact) page = <Missing />;
      else if (!id) page = <Library rows={rows} query={query} />;
      else if (record?.sweepAsset) page = <SweepRevision row={row} record={record} digest={file} />;
      else if (row && !revision && !record && isSweepFamily(id)) page = <>
        <Link to="library">← Asset Library</Link><Heading title={row.label} /><SweepFamilyLinks id={id} row={row} />
      </>;
      else if (id === libraryId) {
        const selected = revision || adrenalLibrary.recommended;
        const study = row.history.find((record) => record.revision === selected);
        page = <Revision revision={selected} assessment={study?.assessment} />;
      } else if (row && (exact || !revision)) {
        const detail = exact?.family === 'cartilage-assembly' ? skeletalDetail(query) : '';
        page = <><CollectionEntry row={row} exact={exact} lessonQuery={detail ? '?from=' + detail : ''} />
          <SweepFamilyLinks id={row.id} /></>;
      }
    } else if (surface === 'use-cases' && (!id || id === studyId))
      page = id ? <Lesson stop={revision || adrenalLesson.stops[0].id} /> : <UseCases />;
    else if (surface === 'use-cases' && id === 'right-arm') page = <ArmLessons id={revision || 'elbow'} />;
    else if (surface === 'use-cases' && id === 'systems') page = <Systems id={revision} query={query} />;
    else if (surface === 'use-cases' && id === 'head-and-neck') page = <SalivaryLesson stop={revision} query={query} />;
    else if (surface === 'use-cases' && id === 'airway' && !revision) page = <AirwayLesson />;
    else if (path === '/' + firstForkPath) page = <FirstForkLesson />;
    else if (path === '/' + heartSlicePath) page = <HeartSlice />;
    else if (path === '/' + oneBreathPath) page = <OneBreath />;
    else if (path === '/' + dentalLayersPath) page = <DentalLayers />;
    else if (surface + '/' + id === oralSpacesPath) page = <OralSpacesLesson lang={revision} query={query} />;
    else if (surface + '/' + id === regionalPath) page = <RegionalLocators stop={revision} />;
    else if (surface + '/' + id === skeletalPath) page = <SkeletalLesson id={revision} query={query} />;
    else if (surface === 'use-cases' && id === 'dental-arch' && (!revision || ['upper', 'lower'].includes(revision)))
      page = <DentalArch arch={revision} />;
    else if (surface === 'use-cases' && Object.hasOwn(pathways, id))
      page = <PathwayLesson key={id} id={id} lang={revision} query={query} />;
    else if (surface === 'compare' && staticReview) page = <StaticReview key={path} study={staticReview} chapter={revision} />;
    else if (surface === 'compare' && !revision && airwayReview) page = <AirwayReview study={airwayReview} />;
    else if (surface === 'compare' && !revision && id === 'salivary-native-r02') page = <SalivaryReview />;
    else if (surface === 'compare' && !revision && id === bodyPartsAdrenal.id)
      page = <BodyPartsReview />;
    else if (surface === 'compare' && !revision && (!id || id === reviewId))
      page = <Compare detail={!!id} query={query} />;
    else if (surface === 'stage' && !revision) page = <Stage key={raw} id={id} query={query} />;
    else if (surface === 'rubric' && !id) page = <Rubric />;
  }
  return (
    <article className="report-content ga-gallery">
      <Header surface={surface} />
      <div className="ga-content" ref={titleRef} tabIndex="-1">
        {page}
      </div>
    </article>
  );
}
