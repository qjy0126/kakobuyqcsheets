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
    if (typeof document === "undefined") return;
    const root = document.documentElement;
    const v = (profile && profile.cssVars) || {};
    if (v.forest) root.style.setProperty("--forest", v.forest);
    if (v.forest2) root.style.setProperty("--forest-2", v.forest2);
    if (v.lime) root.style.setProperty("--lime", v.lime);
    if (v.bgTint) root.style.setProperty("--site-tint", v.bgTint);
    root.dataset.site = (profile && profile.id) || "apex";
  }

  function absOnHost(pathname) {
    const path = pathname.startsWith("/") ? pathname : "/" + pathname;
    return location.origin + path;
  }

  /** Rewrite absolute apex URLs in canonical / og:url / JSON-LD to current origin. */
  function rewriteHostSeo() {
    if (typeof document === "undefined" || typeof location === "undefined") return;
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
      apexRe.lastIndex = 0;
      if (!apexRe.test(raw)) return;
      apexRe.lastIndex = 0;
      el.textContent = raw.replace(apexRe, location.origin);
    });
  }

  w.KF_SITES = sites;
  w.KF.resolveSiteProfile = resolveSiteProfile;
  w.KF.applySiteTheme = applySiteTheme;
  w.KF.rewriteHostSeo = rewriteHostSeo;
})(typeof window !== "undefined" ? window : globalThis);
