import test from 'node:test';
import assert from 'node:assert/strict';
import { createLogger } from '../../functions/lib/log.js';
import { sendEmail } from '../../functions/lib/email.js';
import { onRequestPost as consent } from '../../functions/api/session/consent.js';

async function capture(fn) {
  const lines = [];
  const originals = {};
  for (const method of ['log', 'warn', 'error']) {
    originals[method] = console[method];
    console[method] = (...args) => lines.push(args.join(' '));
  }
  try { await fn(lines); } finally { Object.assign(console, originals); }
}

const email = 'privacy-canary@example.test';
const phone = '+1 (415) 555-0199';

test('structured logs redact contacts in messages, nested context, and errors', async () => {
  await capture(async (lines) => {
    const log = createLogger('privacy', { rid: 'ray-test' }).child({ customer_email: email });
    const circular = {}; circular.self = circular;
    log.error(`failed for ${email} ${phone}`, {
      emailErrors: 2, phone: 4155550199, nested: { recipient: 'invalid-address', detail: `${email} 4155550199` },
      reason: new Error(`${email} ${phone}`), circular,
    });
    const record = JSON.parse(lines[0]);
    assert.equal(record.rid, 'ray-test');
    assert.equal(record.emailErrors, 2);
    assert.equal(record.customer_email, '[redacted]');
    assert.equal(record.phone, '[redacted]');
    assert.equal(record.circular.self, '[circular]');
    assert.ok(!lines[0].includes(email));
    assert.ok(!lines[0].includes('415'));
    assert.ok(!lines[0].includes('invalid-address'));
  });
});

test('email skip and provider failure logs exclude recipient and provider body', async () => {
  await capture(async (lines) => {
    const opts = { to: email, subject: 'test', html: '<p>test</p>' };
    assert.deepEqual(await sendEmail({}, opts), { skipped: true });
    const originalFetch = globalThis.fetch;
    try {
      globalThis.fetch = async () => new Response(`${email} ${phone}`, { status: 422 });
      assert.equal((await sendEmail({ RESEND_API_KEY: 'test' }, opts)).status, 422);
      globalThis.fetch = async () => { throw new Error(`${email} ${phone}`); };
      assert.equal((await sendEmail({ RESEND_API_KEY: 'test' }, opts)).status, 0);
    } finally { globalThis.fetch = originalFetch; }
    assert.ok(!lines.join('\n').includes(email));
    assert.ok(!lines.join('\n').includes(phone));
  });
});

test('consent validation and database failures do not echo contact input', async () => {
  await capture(async (lines) => {
    const env = { DB: { prepare(sql) {
      return { bind() { return this; }, async first() {
        return sql.includes('consent_versions') ? { lawyer_approved: 1 } : { slug: 'test' };
      } };
    } } };
    const request = (body) => new Request('https://example.test/api/session/consent', {
      method: 'POST', body: JSON.stringify({ sessionId: '0'.repeat(26), ...body }),
    });
    assert.equal((await consent({ env, request: request({ email: 'xy' }) })).status, 400);
    assert.equal((await consent({ env, request: request({ phone: '123' }) })).status, 400);
    env.DB.prepare = () => { throw new Error(`${email} ${phone}`); };
    assert.equal((await consent({ env, request: request({ email }) })).status, 500);
    const output = lines.join('\n');
    for (const value of [email, phone, 'xy', '123']) assert.ok(!output.includes(value));
  });
});
