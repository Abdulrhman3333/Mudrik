// 3.4: select-to-edit in the workspace -> versioned edit -> re-render < 3 s -> Undo / restore.
// Needs the backend (E2E_API_URL) and the frontend; no LLM provider is configured for this test.
import {BASE, scenario, sleep} from './cdp.mjs';

await scenario('edit, version label, undo', 9344, async (b, expect) => {
  const frame = `document.querySelector('iframe.phone').contentDocument`;
  const btn = `${frame}.querySelector('[data-id=c_login_btn] button')`;
  const status = () => b.evaluate(`document.querySelector('[role=status]').textContent`);
  const versions = () => b.evaluate(`[...document.querySelectorAll('.edit-versions li span')].map(s => s.textContent)`);
  const version = async n => (await versions()).find(v => v.startsWith(`v${n} ·`)) ?? `v${n} missing`;
  const prop = key => `[...document.querySelectorAll('.edit-props label')].find(l => l.firstChild.textContent === ${JSON.stringify(key)})`;
  const setProp = (key, value) => b.evaluate(`(() => { const el = ${prop(key)}.querySelector('input,select');
    const proto = el instanceof HTMLSelectElement ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, ${JSON.stringify(value)});
    el.dispatchEvent(new Event(el instanceof HTMLSelectElement ? 'change' : 'input', {bubbles: true})); })()`).then(() => sleep(200));
  const apply = async waitExpr => { const t0 = Date.now(); await b.clickText('.edit-props button', 'Apply edit'); await b.waitFor(waitExpr); return Date.now() - t0; };

  await b.goto(BASE + '/');
  await b.clickText('button', 'Create fixture session');
  await b.waitFor(`${frame}?.querySelector('[data-id=c_login_btn]')`);
  await b.evaluate(`document.querySelector('.edit-toggle input').click()`); await sleep(300);
  expect(await b.evaluate(`!!${frame}.querySelector('.p-node.is-editable')`), 'edit mode outlines components');
  expect(await b.evaluate(`getComputedStyle(document.querySelector('[role=status]')).unicodeBidi`) === 'plaintext', 'platform status text resolves its own direction (bidi)');
  await b.evaluate(`${btn}.click()`); await sleep(300);
  expect(await b.evaluate(`${frame}.querySelector('.p-screen').dataset.screenId`) === 's_login', 'tap in edit mode selects, does not navigate');
  expect(await b.evaluate(`document.querySelector('.edit-selected code')?.textContent`) === 'c_login_btn', 'panel shows the selected component');

  // cosmetic only: colour + corner radius
  await setProp('color', '#7A4E2D');
  await setProp('radius', '24');
  let ms = await apply(`getComputedStyle(${btn}).backgroundColor === 'rgb(122, 78, 45)'`);
  expect(ms < 3000, `colour edit re-rendered in ${ms} ms (< 3 s)`);
  expect(await b.evaluate(`getComputedStyle(${btn}).borderTopLeftRadius`) === '24px', 'corner radius applied');
  expect((await version(2)).startsWith('v2 · cosmetic'), 'history records it as cosmetic: ' + await version(2));

  // text: content
  await setProp('label', 'أرسل');
  ms = await apply(`${btn}.textContent === 'أرسل'`);
  expect(ms < 3000, `text edit re-rendered in ${ms} ms`);
  expect((await version(3)).startsWith('v3 · content'), 'text edit recorded as content: ' + await version(3));

  // natural language without a provider: explicit, nothing changes
  await b.fill('.edit-panel > form input', 'خل الزر أكبر');
  await b.clickText('.edit-panel > form button', 'Send'); await sleep(600);
  expect((await status()).includes('not_configured'), 'NL edit without a provider is explicit');
  expect((await versions()).length === 3, 'and adds no version');

  await b.clickText('.edit-versions button', 'Undo');
  await b.waitFor(`${btn}.textContent === 'أرسل الرمز'`);
  expect(await b.evaluate(`getComputedStyle(${btn}).backgroundColor`) === 'rgb(122, 78, 45)', 'Undo goes back one step (colour kept, text restored)');
  await b.evaluate(`[...document.querySelectorAll('.edit-versions li')].find(li => li.textContent.startsWith('v1')).querySelector('button').click()`);
  await b.waitFor(`getComputedStyle(${btn}).backgroundColor === 'rgb(65, 106, 81)'`);
  const list = await versions();
  expect(list.length === 5 && (await version(5)).startsWith('v5 · restore'), 'restore v1 as v5; history is append-only: ' + list.join(' | '));
});
