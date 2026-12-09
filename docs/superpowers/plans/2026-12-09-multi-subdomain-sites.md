# Multi-subdomain Brand Shells Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Serve three branded full sites on `kakobuy.`, `qc.`, and `spreadsheet.` subdomains from the same Cloudflare Pages deploy, sharing one catalog while each host has its own brand chrome and self-canonical SEO.

**Architecture:** Add `js/sites.js` that resolves a site profile from `location.hostname` (or `?site=` preview). Merge into `KF.site`, drive header/footer/titles/colors from that profile, and make crawlable URLs host-agnostic via relative canonicals so each subdomain self-indexes.

**Tech Stack:** Static HTML/CSS/JS on Cloudflare Pages; existing `KF` globals; Python `scripts/build_seo_pages.py` for generated SEO pages.

## Global Constraints

- One deploy, four hosts (apex + three subdomains); no triple catalog copies.
- Same UI layout; only brand strings, meta templates, and CSS color variables differ.
- Independent indexing: canonicals resolve to the **current** host (prefer path-only/relative canonicals).
- Internal links stay on the current host via existing `KF.href`.
- Preview without DNS: `?site=kakobuy|qc|spreadsheet`.
- Do not 301 subdomains to apex in v1.
- Do not invent new product data or redesign homepages.

## File map

| File | Role |
|------|------|
| `js/sites.js` | Host → profile map, resolve, apply theme + SEO helpers |
| `js/data.js` | Call resolve early; expose merged `KF.site` |
| `js/ui.js` | Header/footer/notice copy from `KF.site` |
| `js/pages.js` | Document titles from `KF.site.titleSuffix` |
| `css/style.css` | Keep using CSS vars; sites.js sets `--forest` / `--lime` etc. |
| `index.html` (+ key static pages) | Load `sites.js` before `ui.js`; home meta can be patched at runtime |
| `scripts/build_seo_pages.py` | Emit path-only canonical/`og:url` for future rebuilds |
| `scripts/relativize_canonicals.py` | One-shot rewrite of existing generated HTML absolute apex URLs → path-only |
| `docs/superpowers/specs/2026-12-09-multi-subdomain-sites-design.md` | Source of truth for brand table |

---

### Task 1: Site profile resolver (`js/sites.js`)

**Files:**
- Create: `js/sites.js`
- Create: `scripts/test_sites_resolve.mjs`
- Modify: `js/data.js` (load order note only in later task; this task is pure module)

**Interfaces:**
- Produces: `KF_SITES` map; `KF.resolveSiteProfile(hostname, search)` → profile object; profile shape:
  - `id: string` (`apex` \| `kakobuy` \| `qc` \| `spreadsheet`)
  - `host: string`
  - `brandName: string`
  - `brandLine: string` (header strong/span text parts allowed as HTML-safe plain strings: `brandStrong`, `brandAccent`)
  - `tagline: string`
  - `notice: string`
  - `footerBlurb: string`
  - `titleSuffix: string`
  - `description: string`
  - `displayHost: string` (e.g. `www.kakobuyqcsheets.com` or subdomain)
  - `cssVars: { forest, forest2, lime, bgTint }` hex strings

**Profiles (exact copy):**

| id | host | brandName | titleSuffix | accent (`forest`) |
|----|------|-----------|-------------|-------------------|
| apex | kakobuyqcsheets.com | Kakobuy Spreadsheet | Kakobuy Spreadsheet 2026 | `#fb2840` (current) |
| kakobuy | kakobuy.kakobuyqcsheets.com | Kakobuy Hub | Kakobuy Hub | `#1d4ed8` |
| qc | qc.kakobuyqcsheets.com | Kakobuy QC | Kakobuy QC | `#0f766e` |
| spreadsheet | spreadsheet.kakobuyqcsheets.com | Kakobuy Spreadsheet | Kakobuy Spreadsheet 2026 | `#111827` |

- [ ] **Step 1: Write failing Node test for resolver**

Create `scripts/test_sites_resolve.mjs`:

```js
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import vm from "node:vm";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve("js/sites.js");
const code = fs.readFileSync(root, "utf8");
const sandbox = { window: {}, console };
vm.runInNewContext(code + "\nthis.KF = window.KF; this.KF_SITES = window.KF_SITES;", sandbox);

const { resolveSiteProfile } = sandbox.window.KF;
assert.equal(resolveSiteProfile("qc.kakobuyqcsheets.com", "").id, "qc");
assert.equal(resolveSiteProfile("localhost", "?site=spreadsheet").id, "spreadsheet");
assert.equal(resolveSiteProfile("kakobuyqcsheets.com", "").id, "apex");
assert.equal(resolveSiteProfile("www.kakobuyqcsheets.com", "").id, "apex");
console.log("ok");
```

- [ ] **Step 2: Run test — expect FAIL (file missing)**

Run: `node scripts/test_sites_resolve.mjs`  
Expected: `ENOENT` or `resolveSiteProfile` undefined

- [ ] **Step 3: Implement `js/sites.js`**

```js
(function (w) {
  w.KF = w.KF || {};
  const APEX = "kakobuyqcsheets.com";
  const sites = {
    apex: {
      id: "apex",
      host: APEX,
      brandName: "Kakobuy Spreadsheet",
      brandStrong: "kakobuy",
      brandAccent: "spreadsheet",
      tagline: "QC photos & finds",
      notice:
        "Independent Kakobuy Spreadsheet — verify each listing on Kakobuy before you order. We do not process payments or ship parcels.",
      footerBlurb:
        "Independent Kakobuy Spreadsheet with QC photos and listing links. We do not process orders or payments. Not officially affiliated with Kakobuy.",
      titleSuffix: "Kakobuy Spreadsheet 2026",
      description:
        "Kakobuy Spreadsheet 2026：15,000+ Best Finds with QC Photos. Browse Taobao, Weidian, and 1688 finds, then open Kakobuy to check out.",
      displayHost: "www.kakobuyqcsheets.com",
      cssVars: { forest: "#fb2840", forest2: "#d91b33", lime: "#fb2840", bgTint: "251, 40, 64" },
    },
    kakobuy: {
      id: "kakobuy",
      host: "kakobuy." + APEX,
      brandName: "Kakobuy Hub",
      brandStrong: "kakobuy",
      brandAccent: "hub",
      tagline: "Agent finds hub",
      notice:
        "Independent Kakobuy Hub — verify each listing on Kakobuy before you order. We do not process payments or ship parcels.",
      footerBlurb:
        "Independent Kakobuy Hub with QC photos and listing links. We do not process orders or payments. Not officially affiliated with Kakobuy.",
      titleSuffix: "Kakobuy Hub",
      description:
        "Kakobuy Hub: browse Taobao, Weidian, and 1688 finds with QC photos, then open Kakobuy to check out.",
      displayHost: "kakobuy.kakobuyqcsheets.com",
      cssVars: { forest: "#1d4ed8", forest2: "#1e40af", lime: "#1d4ed8", bgTint: "29, 78, 216" },
    },
    qc: {
      id: "qc",
      host: "qc." + APEX,
      brandName: "Kakobuy QC",
      brandStrong: "kakobuy",
      brandAccent: "qc",
      tagline: "QC photos & videos",
      notice:
        "Independent Kakobuy QC — check warehouse-style QC photos before you order. We do not process payments or ship parcels.",
      footerBlurb:
        "Independent Kakobuy QC gallery with listing links. We do not process orders or payments. Not officially affiliated with Kakobuy.",
      titleSuffix: "Kakobuy QC",
      description:
        "Kakobuy QC: QC photos and finds from Taobao, Weidian, and 1688. Preview quality, then buy on Kakobuy.",
      displayHost: "qc.kakobuyqcsheets.com",
      cssVars: { forest: "#0f766e", forest2: "#0d9488", lime: "#0f766e", bgTint: "15, 118, 110" },
    },
    spreadsheet: {
      id: "spreadsheet",
      host: "spreadsheet." + APEX,
      brandName: "Kakobuy Spreadsheet",
      brandStrong: "kakobuy",
      brandAccent: "spreadsheet",
      tagline: "Spreadsheet finds 2026",
      notice:
        "Independent Kakobuy Spreadsheet — verify each listing on Kakobuy before you order. We do not process payments or ship parcels.",
      footerBlurb:
        "Independent Kakobuy Spreadsheet with QC photos and listing links. We do not process orders or payments. Not officially affiliated with Kakobuy.",
      titleSuffix: "Kakobuy Spreadsheet 2026",
      description:
        "Kakobuy Spreadsheet 2026: searchable finds with QC photos. Browse the sheet-style catalog, then open Kakobuy to check out.",
      displayHost: "spreadsheet.kakobuyqcsheets.com",
      cssVars: { forest: "#111827", forest2: "#030712", lime: "#f59e0b", bgTint: "17, 24, 39" },
    },
  };

  function resolveSiteProfile(hostname, search) {
    const q = String(search || "");
    const m = q.match(/[?&]site=(kakobuy|qc|spreadsheet|apex)\b/i);
    if (m) return sites[m[1].toLowerCase()] || sites.apex;
    const host = String(hostname || "")
      .toLowerCase()
      .replace(/^www\./, "");
    if (host === "kakobuy." + APEX) return sites.kakobuy;
    if (host === "qc." + APEX) return sites.qc;
    if (host === "spreadsheet." + APEX) return sites.spreadsheet;
    return sites.apex;
  }

  function applySiteTheme(profile) {
    const root = document.documentElement;
    const v = profile.cssVars || {};
    if (v.forest) root.style.setProperty("--forest", v.forest);
    if (v.forest2) root.style.setProperty("--forest-2", v.forest2);
    if (v.lime) root.style.setProperty("--lime", v.lime);
    if (v.bgTint) {
      root.style.setProperty("--site-tint", v.bgTint);
    }
    document.documentElement.dataset.site = profile.id;
  }

  function absOnHost(pathname) {
    const path = pathname.startsWith("/") ? pathname : "/" + pathname;
    return location.origin + path;
  }

  /** Rewrite absolute apex URLs in canonical / og:url / JSON-LD to current origin. */
  function rewriteHostSeo() {
    const apexRe = /https?:\/\/(?:www\.)?kakobuyqcsheets\.com/gi;
    document.querySelectorAll('link[rel="canonical"]').forEach((el) => {
      const href = el.getAttribute("href") || "";
      if (/^https?:\/\//i.test(href)) {
        el.setAttribute("href", href.replace(apexRe, location.origin));
      } else if (href.startsWith("/")) {
        el.setAttribute("href", absOnHost(href));
      }
    });
    document.querySelectorAll('meta[property="og:url"]').forEach((el) => {
      const c = el.getAttribute("content") || "";
      if (c) el.setAttribute("content", c.replace(apexRe, location.origin));
    });
    document.querySelectorAll('script[type="application/ld+json"]').forEach((el) => {
      const raw = el.textContent || "";
      if (!apexRe.test(raw)) return;
      apexRe.lastIndex = 0;
      el.textContent = raw.replace(apexRe, location.origin);
    });
  }

  w.KF_SITES = sites;
  w.KF.resolveSiteProfile = resolveSiteProfile;
  w.KF.applySiteTheme = applySiteTheme;
  w.KF.rewriteHostSeo = rewriteHostSeo;
})(window);
```

Export for the test: ensure `window.KF.resolveSiteProfile` exists (vm sandbox sets `window`).

- [ ] **Step 4: Re-run test — expect PASS**

Run: `node scripts/test_sites_resolve.mjs`  
Expected: prints `ok`

- [ ] **Step 5: Commit**

```bash
git add js/sites.js scripts/test_sites_resolve.mjs
git commit -m "feat: add multi-host site profile resolver"
```

---

### Task 2: Wire resolver into `KF.site` + script load order

**Files:**
- Modify: `js/data.js` (after `KF.site` baseline, merge profile)
- Modify: pages that inject scripts — at minimum `index.html`, `shop.html`, `guide.html`, `guides.html`, `about.html`, `author.html`, `privacy.html`, `terms.html`, `404.html`, `item.html`, and the shared bootstrap in generated templates if centralized; otherwise patch the `document.write` script arrays that load `data.js` to insert `sites.js` **before** `data.js`.

**Interfaces:**
- Consumes: `KF.resolveSiteProfile`, `KF.applySiteTheme`, `KF.rewriteHostSeo`
- Produces: `KF.site` gains `brandName`, `brandStrong`, `brandAccent`, `tagline`, `notice`, `footerBlurb`, `titleSuffix`, `description`, `displayHost`, `profileId`; keeps `sheetUrl`, `updated`, `freshMonth`; sets `domain`/`origin`/`name` from profile

- [ ] **Step 1: Merge profile in `js/data.js` right after current `KF.site` object**

Replace/extend the existing `KF.site = { ... }` block so that after defining sheetUrl getters, run:

```js
(function applyHostSite() {
  const profile =
    (KF.resolveSiteProfile &&
      KF.resolveSiteProfile(location.hostname, location.search)) || {
      id: "apex",
      brandName: "Kakobuy Spreadsheet",
      titleSuffix: "Kakobuy Spreadsheet 2026",
      host: "kakobuyqcsheets.com",
      displayHost: "www.kakobuyqcsheets.com",
      notice: KF.site && KF.site.notice,
    };
  KF.site = Object.assign({}, KF.site, profile, {
    name: profile.titleSuffix || profile.brandName,
    domain: profile.host,
    origin: "https://" + profile.host,
    profileId: profile.id,
  });
  if (KF.applySiteTheme) KF.applySiteTheme(profile);
  if (KF.rewriteHostSeo) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", KF.rewriteHostSeo);
    } else {
      KF.rewriteHostSeo();
    }
  }
})();
```

Keep existing `sheetUrl` / `updated` / `freshMonth` behavior.

- [ ] **Step 2: Prepend `sites.js` in script loaders**

In each file that does `["data.js?v=…", ...]`, change to:

```js
["sites.js?v=1", "data.js?v=16", "catalog.js?v=7", "ui.js?v=17", "pages.js?v=17"]
```

Bump `data`/`ui`/`pages` query versions when those files change. For item/category generated pages, update `scripts/build_seo_pages.py` script list the same way (Task 4) and run relativize for existing HTML (Task 3) which can also inject `sites.js` via search-replace if the bootstrap is identical.

Find all unique bootstrap patterns:

```bash
rg -l 'data\.js\?v=' --glob '*.html' | head
```

Patch the shared pattern; for 7000 item pages use Task 3 script.

- [ ] **Step 3: Manual smoke (local)**

Open `index.html` via static server with `?site=qc` — `document.documentElement.dataset.site` should be `qc` and `--forest` should be `#0f766e`.

- [ ] **Step 4: Commit**

```bash
git add js/data.js index.html shop.html guide.html guides.html about.html author.html privacy.html terms.html 404.html item.html
git commit -m "feat: apply host site profile in KF.site and load sites.js"
```

---

### Task 3: Brand chrome in `ui.js` + titles in `pages.js`

**Files:**
- Modify: `js/ui.js` (header, footer, notice, logo alt, displayHost)
- Modify: `js/pages.js` (all `document.title = … Kakobuy Spreadsheet 2026` → `KF.site.titleSuffix`)

**Interfaces:**
- Consumes: `KF.site.brandName`, `brandStrong`, `brandAccent`, `notice`, `footerBlurb`, `displayHost`, `titleSuffix`

- [ ] **Step 1: Update `header()` / `footer()` in `js/ui.js`**

Use:

```js
<div class="wrap">${KF.site.notice}</div>
...
<img ... alt="${KF.site.brandName}" />
...
<strong>${KF.site.brandStrong} <span>${KF.site.brandAccent}</span></strong>
<small>${KF.site.displayHost}</small>
...
<a class="footer-brand" href="${KF.href("/")}">${KF.site.brandName}</a>
<p>${KF.site.footerBlurb}</p>
```

- [ ] **Step 2: Update titles in `js/pages.js`**

Replace every:

```js
document.title = `${x} — Kakobuy Spreadsheet 2026`;
```

with:

```js
document.title = `${x} — ${KF.site.titleSuffix}`;
```

- [ ] **Step 3: Smoke with `?site=kakobuy`**

Header shows “kakobuy hub”, footer brand “Kakobuy Hub”, shop title ends with `Kakobuy Hub`.

- [ ] **Step 4: Commit**

```bash
git add js/ui.js js/pages.js
git commit -m "feat: drive header footer and titles from site profile"
```

---

### Task 4: Host-agnostic canonicals for generated SEO HTML

**Files:**
- Modify: `scripts/build_seo_pages.py` (`head()` canonical/`og:url` → path-only)
- Create: `scripts/relativize_canonicals.py` (rewrite existing HTML + inject `sites.js` into bootstrap)
- Run relativize on repo (large diff — expected)

**Interfaces:**
- Consumes: none from JS
- Produces: `<link rel="canonical" href="/item/.../">` (path-only); `og:url` may stay absolute **or** also path-only — prefer rewriting both to path-only so `KF.rewriteHostSeo` can absolutize to current origin

- [ ] **Step 1: Change `head()` in `build_seo_pages.py`**

Where `canonical` is currently a full `https://kakobuyqcsheets.com/...` URL, pass a path (e.g. `/item/slug/`) into `head()`, and set:

```python
<link rel="canonical" href="{escape(canonical)}" />
<meta property="og:url" content="{escape(canonical)}" />
```

with `canonical` as path-only. Keep JSON-LD `url` as path-only or build from path; `rewriteHostSeo` will absolutize on the client for the active host. For image URLs inside JSON-LD, either leave apex (images still served from same deploy) or rewrite with origin later — leave product image absolute to apex CDN path on same host is fine as relative `/img/...` if already root-absolute paths.

- [ ] **Step 2: Write `scripts/relativize_canonicals.py`**

Script should:
1. Walk `item/**/index.html`, category folders, `brands/**`, `finds/**`
2. Replace `https://kakobuyqcsheets.com` and `http://kakobuyqcsheets.com` in `rel="canonical"`, `og:url`, and ld+json `url` fields with the path portion only
3. In bootstrap arrays, if `sites.js` missing before `data.js`, insert `sites.js?v=1`

- [ ] **Step 3: Run relativize**

Run: `python3 scripts/relativize_canonicals.py`  
Expected: prints counts of files changed

- [ ] **Step 4: Spot-check one item HTML**

Canonical looks like `/item/.../`; bootstrap includes `sites.js?v=1`.

- [ ] **Step 5: Commit**

```bash
git add scripts/build_seo_pages.py scripts/relativize_canonicals.py item brands finds shoes hoodies t-shirts jackets pants jersey accessories # + other cat dirs touched
git commit -m "fix: use path-only canonicals for multi-host SEO"
```

---

### Task 5: Home/static meta + ops notes

**Files:**
- Modify: `index.html` — after sites load, optional tiny inline already covered by `rewriteHostSeo`; also set `document.title` / description from profile when `profileId !== 'apex'` via `pages.js` home hook or end of `data.js`
- Modify: `robots.txt` only if needed (keep pointing at `/sitemap.xml`; ops will submit per-host)
- Create: `docs/superpowers/plans/2026-12-09-multi-subdomain-ops.md` OR a short section appended to the design spec with Cloudflare DNS steps

- [ ] **Step 1: Home title/description override in `js/pages.js` home renderer**

When rendering home, if present:

```js
document.title = KF.site.titleSuffix + (KF.site.profileId === "apex" ? "" : "");
// Prefer: use profile description
const desc = document.querySelector('meta[name="description"]');
if (desc && KF.site.description) desc.setAttribute("content", KF.site.description);
const ogTitle = document.querySelector('meta[property="og:title"]');
if (ogTitle) ogTitle.setAttribute("content", KF.site.titleSuffix);
```

Keep apex behavior equivalent to current copy.

- [ ] **Step 2: Write ops checklist file** `docs/superpowers/specs/2026-12-09-multi-subdomain-ops.md`

Contents:
1. Cloudflare Pages → Custom domains → add three subdomains
2. DNS CNAME to Pages
3. Wait for SSL
4. Search Console: add each host, submit `https://<host>/sitemap.xml`
5. Optional: Cloudflare Transform Rule on sitemap responses to rewrite host string (sitemaps still list apex URLs in v1; crawlers still get correct page canonicals)

- [ ] **Step 3: Final manual matrix**

| URL | Expect |
|-----|--------|
| `/` | apex red theme, current brand |
| `/?site=qc` | teal, Kakobuy QC |
| `/?site=kakobuy` | blue, Kakobuy Hub |
| `/?site=spreadsheet` | dark/amber, Spreadsheet |
| `/item/<any>/?site=qc` | canonical origin becomes current; title suffix QC |

- [ ] **Step 4: Commit**

```bash
git add js/pages.js docs/superpowers/specs/2026-12-09-multi-subdomain-ops.md index.html
git commit -m "feat: home meta overrides and subdomain ops checklist"
```

---

## Spec coverage check

| Spec requirement | Task |
|------------------|------|
| Three subdomain brand shells | 1 |
| Shared catalog / one deploy | 2 (no data fork) |
| Same UI, swap brand/SEO/colors | 1–3 |
| Independent canonicals | 3–4 (`rewriteHostSeo` + path-only) |
| `?site=` preview | 1 |
| DNS/Search Console ops | 5 |
| No triple copy / no 301 to apex | respected |

## Placeholder scan

None intentional. Sitemap host rewrite at the edge is explicitly optional ops, not a code blocker for v1 page canonicals.
