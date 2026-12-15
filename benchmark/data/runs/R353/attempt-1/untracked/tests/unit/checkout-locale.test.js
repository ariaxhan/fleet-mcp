import { test } from 'node:test';
import assert from 'node:assert/strict';
import { onRequestPost } from '../../functions/api/stripe/checkout.js';
import { normalizeLang } from '../../functions/lib/locale.js';
import { linkDelivery, purchaseWelcome } from '../../functions/lib/email-templates.js';

test('checkout preserves supported locales in redirects and fulfillment metadata', async () => {
  const originalFetch = globalThis.fetch;
  let params;
  globalThis.fetch = async (_url, init) => {
    params = new URLSearchParams(init.body);
    return Response.json({ url: 'https://checkout.stripe.com/test' });
  };
  try {
    for (const [type, fields, cancel] of [
      ['event', { plan: 'starter' }, 'events/order'],
      ['venue', { plan: 'light', billing: 'monthly' }, 'restaurants/order'],
      ['clubs', { billing: 'monthly' }, 'clubs'],
    ]) {
      for (const [lang, prefix, expected] of [
        ['es', '/es', 'es'], ['ko', '/ko', 'ko'], ['en', '', 'en'],
        ['fr', '', 'en'], ['toString', '', 'en'], [undefined, '', 'en'],
      ]) {
        const response = await onRequestPost({
          request: new Request('https://our4cuts.com/api/stripe/checkout', {
            method: 'POST', body: JSON.stringify({ type, name: 'Test', lang, ...fields }),
          }),
          env: { STRIPE_SECRET_KEY: 'test', STRIPE_WEBHOOK_SECRET: 'test' },
        });
        assert.equal(response.status, 200);
        assert.equal(params.get('success_url'), `https://our4cuts.com${prefix}/order/success?session_id={CHECKOUT_SESSION_ID}`);
        assert.equal(params.get('cancel_url'), `https://our4cuts.com${prefix}/${cancel}/`);
        assert.equal(normalizeLang(params.get('metadata[lang]')), expected);
        if (lang) assert.equal(params.get('metadata[lang]'), expected);
      }
    }
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('Spanish delivery and buyer welcome emails have Spanish content', () => {
  const delivery = linkDelivery({ lang: 'es', eventName: 'Fiesta', url: 'https://our4cuts.com/r/test' });
  assert.match(delivery.subject, /Tus fotos de Fiesta están listas/);
  assert.match(delivery.html, /<html lang="es">/);
  assert.match(delivery.html, /Descargar fotos/);
  assert.match(delivery.html, /Este enlace es válido durante 48 horas/);
  const welcome = purchaseWelcome({ lang: 'es', boothName: 'Fiesta', url: 'https://our4cuts.com/v/test/' });
  assert.match(welcome.html, /<html lang="es">/);
});
