// Cookie-authenticated admin writes must originate from this exact origin.
// SameSite cookies alone do not protect against requests from sibling sites.
const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

export const onRequest = async (context) => {
  const { request } = context;
  if (!SAFE_METHODS.has(request.method)) {
    // Compare the serialized origin, including scheme and port. Missing and
    // opaque ("null") origins fail closed; no Referer or host-only fallback.
    if (request.headers.get("Origin") !== new URL(request.url).origin) {
      return new Response(JSON.stringify({ error: "forbidden" }), {
        status: 403,
        headers: {
          "Content-Type": "application/json",
          "Cache-Control": "no-store",
        },
      });
    }
  }
  return context.next();
};
