import {useState} from 'react';
import {parseContract} from '@med-assets/contracts';
import type {QualificationReport} from '@med-assets/contracts';

export function BaselineComparison({report}:{report:QualificationReport}) {
  const [baseline,set]=useState<QualificationReport>();
  const [error,fail]=useState('');
  async function open(file:File) {
    set(undefined);
    fail('');
    try {
      const parsed=parseContract('QualificationReport',JSON.parse(await file.text()));
      const expected=new Set(report.views.map(row=>row.viewId));
      for(const row of parsed.views) if(!expected.delete(row.viewId)) throw Error();
      if(expected.size) throw Error();
      set(parsed);
    } catch {fail('Select an unfiltered Workbench report covering the same views.');}
  }
  const changes=baseline?.views.map(old=>{
    const current=report.views.find(r=>r.viewId===old.viewId)!;
    const scan=(r:typeof old)=>r.media.find(m=>m.kind==='scan')?.sha256;
    const image=scan(old)===scan(current)?(scan(old)?'Same scan':'No matched scan'):'Different or missing scan';
    const scope=old.chapter!==current.chapter?'Changed chapter'
      :old.selection.binding!==current.selection.binding?'Changed task or references'
      :old.selection.identity!==current.selection.identity?'Changed acquisition':'Same selection';
    const gates=Object.entries(current.gates).filter(([g,state])=>old.gates[g]!==state)
      .map(([g,state])=>g+' '+old.gates[g]+' → '+state);
    return {current,scope,image,gates};
  }).filter(r=>r.gates.length || r.scope!=='Same selection' || r.image==='Different or missing scan');
  return <details>
    <summary>Compare baselines</summary>
    <label>Earlier local report<input type="file" accept=".json" onChange={event=>{
      const file=event.currentTarget.files?.[0];
      if(file) void open(file);
    }}/></label>
    {error && <p role="alert">{error}</p>}
    {baseline && changes && <section>
      <p>{baseline.snapshot.slice(0,12)} → {report.snapshot.slice(0,12)} · {changes.length} changed views</p>
      <p>Rules {baseline.revision} → {report.revision} · {baseline.history.length} → {report.history.length} rulings</p>
      {changes.map(({current,scope,image,gates})=><article key={current.viewId} className="q-part">
        <a href={'#/qualification?'+new URLSearchParams({scope:current.scope,view:current.viewId})}>{current.title}</a>
        <p>{scope} · {image}</p>
        {gates.join(' · ')}
      </article>)}
    </section>}
  </details>;
}
