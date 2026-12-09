# Multi-subdomain ops checklist

After deploying the multi-host brand shell code:

1. **Cloudflare Pages → Custom domains**  
   Add:
   - `kakobuy.kakobuyqcsheets.com`
   - `qc.kakobuyqcsheets.com`
   - `spreadsheet.kakobuyqcsheets.com`  
   to the same `kakobuyqcsheets` project as the apex.

2. **DNS**  
   Follow Pages prompts (usually CNAME → `*.pages.dev` target). Wait until SSL is Active.

3. **Smoke test**
   - Apex: red theme, “Kakobuy Spreadsheet”
   - `/?site=qc` locally or `qc.` host: teal, “Kakobuy QC”
   - `/?site=kakobuy`: blue, “Kakobuy Hub”
   - `/?site=spreadsheet`: dark/amber, Spreadsheet
   - Open any `/item/.../` on a subdomain: canonical should resolve to that host

4. **Google Search Console**  
   Add each host as a separate property. Submit `https://<host>/sitemap.xml` for each.

5. **Optional sitemap host rewrite**  
   Generated sitemaps still list `https://kakobuyqcsheets.com/...`. Page canonicals are path-only / rewritten to the current host. If you want sitemap locs to match each subdomain, add a Cloudflare Transform Rule or Worker that replaces the apex host in `sitemap*.xml` responses based on `Host`.
