import React from 'react';
import { lessonPath, comparePath, libraryPath } from './catalog.js';
import { adrenalLesson } from './adrenal-study.js';
import { baseView } from './presets.js';
import { Scene } from './Scene.jsx';
import { Link, Label, Heading, Missing } from './GalleryUI.jsx';
import { PathwayLinks } from './Pathways.jsx';
import { oralSpacesPath, regionalPath } from './teaching-data.js';
import { SkeletalLessonLink } from './SkeletalLesson.jsx';
import { dentalLayersPath, heartSlicePath, oneBreathPath } from './SpecialistStills.jsx';

import './use-cases.css';
import guides from './guides.json';

export function GuidesLink() {
  return guides.enabled ? <a href="/guides/?from=gallery">Ultrasound Guides</a> : null;
}

export function Collections({ compact = false }) {
  const choices = [
    ...(guides.enabled ? [{
      link: <GuidesLink />, name: 'guides',
      description: 'Practice probe positioning across nine regions. Match the scan plane to the anatomy in 123 guided stops.',
    }] : []),
    {
      link: <Link to="use-cases/systems">Body Systems</Link>, name: 'systems',
      description: 'Explore eleven body systems. Start with a whole system, then follow a structure into a detailed view.',
    },
  ];
  return (
    <nav className={compact ? 'ga-shortcuts' : 'ga-lesson-index'} aria-label="Teaching collections">
      {choices.map(({ name, link, description }) => compact
        ? <React.Fragment key={name}>{link}</React.Fragment>
        : <div key={name} className="ga-collection-link">{link}<p>{description}</p></div>)}
    </nav>
  );
}

export function UseCases() {
  return <><Heading title="Use Cases" /><Collections /></>;
}

export function LessonsIndex() {
  return (
    <>
      <Link to="use-cases">← Use Cases</Link>
      <Heading title="Lessons">Earlier lessons are preserved here for saved links.</Heading>
      <section>
        <h2>Locate structures</h2>
        <ul className="ga-lesson-links">
          <li><Link to={regionalPath}>Regional locators →</Link></li>
          <li><SkeletalLessonLink /></li>
          <li><Link to={lessonPath + '/' + adrenalLesson.stops[0].id}>{adrenalLesson.title} →</Link></li>
          <li><Link to="use-cases/right-arm/elbow">Practice the right elbow and shoulder →</Link></li>
          <li><Link to="use-cases/dental-arch">Dental arch identification · <span lang="zh">牙列辨认</span> →</Link></li>
          <li><Link to={oralSpacesPath}>Oral spaces · <span lang="zh">口腔空间关系</span> →</Link></li>
        </ul>
      </section>
      <section>
        <h2>Follow sequences and compare views</h2>
        <ul className="ga-lesson-links">
          <li><Link to={oneBreathPath}>One Breath · <span lang="zh">一次呼吸</span> →</Link></li>
          <li><Link to={heartSlicePath}>Read the same heart slice three ways →</Link></li>
          <li><Link to={dentalLayersPath}>Reveal the layers of a prepared incisor →</Link></li>
        </ul>
      </section>
      <section>
        <h2>Pathway diagrams</h2>
        <div className="ga-related"><PathwayLinks /></div>
      </section>
    </>
  );
}

export function Lesson({ stop }) {
  const index = adrenalLesson.stops.findIndex(({ id }) => id === stop);
  if (index === -1) return <Missing />;
  const current = adrenalLesson.stops[index];
  const next = adrenalLesson.stops[index + 1];
  return (
    <>
      <Link to="use-cases/lessons">← Lessons</Link>
      <Heading title={adrenalLesson.title}>Endocrine system · Regional localization</Heading>
      <nav className="ga-tabs" aria-label="Lesson stops">
        {adrenalLesson.stops.map(({ id, label }, i) => (
          <Link key={id} aria-current={id === stop ? 'step' : undefined} to={lessonPath + '/' + id}>
            {i + 1}. {label}
          </Link>
        ))}
      </nav>
      <div className="ga-detail">
        <Scene key={stop} initial={baseView(adrenalLesson.revision, current.part)} origin={lessonPath + '/' + stop} />
        <section>
          <Label>Stop {index + 1} of {adrenalLesson.stops.length}</Label>
          <h2>{current.title}</h2>
          <p>{current.text}</p>
          <div className="ga-related">
            {next && <Link to={lessonPath + '/' + next.id}>Next · {next.label} →</Link>}
            <Link to={libraryPath(adrenalLesson.revision)}>Open asset · s1233 {adrenalLesson.revision} →</Link>
            <Link to={comparePath}>Inspect the fold evidence →</Link>
          </div>
        </section>
      </div>
    </>
  );
}
