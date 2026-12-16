"""P6-14: the four preliminary lessons of Português para principiantes.

Run from the fsi-scraper repo:

    python scripts/ppp_prelim.py

Reads .cache/ppp/ppp.epub, writes .cache/ppp/prelim.json, prints the totals.

Every record has: lesson, section, subsection, heading, number, table, type.
Records of the same type all have the same fields. A field a record
doesn't use is null.

Types:
    note           a paragraph of explanation, as the book prints it
    word           one example word from a word grid
    syllable       a word with its syllable split
    pair           Portuguese with English beside it
    plural         singular, plural and English (lesson 3)
    consonant      one row of the consonant summary table (lesson 1)
    dialogue_line  one line of the three short dialogues (lesson 4)
    practice_word  one word from a "pronounce these words" list
"""

import html
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / ".cache" / "ppp"
EPUB = CACHE / "ppp.epub"
OUT = CACHE / "prelim.json"

PAGES = {
    1: "OEBPS/front-matter-002-first-preliminary-lesson.xhtml",
    2: "OEBPS/front-matter-003-second-preliminary-lesson.xhtml",
    3: "OEBPS/front-matter-004-third-preliminary-lesson.xhtml",
    4: "OEBPS/front-matter-005-fourth-preliminary-lesson.xhtml",
}

# Book typos, fixed on the raw page before anything is read.
TEXT_FIXES = [
    # lesson 1: two bold words printed with no space between them
    ("<strong>unstressed</strong><strong>syllables</strong>",
     "<strong>unstressed</strong> <strong>syllables</strong>"),
    ("<strong>di/de</strong><strong>ti/te</strong>",
     "<strong>di/de</strong> <strong>ti/te</strong>"),
    # lesson 1: the [h] sound is numbered 7.19, it sits between 5.18 and the end
    ('<p class="indent">7.19 ', '<p class="indent">5.19 '),
    # lesson 3: English given as plural twice
    ("[situations, situations]", "[situation, situations]"),
    ("[months, months]", "[month, months]"),
]

# Book typos in single words, fixed after the tags are taken off.
TYPOS = {
    "avendia": "avenida",   # lesson 1, 5.8
    "or-não": "or-fão",     # lesson 2, 3.4 (syllables of órfão)
}

# Every record gets these, in this order.
BASE = ["lesson", "section", "subsection", "heading", "number", "table", "type"]

# The extra fields each type has.
FIELDS = {
    "note": ["text"],
    "word": ["rule", "sound", "word", "bold", "en"],
    "syllable": ["rule", "word", "syllables", "bold", "stressed"],
    "pair": ["rule", "pt", "en", "bold"],
    "plural": ["rule", "singular", "plural", "en", "bold",
               "es_singular", "es_plural"],
    "consonant": ["letter", "variant", "sound", "when", "examples"],
    "dialogue_line": ["dialogue", "line", "pt", "en", "bold"],
    "practice_word": ["prompt", "word"],
}

BLOCK = re.compile(
    r"<(h[1-4])[^>]*>(.*?)</h[1-4]>"
    r"|<table.*?</table>"
    r"|<p[\s>].*?</p>"
    r"|<li[\s>].*?</li>"
    r'|<div class="h5p-content"',
    re.S,
)
ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
CELL = re.compile(r"<td\s*/>|<td(?:\s[^>/]*)?>(.*?)</td>", re.S)
NUMBER = re.compile(r"^\s*(\d+\.\d+[a-z]?|\d+\.)(?=\s)")
SOUND = re.compile(r"\[[^\]]+\]")


def text(fragment):
    """Tags off, entities decoded, spaces tidied, word typos fixed."""
    if fragment is None:
        return ""
    plain = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    plain = re.sub(r"\s+", " ", plain.replace("\u00a0", " ")).strip()
    return TYPOS.get(plain, plain)


def bold(fragment):
    """The bold pieces of a cell, in order. Null when nothing is bold."""
    parts = re.findall(r"<(?:strong|b)>(.*?)</(?:strong|b)>", fragment or "", re.S)
    parts = [text(p).strip("-") for p in parts]
    parts = [p for p in parts if p]
    return parts or None


def cells(row):
    """The cells of one table row, as raw HTML. An empty cell is ''."""
    return [m.group(1) or "" for m in CELL.finditer(row)]


def is_english(cell):
    """True for a cell like [table, tables]."""
    plain = text(cell)
    return plain.startswith("[") and plain.endswith("]")


def english(cell):
    """[table, tables] -> table, tables"""
    return text(cell)[1:-1].strip()


def is_syllables(word, split):
    """True when `split` is `word` cut into syllables (accents may be dropped)."""
    if "-" in split:
        return True
    return word == split and word != ""


class Lesson:
    """Walks one lesson page top to bottom and collects its records."""

    def __init__(self, lesson, page):
        self.lesson = lesson
        self.page = page
        self.records = []
        self.section = None
        self.subsection = None
        self.heading = None
        self.number = None
        self.rule = None
        self.prompt = None       # set while inside a practice list
        self.table = -1
        self.dialogue = 0
        self.h5p = 0
        self.unread = []         # tables no rule matched

    # -- building records -------------------------------------------------

    def add(self, type_, table=None, **values):
        record = {
            "lesson": self.lesson,
            "section": self.section,
            "subsection": self.subsection,
            "heading": self.heading,
            "number": self.number,
            "table": table,
            "type": type_,
        }
        for field in FIELDS[type_]:
            record[field] = values.get(field)
        self.records.append(record)

    def see_number(self, plain):
        match = NUMBER.match(plain)
        if match:
            self.number = match.group(1).rstrip(".")

    # -- the walk ---------------------------------------------------------

    def walk(self):
        for match in BLOCK.finditer(self.page):
            block = match.group(0)
            if block.startswith("<div"):
                self.h5p += 1
            elif match.group(1):
                self.on_heading(match.group(1), match.group(2), block)
            elif block.startswith("<table"):
                self.table += 1
                self.on_table(block)
            elif block.startswith("<li"):
                self.on_item(block)
            else:
                self.on_paragraph(block)
        return self.records

    def on_heading(self, tag, inner, block):
        plain = text(inner)
        self.prompt = None
        if tag == "h1" or "front-matter-number" in block:
            return                      # the lesson title and its number
        if tag == "h2":
            self.section, self.subsection, self.heading = plain, None, None
            self.number, self.rule = None, None
        elif tag == "h3":
            self.subsection, self.heading = plain, None
            self.number = None
            self.see_number(plain)
            self.rule = plain
        else:
            self.heading = plain
            self.see_number(plain)
            if not plain.startswith("Practice"):
                self.rule = plain

    def on_paragraph(self, block):
        plain = text(block)
        if not plain:
            return
        # 2/3.5: a lone word printed above its table belongs with that table
        if " " not in plain and plain.isalpha() and self.rule:
            self.add("word", rule=self.rule, word=plain, bold=bold(block))
            return
        if self.lesson == 4:
            self.number = None          # 4: a number belongs to its own paragraph
        self.see_number(plain)
        self.add("note", text=plain)
        self.rule = plain
        if re.match(r"(Pronounce the following words|EXERCISE)", plain):
            self.prompt = plain
        else:
            self.prompt = None

    def on_item(self, block):
        plain = text(block)
        if not plain:
            return
        if self.prompt:
            self.add("practice_word", prompt=self.prompt, word=plain)
        else:
            self.add("note", text=plain)

    # -- tables -----------------------------------------------------------

    def on_table(self, block):
        self.prompt = None
        rows = [cells(r) for r in ROW.findall(block)]
        rows = [r for r in rows if any(text(c) for c in r)]
        before = len(self.records)

        if self.lesson == 4:
            self.dialogue_table(rows)
        elif rows and len(rows[0]) == 5:
            self.consonant_table(rows)
        else:
            for row in rows:
                self.read_row(row)

        if len(self.records) == before:
            self.unread.append(self.table)

    def dialogue_table(self, rows):
        self.dialogue += 1
        self.number = None
        for line, row in enumerate(rows, start=1):
            self.add(
                "dialogue_line", table=self.table,
                dialogue=self.dialogue, line=line,
                pt=text(row[0]), en=english(row[1]), bold=bold(row[0]),
            )

    def consonant_table(self, rows):
        letter = None
        for row in rows:
            if text(row[0]):
                letter = text(row[0])
            self.add(
                "consonant", table=self.table,
                letter=letter,
                variant=text(row[1]).rstrip(")") or None,
                sound=text(row[2]),
                when=self.pieces(row[3]),
                examples=self.pieces(row[4], split_commas=True),
            )

    @staticmethod
    def pieces(cell, split_commas=False):
        """A cell that may hold several lines -> a list. Null when empty."""
        parts = re.findall(r"<p[^>]*>(.*?)</p>", cell, re.S) or [cell]
        out = []
        for part in parts:
            plain = text(part)
            if split_commas:
                out += [p.strip() for p in plain.split(",")]
            elif out and re.match(r"[a-z]\)", out[0]) and not re.match(r"[a-z]\)", plain):
                out[-1] += " " + plain  # a condition the book broke over two lines
            else:
                out.append(plain)
        out = [p for p in out if p]
        return out or None

    def read_row(self, row):
        sound = None
        if self.lesson == 1 and self.rule:
            found = SOUND.search(self.rule)
            sound = found.group(0) if found else None

        i = 0
        while i < len(row):
            cell = row[i]
            plain = text(cell)
            nxt = row[i + 1] if i + 1 < len(row) else None
            after = row[i + 2] if i + 2 < len(row) else None

            if not plain:
                i += 1

            # Spanish, Portuguese, [English]  (lesson 3, the -n- trick)
            elif after is not None and is_english(after) and "," in plain:
                es = [p.strip() for p in plain.split(",", 1)]
                pt = [p.strip() for p in text(nxt).split(",", 1)]
                self.add(
                    "plural", table=self.table, rule=self.rule,
                    singular=pt[0], plural=pt[1], en=english(after),
                    bold=bold(nxt), es_singular=es[0], es_plural=es[1],
                )
                i += 3

            # Portuguese, [English]
            elif nxt is not None and is_english(nxt):
                if self.lesson == 3 and "," in plain:
                    one, many = [p.strip() for p in plain.split(",", 1)]
                    self.add(
                        "plural", table=self.table, rule=self.rule,
                        singular=one, plural=many, en=english(nxt),
                        bold=bold(cell),
                    )
                else:
                    self.add(
                        "pair", table=self.table, rule=self.rule,
                        pt=plain, en=english(nxt), bold=bold(cell),
                    )
                i += 2

            # word, syl-la-bles
            elif (self.lesson == 2 and nxt is not None
                  and is_syllables(plain, text(nxt))):
                self.add(
                    "syllable", table=self.table, rule=self.rule,
                    word=plain, syllables=text(nxt),
                    bold=bold(cell), stressed=bold(nxt),
                )
                i += 2

            else:
                self.word_cell(cell, plain, sound)
                i += 1

    def word_cell(self, cell, plain, sound):
        # dieta (di-e-ta)
        split = re.fullmatch(r"(\S+) \(([^)]*-[^)]*)\)", plain)
        if split:
            self.add(
                "syllable", table=self.table, rule=self.rule,
                word=split.group(1), syllables=split.group(2),
                bold=bold(cell), stressed=None,
            )
            return
        # sede [thirst]
        gloss = re.fullmatch(r"(.+?) \[([^\]]+)\]", plain)
        word, en = (gloss.group(1), gloss.group(2)) if gloss else (plain, None)
        self.add(
            "word", table=self.table, rule=self.rule, sound=sound,
            word=word, bold=bold(cell), en=en,
        )


def main():
    records = []
    tables_seen = 0
    tables_read = 0
    with zipfile.ZipFile(EPUB) as epub:
        for lesson, name in PAGES.items():
            page = epub.read(name).decode("utf-8")
            for old, new in TEXT_FIXES:
                page = page.replace(old, new)
            walker = Lesson(lesson, page)
            found = walker.walk()
            records += found
            n_tables = walker.table + 1
            tables_seen += n_tables
            tables_read += n_tables - len(walker.unread)
            print(f"Lesson {lesson}: {len(found):>4} records from "
                  f"{n_tables} tables"
                  + (f", {walker.h5p} interactive practices not in the EPUB"
                     if walker.h5p else "")
                  + (f", UNREAD tables {walker.unread}" if walker.unread else ""))

    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")

    print()
    for type_, count in Counter(r["type"] for r in records).most_common():
        print(f"  {type_:<14} {count:>4}")
    print(f"  {'total':<14} {len(records):>4}")
    print()
    print(f"Tables: {tables_read} read of {tables_seen}")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
