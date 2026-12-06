'use client';
// 3.2: client workspace. Chat on one side, the prototype iframe in a phone frame on the other.
import {useCallback, useEffect, useRef, useState} from 'react';
import {createSession, sendMessage} from '../lib/api';
import type {AppSpec, Session} from '../lib/contracts';
import {isFromPreview, type ToPreview} from '../lib/previewBridge';

export default function Home() {
  const frame = useRef<HTMLIFrameElement>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [spec, setSpec] = useState<AppSpec | null>(null);
  const [text, setText] = useState('');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);

  const pushSpec = useCallback(() => {
    if (!spec || !frame.current?.contentWindow) return;
    const msg: ToPreview = {type: 'mudrik:spec', spec, editMode: false, selectedId: null};
    frame.current.contentWindow.postMessage(msg, window.location.origin);
  }, [spec]);

  useEffect(() => { pushSpec(); }, [pushSpec]);
  useEffect(() => {
    const onMessage = (event: MessageEvent) => {
      if (event.origin === window.location.origin && isFromPreview(event.data) && event.data.type === 'mudrik:ready') pushSpec();
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, [pushSpec]);

  const run = async (task: () => Promise<void>) => {
    setBusy(true);
    try { await task(); } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  };

  return (
    <main className="workspace">
      <section className="workspace-side">
        <h1>مدرك | Mudrik</h1>
        <div className="panel">
          <button type="button" disabled={busy} onClick={() => run(async () => {
            const s = await createSession();
            setSession(s); setSpec(s.spec); setNote('Fixture session created (hand-written coffee spec, not AI output).');
          })}>Create fixture session</button>
          {session && <p className="muted">Session {session.id} · {session.state} · v{spec?.spec_version}</p>}
          <form onSubmit={e => { e.preventDefault(); if (session && text.trim()) run(async () => {
            const r = await sendMessage(session.id, text.trim());
            setSpec(r.spec); setNote(r.reply); setText('');
          }); }}>
            <input value={text} onChange={e => setText(e.target.value)} placeholder="اكتب فكرتك" dir="auto" />
            <button type="submit" disabled={!session || !text.trim() || busy}>Send</button>
          </form>
          <p role="status">{note}</p>
        </div>
        <p><a href="/proposal">Proposal placeholder</a> · <a href="/company">Company placeholder</a></p>
      </section>
      <section className="workspace-phone">
        <iframe ref={frame} className="phone" title="Prototype" src="/preview" onLoad={pushSpec} />
      </section>
    </main>
  );
}
