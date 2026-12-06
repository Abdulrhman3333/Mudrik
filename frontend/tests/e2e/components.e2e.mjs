// 3.2: every component type renders and responds, including ProductCard, BottomTabs and TabBar
// (not in the example spec) and the 3.4 cosmetic props. Frontend only: the spec is sent to
// /preview through the same postMessage bridge the workspace uses.
import {readFileSync} from 'node:fs';
import {BASE, scenario, sleep} from './cdp.mjs';

const SPEC = JSON.parse(readFileSync(new URL('./all_components.spec.json', import.meta.url), 'utf8'));
const TYPES = ['AppBar', 'BottomTabs', 'TabBar', 'Banner', 'Text', 'Image', 'ProductGrid', 'ProductCard', 'ListItem',
  'EmptyState', 'PrimaryButton', 'TextField', 'OTPInput', 'SearchBar', 'Toggle', 'QuantityStepper',
  'CartSummary', 'PaymentSheet', 'OrderStatusTimeline'];

await scenario('all 19 component types', 9346, async (b, expect) => {
  const show = async screenId => {
    await b.goto(BASE + '/preview');
    await b.waitFor(`document.querySelector('.p-screen')`);
    // The preview keeps its current screen across spec updates (so edits do not jump screens) and only
    // falls back to initial_screen_id when that screen is gone; the page opens on s_login, so drop it.
    const screens = SPEC.screens.filter(s => s.id === screenId || s.id !== 's_login');
    const spec = {...SPEC, screens, navigation: {...SPEC.navigation, initial_screen_id: screenId}};
    await b.evaluate(`window.postMessage({type: 'mudrik:spec', spec: ${JSON.stringify(spec)}, editMode: false, selectedId: null}, location.origin)`);
    await b.waitFor(`document.querySelector('.p-screen')?.dataset.screenId === ${JSON.stringify(screenId)}`);
  };
  const seen = new Set();
  for (const screen of SPEC.screens) {
    await show(screen.id);
    for (const c of screen.components) {
      const ok = await b.evaluate(`(() => { const n = document.querySelector('[data-id=${c.id}]');
        return !!n && n.children.length > 0 && !n.querySelector('.p-unsupported'); })()`);
      if (!ok) throw new Error(`${c.type} ${c.id} did not render`);
      seen.add(c.type);
    }
  }
  expect(TYPES.every(t => seen.has(t)), `rendered ${seen.size}/19 types`);

  await show('s_gallery');
  const g = id => `document.querySelector('[data-id=${id}]')`;
  // BottomTabs / TabBar: items render and a tap selects that tab
  expect(await b.evaluate(`[...${g('g_tabs')}.querySelectorAll('[role=tab]')].map(t => t.textContent).join('|')`) === 'الرئيسية|طلباتي|حسابي', 'BottomTabs shows its items');
  await b.evaluate(`${g('g_tabs')}.querySelectorAll('[role=tab]')[2].click()`); await sleep(150);
  expect(await b.evaluate(`${g('g_tabs')}.querySelectorAll('[role=tab]')[2].getAttribute('aria-selected')`) === 'true', 'BottomTabs: tap selects a tab');
  await b.evaluate(`${g('g_tabbar')}.querySelectorAll('[role=tab]')[1].click()`); await sleep(150);
  expect(await b.evaluate(`${g('g_tabbar')}.querySelectorAll('[role=tab]')[1].getAttribute('aria-selected')`) === 'true', 'TabBar: tap selects a tab');
  // cosmetic props
  expect(await b.evaluate(`getComputedStyle(${g('g_banner')}.querySelector('.p-banner')).backgroundColor`) === 'rgb(122, 78, 45)', 'Banner color');
  expect(await b.evaluate(`getComputedStyle(${g('g_banner')}.querySelector('.p-banner')).borderTopLeftRadius`) === '0px', 'Banner radius 0');
  expect(await b.evaluate(`getComputedStyle(${g('g_text')}.querySelector('.p-text')).color`) === 'rgb(91, 102, 96)', 'Text color');
  expect(await b.evaluate(`getComputedStyle(${g('g_grid')}.querySelector('.p-grid')).rowGap`) === '20px', 'ProductGrid spacing lg');
  expect(await b.evaluate(`getComputedStyle(${g('g_grid')}.querySelector('.p-card')).borderTopLeftRadius`) === '20px', 'ProductGrid card radius');
  // ProductCard: shows title, subtitle, price; tap opens the product and adds that item
  const card = await b.evaluate(`${g('g_card')}.innerText`);
  expect(card.includes('موكا') && card.includes('19'), 'ProductCard shows title and price: ' + card.replace(/\s+/g, ' '));
  await b.evaluate(`${g('g_card')}.querySelector('.p-card').click()`); await sleep(200);
  expect(await b.evaluate(`document.querySelector('.p-screen').dataset.screenId`) === 's_product', 'ProductCard navigates');
  await b.evaluate(`document.querySelector('[data-id=c_prod_add] button').click()`); await sleep(200);
  const cart = await b.evaluate(`document.querySelector('[data-id=c_cart_summary]').innerText`);
  expect(cart.includes('موكا') && cart.includes('19'), 'the tapped ProductCard item is what lands in the cart');
});
