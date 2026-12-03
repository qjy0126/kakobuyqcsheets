#!/usr/bin/env python3
"""Import products from an xlsx that are missing in js/catalog.js."""
from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

import openpyxl
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
XLSX = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else None
OUT = ROOT / "img" / "products"
JS = ROOT / "js" / "catalog.js"
CACHE = ROOT / "scripts" / "pic_urls.json"
WORKERS = 8
UA = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://weidian.com/",
}

CAT_MAP = {
    "Shoes": "shoes",
    "Jordan 4": "shoes",
    "Air force": "shoes",
    "Nike Shox": "shoes",
    "Dior b30": "shoes",
    "Dior B30": "shoes",
    "Tops": "t-shirts",
    "Polo": "t-shirts",
    "Shirts": "t-shirts",
    "Hoodies": "hoodies",
    "Nike Tech": "hoodies",
    "Jacket": "jackets",
    "Bottoms": "pants",
    "Pants": "pants",
    "Shorts": "pants",
    "Underwear": "underwear",
    "Bag": "accessories",
    "Accessories": "accessories",
    "Watch": "watches",
    "Electronics": "other",
    "Airpods": "other",
    "Cap": "headwear",
    "Hat": "headwear",
    "Jersey": "jersey",
    "Set": "sets",
    "Tracksuit": "sets",
    "Suit": "sets",
    "Sunglasses": "glasses",
    "Dress": "other",
    "Backpack": "accessories",
    "Belt": "accessories",
    "Socks": "accessories",
    "Jeans": "pants",
    "Sweater": "hoodies",
    "Down Jacket": "jackets",
    "Vest": "jackets",
}


def guess_cat(raw, title):
    t = (title or "").lower()
    bag = any(k in t for k in ("bag", "wallet", "shoulder", "backpack", "包"))
    if re.search(r"\b(lego|bricks?)\b", t) or "积木" in t or "building block" in t:
        return "bricks"
    if (re.search(r"\b(sunglasses?|eyewear|ray-?ban|oakley)\b", t) or "眼镜" in t) and "jacket" not in t:
        return "glasses"
    if (re.search(r"\b(watch(?:es)?|rolex|patek|omega|casio|swatch)\b", t) or "手表" in t) and not bag:
        return "watches"
    if (re.search(r"\b(perfume|cologne|parfum)\b", t) or "香水" in t) and not bag:
        return "perfume"
    if any(k in t for k in ("shoe", "slipper", "slide", "sneaker", "jordan", "拖鞋", "鞋")):
        return "shoes"
    if any(k in t for k in ("jersey", "football kit", "soccer", "球衣")):
        return "jersey"
    if any(k in t for k in ("hoodie", "sweater", "fleece", "卫衣", "帽衫")):
        return "hoodies"
    if "帽衫" not in t and any(k in t for k in ("cap", "hat", "beanie", "trucker", "帽")):
        return "headwear"
    if any(k in t for k in ("tracksuit", "套装")) or re.search(r"\bset\b", t):
        return "sets"
    if any(k in t for k in ("jacket", "coat", "windbreaker", "bomber", "夹克", "外套")):
        return "jackets"
    if raw in CAT_MAP:
        return CAT_MAP[raw]
    if any(k in t for k in ("short", "pant", "jean", "裤")):
        return "pants"
    if any(k in t for k in ("tee", "t-shirt", "t恤", "shirt", "polo")):
        return "t-shirts"
    if any(k in t for k in ("bag", "wallet", "包", "belt", "sock", "bracelet")):
        return "accessories"
    return "other"


def usd(cny):
    return round(float(cny or 0) / 7.2, 2)


def stars(ctr, opens):
    s = 4.1 + min(0.8, (ctr or 0) * 0.9) + (0.1 if opens > 200 else 0)
    return round(min(5.0, s), 1)


def load_catalog():
    raw = JS.read_text(encoding="utf-8")
    start = raw.index("KF.products = ") + len("KF.products = ")
    products, end = json.JSONDecoder().raw_decode(raw[start:])
    suffix = raw[start + end :]
    return products, suffix


def write_catalog(products, suffix):
    JS.write_text(
        "KF.products = " + json.dumps(products, ensure_ascii=False, indent=2) + suffix,
        encoding="utf-8",
    )


def load_xlsx_new(existing_ids: set[str]):
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    h = {name: i for i, name in enumerate(rows[0])}
    items = []
    seen = set()
    for r in rows[1:]:
        if not r or not r[h["商品id"]]:
            continue
        iid = str(r[h["商品id"]]).strip()
        if not iid or iid in existing_ids or iid in seen:
            continue
        seen.add(iid)
        title = str(r[h["展示商品标题"]] or r[h["商品标题"]] or "Find").strip()
        items.append(
            {
                "itemId": iid,
                "url": str(r[h["商品url"]] or f"https://weidian.com/item.html?itemID={iid}"),
                "title": title,
                "brand": str(r[h["品牌"]] or "").strip(),
                "category": guess_cat(r[h["品牌分类"]], title),
                "price_cny": float(r[h["商品优惠价"]] or 0),
                "opens": float(r[h["打开商品详情页数"]] or 0),
                "ctr": float(r[h["CTR"]] or 0),
                "shop": str(r[h["卖家店铺名称"]] or "").strip(),
            }
        )
    items.sort(key=lambda x: -x["opens"])
    return items


def load_cache():
    if CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))
    return {}


def save_cache(cache):
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


def save_webp(blob, dest, max_side=560, quality=72):
    im = Image.open(BytesIO(blob))
    im.load()
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    elif im.mode == "L":
        im = im.convert("RGB")
    if max(im.size) > max_side:
        im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    buf = BytesIO()
    im.save(buf, format="WEBP", quality=quality, method=4)
    dest.write_bytes(buf.getvalue())


def fetch_pic(item_id, cache):
    dest = OUT / f"{item_id}.webp"
    if dest.exists() and dest.stat().st_size > 800:
        return item_id, "have", f"img/products/{item_id}.webp"
    pic = cache.get(item_id)
    if not pic:
        param = quote(json.dumps({"itemId": str(item_id)}, separators=(",", ":")))
        api = f"https://thor.weidian.com/detail/getItemSkuInfo/1.0?param={param}"
        for attempt in range(3):
            try:
                req = Request(api, headers=UA)
                with urlopen(req, timeout=18) as r:
                    data = json.loads(r.read().decode("utf-8", "replace"))
                pic = ((data.get("result") or {}).get("itemMainPic") or "").split("?")[0]
                if pic:
                    break
            except Exception:
                time.sleep(0.45 * (attempt + 1))
    if not pic:
        return item_id, "fail", ""
    try:
        req = Request(pic, headers=UA)
        with urlopen(req, timeout=20) as r:
            blob = r.read()
        if len(blob) >= 800:
            save_webp(blob, dest)
            cache[item_id] = pic
            return item_id, "ok", f"img/products/{item_id}.webp"
    except Exception:
        pass
    cache[item_id] = pic
    return item_id, "remote", pic + "?w=560&h=560&cp=1"


def to_product(it, image):
    return {
        "id": f"p-{it['itemId']}",
        "title": it["title"][:80],
        "price": usd(it["price_cny"]),
        "rating": stars(it["ctr"], it["opens"]),
        "category": it["category"],
        "collection": it["brand"] or "Find",
        "qc": True,
        "featured": it["opens"] > 200,
        "seller": "wen",
        "source": "Weidian",
        "sourceUrl": it["url"],
        "image": image,
        "gallery": [image],
        "sizes": ["40", "41", "42", "43", "44"] if it["category"] == "shoes" else ["S", "M", "L", "XL"],
        "summary": f"{it['brand']} · {it['shop']}".strip(" ·"),
    }


def main():
    if not XLSX or not XLSX.exists():
        raise SystemExit(f"xlsx not found: {XLSX}")
    OUT.mkdir(parents=True, exist_ok=True)
    products, suffix = load_catalog()
    existing = {re.sub(r"^p-", "", str(p.get("id") or "")) for p in products}
    incoming = load_xlsx_new(existing)
    print(f"catalog={len(products)} new={len(incoming)} from {XLSX.name}", flush=True)
    if not incoming:
        print("nothing to import")
        return

    cache = load_cache()
    images = {}
    ok = remote = fail = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(fetch_pic, it["itemId"], cache): it for it in incoming}
        for i, fut in enumerate(as_completed(futs), 1):
            it = futs[fut]
            iid, st, src = fut.result()
            if src:
                images[iid] = src
                if st == "remote":
                    remote += 1
                else:
                    ok += 1
            else:
                fail += 1
            if i % 50 == 0 or i == len(futs):
                print(f"pics {i}/{len(futs)} ok={ok} remote={remote} fail={fail}", flush=True)
                save_cache(cache)

    save_cache(cache)
    added = []
    for it in incoming:
        src = images.get(it["itemId"])
        if not src:
            continue
        added.append(to_product(it, src))

    # New finds first
    products = added + products
    write_catalog(products, suffix)
    print(f"added={len(added)} skipped_no_image={len(incoming)-len(added)} total={len(products)}", flush=True)


if __name__ == "__main__":
    main()
