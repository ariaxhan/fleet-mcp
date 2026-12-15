// Keep old printed/shared URLs working after a tenant slug rename. Add future
// aliases here, pointing directly to the current canonical slug.
const SLUG_ALIASES = new Map([
  ['worldcup', 'soccer'],
]);

export function slugAliasRedirect(request, slug) {
  const canonical = SLUG_ALIASES.get(slug);
  if (!canonical) return null;

  const url = new URL(request.url);
  // Replace only the tenant segment; retain /board, trailing slash, and query.
  url.pathname = url.pathname.replace(/^\/v\/[^/]+/, `/v/${canonical}`);
  return Response.redirect(url.href, 301);
}
