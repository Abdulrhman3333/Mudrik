'use client';
// 3.4: select-to-edit panel. Edit mode, selected component, message or direct prop edit,
// version history with Undo and Restore. Every change goes through the API as a new version.
import {useCallback, useEffect, useState} from 'react';
import {applyPatch, listVersions, restoreVersion, sendMessage, undo, type PatchOp, type SessionView, type VersionInfo} from '../lib/api';
import type {AppSpec, Component} from '../lib/contracts';

// Mirror of backend/services/patch.py EDITABLE_PROPS (the backend enforces it; this only drives the form).
const EDITABLE: Record<string, string[]> = {
  AppBar: ['label', 'back'], BottomTabs: ['items'], TabBar: ['items'], Banner: ['label', 'size', 'color', 'radius'],
  Text: ['text', 'size', 'color'], Image: ['alt', 'radius'], ProductGrid: ['columns', 'radius', 'spacing'],
  ProductCard: ['title', 'subtitle', 'price_sar'], ListItem: ['title', 'subtitle', 'spacing'], EmptyState: ['label'],
  PrimaryButton: ['label', 'size', 'color', 'radius'], TextField: ['label', 'placeholder', 'radius'], OTPInput: ['length'],
  SearchBar: ['placeholder', 'radius'], Toggle: ['label'], QuantityStepper: ['min', 'max'], CartSummary: [], PaymentSheet: [],
  OrderStatusTimeline: ['steps'],
};
const NUMBER_PROPS = new Set(['columns', 'length', 'min', 'max', 'price_sar', 'radius']);
const OPTIONAL_NUMBERS = new Set(['radius']); // clearing it falls back to the theme radius
const SCALE_PROPS = new Set(['size', 'spacing']);
const LIST_PROPS = new Set(['steps', 'items']);

export function findComponent(spec: AppSpec, id: string | null): Component | null {
  if (!id) return null;
  for (const s of spec.screens) for (const c of s.components ?? []) if (c.id === id) return c;
  return null;
}

const toInput = (key: string, v: unknown): string =>
  LIST_PROPS.has(key) && Array.isArray(v) ? v.join('، ') : v === undefined || v === null ? '' : String(v);

function fromInput(key: string, raw: string): unknown {
  if (NUMBER_PROPS.has(key)) return Number(raw);
  if (key === 'back') return raw === 'true';
  if (LIST_PROPS.has(key)) return raw.split(/[،,]/).map(s => s.trim()).filter(Boolean);
  return raw;
}

export interface EditPanelProps {
  sessionId: string;
  spec: AppSpec;
  version: number;
  editMode: boolean;
  onEditMode: (on: boolean) => void;
  selectedId: string | null;
  onClearSelection: () => void;
  /** Called with the new session view after every successful change. */
  onChange: (view: SessionView, note: string) => void;
  onNote: (note: string) => void;
}

export default function EditPanel({sessionId, spec, version, editMode, onEditMode, selectedId, onClearSelection, onChange, onNote}: EditPanelProps) {
  const [choices,setChoices] = useState<string[]>([]);
  const [versions, setVersions] = useState<VersionInfo[]>([]);
  const [text, setText] = useState('');
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const component = findComponent(spec, selectedId);
  const editable = component ? EDITABLE[component.type] ?? [] : [];

  const refresh = useCallback(async () => {
    try { setVersions((await listVersions(sessionId)).versions); } catch (e) { onNote(String(e)); }
  }, [sessionId, onNote]);
  useEffect(() => { refresh(); }, [refresh, version]);

  // Reset the direct-edit form when the selection or the spec version changes.
  useEffect(() => {
    if (!component) { setDraft({}); return; }
    setDraft(Object.fromEntries(editable.map(k => [k, toInput(k, component.props?.[k])])));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId, version]);

  const run = async (task: () => Promise<void>) => {
    setBusy(true);
    try { await task(); } catch (e) { onNote(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  };

  const submitMessage = (message=text.trim()) => run(async () => {
    const started = performance.now();
    const r = await sendMessage(sessionId, message, selectedId);
    if (r.spec) onChange(r, `${r.reply} (${r.route}, ${Math.round(performance.now() - started)} ms)`); else onNote(r.reply);
    setChoices(r.choices); setText('');
  });

  const submitDirect = () => run(async () => {
    if (!component) return;
    const ops: PatchOp[] = [];
    for (const key of editable) {
      const before = component.props?.[key];
      const raw = draft[key] ?? '';
      if (raw === toInput(key, before)) continue;
      if (raw === '' && before !== undefined && (!NUMBER_PROPS.has(key) || OPTIONAL_NUMBERS.has(key))) ops.push({op: 'remove', path: `/props/${key}`});
      else ops.push({op: before === undefined ? 'add' : 'replace', path: `/props/${key}`, value: fromInput(key, raw)});
    }
    if (!ops.length) { onNote('Nothing changed.'); return; }
    const started = performance.now();
    const summary = `${component.id}: ${ops.map(o => o.path.replace('/props/', '')).join(', ')}`;
    const view = await applyPatch(sessionId, component.id, ops, version, summary);
    onChange(view, `Applied to ${component.id} as v${view.version} (${Math.round(performance.now() - started)} ms)`);
  });

  const latest = versions.length ? versions[versions.length - 1] : null;
  const canUndo = !!latest && latest.version > 1 && latest.change_type !== 'initial';

  return (
    <div className="panel edit-panel">
      <label className="edit-toggle">
        <input type="checkbox" checked={editMode} onChange={e => onEditMode(e.target.checked)} />
        <span>Edit mode: tap a component in the prototype to select it</span>
      </label>

      {component ? (
        <div className="edit-selected">
          <p><strong>Selected:</strong> <code>{component.id}</code> ({component.type}){' '}
            <button type="button" onClick={onClearSelection}>Clear</button></p>
          {editable.length > 0 ? (
            <form onSubmit={e => { e.preventDefault(); submitDirect(); }} className="edit-props">
              {editable.map(key => (
                <label key={key}>
                  <span>{key}</span>
                  {SCALE_PROPS.has(key) ? (
                    <select value={draft[key] ?? ''} onChange={e => setDraft(d => ({...d, [key]: e.target.value}))}>
                      <option value="">—</option><option value="sm">sm</option><option value="md">md</option><option value="lg">lg</option>
                    </select>
                  ) : key === 'back' ? (
                    <select value={draft[key] ?? ''} onChange={e => setDraft(d => ({...d, [key]: e.target.value}))}>
                      <option value="">—</option><option value="true">true</option><option value="false">false</option>
                    </select>
                  ) : (
                    <input dir="auto" type={NUMBER_PROPS.has(key) ? 'number' : 'text'} value={draft[key] ?? ''}
                      placeholder={key === 'color' ? '#416A51' : undefined}
                      onChange={e => setDraft(d => ({...d, [key]: e.target.value}))} />
                  )}
                </label>
              ))}
              <button type="submit" disabled={busy}>Apply edit</button>
            </form>
          ) : <p className="muted">This component has no small-edit properties. Larger changes go through the impact path.</p>}
        </div>
      ) : editMode ? <p className="muted">No component selected.</p> : null}

      <form onSubmit={e => { e.preventDefault(); if (text.trim()) submitMessage(); }}>
        <input value={text} onChange={e => setText(e.target.value)} dir="auto"
          placeholder={component ? `Describe the change to ${component.id}` : 'اكتب طلبك'} />
        <button type="submit" disabled={busy || !text.trim()}>Send</button>
      </form>

      {choices.map(c=><button key={c} disabled={busy} onClick={()=>submitMessage(c)}>{c}</button>)}
      <div className="edit-versions">
        <div className="edit-versions-head">
          <strong>Versions</strong>
          <button type="button" disabled={busy || !canUndo} onClick={() => run(async () => {
            const view = await undo(sessionId, version);
            onChange(view, `Undo: now v${view.version}`);
          })}>Undo</button>
        </div>
        <ol reversed>
          {[...versions].reverse().map(v => (
            <li key={v.version} aria-current={v.version === version}>
              <span>v{v.version} · {v.change_type} · {v.change_summary}</span>
              {v.version !== version && (
                <button type="button" disabled={busy} onClick={() => run(async () => {
                  const view = await restoreVersion(sessionId, v.version, version);
                  onChange(view, `Restored v${v.version} as v${view.version}`);
                })}>Restore</button>
              )}
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
