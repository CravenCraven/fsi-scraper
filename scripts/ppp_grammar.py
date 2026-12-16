"""Pull the grammar tables out of the Português para principiantes lições.

Book: Português para principiantes (UW-Madison), CC BY-NC-SA 4.0.
"""

from bs4 import BeautifulSoup

from ppp_helpers import epub, pages, kind,  table_pairs


def licao_number(name):
    # "OEBPS/chapter-001-licao-1.xhtml" -> 1
    return int(name.split("-licao-")[1].split(".")[0])


def tables():
    """Every table in the 30 lições, with where it sits."""
    for name in pages:
        soup = BeautifulSoup(epub.read(name), "html.parser")
        section = None
        index = 0
        for tag in soup.find_all(["h3", "table"]):
            if tag.name == "h3":
                section = " ".join(tag.get_text().split())
            else:
                yield licao_number(name), index, section, tag
                index += 1

def pair_records():
    """Tables that pair cleanly: Portuguese with its [English]."""
    for licao, index, section, t in tables():
        if kind(t) != "pairs":
            continue
        pairs, _ = table_pairs(t)
        for pt, en in pairs:
            yield {
                "licao": licao,
                "table": index,
                "section": section,
                "type": "pair",
                "pt": pt,
                "en": en,
            }
                
if __name__ == "__main__":
    records = list(pair_records())
    print(len(records), "pairs")
    print(len({(r["licao"], r["table"]) for r in records}), "tables")
    print(sum(1 for r in records if not r["pt"] or not r["en"]), "with an empty side")
    for r in records[:3]:
        print(r)


