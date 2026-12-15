// Checkout redirects, provisioning, and delivery share the same locale allowlist.
export function normalizeCheckoutLang(lang) {
  return lang === "ko" || lang === "es" ? lang : "en";
}

export function checkoutLocalePrefix(lang) {
  return { en: "", ko: "/ko", es: "/es" }[normalizeCheckoutLang(lang)];
}
