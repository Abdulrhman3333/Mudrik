'use client';
// 3.2: fixed component registry. Draws spec components from whitelisted props only.
// 3.5: input and commerce components read/write the simulated runtime store (browser memory only).
// No eval, generated React, dangerouslySetInnerHTML, external URLs or code execution.
import {useEffect, useState, type ReactNode} from 'react';
import {useStore} from 'zustand';
import type {Action, AppSpec, Component, ComponentType, ScreenTemplate} from '../lib/contracts';
import {resolvePack, type MockItem} from '../lib/mockData';
import {cartTotal, type Product, type RuntimeStoreApi} from '../lib/mockRuntime';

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
const sar = (n: number) => `${n} ريال`;
const toProduct = (item: MockItem): Product => ({id: item.id, name: item.name, price_sar: item.price_sar});

/** Images are never fetched: `mock:<name>` draws a neutral placeholder labelled with its alt text. */
function MockImage({alt}: {alt: string}) {
  return <div className="p-image" role="img" aria-label={alt}><span>{alt || 'صورة تجريبية'}</span></div>;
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
    <label className="p-field">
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
  const set = useStore(ctx.runtime, s => s.set);
  const pack = resolvePack(str(c.props, 'data'), ctx.spec.mock_data, ctx.spec.meta.category);
  return (
    <div className="p-grid" style={{gridTemplateColumns: `repeat(${columns}, 1fr)`}}>
      {pack.items.map(item => (
        <button key={item.id} type="button" className="p-card"
          onClick={() => { set({current: toProduct(item), qty: 1, options: {}}); if (c.action) ctx.onAction(c.action, c.id); }}>
          <MockImage alt={item.name} />
          <strong>{item.name}</strong>
          <span>{sar(item.price_sar)}</span>
        </button>
      ))}
    </div>
  );
}

function Cart({ctx}: {ctx: RenderContext}) {
  const cart = useStore(ctx.runtime, s => s.cart);
  const setLineQty = useStore(ctx.runtime, s => s.setLineQty);
  if (!cart.length) return <div className="p-cart"><span>السلة فارغة</span></div>;
  return (
    <div className="p-cart">
      {cart.map(line => (
        <div key={line.key} className="p-cart-line">
          <div><strong>{line.name}</strong>{line.options.length > 0 && <small> · {line.options.join('، ')}</small>}</div>
          <Stepper value={line.qty} min={0} max={20} onChange={v => setLineQty(line.key, v)} />
          <span>{sar(line.unit_sar * line.qty)}</span>
        </div>
      ))}
      <div className="p-cart-total"><span>الإجمالي</span><strong>{sar(cartTotal(cart))}</strong></div>
    </div>
  );
}

function Payment({ctx, methods}: {ctx: RenderContext; methods: string[]}) {
  const total = useStore(ctx.runtime, s => cartTotal(s.cart));
  return (
    <div className="p-sheet">
      <strong>الدفع — تجريبي فقط</strong>
      <span>{(methods.length ? methods : ['mada']).join(' · ')}</span>
      <span>المبلغ: {sar(total)}</span>
      <small>لا يتم جمع أي بيانات دفع حقيقية. الدفع ينجح دائماً في النموذج.</small>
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
      {order && <p className="p-order-id">طلب تجريبي {order.id} · {sar(order.total_sar)}</p>}
      <ol className="p-timeline">
        {steps.map((s, i) => <li key={i} data-done={i <= status} aria-current={i === status ? 'step' : undefined}>{s}</li>)}
      </ol>
      <div className="p-map" role="img" aria-label="خريطة ثابتة (محاكاة)">خريطة ثابتة (محاكاة)</div>
    </div>
  );
}

function Empty({ctx, label}: {ctx: RenderContext; label: string}) {
  const orders = useStore(ctx.runtime, s => s.orders);
  if (ctx.screenTemplate === 'orders_list' && orders.length) {
    return (
      <div className="p-orders">
        {orders.map(o => (
          <div key={o.id} className="p-listitem"><strong>{o.id}</strong><span>{sar(o.total_sar)} · تجريبي</span></div>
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
    case 'ProductGrid':
      return <Grid c={c} ctx={ctx} columns={Math.min(3, Math.max(1, num(p, 'columns', 2)))} />;
    case 'ProductCard': {
      const product: Product = {id: c.id, name: str(p, 'title', 'عنصر تجريبي'), price_sar: Math.max(0, num(p, 'price_sar', 0))};
      return (
        <button type="button" className="p-card"
          onClick={() => { ctx.runtime.getState().set({current: product, qty: 1, options: {}}); act(); }}>
          <MockImage alt={product.name} />
          <strong>{product.name}</strong>
          {str(p, 'subtitle') && <span>{str(p, 'subtitle')}</span>}
        </button>
      );
    }
    case 'ListItem':
      return (
        <button type="button" className="p-listitem" onClick={act} disabled={!c.action}>
          <strong>{str(p, 'title')}</strong>
          {str(p, 'subtitle') && <span>{str(p, 'subtitle')}</span>}
        </button>
      );
    case 'EmptyState':
      return <Empty ctx={ctx} label={str(p, 'label', 'لا يوجد شيء هنا')} />;
    case 'PrimaryButton': {
      const size = oneOf(str(p, 'size', 'md'), ['sm', 'md', 'lg'] as const, 'md');
      return <button type="button" className={`p-button p-button-${size}`} onClick={act}>{str(p, 'label')}</button>;
    }
    case 'TextField':
      return <Field ctx={ctx} p={p} />;
    case 'OTPInput':
      return <OtpBoxes ctx={ctx} length={Math.min(8, Math.max(4, num(p, 'length', 4)))} />;
    case 'SearchBar':
      return <input className="p-search" type="search" placeholder={str(p, 'placeholder', 'بحث')} dir="auto" />;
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
      return <Timeline ctx={ctx} steps={steps.length ? steps : ['استلمنا طلبك', 'يتم التحضير', 'جاهز']} />;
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
