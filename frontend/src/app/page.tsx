'use client';
// 3.2/3.4: client workspace. Chat and edit panel on one side, the prototype iframe in a phone frame on the other.
import {useCallback, useEffect, useRef, useState} from 'react';
import ImpactCard from '../components/ImpactCard';
import ReferenceUpload from '../components/ReferenceUpload';
import EditPanel from '../components/EditPanel';
import {createIntakeSession, createSession, sendMessage, type SessionView} from '../lib/api';
import type {AppSpec} from '../lib/contracts';
import {isFromPreview, type ToPreview} from '../lib/previewBridge';

export default function Home() {
  const activeSession = useRef<string | null>(null);
  const frame = useRef<HTMLIFrameElement>(null);
  const [session, setSession] = useState<{id: string; state: string; mode: string} | null>(null);
  const [pending,setPending] = useState<SessionView['pending']>(null);
  const [spec, setSpec] = useState<AppSpec | null>(null);
  const [version, setVersion] = useState<number | null>(null);
  const [editMode, setEditMode] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [chat, setChat] = useState('');

  const pushSpec = useCallback(() => {
    if (!spec || !frame.current?.contentWindow) return;
    const msg: ToPreview = {type: 'mudrik:spec', spec, editMode, selectedId};
    frame.current.contentWindow.postMessage(msg, window.location.origin);
  }, [spec, editMode, selectedId]);

  useEffect(() => { pushSpec(); }, [pushSpec]);
  useEffect(() => {
    const onMessage = (event: MessageEvent) => {
      if (event.origin !== window.location.origin || !isFromPreview(event.data)) return;
      if (event.data.type === 'mudrik:ready') pushSpec();
      else setSelectedId(event.data.componentId);
    };
    window.addEventListener('message', onMessage);
    return () => window.removeEventListener('message', onMessage);
  }, [pushSpec]);

  const onChange = useCallback((view: SessionView, message: string) => {
    if (view.id !== activeSession.current) return;
    if (view.spec) setSpec(view.spec);
    setPending(view.pending);
    setVersion(view.version);
    setSession(s => (s ? {...s, state: view.state} : s));
    setNote(message);
  }, []);

  const start = async () => {
    setBusy(true);
    try {
      const s = await createSession();
      activeSession.current = s.id; setPending(null); setSession({id: s.id, state: s.state, mode: s.mode});
      setSpec(s.spec); setVersion(s.spec.spec_version); setSelectedId(null);
      setNote('Fixture session created (hand-written coffee spec, not AI output).');
    } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  };

  return (
    <main className="workspace">
      <section className="workspace-side">
        <h1>مدرك | Mudrik</h1>
        <div className="panel">
          <button type="button" disabled={busy} onClick={start}>Create fixture session</button>{' '}
          <button type="button" disabled={busy} onClick={async () => {
            setBusy(true);
            try {
              const s = await createIntakeSession();
              activeSession.current = s.id; setPending(null); setSession({id: s.id, state: s.state, mode: s.mode}); setSpec(null); setVersion(null); setSelectedId(null);
              setNote('New session: describe the app you want.');
            } catch (e) { setNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
          }}>Start from chat</button>
          {session && !spec && (
            <form onSubmit={async e => {
              e.preventDefault();
              if (!chat.trim()) return;
              setBusy(true);
              try {
                const r = await sendMessage(session.id, chat.trim());
                setSession(s => (s ? {...s, state: r.state} : s));
                if (r.spec) { setSpec(r.spec); setVersion(r.version); }
                setNote(`${r.reply} (${r.route})`); setChat('');
              } catch (err) { setNote(err instanceof Error ? err.message : String(err)); } finally { setBusy(false); }
            }}>
              <input value={chat} onChange={e => setChat(e.target.value)} dir="auto" placeholder="اكتب فكرة تطبيقك" />
              <button type="submit" disabled={busy || !chat.trim()}>Send</button>
            </form>
          )}
          {session && <p className="muted">Session {session.id} · {session.state} · {session.mode} · v{version}</p>}
          <p role="status">{note}</p>
        </div>
        {session && spec && version !== null && !pending && (
          <EditPanel key={session.id} sessionId={session.id} spec={spec} version={version} editMode={editMode}
            onEditMode={on => { setEditMode(on); if (!on) setSelectedId(null); }}
            selectedId={selectedId} onClearSelection={() => setSelectedId(null)} onChange={onChange} onNote={setNote} />
        )}
        {session && version !== null && (pending ?
          <ImpactCard key={pending.id} sessionId={session.id} version={version} pending={pending} onChange={onChange} onNote={setNote}/> :
          session.state === 'editing' && <ReferenceUpload key={session.id} sessionId={session.id} version={version} onChange={onChange} onNote={setNote}/>)}
        <p><a href="/proposal">Proposal placeholder</a> · <a href="/company">Company placeholder</a></p>
      </section>
      <section className="workspace-phone">
        <iframe ref={frame} className="phone" title="Prototype" src="/preview" onLoad={pushSpec} />
      </section>
    </main>
  );
}
