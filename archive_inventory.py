"""List what's in the library's archive.org collection and which text files
each item has. Read-only: it changes nothing.

    python archive_inventory.py           # summary, plus the files of the first 5 items
    python archive_inventory.py --all     # the files of every item
"""
import sys
import time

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
    """The item's files that might hold text: (name, format, original or derived)."""
    r = requests.get(f"https://archive.org/metadata/{identifier}",
                     headers=HEADERS, timeout=30)
    r.raise_for_status()
    return [(f.get("name", ""), f.get("format", "?"), f.get("source", "?"))
            for f in r.json().get("files", [])
            if f.get("name", "").lower().endswith(TEXT_ENDINGS)]


items = list_items()
print(f"{len(items)} items in the collection\n")

kinds = {"plain OCR text (_djvu.txt)": 0, "other .txt": 0,
         "only archives (tar/gz) or PDF": 0, "no text files": 0}
show_all = "--all" in sys.argv
for n, item in enumerate(items):
    files = files_of(item["identifier"])
    names = [name.lower() for name, _, _ in files]
    if any(x.endswith("_djvu.txt") for x in names):
        kind = "plain OCR text (_djvu.txt)"
    elif any(x.endswith(".txt") for x in names):
        kind = "other .txt"
    elif files:
        kind = "only archives (tar/gz) or PDF"
    else:
        kind = "no text files"
    kinds[kind] += 1
    if show_all or n < 5:
        print(f"{item['identifier']} | {item.get('mediatype', '?')} | "
              f"{str(item.get('title', ''))[:50]} -> {kind}")
        for name, fmt, source in files:
            print(f"    {name}  [{fmt}, {source}]")
    time.sleep(0.2)   # be polite to archive.org

print("\nSummary:")
for kind, count in kinds.items():
    print(f"  {count:4d}  {kind}")
