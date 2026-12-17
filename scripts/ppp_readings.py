"""P6-15: Português para principiantes readings -> .cache/ppp/readings.json

The 4 short stories, the 10 culture pages, and the song "Parabéns a você"
(lição 18). Each reading keeps its text, footnotes, vocabulary and practice
questions together. One file, every record has a `type` field.

Run from the fsi-scraper repo:  python scripts/ppp_readings.py
"""

import json
import re
import zipfile
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

EPUB = Path(".cache/ppp/ppp.epub")
OUT = Path(".cache/ppp/readings.json")

# The 14 reading pages, in book order. chapter-075 (media examples) is P6-16.
STORIES = [
    "chapter-061-o-unico-animal",
    "chapter-062-o-alfaiate-joao",
    "chapter-063-o-pulo-do-gato",
    "chapter-064-o-homem-nu",
]
CULTURE = [
    "chapter-065-capoeira",
    "chapter-066-o-samba",
    "chapter-067-o-futebol",
    "chapter-068-portugal",
    "chapter-069-candomble",
    "chapter-070-a-diversidade-brasileira",
    "chapter-071-jogo-do-bicho",
    "chapter-072-a-comida",
    "chapter-073-as-festas-e-os-feriados",
    "chapter-074-o-meio-ambiente",
]
SONG_PAGE = "chapter-035-licao-18"

# Book typos, fixed on the way in. Applied to every text string.
TEXT_FIXES = {
    "muda decor quando": "muda de cor quando",
    "faz urn boneco infável": "faz um boneco inflável",
    "Jodo começa": "João começa",
    "Joao começou": "João começou",
    "Joao casou": "João casou",
    "ihe perguntou": "lhe perguntou",
    "isso A Onça": "isso à Onça",
    "nao me ensinou": "não me ensinou",
    "tao bem quanto": "tão bem quanto",
    "completarnente": "completamente",
    "lentarnente": "lentamente",
    "ser nem se lembrar": "sem nem se lembrar",
    "o pão Iá fora": "o pão lá fora",
    "depois de pass por": "depois de passar por",
    "o ano todos": "o ano todo",
    "alegria intense": "alegria intensa",
    "seus problems sociais": "seus problemas sociais",
    "clima é clima é dos melhores": "clima é dos melhores",
    "entres as classes": "entre as classes",
    "Como exemplos do primeiro caso temo o": "Como exemplos do primeiro caso temos o",
    "com em uma pelada": "como em uma pelada",
    "na cultural brasileira": "na cultura brasileira",
    "[aboute, approximately]": "[about, approximately]",
    "em palo": "em pêlo",
}
# Vocabulary entries the book left without English.
MISSING_EN = {"forte": "strong"}

PRACTICE = re.compile(r"Pra?c?tice- Prática")
LABEL = re.compile(r"^((?:L\d|CC-[A-Za-z]+)\.\d [A-D])\.?\s*")
NUMBERED = re.compile(r"^(\d+)\.\s*(.+)$")

FIELDS = ["reading", "kind", "order", "chapter", "author", "subtitle",
          "section", "subsection", "exercise", "instruction", "number",
          "type", "pt", "en", "refs"]


def clean(s):
    s = " ".join(s.replace("\xa0", " ").split())
    for bad, good in TEXT_FIXES.items():
        s = s.replace(bad, good)
    return s


def lines(el):
    """Split an element's text on <br/>, cleaned, empties dropped."""
    out, cur = [], []
    for d in el.descendants:
        if isinstance(d, Tag) and d.name == "br":
            out.append("".join(cur))
            cur = []
        elif isinstance(d, NavigableString):
            cur.append(str(d))
    out.append("".join(cur))
    return [c for c in (clean(x) for x in out) if c]


def split_en(text):
    """'pt [en]' -> (pt, en). Also takes 'pt – en' (têxtil)."""
    text = clean(text)
    if "[" in text:
        pt, en = text.split("[", 1)
        return clean(pt), clean(en.rsplit("]", 1)[0])
    if " – " in text:
        pt, en = text.split(" – ", 1)
        return clean(pt), clean(en)
    pt = clean(text)
    return pt, MISSING_EN.get(pt)


class Reading:
    def __init__(self, reading, kind, order, chapter):
        self.base = dict.fromkeys(FIELDS)
        self.base.update(reading=reading, kind=kind, order=order,
                         chapter=chapter, section="text")
        self.records = []
        self.boxes = 0          # interactive practices not in the EPUB
        self.counters = Counter()

    def add(self, type_, **kw):
        r = dict(self.base)
        r.update(type=type_, **kw)
        if r["number"] is None and type_ in ("paragraph", "verse_line",
                                             "word", "note"):
            self.counters[type_] += 1
            r["number"] = self.counters[type_]
        self.records.append(r)

    def set(self, **kw):
        self.base.update(kw)

    # ---- walking the page ------------------------------------------------

    def walk(self, el):
        for child in el.children:
            if isinstance(child, Tag):
                self.visit(child)

    def visit(self, el):
        name = el.name
        cls = el.get("class") or []
        text = clean(el.get_text(" "))

        if "chapter-title-wrap" in cls:
            return
        if "h5p-content" in cls or "h5p-iframe-wrapper" in cls:
            self.boxes += 1
            return
        if name in ("h2", "h3", "h5"):
            return self.heading(name, text)
        if name == "ul":
            for li in el.find_all("li"):
                self.word(li)
            return
        if name == "p":
            return self.paragraph(el, text)
        if name == "div" and "textbox" in cls and not el.find(["p", "div", "ul", "h2", "h3", "h5"]):
            # bare text box: festas / meio ambiente text, or a question list
            return self.textbox(el)
        self.walk(el)

    def heading(self, name, text):
        if not text:
            return
        if text.startswith(("Leitura", "Cultural Component")):
            return
        if "Vocabul" in text:
            return self.set(section="vocabulary", subsection=None)
        if PRACTICE.search(text):
            return self.set(section="practice", subsection=None)
        if self.base["section"] == "vocabulary":
            return self.set(subsection=text)          # Clothing- A roupa
        if name == "h3" and not self.records:
            if "Tema" in text:
                return self.set(subtitle=text)
            return self.set(author=text)

    def paragraph(self, el, text):
        if not text:
            return
        if PRACTICE.search(text):                     # <p>L3 Pratice- Prática</p>
            return self.set(section="practice", subsection=None)
        sec = self.base["section"]

        if sec == "practice":
            m = LABEL.match(text)
            if m:
                rest = text[m.end():]
                self.set(exercise=m.group(1), instruction=rest or None)
                return
            if el.find("br"):
                return self.questions(lines(el))
            if self.base["instruction"] is None:
                return self.set(instruction=text)
            return self.questions([text])

        first = next((c for c in el.children
                      if not (isinstance(c, NavigableString) and not c.strip())), None)
        if isinstance(first, Tag) and first.name == "sup":
            return self.footnote(el)

        if sec == "vocabulary":                        # Portugal map note
            return self.add("note", pt=text)

        refs = [int(s.get_text()) for s in el.find_all("sup")
                if s.get_text().strip().isdigit()]
        for s in el.find_all("sup"):
            s.decompose()
        pt = clean(el.get_text(" "))
        pt = re.sub(r" ([,.;:!?…])", r"\1", pt)
        style = el.get("style", "") + (el.parent.get("style", "") if el.parent else "")
        kind = "verse_line" if "center" in style else "paragraph"
        self.add(kind, pt=pt, refs=refs or None)

    def footnote(self, el):
        num = int(el.find("sup").get_text().strip())
        el.find("sup").decompose()
        pt, en = split_en(el.get_text(" "))
        self.add("footnote", number=num, pt=pt, en=en)

    def textbox(self, el):
        if self.base["section"] == "practice":
            return self.questions(lines(el))
        self.add("paragraph", pt=clean(el.get_text(" ")))

    def questions(self, qs):
        for i, q in enumerate(qs, 1):
            m = NUMBERED.match(q)
            if m:
                self.add("question", number=int(m.group(1)), pt=m.group(2))
            else:                                       # English to translate
                self.add("question", number=i, en=q)

    def word(self, li):
        pt, en = split_en(li.get_text(" "))
        if pt:
            self.add("word", pt=pt, en=en)


def song(epub):
    page = BeautifulSoup(epub.read(f"OEBPS/{SONG_PAGE}.xhtml"), "html.parser")
    table = next(t for t in page.find_all("table") if "Parab" in t.get_text())
    rows = [clean(r.get_text(" ")) for r in table.find_all("tr")]
    title, en = [clean(x.strip("“”\" ")) for x in rows[0].split(" – ", 1)]
    title = title.strip("“”")
    r = Reading(title, "song", 15, SONG_PAGE)
    r.set(subtitle=en, section="text")
    for line in rows[1:]:
        r.add("verse_line", pt=line)
    return r


def main():
    epub = zipfile.ZipFile(EPUB)
    readings = []
    pages = [(c, "story") for c in STORIES] + [(c, "culture") for c in CULTURE]
    for order, (chapter, kind) in enumerate(pages, 1):
        page = BeautifulSoup(epub.read(f"OEBPS/{chapter}.xhtml"), "html.parser")
        title = clean(page.find("h2", class_="chapter-title").get_text())
        r = Reading(title, kind, order, chapter)
        r.walk(page.find("div", class_="ugc"))
        readings.append(r)
    readings.append(song(epub))

    records = [rec for r in readings for rec in r.records]
    total_boxes = 0
    for r in readings:
        c = Counter(x["type"] for x in r.records)
        parts = ", ".join(f"{c[t]} {t}" for t in
                          ("paragraph", "verse_line", "footnote", "word", "note", "question") if c[t])
        box = f", {r.boxes} interactive not in the EPUB" if r.boxes else ""
        total_boxes += r.boxes
        print(f"{r.base['order']:>2}. {r.base['reading']:<26} {parts}{box}")

    print()
    for t, n in Counter(x["type"] for x in records).most_common():
        print(f"  {t:<14}{n:>4}")
    print(f"  {'total':<14}{len(records):>4}")
    print(f"\nReadings: {len(readings)}  Interactive practices not in the EPUB: {total_boxes}")

    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2))
    print(f"Wrote {OUT.resolve()}")


if __name__ == "__main__":
    main()
