import {useState} from 'react';
import {uploadReferences, type SessionView} from '../lib/api';

export default function ReferenceUpload({sessionId,version,onChange,onNote}: {
  sessionId:string; version:number; onChange:(v:SessionView,n:string)=>void; onNote:(s:string)=>void
}) {
  const [files,setFiles] = useState<File[]>([]);
  const [busy,setBusy] = useState(false);
  return <form className="panel" onSubmit={async e=>{
    e.preventDefault(); setBusy(true);
    try { onChange(await uploadReferences(sessionId,version,files),'Review the measured preferences before applying.'); }
    catch(err) { onNote(String(err)); } finally { setBusy(false); }
  }}>
    <label>Reference screenshots (1–3) <input type="file" multiple accept="image/png,image/jpeg,image/webp"
      onChange={e=>setFiles(Array.from(e.target.files ?? []))}/></label>
    <button disabled={busy || !files.length || files.length > 3}>Preview theme</button>
  </form>;
}
