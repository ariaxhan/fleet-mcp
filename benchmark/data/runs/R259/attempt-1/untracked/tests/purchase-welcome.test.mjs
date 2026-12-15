import test from 'node:test';
import assert from 'node:assert/strict';
import { purchaseWelcome } from '../functions/lib/email-templates.js';

const safariTabCopy = {
  en: 'Keep the booth open in a Safari tab throughout your session.',
  ko: '사용하는 동안 사파리 탭에서 부스를 계속 열어 두세요.',
  es: 'Mantén la cabina abierta en una pestaña de Safari durante toda la sesión.',
};

for (const lang of ['en', 'ko', 'es']) {
  for (const kind of ['event', 'venue']) {
    test(`purchaseWelcome ${lang}/${kind} keeps operators in a Safari tab`, () => {
      const { subject, html } = purchaseWelcome({
        lang,
        kind,
        boothName: 'Test booth',
        url: 'https://example.com/v/test/',
        slug: 'test',
        origin: 'https://example.com',
        galleryHrs: 24,
      });

      assert.ok(html.includes(safariTabCopy[lang]));
      const message = `${subject}\n${html}`;
      assert.doesNotMatch(message, /add to home screen|홈\s*화면에\s*추가|(?:añadir|agregar)\s+a\s+(?:la\s+)?pantalla de inicio/i);
      assert.doesNotMatch(message, /full[\s-]*screen|no address bar|전체\s*화면|주소창\s*없이|pantalla completa|sin barra de direcciones/i);
    });
  }
}
