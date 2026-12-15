"""List what's in the library's archive.org collection and which text files
each item has. Read-only: it changes nothing.

    python archive_inventory.py           # summary, plus the files of the first 5 items
    python archive_inventory.py --all     # the files of every item
"""
import sys
import time
from collections import Counter

import requests

COLLECTION = "northlibertydigitalhistory"
HEADERS = {"User-Agent": "MordecAI (North Liberty Library assistant)"}

# File endings that might hold text we can use
TEXT_ENDINGS = (".txt", "_hocr.html", "_chocr.html.gz", "_abbyy.gz",
                ".tar.gz", ".tgz", ".tar", ".pdf")


def list_items():
    """Every item in the collection: identifier, title, type, date."""
    url = "https://archive.org/services/search/v1/scrape"
    params = {"q": f"collection:{COLLECTION}",
              "fields": "identifier,title,mediatype,date", "count": 1000}
    items = []
    while True:
        r = requests.get(url, params=params, headers=HEADERS, timeout=30)
        r.raise_for_status()
        data = r.json()
        items += data.get("items", [])
        if "cursor" not in data:        # no more pages
            return items
        params["cursor"] = data["cursor"]


def files_of(identifier):
    """The item's files that might hold text: (name, format, original/derived, size)."""
    r = requests.get(f"https://archive.org/metadata/{identifier}",
                     headers=HEADERS, timeout=30)
    r.raise_for_status()
    return [(f.get("name", ""), f.get("format", "?"), f.get("source", "?"),
             int(f.get("size") or 0))
            for f in r.json().get("files", [])
            if f.get("name", "").lower().endswith(TEXT_ENDINGS)]


items = list_items()
print(f"{len(items)} items in the collection\n")

kinds = Counter()
no_text_types = Counter()        # what the no-text items are (image, audio, ...)
ocr_sizes = []                   # (size, identifier) of every OCR text file
show_all = "--all" in sys.argv
for n, item in enumerate(items):
    files = files_of(item["identifier"])
    names = [name.lower() for name, _, _, _ in files]
    if any(x.endswith("_djvu.txt") for x in names):
        kind = "plain OCR text (_djvu.txt)"
        ocr_sizes += [(size, item["identifier"]) for name, _, _, size in files
                      if name.lower().endswith("_djvu.txt")]
    elif any(x.endswith(".txt") for x in names):
        kind = "other .txt"
    elif files:
        kind = "only archives (tar/gz) or PDF"
    else:
        kind = "no text files"
        no_text_types[item.get("mediatype", "?")] += 1
    kinds[kind] += 1
    if show_all or n < 5:
        print(f"{item['identifier']} | {item.get('mediatype', '?')} | "
              f"{str(item.get('title', ''))[:50]} -> {kind}")
        for name, fmt, source, size in files:
            print(f"    {name}  [{fmt}, {source}, {size:,} bytes]")
    time.sleep(0.2)   # be polite to archive.org

print("\nSummary:")
for kind, count in kinds.items():
    print(f"  {count:4d}  {kind}")

print("\nWhat the no-text items are:")
for mediatype, count in no_text_types.most_common():
    print(f"  {count:4d}  {mediatype}")

total = sum(size for size, _ in ocr_sizes)
print(f"\nOCR text: {total / 1_000_000:.1f} MB in {len(ocr_sizes)} files")
print("Largest:")
for size, identifier in sorted(ocr_sizes, reverse=True)[:5]:
    print(f"  {size / 1_000_000:6.2f} MB  {identifier}")