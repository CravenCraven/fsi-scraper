import re
import zipfile
from collections import Counter, defaultdict
from bs4 import BeautifulSoup

epub = zipfile.ZipFile(".cache/ppp/ppp.epub")
pages = sorted(n for n in epub.namelist() if "-licao-" in n)

def cell_text(c):
    # keep the page's own spacing; get_text(strip=True) glues words,
    # get_text(" ") splits words like dinheir<b>o</b>
    return " ".join(c.get_text().split())

def table_pairs(t):
    pairs, extra = [], []
    for row in t.find_all("tr"):
        cells = [cell_text(c) for c in row.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        i = 0
        while i < len(cells):
            c = cells[i]
            nxt = cells[i + 1] if i + 1 < len(cells) else ""
            if nxt.startswith("["):
                pairs.append((c, nxt.strip("[] ")))
                i += 2
            elif "[" in c and not c.startswith("["):
                pt, _, en = c.partition("[")
                pairs.append((pt.strip(), en.rstrip("] ").strip()))
                i += 1
            else:
                extra.append(c)
                i += 1
    return pairs, extra

def kind(t):
    rows = [[cell_text(c) for c in r.find_all(["td", "th"])] for r in t.find_all("tr")]
    rows = [[c for c in r if c] for r in rows]
    rows = [r for r in rows if r]
    if not rows:
        return "empty"
    cells = [c for r in rows for c in r]
    pairs, extra = table_pairs(t)
    if pairs and not extra:
        return "pairs"
    if len(rows) == 1 and all(c.isupper() for c in cells):
        return "title"
    if len(rows) == 1:
        return "header"
    short = all(len(c.split()) <= 5 and "[" not in c and not c.endswith(".") and ">" not in c and not c.startswith("=") for c in cells)  # 3-word limit too strict
    if short and all(c.isupper() for c in rows[0]):
        return "grid_labeled"
    if short:
        return "grid"
    return "other"

def show(chapter, idxs):
    sp = BeautifulSoup(epub.read(f"{chapter}"), "html.parser")
    ts = sp.find_all("table")
    for i in idxs:
        print("---", chapter.split("-licao-")[1], "table", i, kind(ts[i]))
        for row in ts[i].find_all("tr"):
            print([cell_text(c) for c in row.find_all(["td", "th"])])
