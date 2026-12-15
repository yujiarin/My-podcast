"""Fetch the show's RSS feed and write episodes.json for the app."""
import json, sys, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://feeds.soundon.fm/podcasts/8632047c-dd18-4bde-a86c-f6c44df60b16.xml"
NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}

def main(src=None, out="episodes.json"):
    data = open(src, "rb").read() if src else urllib.request.urlopen(FEED, timeout=60).read()
    root = ET.fromstring(data)
    eps = []
    for it in reversed(root.findall("channel/item")):
        ep = it.findtext("itunes:episode", namespaces=NS)
        enc = it.find("enclosure")
        eps.append({
            "id": it.findtext("guid"),
            "n": int(ep) if ep else None,
            "t": it.findtext("title").strip(),
            "s": (it.findtext("itunes:subtitle", namespaces=NS) or "").strip(),
            "d": parsedate_to_datetime(it.findtext("pubDate")).strftime("%Y-%m-%d"),
            "sec": int(it.findtext("itunes:duration", namespaces=NS) or 0),
            "a": enc.get("url") if enc is not None else "",
            "u": it.findtext("link"),
        })
    with open(out, "w", encoding="utf-8") as f:
        json.dump(eps, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(eps)} episodes -> {out}")

if __name__ == "__main__":
    main(*sys.argv[1:])
