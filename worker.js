const MEDIA_ORIGIN = "https://media.kakobuyqcsheets.com";
const APEX_HOST_RE = /https?:\/\/(?:www\.)?kakobuyqcsheets\.com/gi;

function isSitemapPath(pathname) {
  return (
    pathname === "/sitemap.xml" ||
    pathname === "/sitemap-index.xml" ||
    pathname === "/sitemap-pages.xml" ||
    pathname.startsWith("/sitemaps/")
  );
}

async function rewriteHostInTextResponse(res, origin, contentType) {
  const text = await res.text();
  const rewritten = text.replace(APEX_HOST_RE, origin);
  const headers = new Headers(res.headers);
  // Body is already decoded; keep gzip/length headers and Google fails to parse.
  headers.delete("content-encoding");
  headers.delete("content-length");
  headers.set("Content-Type", contentType);
  headers.set("Cache-Control", "public, max-age=300");
  return new Response(rewritten, { status: res.status, statusText: res.statusText, headers });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname.startsWith("/img/products/")) {
      const file = url.pathname.slice("/img/products/".length);
      if (!file || file.includes("..")) {
        return new Response("Not found", { status: 404 });
      }
      const mediaUrl = new URL(file, MEDIA_ORIGIN + "/");
      const res = await fetch(mediaUrl, {
        method: request.method,
        headers: request.headers,
        redirect: "follow",
      });
      const headers = new Headers(res.headers);
      headers.set("Cache-Control", "public, max-age=86400, stale-while-revalidate=604800");
      return new Response(res.body, { status: res.status, headers });
    }

    const assetRes = await env.ASSETS.fetch(request);

    if (isSitemapPath(url.pathname)) {
      return rewriteHostInTextResponse(assetRes, url.origin, "application/xml; charset=utf-8");
    }
    if (url.pathname === "/robots.txt") {
      return rewriteHostInTextResponse(assetRes, url.origin, "text/plain; charset=utf-8");
    }

    return assetRes;
  },
};
