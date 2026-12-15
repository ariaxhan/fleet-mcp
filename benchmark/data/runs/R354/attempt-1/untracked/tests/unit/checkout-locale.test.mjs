import assert from 'node:assert/strict';
import { test } from 'node:test';
import { onRequestPost } from '../../functions/api/stripe/checkout.js';
import { normalizeCheckoutLang } from '../../functions/lib/checkout-locale.js';
import { linkDelivery, purchaseWelcome } from '../../functions/lib/email-templates.js';

test('checkout preserves supported locales for every purchase type', async () => {
  const originalFetch = globalThis.fetch;
  let params;
  globalThis.fetch = async (_url, init) => {
    params = new URLSearchParams(init.body);
    return Response.json({ url: 'https://checkout.example/session' });
  };
  try {
    for (const [type, plan, cancelPath] of [
      ['event', 'starter', 'events/order'],
      ['venue', 'light', 'restaurants/order'],
      ['clubs', 'clubs', 'clubs'],
    ]) {
      for (const lang of ['en', 'ko', 'es', 'fr', 'toString', null]) {
        const request = new Request('https://example.test/api/stripe/checkout', {
          method: 'POST',
          body: JSON.stringify({ type, plan, billing: 'monthly', name: 'Fiesta', lang }),
        });
        const response = await onRequestPost({ request, env: {
          STRIPE_SECRET_KEY: 'test-only', STRIPE_WEBHOOK_SECRET: 'test-only',
        } });
        assert.equal(response.status, 200);
        const expectedLang = lang === 'ko' || lang === 'es' ? lang : 'en';
        const prefix = expectedLang === 'en' ? '' : `/${expectedLang}`;
        assert.equal(params.get('success_url'), `https://example.test${prefix}/order/success?session_id={CHECKOUT_SESSION_ID}`);
        assert.equal(params.get('cancel_url'), `https://example.test${prefix}/${cancelPath}/`);
        assert.equal(params.get('metadata[lang]'), lang ? expectedLang : null);
        assert.equal(normalizeCheckoutLang(lang), expectedLang);
      }
    }
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('Spanish buyer and photo delivery emails render Spanish copy', () => {
  const welcome = purchaseWelcome({
    lang: normalizeCheckoutLang('es'), boothName: 'Fiesta',
    url: 'https://example.test/v/fiesta/', slug: 'fiesta',
    origin: 'https://example.test', galleryHrs: 48,
  });
  assert.match(welcome.subject, /Tu cabina de fotos/);
  assert.match(welcome.html, /<html lang="es"/);
  assert.match(welcome.html, /Abrir mi cabina de fotos/);
  const delivery = linkDelivery({ lang: 'es', eventName: '<Fiesta>', url: 'https://example.test/r/photo' });
  assert.match(delivery.subject, /Tus fotos de/);
  assert.match(delivery.html, /<html lang="es"/);
  assert.match(delivery.html, /Descargar fotos/);
  assert.match(delivery.html, /48 horas/);
  assert.match(delivery.html, /&lt;Fiesta&gt;/);
});
