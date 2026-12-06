'use client';
// 3.2: fixed component registry. Draws spec components from whitelisted props only.
// 3.5: input and commerce components read/write the simulated runtime store (browser memory only).
// No eval, generated React, dangerouslySetInnerHTML, external URLs or code execution.
import {useEffect, useState, type CSSProperties, type ReactNode} from 'react';
import {useStore} from 'zustand';
import type {Action, AppSpec, Component, ComponentType, ScreenTemplate} from '../lib/contracts';
import {resolvePack, type MockItem} from '../lib/mockData';
import {cartTotal, type Product, type RuntimeStoreApi} from '../lib/mockRuntime';
import {UI, localName, sar, type Lang} from '../lib/i18n';

export interface RenderContext {
  onAction: (action: Action, componentId: string) => void;
  editMode: boolean;
  selectedId: string | null;
  onSelect: (componentId: string) => void;
  /** Screen titles for navigation tabs (id -> title). */
  screenTitles: Record<string, string>;
  spec: AppSpec;
  screenTemplate: ScreenTemplate;
  runtime: RuntimeStoreApi;
  /** Language of renderer-owned text; spec text is shown as written. */
  lang: Lang;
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
/** 3.4 cosmetic props (same rules as backend/services/patch.py PROP_RULES). They override the
 *  theme tokens for this component only, so every child keeps reading the CSS variables. */
const SPACING = {sm: '4px', md: '12px', lg: '20px'} as const;
const FONT_SIZE = {sm: '.85rem', md: '1rem', lg: '1.2rem'} as const;
function look(p: Props, colorAs: 'primary' | 'text' = 'primary'): CSSProperties {
  const style: Record<string, string> = {};
  const color = str(p, 'color');
  if (/^#[0-9A-Fa-f]{6}$/.test(color)) style[colorAs === 'text' ? 'color' : '--p-primary'] = color;
  const radius = num(p, 'radius', -1);
  if (Number.isInteger(radius) && radius >= 0 && radius <= 32) style['--p-radius'] = `${radius}px`;
  const spacing = str(p, 'spacing');
  if (spacing in SPACING) style['--p-gap'] = SPACING[spacing as keyof typeof SPACING];
  return style as CSSProperties;
}
const fontSize = (p: Props): CSSProperties => {
  const size = str(p, 'size');
  return size in FONT_SIZE ? {fontSize: FONT_SIZE[size as keyof typeof FONT_SIZE]} : {};
};
const toProduct = (item: MockItem): Product => ({id: item.id, name: item.name, name_en: item.name_en, price_sar: item.price_sar});

/** Images are never fetched: `mock:<name>` draws a neutral placeholder labelled with its alt text. */
function MockImage({alt, lang}: {alt: string; lang: Lang}) {
  return <div className="p-image" role="img" aria-label={alt || UI[lang].image}><span>{alt || UI[lang].image}</span></div>;
}

function Stepper({value, min, max, onChange}: {value: number; min: number; max: number; onChange: (v: number) => void}) {
  return (
    <div className="p-stepper">
      <button type="button" aria-label="decrease" onClick={() => onChange(Math.max(min, value - 1))}>−</button>
      <output>{value}</output>
      <button type="button" aria-label="increase" onClick={() => onChange(Math.min(max, value + 1))}>+</button>
    </div>
  );
}

function QuantityControl({ctx, min, max}: {ctx: RenderContext; min: number; max: number}) {
  const qty = useStore(ctx.runtime, s => s.qty);
  const set = useStore(ctx.runtime, s => s.set);
  return <Stepper value={Math.min(max, Math.max(min, qty))} min={min} max={max} onChange={v => set({qty: v})} />;
}

function OptionToggle({ctx, label}: {ctx: RenderContext; label: string}) {
  const on = useStore(ctx.runtime, s => label in s.options);
  const toggle = useStore(ctx.runtime, s => s.toggleOption);
  return (
    <label className="p-toggle">
      <span>{label}</span>
      <input type="checkbox" role="switch" checked={on} onChange={e => toggle(label, e.target.checked)} />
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

function Field({ctx, p}: {ctx: RenderContext; p: Props}) {
  const kind = oneOf(str(p, 'input', 'text'), ['text', 'phone', 'email'] as const, 'text');
  const phone = useStore(ctx.runtime, s => s.phoneInput);
  const set = useStore(ctx.runtime, s => s.set);
  const [local, setLocal] = useState('');
  const bound = kind === 'phone';
  return (
    <label className="p-field" style={look(p)}>
      <span>{str(p, 'label')}</span>
      <input type={kind === 'phone' ? 'tel' : kind} inputMode={bound ? 'tel' : undefined} placeholder={str(p, 'placeholder')}
        dir="auto" autoComplete="off" value={bound ? phone : local}
        onChange={e => (bound ? set({phoneInput: e.target.value.replace(/[^\d+]/g, '').slice(0, 15)}) : setLocal(e.target.value))} />
    </label>
  );
}

function OtpBoxes({ctx, length}: {ctx: RenderContext; length: number}) {
  const code = useStore(ctx.runtime, s => s.otpInput);
  const set = useStore(ctx.runtime, s => s.set);
  return (
    <input className="p-otp" inputMode="numeric" autoComplete="off" maxLength={length} value={code}
      placeholder={'•'.repeat(length)} aria-label="OTP"
      onChange={e => set({otpInput: e.target.value.replace(/\D/g, '').slice(0, length)})} />
  );
}

function Grid({c, ctx, columns}: {c: Component; ctx: RenderContext; columns: number}) {
  // radius/spacing set --p-radius/--p-gap for the cards inside the grid
  const set = useStore(ctx.runtime, s => s.set);
  const pack = resolvePack(str(c.props, 'data'), ctx.spec.mock_data, ctx.spec.meta.category);
  return (
    <div className="p-grid" style={{...look(c.props), gridTemplateColumns: `repeat(${columns}, 1fr)`}}>
      {pack.items.map(item => (
        <button key={item.id} type="button" className="p-card"
          onClick={() => { set({current: toProduct(item), qty: 1, options: {}}); if (c.action) ctx.onAction(c.action, c.id); }}>
          <MockImage alt={localName(item, ctx.lang)} lang={ctx.lang} />
          <strong>{localName(item, ctx.lang)}</strong>
          <span>{sar(item.price_sar, ctx.lang)}</span>
        </button>
      ))}
    </div>
  );
}

function Cart({ctx}: {ctx: RenderContext}) {
  const cart = useStore(ctx.runtime, s => s.cart);
  const setLineQty = useStore(ctx.runtime, s => s.setLineQty);
  const t = UI[ctx.lang];
  if (!cart.length) return <div className="p-cart"><span>{t.cartEmpty}</span></div>;
  return (
    <div className="p-cart">
      {cart.map(line => (
        <div key={line.key} className="p-cart-line">
          <div><strong>{localName(line, ctx.lang)}</strong>{line.options.length > 0 && <small> · {line.options.join(ctx.lang === 'en' ? ', ' : '، ')}</small>}</div>
          <Stepper value={line.qty} min={0} max={20} onChange={v => setLineQty(line.key, v)} />
          <span>{sar(line.unit_sar * line.qty, ctx.lang)}</span>
        </div>
      ))}
      <div className="p-cart-total"><span>{t.total}</span><strong>{sar(cartTotal(cart), ctx.lang)}</strong></div>
    </div>
  );
}

function Payment({ctx, methods}: {ctx: RenderContext; methods: string[]}) {
  const total = useStore(ctx.runtime, s => cartTotal(s.cart));
  const t = UI[ctx.lang];
  return (
    <div className="p-sheet">
      <strong>{t.payTitle}</strong>
      <span>{(methods.length ? methods : ['mada']).join(' · ')}</span>
      <span>{t.amount}: {sar(total, ctx.lang)}</span>
      <small>{t.payNote}</small>
    </div>
  );
}

function Timeline({ctx, steps}: {ctx: RenderContext; steps: string[]}) {
  const order = useStore(ctx.runtime, s => s.orders[0]);
  const tick = useStore(ctx.runtime, s => s.tickOrder);
  const status = order?.status ?? -1;
  useEffect(() => {
    if (!order || status >= steps.length - 1 || ctx.editMode) return;
    const timer = setTimeout(() => tick(steps.length), 4000); // status advances on a timer
    return () => clearTimeout(timer);
  }, [order, status, steps.length, tick, ctx.editMode]);
  return (
    <div>
      {order && <p className="p-order-id">{UI[ctx.lang].demoOrder} <bdi>{order.id}</bdi> · <bdi>{sar(order.total_sar, ctx.lang)}</bdi></p>}
      <ol className="p-timeline">
        {steps.map((s, i) => <li key={i} data-done={i <= status} aria-current={i === status ? 'step' : undefined}>{s}</li>)}
      </ol>
      {/* Static, local, simulated map: no map service, no location data. */}
      <figure className="p-map">
        <img src="/mock/static-map.svg" alt={UI[ctx.lang].map} width={320} height={180} />
        <figcaption>{UI[ctx.lang].map}</figcaption>
      </figure>
    </div>
  );
}

function Empty({ctx, label}: {ctx: RenderContext; label: string}) {
  const orders = useStore(ctx.runtime, s => s.orders);
  if (ctx.screenTemplate === 'orders_list' && orders.length) {
    return (
      <div className="p-orders">
        {orders.map(o => (
          <div key={o.id} className="p-listitem"><strong><bdi>{o.id}</bdi></strong><span><bdi>{sar(o.total_sar, ctx.lang)}</bdi> · {UI[ctx.lang].demo}</span></div>
        ))}
      </div>
    );
  }
  return <div className="p-empty">{label}</div>;
}

function body(c: Component, ctx: RenderContext): ReactNode {
  const p = c.props;
  const act = () => { if (c.action) ctx.onAction(c.action, c.id); };
  switch (c.type) {
    case 'AppBar':
      return (
        <header className="p-appbar">
          {bool(p, 'back') && <button type="button" className="p-back" aria-label={UI[ctx.lang].back} onClick={() => ctx.onAction({type: 'back'}, c.id)}>‹</button>}
          <h2>{str(p, 'label')}</h2>
        </header>
      );
    case 'BottomTabs':
    case 'TabBar': {
      const items = strList(p, 'items');
      return <Tabs items={items.length ? items : Object.values(ctx.screenTitles).slice(0, 5)} />;
    }
    case 'Banner':
      return <div className="p-banner" style={{...look(p), ...fontSize(p)}}>{str(p, 'label')}</div>;
    case 'Text':
      return <p className="p-text" style={{...look(p, 'text'), ...fontSize(p)}}>{str(p, 'text')}</p>;
    case 'Image':
      return <div style={look(p)}><MockImage alt={str(p, 'alt')} lang={ctx.lang} /></div>;
    case 'ProductGrid':
      return <Grid c={c} ctx={ctx} columns={Math.min(3, Math.max(1, num(p, 'columns', 2)))} />;
    case 'ProductCard': {
      const product: Product = {id: c.id, name: str(p, 'title', UI[ctx.lang].item), price_sar: Math.max(0, num(p, 'price_sar', 0))};
      return (
        <button type="button" className="p-card"
          onClick={() => { ctx.runtime.getState().set({current: product, qty: 1, options: {}}); act(); }}>
          <MockImage alt={product.name} lang={ctx.lang} />
          <strong>{product.name}</strong>
          {str(p, 'subtitle') && <span>{str(p, 'subtitle')}</span>}
          {num(p, 'price_sar', -1) >= 0 && <span>{sar(product.price_sar, ctx.lang)}</span>}
        </button>
      );
    }
    case 'ListItem':
      return (
        <button type="button" className="p-listitem" onClick={act} disabled={!c.action}
          style={str(p, 'spacing') in SPACING ? {padding: SPACING[str(p, 'spacing') as keyof typeof SPACING]} : undefined}>
          <strong>{str(p, 'title')}</strong>
          {str(p, 'subtitle') && <span>{str(p, 'subtitle')}</span>}
        </button>
      );
    case 'EmptyState':
      return <Empty ctx={ctx} label={str(p, 'label', UI[ctx.lang].empty)} />;
    case 'PrimaryButton': {
      const size = oneOf(str(p, 'size', 'md'), ['sm', 'md', 'lg'] as const, 'md');
      return <button type="button" className={`p-button p-button-${size}`} style={look(p)} onClick={act}>{str(p, 'label')}</button>;
    }
    case 'TextField':
      return <Field ctx={ctx} p={p} />;
    case 'OTPInput':
      return <OtpBoxes ctx={ctx} length={Math.min(8, Math.max(4, num(p, 'length', 4)))} />;
    case 'SearchBar':
      return <input className="p-search" style={look(p)} type="search" placeholder={str(p, 'placeholder', UI[ctx.lang].search)} dir="auto" />;
    case 'Toggle':
      return <OptionToggle ctx={ctx} label={str(p, 'label')} />;
    case 'QuantityStepper': {
      const min = Math.max(1, num(p, 'min', 1));
      return <QuantityControl ctx={ctx} min={min} max={Math.max(min, num(p, 'max', 10))} />;
    }
    case 'CartSummary':
      return <Cart ctx={ctx} />;
    case 'PaymentSheet':
      return <Payment ctx={ctx} methods={strList(p, 'methods')} />;
    case 'OrderStatusTimeline': {
      const steps = strList(p, 'steps');
      return <Timeline ctx={ctx} steps={steps.length ? steps : [...UI[ctx.lang].steps]} />;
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
