import {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './workbench.css';
import Volumetric from './volumetric';
import {loadSession} from '../../../../packages/ultrasound-runtime/regional/runtime';

function Scanner() {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const change = () => setHash(location.hash);
    window.addEventListener('hashchange', change);
    return () => window.removeEventListener('hashchange', change);
  }, []);
  const [route, query] = hash.split('?');
  const params = new URLSearchParams(query);
  if ((route && route !== '#/volumetric') || params.has('saved')) {
    return <main className="section-block"><p role="alert">This review link is retired.</p>
      <a href="#/volumetric">Open Scanner</a></main>;
  }
  return <main><Volumetric params={params} navigate={url => {location.hash = url.hash;}}/></main>;
}

const root = createRoot(document.getElementById('root')!);
void loadSession().then(() => root.render(<Scanner/>)).catch(() => {
  root.render(<main className="section-block"><p role="alert">Scanner configuration could not be loaded.</p></main>);
});
