"""Build the app's episode data from each show's public RSS feed.

Reads shows.json, writes data/<show id>.json and small cover thumbnails in thumbs/.

    python scripts/build_episodes.py                # fetch feeds from the internet
    python scripts/build_episodes.py --feeds DIR    # use DIR/<show id>.xml instead
"""
import argparse, hashlib, html, io, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THUMB_PX = 160

try:
    from PIL import Image
except ImportError:  # thumbnails are optional; the app falls back to full images
    Image = None


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "my-podcast-app/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def thumb_for(url, cache):
    """Return a local thumbnail path for an image URL, or the URL itself on failure."""
    if not url:
        return ""
    if url in cache:
        return cache[url]
    name = "thumbs/" + hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg"
    path = os.path.join(ROOT, name)
    if not os.path.exists(path):
        if Image is None:
            cache[url] = url
            return url
        try:
            im = Image.open(io.BytesIO(fetch(url))).convert("RGB")
            w, h = im.size
            s = min(w, h)
            im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
            im = im.resize((THUMB_PX, THUMB_PX), Image.LANCZOS)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            im.save(path, "JPEG", quality=80, optimize=True, progressive=True)
        except Exception as e:  # keep going; use the original image
            print(f"  thumbnail failed for {url}: {e}", file=sys.stderr)
            cache[url] = url
            return url
    cache[url] = name
    return name


def summary_lines(item):
    s = item.findtext("itunes:summary", namespaces=NS) or item.findtext("description") or ""
    s = html.unescape(re.sub(r"<[^>]+>", "\n", s))
    return [l.strip() for l in s.split("\n") if l.strip()]


def tdh_series(raw):
    m = re.search(r"[｜∣]([^｜∣]*)$", raw)
    if not m:
        return ""
    g = m.group(1).replace("祕", "秘")
    g = re.sub(r"\s*[(（].*$", "", g)
    g = re.sub(r"(番外篇?|完結篇)$", "", g)
    g = re.sub(r"[一二三四五六七八九十\d]+$", "", g)
    g = re.sub(r"系列$", "", g)
    return g.strip()


def build_show(show, xml_bytes, cache):
    root = ET.fromstring(xml_bytes)
    ch = root.find("channel")
    items = ch.findall("item")  # newest first
    if show.get("keep"):
        items = items[: show["keep"]]
    cover_el = ch.find("itunes:image", NS)
    cover = cover_el.get("href") if cover_el is not None else ""
    eps = []
    for it in reversed(items):
        raw = (it.findtext("title") or "").strip()
        num = it.findtext("itunes:episode", namespaces=NS)
        num = int(num) if num and num.strip().isdigit() else None
        date = parsedate_to_datetime(it.findtext("pubDate"))
        enc = it.find("enclosure")
        img_el = it.find("itunes:image", NS)
        art = img_el.get("href") if img_el is not None else cover

        title, sub, series = raw, "", ""
        if show["subtitle"] == "itunes":
            sub = (it.findtext("itunes:subtitle", namespaces=NS) or "").strip()

        if show["id"] == "tdh":
            series = tdh_series(raw)
            title = re.sub(r"^#?(\d+|[A-Z]+\d+)\s*", "", raw)
            title = re.sub(r"[｜∣][^｜∣]*$", "", title).strip()
            special = re.match(r"^#?([A-Z]+\d+)", raw)
            label = f"#{num:03d}" if num is not None else (special.group(1) if special else "特別")
        elif show["id"] == "gooaye":
            title = re.sub(r"^EP\s*\d+\s*[|｜]\s*", "", raw).strip()
            lines = summary_lines(it)
            if lines and not re.search(r"贊助|http", lines[0]):
                title = f"{title} {lines[0]}" if title else lines[0]
            label = f"EP{num}" if num is not None else "特別"
        else:  # mindi
            series = "敏迪專訪" if "專訪" in raw[:8] else ("一週回顧" if "回顧" in raw else "敏迪選讀")
            title = re.sub(r"^敏迪選讀\s*", "", raw).strip() or raw
            label = date.strftime("%Y.%m.%d")

        eps.append({
            "id": (it.findtext("guid") or "").strip(),
            "n": num,
            "l": label,
            "t": title,
            "s": sub,
            "g": series,
            "d": date.strftime("%Y-%m-%d"),
            "sec": int(float(it.findtext("itunes:duration", namespaces=NS) or 0)),
            "a": enc.get("url") if enc is not None else "",
            "img": thumb_for(art, cache),
            "art": art,
        })
    return eps, thumb_for(cover, cache), cover


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feeds", help="directory with <show id>.xml files to use instead of downloading")
    args = ap.parse_args()

    shows = json.load(open(os.path.join(ROOT, "shows.json"), encoding="utf-8"))
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    cache, index = {}, []
    for show in shows:
        if args.feeds:
            xml_bytes = open(os.path.join(args.feeds, show["id"] + ".xml"), "rb").read()
        else:
            xml_bytes = fetch(show["feed"])
        eps, cover_thumb, cover = build_show(show, xml_bytes, cache)
        with open(os.path.join(ROOT, "data", show["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(eps, f, ensure_ascii=False, separators=(",", ":"))
        meta = {k: show[k] for k in ("id", "name", "short", "host", "order", "label", "start", "keep") if k in show}
        meta.update({"count": len(eps), "latest": eps[-1]["d"] if eps else "", "cover": cover_thumb, "art": cover})
        index.append(meta)
        print(f"{show['id']}: {len(eps)} episodes")
    with open(os.path.join(ROOT, "data", "shows.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    # Remove cover thumbnails no episode uses any more (e.g. episodes past the keep limit).
    used = {v for v in cache.values() if v.startswith("thumbs/")}
    tdir = os.path.join(ROOT, "thumbs")
    for name in os.listdir(tdir) if os.path.isdir(tdir) else []:
        if "thumbs/" + name not in used:
            os.remove(os.path.join(tdir, name))


if __name__ == "__main__":
    main()
