'use client';
// 3.2: fixed component registry. Draws spec components from whitelisted props only.
// No eval, generated React, dangerouslySetInnerHTML, external URLs or code execution.
import {useState, type ReactNode} from 'react';
import type {Action, Component, ComponentType} from '../lib/contracts';

export interface RenderContext {
  onAction: (action: Action, componentId: string) => void;
  editMode: boolean;
  selectedId: string | null;
  onSelect: (componentId: string) => void;
  /** Screen titles for navigation tabs (id -> title). */
  screenTitles: Record<string, string>;
}

// ---- safe prop readers (anything else in props is ignored) --------------
type Props = Record<string, unknown> | undefined;
const str = (p: Props, k: string, d = ''): string => (typeof p?.[k] === 'string' ? (p[k] as string) : d);
const num = (p: Props, k: string, d: number): number =>
  typeof p?.[k] === 'number' && Number.isFinite(p[k] as number) ? (p[k] as number) : d;
const bool = (p: Props, k: string): boolean => p?.[k] === true;
const strList = (p: Props, k: string): string[] =>
  Array.isArray(p?.[k]) ? (p[k] as unknown[]).filter((v): v is string => typeof v === 'string').slice(0, 12) : [];
const oneOf = <T extends string>(value: string, allowed: readonly T[], d: T): T =>
  (allowed as readonly string[]).includes(value) ? (value as T) : d;

/** Images are never fetched: `mock:<name>` draws a neutral placeholder labelled with its alt text. */
function MockImage({alt}: {alt: string}) {
  return <div className="p-image" role="img" aria-label={alt}><span>{alt || 'صورة تجريبية'}</span></div>;
}

function Stepper({min, max}: {min: number; max: number}) {
  const [value, setValue] = useState(min);
  return (
    <div className="p-stepper">
      <button type="button" aria-label="decrease" onClick={() => setValue(v => Math.max(min, v - 1))}>−</button>
      <output>{value}</output>
      <button type="button" aria-label="increase" onClick={() => setValue(v => Math.min(max, v + 1))}>+</button>
    </div>
  );
}

function ToggleRow({label}: {label: string}) {
  const [on, setOn] = useState(false);
  return (
    <label className="p-toggle">
      <span>{label}</span>
      <input type="checkbox" role="switch" checked={on} onChange={e => setOn(e.target.checked)} />
    </label>
  );
}

function Tabs({items}: {items: string[]}) {
  const [active, setActive] = useState(0);
  return (
    <div className="p-tabbar" role="tablist">
      {items.map((item, i) => (
        <button key={i} type="button" role="tab" aria-selected={i === active} onClick={() => setActive(i)}>{item}</button>
      ))}
    </div>
  );
}

function OtpBoxes({length}: {length: number}) {
  const [code, setCode] = useState('');
  return (
    <input className="p-otp" inputMode="numeric" autoComplete="one-time-code" maxLength={length}
      value={code} placeholder={'•'.repeat(length)} aria-label="OTP"
      onChange={e => setCode(e.target.value.replace(/\D/g, '').slice(0, length))} />
  );
}

function body(c: Component, ctx: RenderContext): ReactNode {
  const p = c.props;
  const act = () => { if (c.action) ctx.onAction(c.action, c.id); };
  switch (c.type) {
    case 'AppBar':
      return (
        <header className="p-appbar">
          {bool(p, 'back') && <button type="button" className="p-back" aria-label="رجوع" onClick={() => ctx.onAction({type: 'back'}, c.id)}>‹</button>}
          <h2>{str(p, 'label')}</h2>
        </header>
      );
    case 'BottomTabs':
    case 'TabBar': {
      const items = strList(p, 'items');
      return <Tabs items={items.length ? items : Object.values(ctx.screenTitles).slice(0, 5)} />;
    }
    case 'Banner':
      return <div className="p-banner">{str(p, 'label')}</div>;
    case 'Text':
      return <p className="p-text">{str(p, 'text')}</p>;
    case 'Image':
      return <MockImage alt={str(p, 'alt')} />;
    case 'ProductGrid': {
      const columns = Math.min(3, Math.max(1, num(p, 'columns', 2)));
      return (
        <div className="p-grid" style={{gridTemplateColumns: `repeat(${columns}, 1fr)`}}>
          {Array.from({length: columns * 2}, (_, i) => (
            <button key={i} type="button" className="p-card" onClick={act}>
              <MockImage alt={`عنصر ${i + 1}`} />
              <strong>عنصر تجريبي {i + 1}</strong>
            </button>
          ))}
        </div>
      );
    }
    case 'ProductCard':
      return (
        <button type="button" className="p-card" onClick={act}>
          <MockImage alt={str(p, 'title')} />
          <strong>{str(p, 'title', 'عنصر تجريبي')}</strong>
          {str(p, 'subtitle') && <span>{str(p, 'subtitle')}</span>}
        </button>
      );
    case 'ListItem':
      return (
        <button type="button" className="p-listitem" onClick={act} disabled={!c.action}>
          <strong>{str(p, 'title')}</strong>
          {str(p, 'subtitle') && <span>{str(p, 'subtitle')}</span>}
        </button>
      );
    case 'EmptyState':
      return <div className="p-empty">{str(p, 'label', 'لا يوجد شيء هنا')}</div>;
    case 'PrimaryButton': {
      const size = oneOf(str(p, 'size', 'md'), ['sm', 'md', 'lg'] as const, 'md');
      return <button type="button" className={`p-button p-button-${size}`} onClick={act}>{str(p, 'label')}</button>;
    }
    case 'TextField': {
      const kind = oneOf(str(p, 'input', 'text'), ['text', 'phone', 'email'] as const, 'text');
      return (
        <label className="p-field">
          <span>{str(p, 'label')}</span>
          <input type={kind === 'phone' ? 'tel' : kind} placeholder={str(p, 'placeholder')} dir="auto" />
        </label>
      );
    }
    case 'OTPInput':
      return <OtpBoxes length={Math.min(8, Math.max(4, num(p, 'length', 4)))} />;
    case 'SearchBar':
      return <input className="p-search" type="search" placeholder={str(p, 'placeholder', 'بحث')} dir="auto" />;
    case 'Toggle':
      return <ToggleRow label={str(p, 'label')} />;
    case 'QuantityStepper': {
      const min = Math.max(0, num(p, 'min', 1));
      return <Stepper min={min} max={Math.max(min, num(p, 'max', 10))} />;
    }
    case 'CartSummary':
      return <div className="p-cart"><span>السلة فارغة (محاكاة)</span></div>;
    case 'PaymentSheet': {
      const methods = strList(p, 'methods');
      return (
        <div className="p-sheet">
          <strong>الدفع — تجريبي فقط</strong>
          <span>{(methods.length ? methods : ['mada']).join(' · ')}</span>
          <small>لا يتم جمع أي بيانات دفع حقيقية.</small>
        </div>
      );
    }
    case 'OrderStatusTimeline': {
      const steps = strList(p, 'steps');
      return (
        <ol className="p-timeline">
          {steps.map((s, i) => <li key={i} data-done={i === 0}>{s}</li>)}
        </ol>
      );
    }
    default: {
      const unknown: never = c.type;
      return <div className="p-unsupported">Unsupported component: {String(unknown)}</div>;
    }
  }
}

export const SUPPORTED_TYPES: readonly ComponentType[] = [
  'AppBar', 'BottomTabs', 'TabBar', 'Banner', 'Text', 'Image', 'ProductGrid', 'ProductCard', 'ListItem',
  'EmptyState', 'PrimaryButton', 'TextField', 'OTPInput', 'SearchBar', 'Toggle', 'QuantityStepper',
  'CartSummary', 'PaymentSheet', 'OrderStatusTimeline',
];

export function RenderComponent({component, ctx}: {component: Component; ctx: RenderContext}) {
  const selected = ctx.selectedId === component.id;
  return (
    <div
      data-id={component.id}
      data-type={component.type}
      className={`p-node${ctx.editMode ? ' is-editable' : ''}${selected ? ' is-selected' : ''}`}
      onClickCapture={ctx.editMode ? e => { e.preventDefault(); e.stopPropagation(); ctx.onSelect(component.id); } : undefined}
    >
      {body(component, ctx)}
    </div>
  );
}
