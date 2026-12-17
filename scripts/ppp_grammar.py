"""Pull the grammar out of the Português para principiantes lições:
the tables (steps 2-4) and the explanation text around them (step 6).

Book: Português para principiantes (UW-Madison), CC BY-NC-SA 4.0.

Run from the fsi-scraper repo:  python scripts/ppp_grammar.py
"""

import copy
import json
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

from ppp_helpers import epub, pages, kind,  table_pairs, cell_text
from ppp_exercises import Lesson, blocks, marked, PRACTICE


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


PERSONS_2X2 = ["eu", "nós", "você/ele/ela", "vocês/eles/elas"]

TYPOS = {"incluimos": "incluímos", "inlfuir": "influir",
         "Presente Indicative": "Present Indicative"}
def verb_from_title(title):
    name = title.get_text(strip=True).split(": ")[-1]
    if name == "SER/IR":
        return name.lower()
    return name.replace("/", "").lower()


def title_grid_records():
    ts = list(tables())
    for a, b in zip(ts, ts[1:]):
        if a[0] != b[0] or kind(a[3]) != "title" or kind(b[3]) != "grid":
            continue
        licao, index, section, grid = b
        verb = verb_from_title(a[3])
        cells = [cell_text(td) for td in grid.find_all("td")]
        for person, form in zip(PERSONS_2X2, cells):
            yield {"licao": licao, "table": index, "section": section,
                   "type": "form", "verb": verb, "tense": section,
                   "person": person, "form": form}

def pair_grid_records():
    ts = list(tables())
    for a, b in zip(ts, ts[1:]):
        if a[0] != b[0] or kind(a[3]) != "pairs" or kind(b[3]) != "grid":
            continue
        pairs, _ = table_pairs(a[3])
        if len(pairs) != 1 or not pairs[0][0].split()[0].isupper():
            continue
        licao, index, section, grid = b
        pt, en = pairs[0]
        verb = pt.split()[0].lower()
        tense = en.split(" in the ")[-1] if licao == 10 else section
        cells = [cell_text(td) for td in grid.find_all("td")]
        for person, form in zip(PERSONS_2X2, cells):
            yield {"licao": licao, "table": index, "section": section,
                   "type": "form", "verb": verb, "tense": tense,
                   "person": person, "form": form}

def bare_grid_records():
    done = {(r["licao"], r["table"]) for r in list(title_grid_records()) + list(pair_grid_records())}
    for licao, index, section, t in tables():
        if kind(t) != "grid" or len(t.find_all("tr")) != 2 or len(t.find_all("td")) != 4:
            continue
        if (licao, index) in done or licao == 26:
            continue
        cells = [cell_text(td) for td in t.find_all("td")]
        kind_of = "ending" if all(c.startswith("-") for c in cells) else "form"
        for person, form in zip(PERSONS_2X2, cells):
            yield {"licao": licao, "table": index, "section": section,
                   "type": kind_of, "verb": None, "tense": section,
                   "person": person, "form": TYPOS.get(form, form)}

VERB_ROW_TABLES = {(15, 2), (29, 6), (29, 7), (29, 8),
                   (21, 0), (21, 1), (22, 0), (22, 1)}
PERSONS_ROWS = ["eu", "você/ele/ela", "nós", "vocês/eles/elas"]


def table_rows(t):
    """A table as a list of rows, each a list of cell texts. Empty rows dropped."""
    rows = [[cell_text(c) for c in r.find_all(["td", "th"])]
            for r in t.find_all("tr")]
    return [r for r in rows if any(r)]


def verb_row_records():
    """Verbs across the top row, one column per verb, 4 person rows under it.

    Lições 21 and 22 print the top cell as "verb = built-from"
    (falar = falaram); the part after "=" is kept as built_from.
    """
    for licao, index, section, t in tables():
        if (licao, index) not in VERB_ROW_TABLES:
            continue
        rows = table_rows(t)
        for top, col in zip(rows[0], zip(*rows[1:])):
            verb, _, built_from = top.partition(" = ")
            verb = TYPOS.get(verb.lower(), verb.lower())
            for person, form in zip(PERSONS_ROWS, col):
                yield {"licao": licao, "table": index, "section": section,
                       "type": "form", "verb": verb, "tense": section,
                       "person": person, "form": TYPOS.get(form, form),
                       "built_from": built_from or None}


COMMAND_TABLES = {(13, 29), (13, 30), (13, 31), (13, 32)}
PERSONS_COMMANDS = ["você", "nós", "vocês"]


def command_records():
    """Commands: verb on top (IR), then você, nós, vocês. Forms kept with ! and *."""
    for licao, index, section, t in tables():
        if (licao, index) not in COMMAND_TABLES:
            continue
        rows = table_rows(t)
        verb = rows[0][0].lower()
        for person, row in zip(PERSONS_COMMANDS, rows[1:]):
            yield {"licao": licao, "table": index, "section": section,
                   "type": "form", "verb": verb, "tense": section,
                   "person": person, "form": row[0]}


def personal_infinitive_records():
    """28/0: no verb row. Row 1 (the eu form) is the infinitive, so it names the verb."""
    for licao, index, section, t in tables():
        if (licao, index) != (28, 0):
            continue
        rows = table_rows(t)
        for col in zip(*rows):
            verb = col[0].lower()
            for person, form in zip(PERSONS_ROWS, col):
                yield {"licao": licao, "table": index, "section": section,
                       "type": "form", "verb": verb, "tense": section,
                       "person": person, "form": form}


# grid table -> (title table, header table), all in Lição 29
TITLE_HEADER_GRIDS = {(29, 2): (0, 1), (29, 5): (3, 4)}


def title_header_grid_records():
    """29/2 and 29/5: verbs in a title table, tenses in a header table,
    then a grid with two columns per verb (present indicative, present subjunctive).
    """
    ts = {(licao, index): (section, t) for licao, index, section, t in tables()}
    for (licao, index), (title_i, header_i) in TITLE_HEADER_GRIDS.items():
        section, grid = ts[(licao, index)]
        verbs = [v.lower() for v in table_rows(ts[(licao, title_i)][1])[0]]
        tenses = [TYPOS.get(h, h) for h in table_rows(ts[(licao, header_i)][1])[0]]
        rows = table_rows(grid)
        for j, col in enumerate(zip(*rows)):
            for person, form in zip(PERSONS_ROWS, col):
                yield {"licao": licao, "table": index, "section": section,
                       "type": "form", "verb": verbs[j // 2], "tense": tenses[j],
                       "person": person, "form": form}


def que_records():
    """15/0: one column per ending group (-AR, -ER, -IR).
    Row 2 is the eu present form it's built from (falo); then 4 "que" rows.
    """
    for licao, index, section, t in tables():
        if (licao, index) != (15, 0):
            continue
        rows = table_rows(t)
        for col in zip(*rows):
            group, built_from, forms = col[0], col[1], col[2:]
            for person, form in zip(PERSONS_ROWS, forms):
                yield {"licao": licao, "table": index, "section": section,
                       "type": "form", "verb": None, "tense": section,
                       "person": person, "form": form,
                       "built_from": built_from, "group": group}


# ---------------------------------------------------------------------------
# Step 4: the "other" tables. Each one has its own small handler below,
# and OTHER_TABLES says which handler reads which table.
# Every handler gets the table's rows (book typos already fixed) and its
# section, and yields records without licao/table/section;
# other_records() adds those.
# ---------------------------------------------------------------------------

# Book typos inside sentences, fixed wherever they show up in these tables.
TEXT_FIXES = {
    "você, ele, ela, trouxera": "você, ele, ela trouxera",  # 19/8 stray comma
    "vocês, tocaram": "vocês tocaram",                       # 5/8 stray comma
    "vocês ficou": "você ficou",                             # 5/8
    "speak English.": "speak Chinese.",                      # 20/0
}


def fix(text):
    for old, new in TEXT_FIXES.items():
        text = text.replace(old, new)
    return text


def strip_en(text):
    """'[I had spoken]' -> 'I had spoken'. Also handles a missing bracket (24/10)."""
    return text.strip().strip("[]").strip()


def drop_number(text):
    """'(1) O que vocês...' -> 'O que vocês...'"""
    return re.sub(r"^\(\d+\)\s*", "", text.strip())


def drop_or(text):
    """'a vigésima-primeira zona eleitoral OR' -> 'a vigésima-primeira zona eleitoral'"""
    text = text.strip()
    return text[:-3].strip() if text.endswith(" OR") else text


def drop_etc(text):
    """'sirvo, serve, etc.' -> 'sirvo, serve'"""
    text = text.strip()
    for end in (", etc.", " etc.", "etc."):
        if text.endswith(end):
            text = text[: -len(end)]
            break
    return text.strip(" ,")


def pair(pt, en, **labels):
    return {"type": "pair", "pt": pt.strip(), "en": en, **labels}


# --- conjugation forms -----------------------------------------------------

def pluperfect_forms(rows, section):
    """19/1, 3, 4, 6, 8: 2x2 Portuguese, then the 2x2 English beside it."""
    pts = [rows[0][0], rows[0][1], rows[1][0], rows[1][1]]
    ens = [rows[0][2], rows[0][3], rows[1][2], rows[1][3]]
    for person, form, en in zip(PERSONS_2X2, pts, ens):
        yield {"type": "form", "verb": None, "tense": section,
               "person": person, "form": form, "en": strip_en(en)}


def built_from_forms(rows, section):
    """15/3: 'ficar > fico' | '= fique, fique, fiquemos, fiquem'"""
    for left, right in rows:
        verb, _, built_from = left.partition(" > ")
        forms = right.lstrip("= ").split(", ")
        for person, form in zip(PERSONS_ROWS, forms):
            yield {"type": "form", "verb": verb.strip(), "tense": section,
                   "person": person, "form": form.strip(),
                   "built_from": built_from.strip()}


def haver_tenses(rows, section):
    """17/7: one row per tense of haver. Tense from column 1, person and verb blank."""
    for tense, form, en in rows:
        yield {"type": "form", "verb": None, "tense": tense,
               "person": None, "form": form, "en": strip_en(en)}


# --- rule examples (verb + form, not person by person) ---------------------

def rule(verb, form, built_from=None, but=None):
    return {"type": "rule_example", "verb": verb.strip(), "form": form.strip(),
            "built_from": built_from, "but": but}


def stem_rule_examples(rows, section):
    """15/1: 'dizer (digo) = diga, etc.', two per row."""
    for row in rows:
        for cell in row:
            m = re.match(r"(.+?) \((.+?)\) = (.+)", cell)
            yield rule(m[1], drop_etc(m[3]), built_from=m[2])


def arrow_rule_examples(rows, section):
    """15/4, 15/5: 'pagar > pago' | '= pague, etc.'"""
    for left, right in rows:
        verb, _, built_from = left.partition(" > ")
        yield rule(verb, drop_etc(right.lstrip("= ")), built_from=built_from.strip())


def dash_rule_examples(rows, section):
    """5/7-9: 'tocar – eu toquei' | 'but, você tocou, ...'
    11/8: 'servir – sirvo, serve, etc.'
    11/9, 11/10: 'aparecer – apareço – but aparece, etc.'
    """
    for row in rows:
        parts = [p.strip() for p in row[0].split("–")]
        verb, form = parts[0], drop_etc(parts[1])
        rest = row[1] if len(row) > 1 else (parts[2] if len(parts) > 2 else None)
        but = None
        if rest:
            but = drop_etc(re.sub(r"^but,?\s*", "", rest))
        yield rule(verb, form, but=but)


# --- pairs -------------------------------------------------------------------

def shared_en_pairs(rows, section):
    """Two ways to say it; the English is only on the first, so carry it down.
    15/21, 17/1, 17/2, 4/15, 12/19 (trailing OR), 13/5, 14/7, 16/6, 28/4, 28/5.
    """
    en = None
    for row in rows:
        if len(row) > 1 and row[1].strip():
            en = strip_en(row[1])
        yield pair(drop_or(row[0]), en)


def plain_pairs(rows, section):
    """PT | EN, with or without brackets, with or without (1), (2).
    5/6, 4/12, 6/24, 6/26, 24/10.
    """
    for row in rows:
        yield pair(drop_number(row[0]), strip_en(drop_number(row[1])))


def ser_estar(rows, section):
    """1/6: SER on the left (cols 1-2), ESTAR on the right (cols 3-4).
    A row with Portuguese but no English is a label: 'A. Equating' is the rule,
    '(1) Origin:' or '*NOTE: ...' is the sub-label under it.
    """
    labels = {"SER": [None, None], "ESTAR": [None, None]}
    for row in rows[1:]:
        row = row + [""] * (4 - len(row))
        for side, i in (("SER", 0), ("ESTAR", 2)):
            pt, en = row[i].strip(), row[i + 1].strip()
            if not pt:
                continue
            if not en:
                if re.match(r"[A-E]\. ", pt):
                    labels[side] = [pt, None]
                else:
                    labels[side][1] = pt
                continue
            rule_label, sub = labels[side]
            yield pair(pt, strip_en(en), side=side, rule=rule_label, sub=sub)


def before_after_but(rows, section):
    """20/0, 20/1: pairs above the BUT row and pairs below it."""
    side = "before BUT"
    for row in rows:
        if row[0].strip() == "BUT":
            side = "after BUT"
            continue
        yield pair(row[0], strip_en(row[1]), side=side)


def articles_by_gender_number(rows, section):
    """1/11: gender in column 1 (carried down), singular pair, then plural pair."""
    gender = None
    for row in rows[1:]:
        if row[0].strip():
            gender = row[0].strip().rstrip(":").lower()
        yield pair(row[1], strip_en(row[2]), gender=gender, number="singular")
        yield pair(row[3], strip_en(row[4]), gender=gender, number="plural")


def articles_by_gender(rows, section):
    """1/15, 1/16: a Masculine column and a Feminine column, 'um professor [a teacher]'."""
    genders = [g.strip().rstrip(":").lower() for g in rows[0]]
    for row in rows[1:]:
        for gender, cell in zip(genders, row):
            pt, _, en = cell.partition(" [")
            yield pair(pt, strip_en(en), gender=gender)


def demonstratives(rows, section):
    """3/0: masculine and feminine share one English; number in column 1, carried down."""
    number = None
    for label, masc, fem, en in rows[1:]:
        if label.strip():
            number = label.strip().lower()
        for gender, pt in (("masculine", masc), ("feminine", fem)):
            yield pair(pt, strip_en(en), gender=gender, number=number)


def possessives(rows, section):
    """4/0: masculine and feminine share one English."""
    for masc, fem, en in rows[1:]:
        for gender, pt in (("masculine", masc), ("feminine", fem)):
            yield pair(pt, strip_en(en), gender=gender)


def pronoun_pairs(rows, section):
    """9/1: short form, long form, English. Both Portuguese forms on one record."""
    for short, long_form, en in rows:
        yield pair(short, strip_en(en), pt_long=long_form.strip())


# --- diminutives, Portuguese only, notes -------------------------------------

def diminutives(rows, section):
    """26/0-3: base, diminutive. 26/4: singular, plural, diminutive plural."""
    for row in rows:
        if len(row) == 3:
            yield {"type": "diminutive", "base": row[0], "plural": row[1],
                   "diminutive": row[2]}
        else:
            yield {"type": "diminutive", "base": row[0], "plural": None,
                   "diminutive": row[1]}


def portuguese_examples(rows, section):
    """17/4: Portuguese example sentences, no English."""
    for row in rows:
        yield {"type": "example", "pt": row[0]}


def english_note(rows, section):
    """17/0, 29/9: an English-only note on the section, one record per table."""
    yield {"type": "note", "en": " ".join(row[0].strip() for row in rows)}


OTHER_TABLES = {
    # conjugation forms
    (19, 1): pluperfect_forms, (19, 3): pluperfect_forms, (19, 4): pluperfect_forms,
    (19, 6): pluperfect_forms, (19, 8): pluperfect_forms,
    (15, 3): built_from_forms,
    (17, 7): haver_tenses,
    # rule examples
    (15, 1): stem_rule_examples,
    (15, 4): arrow_rule_examples, (15, 5): arrow_rule_examples,
    (5, 7): dash_rule_examples, (5, 8): dash_rule_examples, (5, 9): dash_rule_examples,
    (11, 8): dash_rule_examples, (11, 9): dash_rule_examples, (11, 10): dash_rule_examples,
    # pairs, shared English
    (15, 21): shared_en_pairs, (17, 1): shared_en_pairs, (17, 2): shared_en_pairs,
    (4, 15): shared_en_pairs, (12, 19): shared_en_pairs, (13, 5): shared_en_pairs,
    (14, 7): shared_en_pairs, (16, 6): shared_en_pairs, (28, 4): shared_en_pairs,
    (28, 5): shared_en_pairs,
    # pairs with labels
    (1, 11): articles_by_gender_number,
    (1, 15): articles_by_gender, (1, 16): articles_by_gender,
    (3, 0): demonstratives,
    (4, 0): possessives,
    (1, 6): ser_estar,
    (20, 0): before_after_but, (20, 1): before_after_but,
    # other pairs
    (5, 6): plain_pairs, (4, 12): plain_pairs,
    (6, 24): plain_pairs, (6, 26): plain_pairs,
    (24, 10): plain_pairs,
    (9, 1): pronoun_pairs,
    # diminutives
    (26, 0): diminutives, (26, 1): diminutives, (26, 2): diminutives,
    (26, 3): diminutives, (26, 4): diminutives,
    # Portuguese only, English-only notes
    (17, 4): portuguese_examples,
    (17, 0): english_note, (29, 9): english_note,
}


def other_records():
    for licao, index, section, t in tables():
        handler = OTHER_TABLES.get((licao, index))
        if handler is None:
            continue
        rows = [[fix(c) for c in row] for row in table_rows(t)]
        for rec in handler(rows, section):
            yield {"licao": licao, "table": index, "section": section, **rec}


# ---------------------------------------------------------------------------
# Step 5: everything into one grammar.json, next to vocabulary.json.
# ---------------------------------------------------------------------------

OUT = Path(".cache/ppp/grammar.json")

SOURCES = [
    pair_records,                 # step 2
    title_grid_records,           # step 3
    pair_grid_records,
    bare_grid_records,
    verb_row_records,
    command_records,
    personal_infinitive_records,
    title_header_grid_records,
    que_records,
    other_records,                # step 4
]


def all_records():
    """Every record from every step, in book order.

    Records of the same type all get the same fields: a field one record
    has and another doesn't (built_from, en, group...) is filled in as None.
    """
    records = [r for source in SOURCES for r in source()]
    records.sort(key=lambda r: (r["licao"], r["table"]))
    fields = {}
    for r in records:
        fields.setdefault(r["type"], {}).update(dict.fromkeys(r))
    return [{f: r.get(f) for f in fields[r["type"]]} for r in records]


def read_twice():
    """Tables that more than one step read. Should be none."""
    seen = {}
    for source in SOURCES:
        for r in source():
            seen.setdefault((r["licao"], r["table"]), set()).add(source.__name__)
    return {table: names for table, names in seen.items() if len(names) > 1}


# ---------------------------------------------------------------------------
# Step 6: the explanation text, sub-headings and order (Dec 17).
#
# * Each piece of explanation text is a record of type "explanation",
#   placed where it sits on the page: Learning Objectives boxes, paragraphs,
#   notes, lists that aren't vocabulary, text inside the shaded boxes
#   around their tables, and grammar text that runs on after an exercise.
# * A table with no records of its own (a label like SER or
#   "[for (deadline)]", or a rule written in a table) becomes one
#   explanation record: cells joined with " | ", rows with a new line.
# * Every record gets `order` (counting up through each lição in the book's
#   order) and `subsection` (the <h4> sub-heading it sits under, or None).
# * Bold stays marked as **like this**, same as exercises.json.
# * Left out: exercises (exercises.json), vocabulary lists (vocabulary.json),
#   and the "Parabéns a você" song (readings.json).
# ---------------------------------------------------------------------------

HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
INLINE = ("strong", "b", "em", "i", "span", "a", "sup", "sub", "br", "u")

# Tables with no records that stay out of grammar.json.
SKIP_TABLES = {(18, 33)}    # "Parabéns a você", already in readings.json

EXPLANATION_FIELDS = ["licao", "table", "section", "type", "text"]


def heading_of(b):
    """The heading a block is, or wraps: <h4>…</h4> or <div><h4>…</h4></div>.
    Lição 2's Grammar <h2> sits in a <div> with an <hr>."""
    if b.name in HEADINGS:
        return b
    if b.name == "div" and not b.get("class"):
        kids = [c for c in b.children if isinstance(c, Tag) and c.name != "hr"]
        loose = "".join(c for c in b.children if isinstance(c, NavigableString)).strip()
        if len(kids) == 1 and kids[0].name in HEADINGS and not loose:
            return kids[0]
    return None


def in_practice(el):
    head = el.find_previous(["h2", "h3", "h4", "h5"])
    return bool(head and head.name == "h5" and PRACTICE.search(head.get_text()))


def is_vocabulary(li):
    """Same test ppp_vocabulary.py uses: a [bracketed] English, outside practice."""
    text = "".join(t for t in li.find_all(string=True) if not t.find_parent("audio"))
    return "[" in text and text.split("[", 1)[1].strip(" ]") != "" and not in_practice(li)


def text_rows(el):
    """("text", element, text) for a block with no table in it.
    A list gives one row per item; vocabulary items are left to vocabulary.json."""
    if el.name in ("ul", "ol"):
        for li in el.find_all("li", recursive=False):
            if not is_vocabulary(li):
                yield ("text", li, marked(li))
    else:
        yield ("text", el, marked(el))


def box_items(el):
    """Walk a shaded box (or anything holding a table) in page order:
    ("table", table) for each table, ("text", element, text) for the text
    between them. Loose words and bold/italic runs next to each other are
    gathered into one row."""
    loose = []

    def flush():
        if loose:
            holder = BeautifulSoup("<div></div>", "html.parser").div
            for piece in loose:
                holder.append(copy.copy(piece))
            first = next(p for p in loose if isinstance(p, Tag) or p.strip())
            yield ("text", first, marked(holder))
            loose.clear()

    for c in el.children:
        if isinstance(c, NavigableString):
            if c.strip() or loose:
                loose.append(c)
        elif c.name == "table":
            yield from flush()
            yield ("table", c)
        elif c.find("table"):
            yield from flush()
            yield from box_items(c)
        elif c.name in INLINE:
            loose.append(c)
        elif c.name == "h3":
            yield from flush()      # the box's own title is its section
        else:
            yield from flush()
            yield from text_rows(c)
    yield from flush()


def page_items(licao, page):
    """Everything on one lição page, in order: ("table", table) and
    ("text", element, text), each with True if it runs on after an exercise.
    Exercises and the Vocabulary part only give their tables (so each table
    gets its place); their text is left out."""
    root = page.find("div", class_="ugc") or page.body
    lesson = Lesson(licao, None)    # the same walk exercises.json does
    zone = "before"
    for b in blocks(root):
        skipped_before = len(lesson.skipped)
        lesson.visit(b)
        h = heading_of(b)
        if h is not None:
            if h.name == "h2":
                zone = h.get_text().split()[0].lower().rstrip("-")
            continue
        exercise = lesson.in_practice and len(lesson.skipped) == skipped_before
        after_exercise = lesson.in_practice and not exercise
        if exercise or zone == "vocabulary":
            items = [("table", t) for t in ([b] if b.name == "table" else b.find_all("table"))]
        elif b.name == "table":
            items = [("table", b)]
        elif "textbox" in (b.get("class") or []) or b.find("table"):
            items = box_items(b)
        else:
            items = text_rows(b)
        for item in items:
            yield item, after_exercise


def subsection_of(el, pos):
    """The <h4> above el, if no <h3> or <h2> comes between them."""
    h4 = next((h for h in el.find_all_previous("h4") if not h.find_parent("table")), None)
    if h4 is None:
        return None
    for name in ("h3", "h2"):
        other = el.find_previous(name)
        if other is not None and pos[id(other)] > pos[id(h4)]:
            return None
    return " ".join(h4.get_text().split())


def section_of(el):
    h = el.find_previous("h3")     # same as tables(): the last <h3> above
    return " ".join(h.get_text().split()) if h else None


def table_text(t):
    rows = [[marked(c) for c in r.find_all(["td", "th"])] for r in t.find_all("tr")]
    rows = [" | ".join(c for c in r if c) for r in rows]
    return "\n".join(r for r in rows if r)


def with_explanations(records):
    """Add the explanation records, then number everything in page order."""
    by_table = {}
    for r in records:
        by_table.setdefault((r["licao"], r["table"]), []).append(r)

    out = []
    stats = Counter()
    for name in pages:
        licao = licao_number(name)
        page = BeautifulSoup(epub.read(name), "html.parser")
        index = {id(t): i for i, t in enumerate(page.find_all("table"))}
        pos = {id(t): i for i, t in enumerate(page.find_all(True))}
        order = 0
        placed = set()

        for item, after_exercise in page_items(licao, page):
            el = item[1]
            sub = subsection_of(el, pos)
            if item[0] == "table":
                i = index[id(el)]
                placed.add(i)
                recs = by_table.pop((licao, i), None)
                if recs:
                    for r in recs:
                        order += 1
                        out.append({**r, "order": order, "subsection": sub})
                    continue
                if (licao, i) in SKIP_TABLES:
                    stats["tables left out (song)"] += 1
                    continue
                text, table, how = table_text(el), i, "from tables with no records"
            else:
                text, table = item[2], None
                how = ("Learning Objectives" if el.find_parent(class_="learning-objectives")
                       else "after an exercise" if after_exercise
                       else "text on the grammar pages")
            if not text or text == "****":
                continue
            order += 1
            stats[how] += 1
            out.append({"licao": licao, "table": table, "section": section_of(el),
                        "type": "explanation", "text": text,
                        "order": order, "subsection": sub})

        missing = set(index.values()) - placed
        assert not missing, f"lição {licao}: tables never reached {sorted(missing)}"

    assert not by_table, f"records never placed: {sorted(by_table)}"
    return out, stats


FRONT = ["licao", "order", "table", "section", "subsection", "type"]


def tidy(r):
    """Same fields in the same order for every record of a type."""
    return {**{f: r.get(f) for f in FRONT}, **{k: v for k, v in r.items() if k not in FRONT}}


if __name__ == "__main__":
    tables_only = all_records()
    records, stats = with_explanations(tables_only)
    records = [tidy(r) for r in sorted(records, key=lambda r: (r["licao"], r["order"]))]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2))
    print(len(records), "records written to", OUT)
    for kind_of, n in Counter(r["type"] for r in records).most_common():
        print(" ", kind_of, n)
    print(len({(r["licao"], r["table"]) for r in tables_only}), "tables with records")
    print("tables read twice:", read_twice() or "none")
    print()
    print("explanation records:")
    for how, n in stats.items():
        print(f"  {how}: {n}")
    under = sum(1 for r in records if r["subsection"])
    print(under, "records under a sub-heading")
