import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sendEmail } from '../../functions/lib/email.js';
import { onRequestPost } from '../../functions/api/session/consent.js';

// Isolated mocks: no requests reach the email provider or a database.
test('email failures and consent validation never log contact values', async () => {
  const entries = [];
  const originalFetch = globalThis.fetch;
  const originals = Object.fromEntries(['log', 'warn', 'error'].map(level => [level, console[level]]));
  for (const level of Object.keys(originals)) console[level] = (...args) => entries.push(args.join(' '));
  const email = 'private.person@example.test';
  const phone = '+1 (202) 555-0199';
  try {
    const opts = { to: email, subject: 'test', html: phone };
    assert.deepEqual(await sendEmail({}, opts), { skipped: true });
    globalThis.fetch = async () => { throw new Error(`${email} ${phone}`); };
    assert.deepEqual(await sendEmail({ RESEND_API_KEY: 'fake' }, opts), { error: 'Email transport failed', status: 0 });
    globalThis.fetch = async () => new Response(`${email} ${phone}`, { status: 422 });
    assert.deepEqual(await sendEmail({ RESEND_API_KEY: 'fake' }, opts), { error: 'Email provider HTTP 422', status: 422 });

    const env = { DB: { prepare: () => ({ bind: () => ({ first: async () => ({ slug: 'test', lawyer_approved: 1 }) }) }) } };
    for (const contact of [{ email: 'xy' }, { phone: '202555' }]) {
      const response = await onRequestPost({ env, request: new Request('https://local.test/api/session/consent', {
        method: 'POST', body: JSON.stringify({ sessionId: 's'.repeat(26), ...contact }),
      }) });
      assert.equal(response.status, 400);
    }
    // Database exceptions may include bound contact parameters.
    const failingEnv = { DB: { prepare: () => { throw new Error(`${email} ${phone}`); } } };
    assert.equal((await onRequestPost({ env: failingEnv, request: new Request('https://local.test', {
      method: 'POST', body: JSON.stringify({ sessionId: 's'.repeat(26), email }),
    }) })).status, 500);
    const output = entries.join('\n');
    for (const value of [email, phone, 'xy', '202555']) assert.ok(!output.includes(value), output);
    assert.match(output, /Resend error 422/);
    assert.match(output, /invalid email/);
    assert.match(output, /invalid phone/);
    assert.match(output, /lookup failed/);
  } finally {
    globalThis.fetch = originalFetch;
    Object.assign(console, originals);
  }
});
