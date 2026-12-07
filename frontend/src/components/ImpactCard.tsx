import {useState} from 'react';
import {cheaper, decide, type Pending, type SessionView} from '../lib/api';

export default function ImpactCard({sessionId, version, pending, onChange, onNote}: {
  sessionId:string; version:number; pending:Pending; onChange:(v:SessionView,n:string)=>void; onNote:(s:string)=>void
}) {
  const [options,setOptions] = useState<Awaited<ReturnType<typeof cheaper>>>();
  const [busy,setBusy] = useState(false);
  async function act(action:'confirm'|'cancel'|'cheaper') {
    setBusy(true);
    try {
      if (action === 'cheaper') setOptions(await cheaper(sessionId,pending,version));
      else onChange(await decide(sessionId,pending,version,action),action === 'confirm' ? 'Proposal applied.' : 'Proposal cancelled.');
    } catch(e) { onNote(String(e)); } finally { setBusy(false); }
  }
  return <section className="panel"><h2>{pending.kind === 'impact' ? 'Review scope change' : 'Review theme'}</h2>
    {pending.kind === 'impact' ? <>
      {(['added_features','removed_features','changed_features','added_screens','removed_screens','changed_screens'] as const).map(k =>
        pending.details[k].length > 0 && <p key={k}>{k.replace('_',' ')} · {pending.details[k].join(', ')}</p>)}
      <p>Effort change (lower / upper bound) · {pending.details.effort_change.hours_min} / {pending.details.effort_change.hours_max} hours</p>
      <p>Demo catalog estimate · SAR {pending.details.estimate.sar_min}–{pending.details.estimate.sar_max} · {pending.details.budget_fit.replaceAll('_',' ')}</p>
      {pending.details.estimate.unpriced.length > 0 && <p>Awaiting price · {pending.details.estimate.unpriced.join(', ')}</p>}
      <button disabled={busy} onClick={()=>act('cheaper')}>Cheaper option</button>
      {options && <div><p>{options.status.replaceAll('_',' ')}</p>{[options.original,options.best_within_budget,options.leanest_mvp].map((o,i)=>o &&
        <p key={i}>{['Original','Best within budget','Leanest MVP'][i]} · SAR {o.cost_max_sar} upper estimate · Omitted: {o.dropped_ids.join(', ') || 'none'}</p>)}</div>}
    </> : <>
      <p>{Object.entries(pending.details.theme).map(([k,v])=>k+' '+v).join(' · ')}</p>
      {pending.details.detections?.map(d=><p key={d.image}>Screenshot {d.image} · {d.palette.join(', ')} · {d.components ? Array.from(new Set(d.components.map(c=>c.label))).join(', ') || 'No components detected' : 'Detector unavailable'}</p>)}
      {pending.details.warnings?.map(w=><p key={w}>{w}</p>)}
    </>}
    <button disabled={busy} onClick={()=>act('confirm')}>Confirm</button> <button disabled={busy} onClick={()=>act('cancel')}>Cancel</button>
  </section>;
}
