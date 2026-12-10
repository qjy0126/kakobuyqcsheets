const MEDIA_ORIGIN = "https://media.kakobuyqcsheets.com";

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
    return env.ASSETS.fetch(request);
  },
};
