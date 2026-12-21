import {useState} from 'react';
import type {QualificationReport} from '@med-assets/contracts';

export function Judgments({report,view,gate,part}:{report:QualificationReport;view:string;gate:string;part?:string}) {
  const [filter,search]=useState('');
  const [human,onlyHuman]=useState(false);
  const claim=part?'geometry/'+part:view;
  const item=report.proposals.find(p=>p.claim===claim&&p.gate===gate);
  const history=report.history.filter(e=>(!human||e.decidedBy.kind==='human') &&
    [e.claim,e.gate,e.outcome,e.decidedBy.name,e.decidedBy.id,e.recordedBy.id,e.recordedBy.name].join(' ').toLowerCase().includes(filter.toLowerCase()));
  return <>
    {item && <section className="q-check"><h3>{item.question}</h3>
      <p>{item.gate} · {item.effective} · Recommendation · {item.recommendation}</p>
      {item.gate==='G8' && !item.options.includes('accept') && <p>G8 cannot be accepted in this review.</p>}
      <details><summary>Review Packet</summary><code>{JSON.stringify(item)}</code></details>
      <p>Read-only review. Preview captures cannot issue qualification.</p>
    </section>}
    <h3>Ruling history · {history.length}</h3>
    <label>Decision maker, recorder, gate or outcome<input type="search" value={filter} onChange={e=>search(e.target.value)}/></label>
    <label><input type="checkbox" checked={human} onChange={e=>onlyHuman(e.target.checked)}/> Human decisions only</label>
    {history.map(e=><article className="q-part" key={e.id}>
      <strong>{e.gate} · {e.outcome} · {e.current?'current evidence':'historical evidence'}</strong>
      <p>{e.question}</p>
      <p>Decided by {e.decidedBy.name} ({e.decidedBy.id}) · Recorded by {e.recordedBy.name} ({e.recordedBy.id})</p>
      <p>{e.reason} · {e.source} · {e.at}</p>
      <details><summary>Decision and prior ruling</summary><code>{JSON.stringify(e)}</code></details>
    </article>)}
  </>;
}
