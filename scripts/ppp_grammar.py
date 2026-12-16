"""Pull the grammar tables out of the Português para principiantes lições.

Book: Português para principiantes (UW-Madison), CC BY-NC-SA 4.0.
"""

import json
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

from ppp_helpers import epub, pages, kind,  table_pairs, cell_text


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


if __name__ == "__main__":
    records = all_records()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2))
    print(len(records), "records written to", OUT)
    for kind_of, n in Counter(r["type"] for r in records).most_common():
        print(" ", kind_of, n)
    print(len({(r["licao"], r["table"]) for r in records}), "tables")
    print("tables read twice:", read_twice() or "none")
