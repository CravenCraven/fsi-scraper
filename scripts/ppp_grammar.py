"""Pull the grammar tables out of the Português para principiantes lições.

Book: Português para principiantes (UW-Madison), CC BY-NC-SA 4.0.
"""
from collections import Counter

from bs4 import BeautifulSoup

from ppp_helpers import epub, pages, kind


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


if __name__ == "__main__":
    counts = Counter(kind(t) for _, _, _, t in tables())
    for k, n in counts.most_common():
        print(k, n)
