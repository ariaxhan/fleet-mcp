// Keep distributed QR codes working after a slug rename. Targets must be the
// current canonical slug so requests redirect in a single hop.
const SLUG_ALIASES = new Map([
  ['worldcup', 'soccer'],
]);

export function slugAliasRedirect(request, slug) {
  const canonical = SLUG_ALIASES.get(slug);
  if (!canonical) return null;

  const url = new URL(request.url);
  // Replace only the slug segment, retaining /board, trailing slash and query.
  url.pathname = url.pathname.replace(/^\/v\/[^/]+/, `/v/${canonical}`);
  return Response.redirect(url.toString(), 301);
}
