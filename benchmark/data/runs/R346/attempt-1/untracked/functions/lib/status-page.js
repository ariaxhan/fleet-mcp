// Minimal, on-brand status pages. No new fonts/CDNs/colors — plain system stack,
// neutral ink, matching the booth shell's restraint. Used only for the failure
// paths (404 / 410 / 503).
const STATUS_BODY_STYLE = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f5f5f0;color:#111;line-height:1.5;";
const STATUS_CARD_STYLE = "max-width:420px;padding:40px 28px;text-align:center;";
const STATUS_H1_STYLE = "font-size:20px;font-weight:600;margin:0 0 8px 0;letter-spacing:-0.01em;";
const STATUS_P_STYLE = "font-size:14px;color:#666;margin:0;";

export function statusPage({ status, title, message, lang = 'en', homeLabel }) {
  const html = `<!doctype html>
<html lang="${lang}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta name="robots" content="noindex" />
<title>${title} · our4cuts</title>
</head>
<body style="${STATUS_BODY_STYLE}">
  <main style="${STATUS_CARD_STYLE}">
    <h1 style="${STATUS_H1_STYLE}">${title}</h1>
    <p style="${STATUS_P_STYLE}">${message}</p>
    ${homeLabel ? `<a href="https://our4cuts.com/" style="display:inline-block;margin-top:24px;padding:12px 20px;border-radius:8px;background:#111;color:#fff;text-decoration:none;font-size:14px;font-weight:600;">${homeLabel}</a>` : ''}
  </main>
</body>
</html>`;
  return new Response(html, {
    status,
    headers: {
      'content-type': 'text/html; charset=utf-8',
      'cache-control': 'no-store',
      'x-robots-tag': 'noindex',
    },
  });
}

// Keep this copy aligned with public/v/i18n/{en,ko}.json (event_ended.*).
export function eventEndedPage(defaultLang) {
  const lang = defaultLang === 'ko' ? 'ko' : 'en';
  const copy = lang === 'ko'
    ? { title: '이 이벤트가 종료되었습니다', message: '함께해 주셔서 감사합니다! 부스가 닫혔습니다.', homeLabel: 'our4cuts.com으로 이동' }
    : { title: 'This event has ended', message: 'Thank you for joining! The booth is now closed.', homeLabel: 'Go to our4cuts.com' };
  return statusPage({ status: 410, lang, ...copy });
}
