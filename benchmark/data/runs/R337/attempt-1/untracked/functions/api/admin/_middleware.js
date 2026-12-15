// Cookie-authenticated admin mutations must originate from this application.
// SameSite cookies alone do not protect against requests from sibling origins.
// Fail closed for absent/opaque origins as well as cross-origin requests.
export const onRequest = (context) => {
  const { request } = context;
  if (!["GET", "HEAD", "OPTIONS"].includes(request.method)) {
    if (request.headers.get("Origin") !== new URL(request.url).origin) {
      return new Response(JSON.stringify({ error: "forbidden origin" }), {
        status: 403,
        headers: { "Content-Type": "application/json" },
      });
    }
  }
  return context.next();
};
