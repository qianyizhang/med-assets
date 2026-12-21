import {useEffect, useState} from 'react';
import type {AnatomyUse, QualificationReport, QualificationView, QualificationMedia} from '@med-assets/contracts';
import {fetchContract, reviewSession} from './runtime';
import {workspaceHref, workbenchRoute} from './routes';
import Volumetric from './volumetric';
import './qualification.css';
import {BaselineComparison} from './qualification-diff';
import {Judgments} from './qualification-review';

const pilot = 'carotid-normal--right-cca-gray';
const gates = ['Coverage','Purpose','Clinical','Synthetic','Assets','Probe pose','Engine','Qualification'];
function href(params:URLSearchParams, changes:Record<string,string>) {
  const next = new URLSearchParams(params);
  for (const [key,value] of Object.entries(changes)) value ? next.set(key,value) : next.delete(key);
  return '#/qualification?' + next;
}

function Evidence({row}:{row:QualificationView}) {
  const [overlay,toggle]=useState(false);
  const [retry,reload]=useState(0);
  const [missing,fail]=useState(false);
  const image=(m:QualificationMedia)=>'/selected/'+m.sha256+'?retry='+retry;
  const {target,overlay:overlayPin}=row.selection;
  const synthetic=row.media.find(m=>m.kind==='synthetic' && (!target || m.sha256===target));
  const scan=row.media.find(m=>m.kind==='scan');
  const panels=[row.media.find(m=>m.kind==='clinical'),synthetic,scan];
  // The tissue drawing belongs to the stamped target, never to a legacy companion.
  const masks=[
    undefined,
    target && synthetic?.state==='verified'
      ? row.media.find(m=>m.kind==='overlay' && m.sha256===overlayPin && m.state==='verified')
      : undefined,
    scan?.state==='verified' ? row.media.find(m=>m.kind==='labels' && m.state==='verified') : undefined,
  ];
  const extra=row.media.filter(m=>!panels.includes(m) && !['overlay','labels'].includes(m.kind));
  return <>
    <div className="q-images">{panels.map((item,index)=>{
      const title=['Acquired reference','Synthetic reference','Standard · simulated'][index]!;
      const mask=masks[index];
      return <figure key={title}>
        <figcaption>{title}</figcaption>
        {item?.state==='verified' ? <div>
          <img src={image(item)} alt={title} onError={()=>fail(true)}/>
          {mask && overlay && !missing && <img className="q-mask" src={image(mask)} alt={mask.label} onError={()=>fail(true)}/>}
        </div> : <div>{item?.state ?? 'No selection'}</div>}
        {item?.kind==='synthetic' && item.state==='verified' && <small>{item.credit}</small>}
      </figure>;
    })}</div>
    {missing && <p role="alert">Image unavailable. <button onClick={()=>{fail(false);reload(retry+1);}}>Retry images</button></p>}
    <nav className="q-nav">
      {masks.some(Boolean) && <button aria-pressed={overlay} onClick={()=>toggle(!overlay)}>Tissue overlays</button>}
      {reviewSession?.volumetric && row.scope==='active' && <>
        <a href={workspaceHref('volumetric',row.gates.G8==='PASS' && row.selection.identity && row.selection.state==='current' ? {view:row.viewId,saved:row.selection.identity} : {view:row.viewId})}>Open scanner</a>
        {row.selection.identity && row.selection.state==='current' && <a href={workspaceHref('volumetric',{view:row.viewId,saved:row.selection.identity})}>Replay scan</a>}
      </>}
    </nav>
    <p>{row.limits}</p>
    <details><summary>Credits, companions and scope</summary>
      {row.media.map((m,i)=><p key={i}>{m.label} · {m.credit} · {m.state}
        {extra.includes(m) && m.state==='verified' && <img src={image(m)} alt={m.label}/>}</p>)}
      {row.referenceDecision && <code>{row.referenceDecision}</code>}
    </details>
  </>;
}

function Anatomy({report,row,params}:{report:QualificationReport;row:QualificationView;params:URLSearchParams}) {
  const query=params.get('anatomy')??'';
  const [term,edit]=useState(query);
  const specific=report.uses.some(u=>u.concept===query||u.exportKey===query);
  const matches=report.uses.filter(u=>query && specific ? (u.concept===query||u.exportKey===query) : query
    ? [u.exportKey,u.local,u.view,u.landmark,u.chapter,u.concept,u.side,u.stage,u.origin,u.identity,u.condition].join(' ').toLowerCase().includes(query.toLowerCase())
    : u.view===row.viewId);
  const grouped=new Map<string,AnatomyUse[]>();
  for (const use of matches) {
    const key=use.exportKey || use.local || use.kind;
    const group=grouped.get(key)??[];
    group.push(use);
    grouped.set(key,group);
  }
  return <section>
    <h2>Anatomy Coverage</h2>
    <form className="q-nav" onSubmit={e=>{e.preventDefault();location.hash=href(params,{anatomy:term.trim()});}}>
      <input aria-label="Search anatomy" value={term} onChange={e=>edit(e.target.value)} placeholder="Part, chapter or landmark"/>
      <button>Find uses</button>
      {['common-carotid','internal-jugular','calvarium',''].map(q=><a key={q} href={href(params,{anatomy:q})}>{q||'This view'}</a>)}
    </form>
    <p>{new Set(matches.map(m=>m.view)).size} views · {new Set(matches.map(m=>m.chapter)).size} chapters · {new Set(matches.map(m=>m.exportKey).filter(Boolean)).size} exports</p>
    <p>Each landmark requirement belongs to one modeled acquisition. Shared concepts are alternatives for review. Inspect registration before substitution. Section visibility and recognition require separate evidence.</p>
    {[...grouped].map(([key,group])=>{
      const u=group[0]!;
      const owners=[...new Set(group.map(m=>m.view))];
      const item=key.split('@')[0]!;
      return <details key={key} className="q-use">
        <summary>{[u.concept,u.side,u.stage,u.local||u.kind].filter(Boolean).join(' · ')} — {item} · {owners.length} {owners.length===1?"view":"views"}</summary>
        {u.exportKey && <p><a href={href(params,{anatomy:key})}>All uses of this export</a> · <a href={'http://127.0.0.1:8891/#inspect/'+encodeURIComponent(item)+'/'+encodeURIComponent(key)}>Local AssetKit</a></p>}
        {u.identity && <a href={href(params,{panel:'history',focus:'G5',part:u.identity})}>Review shared geometry</a>}
        <p>{u.origin} · {u.condition}</p><code>{key} · {u.identity}</code>
        {group.map((m,i)=><div key={i} className="q-part">
          <a href={href(params,{view:m.view,panel:'',scope:report.views.find(v=>v.viewId===m.view)?.scope??'active',gate:'',anatomy:'',q:'',focus:''})}>{m.chapter}</a> · {m.role} · {m.landmark||m.local} · {m.kind}
          {m.limit && <p>{m.limit}</p>}<details><summary>Part placement</summary><code>{m.detail}</code></details>
        </div>)}
      </details>;
    })}
  </section>;
}

function Inspect({row,params,report}:{row:QualificationView;params:URLSearchParams;report:QualificationReport}) {
  const gate=params.get('focus') || row.checks.find(c=>c.status==='FAIL')?.gate || row.blocker;
  const unavailable=row.scope!=='active';
  const history=params.get('panel')==='history';
  const anatomy=params.get('panel')==='anatomy';
  const part=history ? params.get('part') || undefined : undefined;
  return <section className="q-inspect">
    <header className="q-nav">
      <a href={href(params,{panel:'',anatomy:''})} aria-current={!params.get('panel')?'page':undefined}>References</a>
      <a href={href(params,{panel:'anatomy'})} aria-current={params.get('panel')==='anatomy'?'page':undefined}>Anatomy Coverage</a>
      <a href={href(params,{panel:'history',part:''})} aria-current={params.get('panel')==='history'?'page':undefined}>Rulings</a>
      <span>Chapter · {row.chapter}</span>
    </header>
    {reviewSession?.writable && row.selection.state==='current' && row.selection.identity &&
      params.get('capture')===row.selection.identity && <p role="status">Candidate saved to this preview.</p>}
    <h1>{row.title}</h1><p>{row.question}</p>
    {row.modeledAcquisition && <p className="q-realization">Modeled acquisition · {row.modeledAcquisition.split('/').join(' · ')} · Capture {row.selection.state}</p>}
    {row.aliases?.map(alias=><p key={alias} className="q-realization">
      Also governs {alias.replace('--',' / ')}. Each acquisition keeps its own evidence.
      {reviewSession?.volumetric && <> <a href={workspaceHref('volumetric',{view:alias})}>Open original acquisition</a></>}
    </p>)}
    {row.selection.state==='stale evidence' &&
      <p className="q-warning">The saved scan has an earlier binding. It cannot support this version of the task.</p>}
    {row.hold && <p className="q-warning">Hold · {row.hold}</p>}
    {!unavailable && !anatomy && !part &&
      <nav className="q-gates" aria-label="Qualification gates">{Object.entries(row.gates).map(([id,status],i)=>
        <a key={id} data-state={status} aria-current={id===gate?'true':undefined} href={href(params,{focus:id})}>
          {id} · {gates[i]}<strong>{status}</strong></a>)}</nav>}
    {history ? <Judgments report={report} view={row.viewId} gate={part?'G5':gate||'G2'} part={part}/> :
    anatomy ? <Anatomy key={params.get('anatomy')} {...{row,report,params}}/> : <>
      {gate && !unavailable && <section className="q-check">
        {row.checks.filter(c=>c.gate===gate).map(c=><div key={c.id} data-state={c.status}>
          <strong>{c.id==='rubric' ? 'Rubric review' : c.id==='ruling' ? 'Qualification ruling' : c.gate} · {c.status}</strong> {c.id==='rubric' ? c.observation.replace(/ · [0-9a-f]{64}$/, '') : c.observation} <small>{c.action}</small>
        </div>)}
      </section>}
      <Evidence key={row.viewId} row={row}/>
      <details><summary>Evidence and settings</summary><pre>{JSON.stringify(row.selection,null,2)}</pre>
        {row.media.map((m,i)=><p key={i}>{m.label} · <code>{m.sha256}</code></p>)}</details>
    </>}
  </section>;
}

export default function Qualification() {
  const [hash, route] = useState(location.hash);
  const [retry, reload] = useState(0);
  const [report, set] = useState<QualificationReport>();
  const [failed, fail] = useState(false);
  const scanner=workbenchRoute(hash).workspace==='volumetric';
  useEffect(() => {
    const change = () => route(location.hash);
    window.addEventListener('hashchange', change);
    return () => window.removeEventListener('hashchange', change);
  }, []);
  useEffect(() => {
    if(scanner) return;
    const controller = new AbortController();
    set(undefined);
    fail(false);
    void fetchContract('QualificationReport','/api/qualification',controller.signal)
      .then(data => {if (!controller.signal.aborted) set(data);})
      .catch(() => {if (!controller.signal.aborted) fail(true);});
    return () => controller.abort();
  }, [scanner,retry]);
  const params = new URLSearchParams(hash.split('?')[1]);
  const view = params.get('view') ?? pilot;
  if (scanner) return <>
    <nav className="q-nav"><a href={href(new URLSearchParams(),{view})}>← Qualification</a> · Regional acquisition</nav>
    <Volumetric params={params} navigate={url => {location.hash = url.hash;}}/>
  </>;
  if (failed) return <main className="q-page"><p role="alert">Evidence unavailable.</p>
    <button onClick={() => reload(retry + 1)}>Retry</button></main>;
  if (!report) return <p role="status">Checking evidence…</p>;
  const scope=params.get('scope')||'active';
  const filter=params.get('gate');
  const query=params.get('q')||'';
  const group=report.views.filter(r=>r.scope===scope);
  const filtered=group.filter(r=>(!filter || Object.entries(r.gates).some(([id,status])=>filter===id+' '+status))
    && [r.title,r.viewId,r.chapter,...r.aliases??[]].join(' ').toLowerCase().includes(query.toLowerCase()));
  const row=filtered.find(item=>item.viewId===view || item.aliases?.includes(view))??filtered[0];
  const qualified=report.views.filter(r=>r.gates.G8==='PASS').length;
  return <main className="q-page" data-snapshot={report.snapshot}>
    <header className="q-nav"><strong>Ultrasound Workbench</strong> {report.revision.split(' · ')[0]} · {report.profile === 'baseline' ? 'Local development baseline' : report.profile === 'preview' ? 'Private preview' : report.profile} · {qualified ? qualified+' qualified' : 'No qualification issued'}
      <button onClick={()=>reload(retry+1)}>Refresh</button>
      <button onClick={()=>{
        const url=URL.createObjectURL(new Blob([JSON.stringify(report)],{type:'application/json'}));
        const a=document.createElement('a');
        a.href=url;
        a.download='qualification-'+report.snapshot.slice(0,12)+'.json';
        a.click();
        setTimeout(()=>URL.revokeObjectURL(url),5000);
      }}>Export report</button>
      <small>Snapshot {report.snapshot.slice(0,12)}</small></header>
    <div className="q-grid"><aside><h2>Protocol Qualification</h2>
      <div className="q-tabs">{['active','held','deferred'].map(item=>
        <a key={item} aria-current={scope===item?'page':undefined} href={href(new URLSearchParams(),{scope:item})}>
          {item} <b>{report.views.filter(v=>v.scope===item).length}</b></a>)}</div>
      <label>Find a view<input type="search" value={query} onChange={e=>{location.hash=href(params,{q:e.target.value,part:''});}}/></label>
      {scope==='active' && <label>Gate result<select value={filter||''} onChange={e=>{
        location.hash=href(params,{gate:e.target.value,focus:e.target.value.split(' ')[0]!,q:'',part:''});
      }}><option value="">All active views</option>
        {[...new Set(group.flatMap(r=>Object.entries(r.gates).map(([g,s])=>g+' '+s)))].sort().map(k=>
          <option key={k} value={k}>{k} · {group.filter(r=>r.gates[k.slice(0,2)]===k.slice(3)).length}</option>)}
      </select></label>}
      <BaselineComparison report={report}/>
      <div className="q-list">{filtered.map(r=><a key={r.viewId} href={href(params,{view:r.viewId,anatomy:'',capture:'',part:''})}
        aria-current={r===row?'page':undefined}>{r.title}<small>{r.viewId.split('--')[0]} · {r.blocker?'First blocker '+r.blocker:r.scope}</small></a>)}</div>
    </aside>
    {row?<Inspect key={row.viewId} {...{report,row,params}}/>:<p>No matching views.</p>}
    </div>
  </main>;
}
