// Supported buyer locales; unknown or missing values fall back to English.
export function normalizeLang(lang) {
  return lang === "ko" || lang === "es" ? lang : "en";
}

export const LOCALE_PREFIX = { en: "", ko: "/ko", es: "/es" };
