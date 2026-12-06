// 3.3 UI path with NO LLM provider: explicit not_configured, no invented prototype.
// This is not the live 3.3 acceptance (that is scripts/chat_to_spec_gold.py with a real key).
import {BASE, scenario, sleep} from './cdp.mjs';

await scenario('chat without a provider', 9345, async (b, expect) => {
  await b.goto(BASE + '/');
  await b.clickText('button', 'Start from chat'); await sleep(500);
  await b.fill('.panel form input', 'ابي تطبيق لكوفي يطلبون ويستلمون من الفرع');
  await b.clickText('.panel form button', 'Send'); await sleep(800);
  const status = await b.evaluate(`document.querySelector('[role=status]').textContent`);
  expect(status.includes('not_configured'), 'explicit not_configured: ' + status.slice(0, 100));
  expect(!(await b.evaluate(`!!document.querySelector('.edit-panel')`)), 'no prototype is shown');
});
