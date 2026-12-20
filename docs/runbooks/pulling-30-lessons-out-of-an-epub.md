# Runbook: P6-13, vocabulary and grammar from the Português para principiantes lições

The steps I took from Dec 15 to 17, 2026 to pull the vocabulary and grammar out of all 30 lições of *Português para principiantes*. In order, with what I should see after each one. The code is the same code that's in the repo. Run everything from `~/Developer/fsi-scraper` with the venv on.

The dialogues came first, in P6-12. The exercises got their own row, P6-18.

| Thing | Value |
| --- | --- |
| Roadmap row | P6-13 |
| Repo | `fsi-scraper` |
| Book | *Português para principiantes*, University of Wisconsin–Madison |
| License | CC BY-NC-SA 4.0. Credit UW-Madison, non-commercial, keep it behind a login |
| Where to get the EPUB | [Item page](https://openlibrary-repo.ecampusontario.ca/jspui/handle/123456789/861), the EPUB3 row (55.87 MB) |
| EPUB on the Mac | `~/Developer/fsi-scraper/.cache/ppp/ppp.epub` (git-ignored) |
| Lição pages inside it | `OEBPS/chapter-001-licao-1.xhtml` to `OEBPS/chapter-059-licao-30.xhtml` |
| Scripts | `scripts/ppp_vocabulary.py`, `scripts/ppp_helpers.py`, `scripts/ppp_grammar.py` |
| Output | `.cache/ppp/vocabulary.json`, `.cache/ppp/grammar.json` (git-ignored) |

## Part 1: get set up

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

```
git pull
```

Check the EPUB is where the scripts look for it:

```
ls -lh .cache/ppp/ppp.epub
```

I should see: one file, about 55M. If it's not there, download the EPUB3 from the item page, then:

```
mkdir -p .cache/ppp
```

```
mv ~/Downloads/<the epub file name> .cache/ppp/ppp.epub
```

The EPUB has the real MP3s inside it. The PDF only links to the audio on the website, so the EPUB is the one to use.

## Part 2: look at a lição before writing anything

I didn't write a script first. I opened Lição 1 at the Python prompt to see how the page is built.

```
python3 -i
```

Wait for `>>>`, then one line at a time:

```
import zipfile
from bs4 import BeautifulSoup
epub = zipfile.ZipFile(".cache/ppp/ppp.epub")
pages = sorted(n for n in epub.namelist() if "-licao-" in n)
len(pages), pages[0], pages[-1]
```

I should see:

```
(30, 'OEBPS/chapter-001-licao-1.xhtml', 'OEBPS/chapter-059-licao-30.xhtml')
```

The section headings on Lição 1:

```
sp = BeautifulSoup(epub.read(pages[0]), "html.parser")
[" ".join(h.get_text().split()) for h in sp.find_all("h3")]
```

I should see 16 headings, from `Learning Objectives – Objetivos da Lição` through grammar (`Subject Pronouns`, `The verbs ser and estar…`, `Gender`, articles, answering questions) and vocabulary (`Countries – Países` down to `Expressions – Expressões`).

How much is on the page:

```
len(sp.find_all("table")), len(sp.find_all("ul")), len(sp.find_all("li")), len(sp.find_all("audio"))
```

I should see: `(26, 14, 136, 88)`. 26 tables, 14 lists, 136 list items, 88 audio tags.

Where the audio sits:

```
sp.find("audio").find_parent("li")
```

I should see:

```
<li>zero <i><i>[zero] </i></i><audio class="wp-audio-shortcode" controls="controls" id="audio-0-1644"><source src="assets/L01_001_Zero.mp3" type="audio/mpeg"/><a href="https://wisc.pb.unizin.org/portuguese/wp-content/uploads/sites/23/2016/08/L01_001_Zero.mp3">https://wisc.pb.unizin.org/portuguese/wp-content/uploads/sites/23/2016/08/L01_001_Zero.mp3</a></audio></li>
```

Three things I learned from that one line:

- **The vocabulary is in lists, not tables.** One `<li>` is one word.
- **The English is in square brackets**, and the tag around it changes. Here it's `<i><i>`. On `quatro` it's `quatro <em>[</em><i><i>four] </i></i>`, with only the `[` in `<em>`. So split on the `[`, not on the tag.
- **The `<audio>` has a link inside it**, and the link's text is the whole web address. Grab all the text in the `<li>` and the address gets glued onto the word. So skip any text inside `<audio>`.

```
exit()
```

## Part 3: the vocabulary script

```
nvim scripts/ppp_vocabulary.py
```

The whole file, as I first committed it:

```python
"""Pull vocabulary words from the Português para principiantes lições (P6-13)."""
import json
import re
import zipfile
from pathlib import Path

from bs4 import BeautifulSoup

EPUB = Path(".cache/ppp/ppp.epub")
OUT = Path(".cache/ppp/vocabulary.json")


def parse_li(li):
    text = "".join(t for t in li.find_all(string=True) if not t.find_parent("audio"))
    text = " ".join(text.split())
    pt, _, en = text.partition("[")
    src = li.find("source")
    return {
        "pt": pt.strip(),
        "en": en.rstrip("]").strip() or None,
        "audio": src.get("src") if src else None,
    }


def main():
    epub = zipfile.ZipFile(EPUB)
    pages = sorted(n for n in epub.namelist() if "-licao-" in n)

    words = []
    for name in pages:
        licao = int(re.search(r"licao-(\d+)", name).group(1))
        soup = BeautifulSoup(epub.read(name), "html.parser")

        for li in soup.find_all("li"):
            rec = parse_li(li)
            if not rec["en"]:
                continue
            h = li.find_previous("h3")
            words.append({
                "licao": licao,
                "section": h.get_text(strip=True) if h else None,
                **rec,
            })

    OUT.write_text(json.dumps(words, ensure_ascii=False, indent=2))
    with_audio = sum(1 for w in words if w["audio"])
    print(len(words), "words |", with_audio, "with audio | written to", OUT)


if __name__ == "__main__":
    main()
```

What each part does:

| Part | Why |
| --- | --- |
| `if not t.find_parent("audio")` | Skips the web address inside the `<audio>` tag |
| `" ".join(text.split())` | Squashes the page's spacing and line breaks into single spaces |
| `text.partition("[")` | Splits on the bracket, whatever tag is around it |
| `if not rec["en"]: continue` | The rule: **a word is a `<li>` with a `[` in it.** Learning Objectives and grammar notes have no `[`, so they drop out |
| `li.find_previous("h3")` | The section heading the word sits under |
| `ensure_ascii=False` | Keeps `ç`, `ã`, `ê` readable instead of `\u00e7` |

Run it with `-i`, so Python stays open after it finishes:

```
python -i scripts/ppp_vocabulary.py
```

I should see:

```
1798 words | 1613 with audio | written to .cache/ppp/vocabulary.json
```

Before trusting the rule, I checked it didn't throw away any audio. At the `>>>`, this counts every `<li>` in the 30 lições, how many have English, how many don't, and how many without English still have a clip:

```
epub = zipfile.ZipFile(EPUB)
pages = sorted(n for n in epub.namelist() if "-licao-" in n)
recs = [parse_li(li) for p in pages for li in BeautifulSoup(epub.read(p), "html.parser").find_all("li")]
len(recs), sum(1 for r in recs if r["en"]), sum(1 for r in recs if not r["en"]), sum(1 for r in recs if not r["en"] and r["audio"])
```

I should see: `(2032, 1798, 234, 0)`. The rule drops 234 items and **loses 0 clips**.

```
exit()
```

```
head -30 .cache/ppp/vocabulary.json
```

I should see records with `licao`, `section`, `pt`, `en` and `audio` (like `assets/L01_001_Zero.mp3`), with the accents readable.

Commit:

```
git add scripts/ppp_vocabulary.py
```

```
git commit -m "Add ppp_vocabulary.py: pull lição vocabulary + word audio from the EPUB"
```

```
git push
```

(`.cache/` is in `.gitignore`, so the EPUB and the JSON never go into Git. Only the script does.)

## Part 4: the helpers for looking at tables

Lição 1 alone has 26 tables, and they don't share one layout. Before deciding anything, I wanted a way to look at any table and sort every table into a bucket. Pasting these into the prompt every session scrambled them, so they live in a file.

```
nvim scripts/ppp_helpers.py
```

The whole file:

```python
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
```

| Function | What it does |
| --- | --- |
| `cell_text` | A cell's text with the page's own spacing. `get_text(strip=True)` glued words together, and `get_text(" ")` split words like `dinheir<b>o</b>` in two |
| `table_pairs` | Pulls `Portuguese [English]` pairs out of a table, from the same cell or the next one. Anything it can't pair goes in `extra` |
| `kind` | Sorts a table: `pairs`, `title` (one row, all capitals), `header` (one row), `grid` (short cells, no English), `grid_labeled` (grid with a capitals row on top), or `other` |
| `show` | Prints a lição's tables by number, with their kind and their rows |

Start it:

```
python -i scripts/ppp_helpers.py
```

Wait for `>>>`. Count every table in the 30 lições by kind:

```
Counter(kind(t) for p in pages for t in BeautifulSoup(epub.read(p), "html.parser").find_all("table"))
```

I should see:

```
Counter({'pairs': 334, 'grid': 71, 'header': 67, 'other': 48, 'title': 29, 'grid_labeled': 8})
```

Look at a table. `pages[n - 1]` is Lição n, so this is Lição 5, tables 0 and 1:

```
show(pages[4], [0, 1])
```

I should see:

```
--- 5.xhtml table 0 title
['-AR: FAL/AR']
--- 5.xhtml table 1 grid
['Eu falei', 'Nós falamos']
['Você, ele, ela falou', 'Vocês, eles, elas falaram']
```

How `kind()` got to those numbers:

- The first version allowed 3 words per grid cell. That put 92 tables in "other", including grids like the one above, because `Você, ele, ela falou` is 4 words. I raised it to 4, then to 5 for Lição 6's 2×2s.
- Then Lição 15 table 3 (`ficar > fico = fique, fique, fiquemos, fiquem`) counted as a grid. A grid cell now can't have `>` in it or start with `=`.
- That took "other" from 92 to 48. I went through all 48 with `show()` and gave every one a decision. Those decisions are step 4 of the grammar script.

```
exit()
```

Commit:

```
git add scripts/ppp_helpers.py
```

```
git commit -m "Add ppp_helpers.py: table survey helpers for the lição grammar tables"
```

```
git push
```

## Part 5: what the grammar gets saved as

Decided before writing the grammar script:

- Every conjugation form gets **person, form, lição and section**.
- **Verb** only when the book names it. A bare grid leaves it blank.
- **Tense** is the `<h3>` heading in the book's own words, unless the table names its own tense.
- Endings tables (`-ei`, `-emos`) are saved as `ending`, not `form`.
- Tables that pair cleanly are saved as pairs.
- Forms are saved **exactly as printed**: pronouns, `!` and `*` kept. Only real typos get fixed.

Person comes from where the form sits:

| Layout | Person by position |
| --- | --- |
| 2×2 | top left eu, top right nós, bottom left você/ele/ela, bottom right vocês/eles/elas |
| 4 rows | eu, você/ele/ela, nós, vocês/eles/elas, top to bottom |
| Commands (Lição 13) | você, nós, vocês |

## Part 6: grammar step 1, walk every table

```
nvim scripts/ppp_grammar.py
```

The whole file for this step:

```python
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
```

`find_all(["h3", "table"])` gets both kinds of tag in page order, so `section` always holds the last heading the loop passed. That's how every table knows its section. `index` restarts at 0 on each page, so it matches the table numbers `show()` uses.

```
python scripts/ppp_grammar.py
```

I should see the same counts as the helpers:

```
pairs 334
grid 71
header 67
other 48
title 29
grid_labeled 8
```

If the numbers match, the numbering is right. That matters, because every decision is written as lição/table, and an off-by-one would give one table another table's rule.

```
git add scripts/ppp_grammar.py
```

```
git commit -m "Add ppp_grammar.py: walk every lição table with its section"
```

```
git push
```

## Part 7: grammar step 2, the clean pair tables

In `scripts/ppp_grammar.py`, the import line at the top changes to:

```python
from ppp_helpers import epub, pages, kind,  table_pairs
```

Delete the `from collections import Counter` line (the new ending doesn't use it).

Add this between `tables()` and `if __name__`, with two empty lines above and below:

```python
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
```

And replace the `if __name__` block with:

```python
if __name__ == "__main__":
    records = list(pair_records())
    print(len(records), "pairs")
    print(len({(r["licao"], r["table"]) for r in records}), "tables")
    print(sum(1 for r in records if not r["pt"] or not r["en"]), "with an empty side")
    for r in records[:3]:
        print(r)
```

`pairs, _ = table_pairs(t)`: a table only counts as `pairs` when there's nothing left over, so the leftovers (`_`) are ignored.

```
python scripts/ppp_grammar.py
```

I should see:

```
1034 pairs
334 tables
0 with an empty side
{'licao': 1, 'table': 1, 'section': 'Subject Pronouns – Os pronomes subjetivos', 'type': 'pair', 'pt': 'Eu', 'en': 'I'}
{'licao': 1, 'table': 1, 'section': 'Subject Pronouns – Os pronomes subjetivos', 'type': 'pair', 'pt': 'Nós', 'en': 'we'}
{'licao': 1, 'table': 1, 'section': 'Subject Pronouns – Os pronomes subjetivos', 'type': 'pair', 'pt': 'Você', 'en': 'you'}
```

334 tables means no clean table got missed. 0 with an empty side means every bracket split worked. The samples start at table 1 because Lição 1's table 0 is a header.

```
git add scripts/ppp_grammar.py
```

```
git commit -m "ppp_grammar.py: pull the clean pair tables (1,034 pairs from 334 tables)"
```

```
git push
```

## Part 8: grammar step 3, the conjugation grids

Before writing rules, I counted the 79 grids (71 `grid` + 8 `grid_labeled`) by shape. 61 were 2×2. The other 18:

| Lição/table | What it is |
| --- | --- |
| 13/29–32 | Commands: verb in capitals, then you, nós, vocês (`IR`, `vá!`, `*vamos!`, `vão!`) |
| 15/0 | The `que` table: `-AR -ER -IR` on top, then the eu form it's built from, then 4 `que` rows |
| 15/2, 29/6–8 | Verbs across the top row, then 4 person rows |
| 21/0–1, 22/0–1 | Same, but the top cell is `verb = built-from` (`falar = falaram`) |
| 26/2, 26/4 | Diminutives, not conjugations (step 4) |
| 28/0 | Personal infinitive: 4 rows, no verb row. The eu form is the verb |
| 29/2, 29/5 | Verbs in a title table, tenses in a header table, then the grid. Two columns per verb |

Then I looked at what sits right before each 2×2. 21 come after a title (`-AR: FAL/AR`). 20 come after a one-row pair in capitals that names the verb (`CRER (em) [to believe]`), 16 in Lição 3 and 4 in Lição 10. In Lição 10 the pair's English also names the tense (`to bring] in the Present Indicative`). The rest are bare.

Each layout below goes in `scripts/ppp_grammar.py` above `if __name__`, and gets checked at the prompt. The `if __name__` block doesn't change in this step.

### 8a: title + 2×2 (Lições 5, 6)

Import line at the top becomes:

```python
from ppp_helpers import epub, pages, kind,  table_pairs, cell_text
```

Add:

```python
PERSONS_2X2 = ["eu", "nós", "você/ele/ela", "vocês/eles/elas"]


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
```

`zip(ts, ts[1:])` walks the tables in pairs: each one with the table right after it. `verb_from_title` turns `-AR: FAL/AR` into `falar`, and keeps `ser/ir` as one verb.

Check:

```
python -i scripts/ppp_grammar.py
```

Wait for `>>>`, then:

```
len(list(title_grid_records()))
```

```
next(title_grid_records())
```

I should see `84`, then:

```
{'licao': 5, 'table': 1, 'section': 'Preterite Perfect – O Pretérito perfeito', 'type': 'form', 'verb': 'falar', 'tense': 'Preterite Perfect – O Pretérito perfeito', 'person': 'eu', 'form': 'Eu falei'}
```

```
exit()
```

```
git add scripts/ppp_grammar.py
```

```
git commit -m "step 3: forms from title + 2x2 grids (Lições 5, 6)"
```

```
git push
```

### 8b: capitals pair + 2×2 (Lições 3, 10)

Add:

```python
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
```

- `pt.split()[0].isupper()` is the check that the pair is a verb name in capitals. Lição 6/23's pair before it (a list of gerunds) and 21/24's (a full sentence) fail it, so they stay bare.
- `pt.split()[0].lower()` turns `CRER (em)` into `crer`. The `(em)` is still in the step 2 pair.
- Lição 10 takes the tense from the English after ` in the `.

```
python -i scripts/ppp_grammar.py
```

```
len(list(pair_grid_records()))
```

```
next(pair_grid_records())
```

I should see `80`, then:

```
{'licao': 3, 'table': 5, 'section': 'Irregular Verbs in the Present Indicative – Verbos irregulares no presente do indicativo', 'type': 'form', 'verb': 'crer', 'tense': 'Irregular Verbs in the Present Indicative – Verbos irregulares no presente do indicativo', 'person': 'eu', 'form': 'Eu creio'}
```

```
exit()
```

```
git add scripts/ppp_grammar.py
```

```
git commit -m "step 3: forms from capitals pair + 2x2 grids (Lições 3, 10)"
```

```
git push
```

### 8c: bare 2×2

Add:

```python
TYPOS = {"incluimos": "incluímos"}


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
```

- `done` skips the 2×2s the two layouts above already read.
- `licao == 26` skips Lição 26's 2×2s. They're diminutives (step 4).
- A table where every cell starts with `-` is saved as `ending`.
- `TYPOS` fixes `incluimos` (13/33) to `incluímos`.

```
python -i scripts/ppp_grammar.py
```

```
len(list(bare_grid_records()))
```

```
from collections import Counter
```

```
Counter(r["type"] for r in bare_grid_records())
```

I should see `72`, then `Counter({'form': 64, 'ending': 8})`.

```
exit()
```

```
git add scripts/ppp_grammar.py
```

```
git commit -m "step 3: forms from bare 2x2 grids, endings flagged, typo fix"
```

```
git push
```

### 8d: verb row + 4 person rows (15/2, 29/6–8)

`TYPOS` becomes (adds the `INLFUIR` typo in 29/6):

```python
TYPOS = {"incluimos": "incluímos", "inlfuir": "influir"}
```

Add:

```python
VERB_ROW_TABLES = {(15, 2), (29, 6), (29, 7), (29, 8)}


PERSONS_ROWS = ["eu", "você/ele/ela", "nós", "vocês/eles/elas"]


def verb_row_records():
    for licao, index, section, t in tables():
        if (licao, index) not in VERB_ROW_TABLES:
            continue
        rows = [[cell_text(c) for c in r.find_all(["td", "th"])]
                for r in t.find_all("tr")]
        for verb, col in zip(rows[0], zip(*rows[1:])):
            verb = TYPOS.get(verb.lower(), verb.lower())
            for person, form in zip(PERSONS_ROWS, col):
                yield {"licao": licao, "table": index, "section": section,
                       "type": "form", "verb": verb, "tense": section,
                       "person": person, "form": TYPOS.get(form, form)}
```

`zip(rows[0], zip(*rows[1:]))` pairs each verb in the top row with its column underneath.

```
python -i scripts/ppp_grammar.py
```

```
len(list(verb_row_records()))
```

```
next(verb_row_records())
```

I should see `68`, then:

```
{'licao': 15, 'table': 2, 'section': 'The presente subjunctive – O presente do subjuntivo', 'type': 'form', 'verb': 'dar', 'tense': 'The presente subjunctive – O presente do subjuntivo', 'person': 'eu', 'form': 'dê'}
```

Rows 2 and 3 both say `dê`. That's right: in the subjunctive the eu and ele forms are the same.

```
exit()
```

```
git add scripts/ppp_grammar.py
```

```
git commit -m "step 3: forms from verb row + 4 person rows (15/2, 29/6-8)"
```

```
git push
```

### 8e: the rest of step 3

From here I stopped adding pieces by hand in Neovim (see "What broke") and swapped in the whole file instead:

```
pbcopy < scripts/ppp_grammar.py
```

then, with the full new version saved to Downloads, swap it in:

```
mv ~/Downloads/ppp_grammar.py scripts/ppp_grammar.py
```

What changed in this step. `TYPOS` becomes (adds `Presente Indicative` from 29/1 and 29/4):

```python
TYPOS = {"incluimos": "incluímos", "inlfuir": "influir",
         "Presente Indicative": "Present Indicative"}
```

`VERB_ROW_TABLES` adds Lições 21 and 22, and `verb_row_records` now keeps the `built_from` part:

```python
VERB_ROW_TABLES = {(15, 2), (29, 6), (29, 7), (29, 8),
                   (21, 0), (21, 1), (22, 0), (22, 1)}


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
```

New: commands (13/29–32), the personal infinitive (28/0), the title + header + grid tables (29/2, 29/5) and the `que` table (15/0):

```python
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
```

- `verbs[j // 2]` in `title_header_grid_records`: each verb has two columns, so columns 0 and 1 are verb 0, columns 2 and 3 are verb 1, and so on. The tense comes from the header column, because the two tenses sit side by side.
- `group` keeps `-AR`, `-ER` or `-IR` on the `que` table's forms, since it names an ending group, not a verb.

```
python -i scripts/ppp_grammar.py
```

```
len(list(verb_row_records())), len(list(command_records())), len(list(personal_infinitive_records())), len(list(title_header_grid_records())), len(list(que_records()))
```

I should see: `(128, 12, 20, 48, 12)`.

```
[r for r in verb_row_records() if r["built_from"]][0]
```

```
next(command_records())
```

```
next(title_header_grid_records())
```

I should see:

```
{'licao': 21, 'table': 0, 'section': 'The future subjunctive – O futuro do subjuntivo', 'type': 'form', 'verb': 'falar', 'tense': 'The future subjunctive – O futuro do subjuntivo', 'person': 'eu', 'form': 'falar', 'built_from': 'falaram'}
{'licao': 13, 'table': 29, 'section': 'Formal commands – Os imperativos formais', 'type': 'form', 'verb': 'ir', 'tense': 'Formal commands – Os imperativos formais', 'person': 'você', 'form': 'vá!'}
{'licao': 29, 'table': 2, 'section': 'Irregular verb conjugations in the present indicative – Conjugações irregulares de verbos no presente do indicativo', 'type': 'form', 'verb': 'recear', 'tense': 'Present Indicative', 'person': 'eu', 'form': 'receio'}
```

```
exit()
```

```
git diff --stat
```

```
git add scripts/ppp_grammar.py
```

```
git commit -m "step 3 done: built-from, commands, personal infinitive, 29/2 and 29/5, que table"
```

```
git push
```

Step 3 total: 84 + 80 + 72 + 128 + 12 + 20 + 48 + 12 = 456 records (448 forms, 8 endings).

## Part 9: grammar step 4, the 48 "other" tables

Every "other" table got its own decision, so each kind of table has a small handler, and `OTHER_TABLES` says which handler reads which lição/table. Add `import re` at the top, then this whole block above `if __name__`:

<details>
<summary>The code (266 lines, from commit 80c5f1c)</summary>

```python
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
```

</details>

The decisions, by table:

| Tables | Saved as |
| --- | --- |
| 19/1, 3, 4, 6, 8 | 2×2 forms with English two cells over (column 1 with 3, column 2 with 4) |
| 15/3 | the four forms of `ficar > fico = fique…`, verb named, `fico` as `built_from` |
| 17/7 | every tense of haver, tense from column 1, English attached |
| 15/1 | rule examples from irregular stems (`dizer (digo) = diga`) |
| 15/4, 15/5 | rule examples written with an arrow (`pagar > pago = pague`) |
| 5/7–9, 11/8–10 | rule examples written with a dash (`servir – sirvo, serve`) |
| 15/21, 17/1, 17/2, 4/15, 12/19, 13/5, 14/7, 16/6, 28/4, 28/5 | pairs that share one English (two ways to say it) |
| 1/11, 1/15, 1/16, 3/0, 4/0 | pairs with gender (and singular/plural) attached |
| 1/6 | SER vs ESTAR: every example a pair, with its side and the rule label it sits under |
| 20/0, 20/1 | pairs marked "before BUT" / "after BUT" |
| 5/6, 4/12 | pairs with no brackets on the English |
| 6/24, 6/26 | pairs with the `(1)`, `(2)` numbers taken off |
| 24/10 | normal pair after fixing a missing `[` |
| 9/1 | pronoun, long form and English (`me`, `a mim`, `[to me]`) |
| 26/0–4 | diminutives, Portuguese only |
| 17/4 | Portuguese examples only |
| 17/0, 29/9 | English-only notes |

Book typos fixed in `TEXT_FIXES`: 19/8 `ela, trouxera`, 5/8 `vocês, tocaram` and `vocês ficou`, 20/0 English → Chinese, and 24/10's missing `[`.

```
python -i scripts/ppp_grammar.py
```

```
len(list(other_records()))
```

```
from collections import Counter
```

```
Counter(r["type"] for r in other_records())
```

I should see `237`, then:

```
Counter({'pair': 150, 'form': 39, 'rule_example': 29, 'diminutive': 15, 'note': 2, 'example': 2})
```

```
exit()
```

```
git add scripts/ppp_grammar.py
```

```
git commit -m "step 4: the other tables (pairs, labels, rule examples, diminutives, notes)"
```

```
git push
```

## Part 10: grammar step 5, write grammar.json

Decided: **one file** with a `type` field, not one file per type, so the loader has one place to read. Records of the same type all get the same fields, and a field a record doesn't use is `null`.

Add at the top:

```python
import json
from collections import Counter
from pathlib import Path
```

Add above `if __name__`:

```python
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
```

Replace the `if __name__` block:

```python
if __name__ == "__main__":
    records = all_records()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2))
    print(len(records), "records written to", OUT)
    for kind_of, n in Counter(r["type"] for r in records).most_common():
        print(" ", kind_of, n)
    print(len({(r["licao"], r["table"]) for r in records}), "tables")
    print("tables read twice:", read_twice() or "none")
```

`read_twice` is the safety check that no table got picked up by two steps, which would double its records.

```
python scripts/ppp_grammar.py
```

I should see:

```
1727 records written to .cache/ppp/grammar.json
  pair 1184
  form 487
  rule_example 29
  diminutive 15
  ending 8
  note 2
  example 2
457 tables
tables read twice: none
```

```
head -30 .cache/ppp/grammar.json
```

```
git add scripts/ppp_grammar.py
```

```
git commit -m "step 5: write grammar.json (1,727 records)"
```

```
git push
```

At this point I marked P6-13 Done and moved the exercises to a new row, P6-18.

## Part 11: two vocabulary fixes that came from P6-16 and P6-18

### 11a: broken clips (from P6-16)

93 of the EPUB's 1,634 MP3s aren't audio. They're saved web error pages, all under 1 KB (80 say "500 Internal Server Error", 13 say "404 Not Found"). The smallest real clip is 13,279 bytes. Downloading them again didn't work: `curl` got a CloudFront "403 Request blocked", and the site doesn't serve those old addresses anymore. So the vocabulary script sets those words to `audio: null`.

In `scripts/ppp_vocabulary.py`, add under `OUT = ...`:

```python
STUB_BYTES = 1024


def broken_clips(epub):
    return {
        Path(i.filename).name
        for i in epub.infolist()
        if i.filename.lower().endswith(".mp3") and i.file_size < STUB_BYTES
    }
```

In `main()`, after `pages = ...`:

```python
    broken = broken_clips(epub)
```

after `words = []`:

```python
    dropped = 0
```

after the `if not rec["en"]: continue` lines:

```python
            if rec["audio"] and Path(rec["audio"]).name in broken:
                rec["audio"] = None
                dropped += 1
```

and after the first `print`:

```python
    print(len(broken), "broken clips in the EPUB |", dropped, "words set to no audio")
```

```
python scripts/ppp_vocabulary.py
```

I should see:

```
1798 words | 1519 with audio | written to .cache/ppp/vocabulary.json
93 broken clips in the EPUB | 94 words set to no audio
```

```
git add scripts/ppp_vocabulary.py
```

```
git commit -m "ppp_vocabulary: skip broken clips (error pages under 1 KB) for P6-16"
```

```
git push
```

### 11b: 8 words that belong to an exercise (from P6-18)

Exercise 13.3 B has an ad with a word list, and those 8 words (acender, a loucura, apagar, a razão, cubra, a toalha, o forno, a vela) were getting filed as vocabulary under "Expressions – Expressões". Lists under a "Practice – Prática" heading now stay with the exercise.

Add under `OUT = ...`:

```python
PRACTICE = re.compile(r"Pra?c?tice\s*[–-]\s*Prática")
```

In `main()`, after `dropped = 0`:

```python
    skipped = 0
```

after the `if not rec["en"]: continue` lines:

```python
            head = li.find_previous(["h2", "h3", "h4", "h5"])
            if head and head.name == "h5" and PRACTICE.search(head.get_text()):
                skipped += 1
                continue
```

and at the end of `main()`:

```python
    print(skipped, "words left to exercises.json (practice sections)")
```

The whole file after both fixes:

<details>
<summary>The whole file (scripts/ppp_vocabulary.py, commit 54d2361)</summary>

```python
"""Pull vocabulary words from the Português para principiantes lições (P6-13)."""
import json
import re
import zipfile
from pathlib import Path

from bs4 import BeautifulSoup

EPUB = Path(".cache/ppp/ppp.epub")
OUT = Path(".cache/ppp/vocabulary.json")

# P6-18: lists inside a "Practice – Prática" section belong to the exercise
# (13.3 B's ad vocabulary lives in exercises.json), not here.
PRACTICE = re.compile(r"Pra?c?tice\s*[–-]\s*Prática")

# P6-16: 93 mp3s in the EPUB are saved web error pages (500 / 404), not audio.
# They're all under 1 KB; the smallest real clip is about 13 KB.
STUB_BYTES = 1024


def broken_clips(epub):
    return {
        Path(i.filename).name
        for i in epub.infolist()
        if i.filename.lower().endswith(".mp3") and i.file_size < STUB_BYTES
    }


def parse_li(li):
    text = "".join(t for t in li.find_all(string=True) if not t.find_parent("audio"))
    text = " ".join(text.split())
    pt, _, en = text.partition("[")
    src = li.find("source")
    return {
        "pt": pt.strip(),
        "en": en.rstrip("]").strip() or None,
        "audio": src.get("src") if src else None,
    }


def main():
    epub = zipfile.ZipFile(EPUB)
    pages = sorted(n for n in epub.namelist() if "-licao-" in n)
    broken = broken_clips(epub)

    words = []
    dropped = 0
    skipped = 0
    for name in pages:
        licao = int(re.search(r"licao-(\d+)", name).group(1))
        soup = BeautifulSoup(epub.read(name), "html.parser")

        for li in soup.find_all("li"):
            rec = parse_li(li)
            if not rec["en"]:
                continue
            head = li.find_previous(["h2", "h3", "h4", "h5"])
            if head and head.name == "h5" and PRACTICE.search(head.get_text()):
                skipped += 1
                continue
            if rec["audio"] and Path(rec["audio"]).name in broken:
                rec["audio"] = None
                dropped += 1
            h = li.find_previous("h3")
            words.append({
                "licao": licao,
                "section": h.get_text(strip=True) if h else None,
                **rec,
            })

    OUT.write_text(json.dumps(words, ensure_ascii=False, indent=2))
    with_audio = sum(1 for w in words if w["audio"])
    print(len(words), "words |", with_audio, "with audio | written to", OUT)
    print(len(broken), "broken clips in the EPUB |", dropped, "words set to no audio")
    print(skipped, "words left to exercises.json (practice sections)")


if __name__ == "__main__":
    main()
```

</details>

```
python scripts/ppp_vocabulary.py
```

I should see:

```
1790 words | 1519 with audio | written to .cache/ppp/vocabulary.json
93 broken clips in the EPUB | 94 words set to no audio
8 words left to exercises.json (practice sections)
```

```
git add scripts/ppp_vocabulary.py
```

```
git commit -m "ppp_vocabulary: leave practice-section words to exercises.json (13.3 B)"
```

```
git push
```

## Part 12: P6-13 reopened, the explanation text

While doing P6-18, I found that all 1,727 grammar records came from tables. The paragraphs that explain the grammar weren't saved anywhere, and that's the part that teaches. So I reopened P6-13 instead of making a new row.

Decided:

- Explanation text goes **inside `grammar.json`** as `type: "explanation"`, with the words in `text`. Bold stays marked as `**…**`.
- **Every record gets `order`**, counting up through each lição in page order. Sort by `(licao, order)` and the page comes back: explanation, table, explanation, table.
- **Sub-headings (`<h4>`) are a field, not rows.** Every record gets `subsection`, the `<h4>` above it or `null`, so every row can be found by its sub-heading.
- **Learning Objectives boxes are saved** as the first rows of each lição.
- Text in shaded boxes outside a table is saved next to its table.
- **The 99 tables that had no records** (labels like `SER`, "Singular Plural") are saved as explanation rows, cells joined with ` | `.
- The "Parabéns a você" song (18/33) stays out. It's in `readings.json` (P6-15).
- No typo fixes in the explanation text.

This step needs `scripts/ppp_exercises.py` from P6-18, because it reuses that file's way of finding exercises so exercise text doesn't land in grammar.

The imports at the top become:

```python
import copy
import json
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

from ppp_helpers import epub, pages, kind,  table_pairs, cell_text
from ppp_exercises import Lesson, blocks, marked, PRACTICE
```

Add above `if __name__`:

<details>
<summary>The code (194 lines, from commit f3b7cb3)</summary>

```python
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")


INLINE = ("strong", "b", "em", "i", "span", "a", "sup", "sub", "br", "u")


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
```

</details>

Replace the `if __name__` block:

```python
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
```

The whole file after this step: [scripts/ppp_grammar.py](https://github.com/CravenCraven/fsi-scraper/blob/main/scripts/ppp_grammar.py) (commit `f3b7cb3`).

```
python scripts/ppp_grammar.py
```

It takes about 20 seconds. I should see:

```
2444 records written to .cache/ppp/grammar.json
  pair 1184
  explanation 717
  form 487
  rule_example 29
  diminutive 15
  ending 8
  note 2
  example 2
457 tables with records
tables read twice: none

explanation records:
  Learning Objectives: 237
  text on the grammar pages: 339
  from tables with no records: 99
  after an exercise: 42
  tables left out (song): 1
404 records under a sub-heading
```

The old 1,727 records come out with the same values, just with `order` and `subsection` added. And every bit of text on the grammar pages (2,394 strings) is in some record.

```
git add scripts/ppp_grammar.py
```

```
git commit -m "grammar: add explanation rows, order and subsection fields"
```

```
git push
```

## Part 13: mark it done

The Tracker sheet (Modules row 102 and the Change log) and the project `roadmap.json` were updated for me. The website roadmap I swap in myself:

```
cd ~/Developer/projectpattie
```

```
mv ~/Downloads/roadmap.json src/data/roadmap.json
```

```
git diff src/data/roadmap.json
```

I should see: one change, P6-13 from `"Partly"` to `"Done"`.

```
npm run build
```

```
git add src/data/roadmap.json
```

```
git commit -m "roadmap: P6-13 done"
```

```
git push
```

## Rebuild everything from scratch

On a new machine, or to check nothing drifted:

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

```
python scripts/ppp_vocabulary.py
```

I should see:

```
1790 words | 1519 with audio | written to .cache/ppp/vocabulary.json
93 broken clips in the EPUB | 94 words set to no audio
8 words left to exercises.json (practice sections)
```

```
python scripts/ppp_grammar.py
```

I should see the same printout as Part 12.

## What broke

1. **The pasted helpers scrambled.** Pasting the helper functions into the Python prompt every session mangled them. Fix: put them in `scripts/ppp_helpers.py` and start it with `python -i`.
2. **The file wrote itself.** To make the helpers file I copied the helpers, then copied the `pbpaste > scripts/ppp_helpers.py` command from the chat. That replaced the helpers on my clipboard, so the file ended up holding the command. Copy the thing you're pasting last.
3. **`OEBPS/OEBPS/`.** `show()` first read `epub.read(f"OEBPS/{chapter}")`, but the page names already start with `OEBPS/`, so it looked for a file that doesn't exist. Fix, in Neovim on that line: `:s#OEBPS/{chapter}#{chapter}#`.
4. **The 3-word limit.** `Você, ele, ela falou` is 4 words, so real conjugation grids landed in "other". Raised to 5.
5. **15/3 counted as a grid.** `ficar > fico = fique` is short enough to look like a grid. A grid cell now can't have `>` or start with `=`.
6. **Two `if __name__` blocks and a missing function.** Adding step 2 by hand in Neovim, the new `if __name__` block went in, the old one stayed, and `pair_records` never made it into the file:
   ```
   NameError: name 'pair_records' is not defined
   ```
   The code was right, it just wasn't where it was supposed to be. Fix: delete the old block (cursor on it, `4dd`), add the function between `tables()` and `if __name__`. After this happened again, I switched to swapping in whole files (Part 8e).
7. **Typing test lines too early.** `python -i` runs the whole file first. Test lines typed before `>>>` shows up go to the terminal, not Python. Wait for `>>>`.
8. **`python scripts/...` inside Python.** Typed at `>>>`, it's a `SyntaxError`. It's a terminal command, so `exit()` first.
9. **A loop at the prompt needs an empty line after it**, or Python sits at `...` waiting for more.
10. **My guesses were wrong twice.** I thought Lição 13's labeled grids were 4-row grids. They're single-column commands. I thought Lição 3's 2×2s after a pair table might not be conjugations. They're the irregular present, with the verb named right above. Looking first (`show()`) is what caught both.
11. **The explanation text was missing.** Every grammar record came from a table, so the part that teaches wasn't saved. Reopened P6-13 (Part 12).
12. **8 exercise words in the vocabulary** (Part 11b).
13. **93 "clips" that are error pages** (Part 11a).

## Things to know

- **Book typos fixed in code:** `INLFUIR`, `incluimos`, `Presente Indicative` (`TYPOS`); 19/8, 5/8 (twice), 20/0, 24/10 (`TEXT_FIXES`). Everything else is kept as printed, including the `!` and `*` on the Lição 13 commands, the pronouns in the 2×2 cells, and `saber = souber`, `querer = quiser` in Lição 21.
- **`pages[n - 1]` is Lição n.** The list starts counting at 0.
- **`.cache/` is git-ignored.** The EPUB and the JSON stay off GitHub. Only the scripts go in.
- **The book spells it "Pratice" in places** (Lições 18, 19, 22, 27, 30), and the dash is sometimes `–` and sometimes `-`. That's why the pattern is `Pra?c?tice\s*[–-]\s*Prática`.

## Commits

| Commit | Date | What |
| --- | --- | --- |
| `e110bb7` | Dec 15 | Add ppp_vocabulary.py: pull lição vocabulary + word audio from the EPUB |
| `3b61fdf` | Dec 16 | Add ppp_helpers.py: table survey helpers for the lição grammar tables |
| `a05bf00` | Dec 16 | Add ppp_grammar.py: walk every lição table with its section |
| `72c3b57` | Dec 16 | ppp_grammar.py: pull the clean pair tables (1,034 pairs from 334 tables) |
| `d1aba69` | Dec 16 | step 3: forms from title + 2x2 grids (Lições 5, 6) |
| `4418fdf` | Dec 16 | step 3: forms from capitals pair + 2x2 grids (Lições 3, 10) |
| `8da9114` | Dec 16 | step 3: forms from bare 2x2 grids, endings flagged, typo fix |
| `982c649` | Dec 16 | step 3: forms from verb row + 4 person rows (15/2, 29/6-8) |
| `60ada2c` | Dec 16 | step 3 done: built-from, commands, personal infinitive, 29/2 and 29/5, que table |
| `80c5f1c` | Dec 16 | step 4: the other tables (pairs, labels, rule examples, diminutives, notes) |
| `96720cd` | Dec 16 | step 5: write grammar.json (1,727 records) |
| `2e23fd1` | Dec 16 | ppp_vocabulary: skip broken clips (error pages under 1 KB) for P6-16 |
| `54d2361` | Dec 17 | ppp_vocabulary: leave practice-section words to exercises.json (13.3 B) |
| `f3b7cb3` | Dec 17 | grammar: add explanation rows, order and subsection fields |

## Results, Dec 17, 2026

| File | Records | Check |
| --- | --- | --- |
| `vocabulary.json` | 1,790 words, 1,519 with audio | matches the prompt tests ✓ |
| `grammar.json` | 2,444 records, 457 tables with records | tables read twice: none ✓ |

P6-13 is Done. Next in order: P6-14, the four preliminary lessons.
