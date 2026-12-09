# Multi-subdomain brand shells — Design

Date: 2026-12-09  
Status: Approved for planning

## Goal

Ship three full sites on free subdomains of `kakobuyqcsheets.com`, reusing one Cloudflare Pages deploy and the same product catalog, while each host ranks independently for its keyword.

## Hosts

| Host | Brand | Keyword focus | Accent |
|------|-------|---------------|--------|
| `kakobuyqcsheets.com` | Existing (unchanged) | Current SEO | Current theme |
| `kakobuy.kakobuyqcsheets.com` | Kakobuy Hub | Kakobuy / agent finds | Blue/black near main |
| `qc.kakobuyqcsheets.com` | Kakobuy QC | QC photos / QC finds | Teal/green |
| `spreadsheet.kakobuyqcsheets.com` | Kakobuy Spreadsheet | Kakobuy Spreadsheet 2026 | Deep + accent (sheet feel) |

## Product decisions

- **Scope:** Full site parity (home, shop, categories, item pages, guides) — not landing pages only.
- **Data:** One shared catalog (`KF.products` / existing assets). No per-host product forks.
- **UI:** Same layout and components; swap brand strings, meta, and CSS color variables only.
- **SEO:** Independent indexing per host. Canonicals point at the **current** host + path. No canonical funnel to the apex domain. Separate sitemaps / Search Console properties per host.
- **Links:** Internal links stay on the current host (do not force users to apex).

## Architecture (Approach 1)

Single Cloudflare Pages project (`kakobuyqcsheets`) with apex + three custom subdomain bindings.

Runtime host → config:

1. Add `js/sites.js` (or equivalent) mapping hostname → site profile:
   - `id`, `host`, `brandName`, `brandShort`, `tagline`
   - `titleTemplate`, `descriptionTemplate`
   - `cssVars` (primary / accent)
   - `canonicalHost` / `siteUrl`
2. On boot, resolve host from `location.hostname` (fallback: query `?site=qc|kakobuy|spreadsheet` for local preview without DNS).
3. Merge into `KF.site` before header/footer/title render.
4. Replace hardcoded “Kakobuy Spreadsheet” / fixed host strings in `ui.js`, `pages.js`, and static HTML meta where needed so they read from `KF.site`.

Sitemap / robots: emit or rewrite absolute URLs using the active `siteUrl` so each host’s sitemap lists itself.

## Out of scope (v1)

- Buying new apex domains
- Changing catalog schema or build pipelines for products
- Distinct homepage layouts per brand
- 301 from subdomains to apex
- Separate Cloudflare Pages projects / triple file copies

## Ops checklist (user)

1. DNS / Pages: attach the three subdomains to the same project; wait for SSL.
2. Google Search Console: add each host; submit host-specific sitemap.
3. Spot-check titles, canonicals, and brand chrome on each host.

## Success criteria

- Visiting each subdomain shows the correct brand name, colors, titles, and self-canonicals.
- Product counts and item pages match the apex site.
- One code change updates all four hosts.
- Local preview via `?site=` works without DNS.
