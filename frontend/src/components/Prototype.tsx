'use client';
// 3.2: renders an App Spec as a clickable phone prototype. Theme tokens come only from spec.theme.
// 3.5: mock actions run against an in-memory runtime store (no server data).
import {useEffect, useMemo, useState, type CSSProperties} from 'react';
import type {Action, AppSpec} from '../lib/contracts';
import {resolvePack} from '../lib/mockData';
import {createRuntimeStore} from '../lib/mockRuntime';
import {RenderComponent, type RenderContext} from './ComponentLibrary';

type Lang = 'ar' | 'en';

const CHROME: Record<Lang, {banner: string; toLang: string}> = {
  ar: {banner: 'نموذج تجريبي. الأزرار والبيانات محاكاة.', toLang: 'English'},
  en: {banner: 'Prototype. Buttons and data are simulated.', toLang: 'العربية'},
};

const FONT_STACK: Record<string, string> = {
  default: 'system-ui, "Segoe UI", Tahoma, "Noto Sans Arabic", sans-serif',
  rounded: 'ui-rounded, system-ui, "Segoe UI", Tahoma, sans-serif',
  serif: 'ui-serif, "Times New Roman", "Noto Naskh Arabic", serif',
};

/** CSS variables derived from spec.theme; components read these, never hard-coded colors. */
export function themeVars(spec: AppSpec): CSSProperties {
  const t = spec.theme ?? {};
  const dark = t.mode === 'dark';
  return {
    '--p-primary': t.primary ?? '#416A51',
    '--p-bg': t.background ?? (dark ? '#111111' : '#F6F6F2'),
    '--p-text': dark ? '#F2F2F2' : '#1D2923',
    '--p-surface': dark ? 'rgba(255,255,255,0.08)' : 'rgba(255,255,255,0.9)',
    '--p-radius': `${t.radius ?? 12}px`,
    '--p-gap': t.density === 'compact' ? '6px' : '12px',
    '--p-font': FONT_STACK[t.font ?? 'default'] ?? FONT_STACK.default,
  } as CSSProperties;
}

export interface PrototypeProps {
  spec: AppSpec;
  editMode?: boolean;
  selectedId?: string | null;
  onSelect?: (componentId: string) => void;

}

export default function Prototype({spec, editMode = false, selectedId = null, onSelect = () => {}}: PrototypeProps) {
  const initial = spec.navigation.initial_screen_id ?? spec.screens[0]?.id ?? '';
  const [screenId, setScreenId] = useState(initial);
  const [history, setHistory] = useState<string[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [runtime] = useState(createRuntimeStore);
  const bilingual = (spec.meta.languages ?? ['ar']).includes('en') && (spec.meta.languages ?? []).includes('ar');
  const [lang, setLang] = useState<Lang>(spec.meta.direction === 'ltr' ? 'en' : 'ar');

  // Keep the current screen across edits; fall back to the start screen if it disappeared.
  useEffect(() => {
    if (!spec.screens.some(s => s.id === screenId)) { setScreenId(initial); setHistory([]); }
  }, [spec, screenId, initial]);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 2500);
    return () => clearTimeout(timer);
  }, [toast]);

  const screen = spec.screens.find(s => s.id === screenId) ?? spec.screens[0];
  const screenTitles = useMemo(
    () => Object.fromEntries(spec.screens.map(s => [s.id, s.title ?? s.id])), [spec.screens]);
  const tabs = (spec.navigation.tabs ?? []).filter(id => screenTitles[id]);
  const showTabs = (spec.theme?.nav ?? 'bottom_tabs') !== 'none' && tabs.includes(screen?.id ?? '');

  const go = (id: string | null | undefined) => {
    if (id && spec.screens.some(s => s.id === id) && id !== screenId) {
      setHistory(h => [...h, screenId]);
      setScreenId(id);
    }
  };

  const onAction = (action: Action) => {
    if (action.type === 'navigate') go(action.screen_id);
    else if (action.type === 'back') {
      if (history.length) { setScreenId(history[history.length - 1]); setHistory(h => h.slice(0, -1)); }
    } else if (action.type === 'mock') {
      if (editMode) return; // edit mode selects components; it does not run the app
      const fallback = resolvePack(undefined, spec.mock_data, spec.meta.category).items[0];
      const result = runtime.getState().run(action.name, fallback ? {id: fallback.id, name: fallback.name, price_sar: fallback.price_sar} : null);
      if (result.message) setToast(result.message);
      if (result.ok) go(action.then_screen_id);
    }
  };

  const ctx: RenderContext = {onAction, editMode, selectedId, onSelect, screenTitles, spec,
    screenTemplate: screen?.template ?? 'generic', runtime};
  const tabBar = showTabs && (
    <nav className={`p-tabs p-tabs-${spec.theme?.nav === 'top_tabs' ? 'top' : 'bottom'}`}>
      {tabs.map(id => (
        <button key={id} type="button" aria-current={id === screen?.id} onClick={() => go(id)}>{screenTitles[id]}</button>
      ))}
    </nav>
  );

  return (
    <div className="p-root" dir={lang === 'ar' ? 'rtl' : 'ltr'} lang={lang} style={themeVars(spec)}>
      <div className="p-notice" role="note">
        <span>{CHROME[lang].banner}</span>
        {bilingual && <button type="button" onClick={() => setLang(l => (l === 'ar' ? 'en' : 'ar'))}>{CHROME[lang].toLang}</button>}
      </div>
      {spec.theme?.nav === 'top_tabs' && tabBar}
      <section className="p-screen" data-screen-id={screen?.id} aria-label={screen?.title ?? screen?.id}>
        {screen?.components?.map(c => <RenderComponent key={c.id} component={c} ctx={ctx} />)}
      </section>
      {spec.theme?.nav !== 'top_tabs' && tabBar}
      {toast && <div className="p-toast" role="status">{toast}</div>}
    </div>
  );
}
