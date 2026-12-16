"""Pull the grammar tables out of the Português para principiantes lições.

Book: Português para principiantes (UW-Madison), CC BY-NC-SA 4.0.
"""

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


if __name__ == "__main__":
    records = list(pair_records())
    print(len(records), "pairs")
    print(len({(r["licao"], r["table"]) for r in records}), "tables")
    print(sum(1 for r in records if not r["pt"] or not r["en"]), "with an empty side")
    for r in records[:3]:
        print(r)
