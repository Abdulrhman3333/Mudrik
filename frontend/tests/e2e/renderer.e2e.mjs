// 3.2 done-when: the example spec renders as a clickable app of at least 3 screens (frontend only).
import {BASE, scenario} from './cdp.mjs';

await scenario('renderer', 9341, async (b, expect) => {
  const screen = () => b.evaluate(`document.querySelector('.p-screen')?.dataset.screenId`);
  const visited = new Set();
  const step = async label => { const s = await screen(); visited.add(s); console.log(`  ${label.padEnd(20)} -> ${s}`); };
  await b.goto(BASE + '/preview');
  await b.waitFor(`document.querySelector('.p-screen')`);
  expect(await b.evaluate(`document.querySelector('.p-root').dir`) === 'rtl', 'Arabic spec renders right-to-left');
  expect(await b.evaluate(`document.querySelector('.p-root').style.getPropertyValue('--p-primary')`) === '#416A51', 'theme primary comes from spec.theme');
  expect(await b.evaluate(`document.querySelectorAll('.p-unsupported').length`) === 0, 'no unsupported components');
  const font = await b.evaluate(`getComputedStyle(document.querySelector('.p-root')).fontFamily`);
  expect(/arabic/i.test(font), 'Arabic font is first in the stack: ' + font.slice(0, 60));
  await step('start');
  await b.fill('[data-id=c_login_phone] input', '0551234567');
  await b.click('[data-id=c_login_btn] button'); await step('send code');
  await b.fill('[data-id=c_otp_input] input', '1234');
  await b.click('[data-id=c_otp_btn] button'); await step('verify otp');
  await b.click('[data-id=c_home_grid] .p-card'); await step('tap product');
  await b.click('[data-id=c_prod_bar] .p-back'); await step('back');
  await b.evaluate(`[...document.querySelectorAll('.p-tabs button')][1].click()`); await step('tab 2');
  await b.evaluate(`[...document.querySelectorAll('.p-tabs button')][2].click()`); await step('tab 3');
  expect(visited.size >= 3, `clickable across ${visited.size} screens: ${[...visited].join(', ')}`);
  await b.click('.p-notice button');
  expect(await b.evaluate(`document.querySelector('.p-root').dir`) === 'ltr', 'English toggle switches to left-to-right');
  expect((await b.evaluate(`document.querySelector('.p-notice').textContent`)).includes('Prototype'), 'English banner');
});
