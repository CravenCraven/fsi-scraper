# Runbook: P6-14, the four preliminary lessons of Português para principiantes

Every step I took on Dec 16, 2026 to pull the four preliminary lessons out of the EPUB of *Português para principiantes* and into `prelim.json`. In the order it happened, with what I should see after each one, and what went wrong where it went wrong. The code is the same code that's in the repo.

The lições came first, in P6-13. The readings are next, in P6-15.

| Thing | Value |
| --- | --- |
| Roadmap row | P6-14, "UW-Madison preliminary lessons from EPUB: Português para principiantes, pronunciation (4 lessons)" |
| Repo | `fsi-scraper` (the scripts for this book live here. It is not the FSI course) |
| Book | *Português para principiantes*, University of Wisconsin–Madison |
| License | CC BY-NC-SA 4.0. Credit UW-Madison, non-commercial, keep it behind a login |
| Where to get the EPUB | [Item page](https://openlibrary-repo.ecampusontario.ca/jspui/handle/123456789/861), the EPUB3 row (55.87 MB) |
| EPUB on the Mac | `~/Developer/fsi-scraper/.cache/ppp/ppp.epub` (git-ignored) |
| The four pages inside it | `OEBPS/front-matter-002-first-preliminary-lesson.xhtml` to `OEBPS/front-matter-005-fourth-preliminary-lesson.xhtml` |
| Script | `scripts/ppp_prelim.py` (404 lines, standard library only) |
| Also used | `scripts/ppp_helpers.py` (from P6-13), only to open the EPUB at the prompt |
| Output | `.cache/ppp/prelim.json` (git-ignored), 939 records |
| Commit | `fsi-scraper` `bb99f87` |

| Time (Dec 16) | What |
| --- | --- |
| 2:20 PM | The four pages found (Part 2) |
| 2:22 to 2:31 PM | Looking at the pages (Parts 3 to 10) |
| 4:02 PM | `ppp_prelim.py` committed (Part 14) |

## Part 1: get set up, in the right folder

**What went wrong here.** I was in a different folder and started at the `python -i` line. Wrong folder, no venv. I exited out and redid it from the top. All three lines, in this order:

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

The prompt should now start with `(.venv)` and show `fsi-scraper`. Check the EPUB is there:

```
ls -lh .cache/ppp/ppp.epub
```

I should see: one file, about 55M. If it's not there, the P6-13 runbook (Part 0) has the download steps.

```
python -i scripts/ppp_helpers.py
```

Wait for `>>>`. The helpers open the EPUB as `epub`. If I'm stuck at a Python prompt I didn't mean to be in, Ctrl+D gets out.

## Part 2: find the four pages

Every lição page has `-licao-` in its name, so list the pages that don't:

```
[n for n in epub.namelist() if n.endswith(".xhtml") and "-licao-" not in n]
```

I should see one long list, all run together: the 30 `dialogo` pages, the readings (`chapter-061` to `chapter-075`), `front-cover`, `title-page`, `copyright`, `table-of-contents`, `front-matter-001-preface`, `toc.xhtml`. And these four, not next to each other and not in order:

```
'OEBPS/front-matter-004-third-preliminary-lesson.xhtml'
'OEBPS/front-matter-002-first-preliminary-lesson.xhtml'
'OEBPS/front-matter-005-fourth-preliminary-lesson.xhtml'
'OEBPS/front-matter-003-second-preliminary-lesson.xhtml'
```

Those are the four preliminary lessons. **Nothing gets pasted from that list.** It's only a printout. The path I need is already inside the next step's line.

## Part 3: look at lesson 1

Still at `>>>`. Four lines, one at a time, in this order.

```
import re
```

```
page = epub.read("OEBPS/front-matter-002-first-preliminary-lesson.xhtml").decode("utf-8")
```

**What went wrong here.** I skipped that `page = ...` line. The next two lines then both failed with:

```
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
NameError: name 'page' is not defined. Did you mean: 'pages'?
```

`pages` is the lição list from the helpers, not what I want. Fix: paste the `page = ...` line, then run the next two again.

```
print(re.findall(r"<h[1-4][^>]*>(.*?)</h[1-4]>", page, re.S))
```

I should see:

```
['2', 'First Preliminary Lesson', 'Pronunciation of Brazilian Portuguese', 'Learning Objectives- Objetivos da Lição', 'Vowels- As vogais', 'Nasals- As vogais nasais', 'Diphthongs- Os ditongos', 'Oral diphthongs- Os ditongos orais', 'Nasal diphthongs- Os ditongos nasais', 'Consonants- As consoantes', 'Summary of the consonants of the Portuguese alphabet and their sound values in Brazilian Portuguese- Resumo das consoantes do alfabeto português e seus valores sonoros em português brasileiro', 'Practice i.1- Prática i.1']
```

The first one, `'2'`, is the chapter number. The book puts it in its own heading tag (`<h3 class="front-matter-number">`).

```
for tag in ["table", "ul", "ol", "audio"]: print(tag, len(re.findall("<" + tag + r"[\s>]", page)))
```

Press Enter twice after that one. I should see:

```
table 57
ul 2
ol 0
audio 0
```

57 tables, 2 bullet lists, no numbered lists, no audio tags.

## Part 4: check for audio another way

No `<audio>` tags doesn't have to mean no audio. Count anything on the page that mentions an MP3:

```
print(len(re.findall(r"\.mp3", page)))
```

I should see: `0`.

## Part 5: look at the first three tables

The HTML is too long to read in the terminal, so write it to a file in `/tmp` and copy the file to the clipboard, from inside Python.

```
tables = re.findall(r"<table.*?</table>", page, re.S)
```

```
open("/tmp/prelim1.txt", "w").write("\n\n".join(tables[:3]))
```

I should see: `1284` (how many characters got written).

```
import os; os.system("pbcopy < /tmp/prelim1.txt")
```

I should see: `0` (the copy worked). Paste it somewhere to read it. The three tables:

```html
<table>
    <tbody>
      <tr><td>h<strong>á</strong></td> <td>m<strong>á</strong></td> </tr>
      <tr><td>c<strong>á</strong></td> <td>p<strong>á</strong></td> </tr>
      <tr><td>l<strong>á</strong></td> <td>v<strong>á</strong></td> </tr>
      <tr><td>d<strong>á</strong></td> <td>ch<strong>á</strong></td> </tr>
    </tbody>
  </table>

<table>
    <tbody>
      <tr><td>nad<strong>a</strong></td> <td>vac<strong>a</strong></td> <td>cam<strong>a</strong></td> </tr>
      <tr><td>mal<strong>a</strong></td> <td>bal<strong>a</strong></td> <td>dam<strong>a</strong></td> </tr>
      <tr><td>fal<strong>a</strong></td> <td>cas<strong>a</strong></td> <td>fulan<strong>a</strong></td> </tr>
      <tr><td>dav<strong>a</strong></td> <td>sal<strong>a</strong></td> <td>manh<strong>a</strong></td> </tr>
    </tbody>
  </table>

<table>
    <tbody>
      <tr><td>s<strong>i</strong></td> <td>t<strong>i</strong>a</td> </tr>
      <tr><td>v<strong>i</strong></td> <td>t<strong>i</strong>t<strong>i</strong>a</td> </tr>
      <tr><td>t<strong>i</strong></td> <td><strong>i</strong>da</td> </tr>
      <tr><td>l<strong>i</strong></td> <td>f<strong>i</strong>la</td> </tr>
      <tr><td>m<strong>i</strong>m<strong>i</strong></td> <td>f<strong>i</strong>ta</td> </tr>
    </tbody>
  </table>
```

Example words, no English, no audio. The letter in bold is the sound being practiced. A word can have it twice (`titia`, `mimi`).

## Part 6: look at what sits around a table

```
i = page.find("Vowels")
```

```
open("/tmp/prelim1.txt", "w").write(page[i:i+4000])
```

I should see: `4000`.

```
os.system("pbcopy < /tmp/prelim1.txt")
```

I should see: `0`. The start of what it copies:

```html
Vowels- As vogais</h2> <p class="nonindent">Brazilian Portuguese has seven basic (oral) vowel sounds.</p> <p class="indent">1.1 <strong>[a]</strong> the “front a,” the most common sound represented by the letter <strong>a</strong>. Similar to the <strong><em>a </em></strong>of <em>f<strong>a</strong>ther</em>.</p> <div class="textbox shaded">
  <table>
    <tbody>
      <tr><td>h<strong>á</strong></td> <td>m<strong>á</strong></td> </tr>
      <tr><td>c<strong>á</strong></td> <td>p<strong>á</strong></td> </tr>
      <tr><td>l<strong>á</strong></td> <td>v<strong>á</strong></td> </tr>
      <tr><td>d<strong>á</strong></td> <td>ch<strong>á</strong></td> </tr>
    </tbody>
  </table>
</div> <p class="indent"><strong>[ɐ]</strong> the “central a,” which occurs in <strong>unstressed</strong><strong>syllables</strong>. Similar to the English sound <em><strong>o </strong></em>in <em>m<strong>o</strong>ney</em> or <em>s<strong>o</strong>me<strong>.</strong></em> Note the sound <strong>[ɐ]</strong> in the final syllable of the following words.</p>
```

What that shows:

- The pattern: a heading, a sentence that names the sound (a number like `1.1`, the sound in `[ ]`, a description), then a table of words inside a `textbox shaded` box.
- The second sound, `[ɐ]`, has no number. It's still under 1.1. So the number has to be carried forward.
- `<strong>unstressed</strong><strong>syllables</strong>`: two bold words with no space between them. A book typo that becomes `unstressedsyllables` when the tags come off.

## Part 7: count all four lessons

```
for n in sorted(x for x in epub.namelist() if "preliminary-lesson" in x): p = epub.read(n).decode("utf-8"); print(n, len(re.findall("<h2", p)), len(re.findall("<table", p)), len(re.findall("<audio", p)), len(re.findall(r"\.mp3", p)))
```

Press Enter twice. I should see:

```
OEBPS/front-matter-002-first-preliminary-lesson.xhtml 5 57 0 0
OEBPS/front-matter-003-second-preliminary-lesson.xhtml 2 36 0 0
OEBPS/front-matter-004-third-preliminary-lesson.xhtml 2 16 0 0
OEBPS/front-matter-005-fourth-preliminary-lesson.xhtml 2 3 0 0
```

The four numbers are `<h2>` headings, tables, audio tags, MP3 links. 57 + 36 + 16 + 3 = 112 tables. No audio in any of the four.

## Part 8: outline all four lessons

Every heading, every sentence (cut at 160 characters) and the first words of every table, for all four pages.

```
out = []
```

```
for n in sorted(x for x in epub.namelist() if "preliminary-lesson" in x): p = epub.read(n).decode("utf-8"); out.append("=== " + n); out += [re.sub(r"<[^>]+>", "", m)[:160].strip() if not m.startswith("<table") else "TABLE " + " | ".join(re.sub(r"<[^>]+>", "", c) for c in re.findall(r"<td[^>]*>(.*?)</td>", m, re.S))[:160] for m in re.findall(r"<h[1-4].*?</h[1-4]>|<p[\s>].*?</p>|<li.*?</li>|<table.*?</table>", p, re.S)]
```

Press Enter twice.

```
open("/tmp/prelim_outline.txt", "w").write("\n".join(out))
```

I should see: `24947`.

```
os.system("pbcopy < /tmp/prelim_outline.txt")
```

I should see: `0`. Three lines from it, from lessons 2, 3 and 4:

```
2.1 When the last syllable ends in a, e, o, or am, em with or without s, the stress falls on the second-last syllable:
TABLE mesa | me-sa | contente | con-ten-te | baixos | bai-xos | aborrecem | a-bor-re-cem | arranjam | ar-ran-jam | homens | ho-mens | simples | sim-ples

1. For words ending with a vowel (other than ão), add a final -s:
TABLE mesa, mesas  | [table, tables] | contente, contentes | [content]

The following dialogues illustrate the different usages of “you” in Brazilian Portuguese:
TABLE Bom dia, Teresa. | [Good morning, Teresa.] | – Bom dia, Paulo. | [-Good morning, Paulo.] | Como vai? | [How are you?] | – Vou bem, obrigada. E você? | [-Fine, t
```

What each lesson is:

| Lesson | Teaches | Tables |
| --- | --- | --- |
| 1 | The sounds of Brazilian Portuguese: vowels (1.1 to 1.7), nasals (2.1 to 2.5), oral diphthongs (3.1 to 3.11), nasal diphthongs (4.1 to 4.6), consonants (5.1 to 5.19) | 57. Example words with the sound in bold. The last one is the consonant summary (5 columns). Ends with "Practice i.1", a list of 39 words to pronounce |
| 2 | Syllables (1.1 to 1.6), stress (2.1 to 2.3), accent marks (3.1 to 3.5) | 36. Word and its split (`mesa`, `me-sa`), some plain word grids, some Portuguese with English. Ends with "EXERCISE:", a list of 35 words |
| 3 | Plurals of nouns and adjectives, rules 1 to 10 | 16. `mesa, mesas` with `[table, tables]`. The rules are headings here, not paragraphs. Ten "Practice iii.N" headings with nothing under them |
| 4 | How to say "you": você, o senhor / a senhora, tu, dona / seu | 3. Short dialogues, Portuguese with English. The rest is four numbered paragraphs |

Note: the outline's cell pattern, `<td[^>]*>(.*?)</td>`, is only good enough for an outline. See "What broke", number 6.

## Part 9: what gets saved

Decided before the script:

- **The two "pronounce these words" lists stay in P6-14** as `practice_word`, not in the P6-18 exercises pile.
- **Lesson 4's three dialogues stay in P6-14** as `dialogue_line`, not in `dialogues.json`.
- **All the explanation text is saved.** Each word keeps the rule sentence above its table in `rule`, and every paragraph is saved as a `note`. (In P6-13 I saved only the tables and had to reopen it. Not this time.)
- **One file**, `prelim.json`, with a `type` field, same as `grammar.json`.
- Every record has `lesson`, `section`, `subsection`, `heading`, `number`, `table`, `type`. Records of the same type all have the same fields. A field a record doesn't use is `null`.

| Type | What it is | Its own fields |
| --- | --- | --- |
| `note` | a paragraph of explanation, as printed | `text` |
| `word` | one example word from a word grid | `rule`, `sound`, `word`, `bold`, `en` |
| `syllable` | a word with its syllable split | `rule`, `word`, `syllables`, `bold`, `stressed` |
| `pair` | Portuguese with English beside it | `rule`, `pt`, `en`, `bold` |
| `plural` | singular, plural and English (lesson 3) | `rule`, `singular`, `plural`, `en`, `bold`, `es_singular`, `es_plural` |
| `consonant` | one row of the consonant summary (lesson 1) | `letter`, `variant`, `sound`, `when`, `examples` |
| `dialogue_line` | one line of the three dialogues (lesson 4) | `dialogue`, `line`, `pt`, `en`, `bold` |
| `practice_word` | one word from a "pronounce these words" list | `prompt`, `word` |

What the shared fields mean:

| Field | Where it comes from |
| --- | --- |
| `lesson` | 1 to 4 |
| `section` | the last `<h2>` |
| `subsection` | the last `<h3>` |
| `heading` | the last `<h4>` |
| `number` | the last number seen at the start of a rule or heading, like `1.1` or `5.5a`. Carried forward until the next one |
| `table` | the table's place on its page, counting from 0. `null` for anything not from a table |
| `rule` | the last sentence (or rule heading) before the table |
| `bold` | the bold pieces of the Portuguese cell, as a list. The letter, ending or word the lesson is pointing at |

## Part 10: copy the four full pages

The outline cuts every line short. To write the script against the real pages, copy all four in full:

```
raw = "\n".join("=== " + n + "\n" + epub.read(n).decode("utf-8") for n in sorted(x for x in epub.namelist() if "preliminary-lesson" in x))
```

```
open("/tmp/prelim_raw.txt", "w").write(raw)
```

I should see: about `85456`.

```
os.system("pbcopy < /tmp/prelim_raw.txt")
```

I should see: `0`.

Leave Python:

```
exit()
```

## Part 11: the script, top to bottom

This one went in as a whole file. With the full file saved to Downloads:

```
mv ~/Downloads/ppp_prelim.py scripts/ppp_prelim.py
```

No output means it worked. To read it:

```
nvim scripts/ppp_prelim.py
```

Below is the whole file in order, cut into ten pieces. Put back together they are `scripts/ppp_prelim.py` exactly (commit `bb99f87`).

### 11a: where things are

```python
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
```

`CACHE` is found from where the script file sits (`parent.parent` is the repo), so the script works from any folder. `PAGES` names the four pages and numbers them 1 to 4, because the zip doesn't keep them in order.

### 11b: the book's typos

```python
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
```

`TEXT_FIXES` are fixed on the raw page, before anything is read, because they involve tags or brackets. `TYPOS` are single words, fixed after the tags come off.

### 11c: the fields

```python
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
```

`BASE` is on every record. `FIELDS` says what else each type has. `add()` (in 11f) fills in any field it wasn't given with `None`, which is how every record of a type ends up with the same fields.

### 11d: the patterns

```python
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
```

`BLOCK` finds headings, tables, paragraphs, list items and the empty practice boxes, in page order. A table is matched whole, so the paragraphs inside its cells aren't read a second time. `CELL` checks for the self-closing `<td/>` first, so an empty cell stays an empty cell. `NUMBER` catches `1.1`, `5.5a` and `2.` at the start of a line. `SOUND` catches `[a]`.

### 11e: the small helpers

```python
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
```

`text()` takes the tags off, turns codes like `&amp;` back into characters, squashes the spacing and fixes word typos. `bold()` returns the bold pieces of a cell (the `.strip("-")` is for `<strong>or-</strong>`). `cells()` splits a row. `is_english()` is true for `[table, tables]`. `is_syllables()` is true when the second cell has a hyphen, or is the same as the word (`mau`, one syllable).

### 11f: the Lesson class, and how a record gets made

```python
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
```

One `Lesson` per page. It remembers the section, subsection, heading, number and rule as it goes. `self.unread` collects any table that produced no records. `see_number()` keeps the number, without its trailing dot.

### 11g: the walk, headings, paragraphs and list items

```python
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
```

`walk()` hands each piece to the right method. `on_heading()` skips the lesson title and the chapter number; an `<h2>` resets everything under it; a "Practice" `<h4>` doesn't become a rule. `on_paragraph()` saves a `note` and makes it the rule for the next table; a paragraph that is one single word (`içar`, lesson 2, rule 3.5) is saved as a `word` instead, and the rule above it stays the rule; in lesson 4 a number only belongs to its own paragraph. `on_item()`: a list item after "Pronounce the following words" or "EXERCISE" is a `practice_word`, any other (the lesson objectives) is a `note`.

### 11h: the tables that are read whole

```python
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
```

`on_table()` decides: lesson 4 is a dialogue, a table whose first row has 5 cells is the consonant summary, everything else goes row by row. `consonant_table()` carries the letter down when its cell is empty. `pieces()` turns a cell with several `<p>` lines into a list, and joins a line that doesn't start with `a)`, `b)` onto the one before it (the `x` row).

### 11i: reading a row

```python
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
```

`read_row()` moves through a row with `i`, and each kind of record uses 1, 2 or 3 cells: Spanish + Portuguese + `[English]` is a `plural` with Spanish (3 cells); Portuguese + `[English]` is a `plural` in lesson 3 when there's a comma, otherwise a `pair` (2 cells); in lesson 2, a word + its split is a `syllable` (2 cells); anything else is a `word` (1 cell). `sound` is the first `[ ]` in the rule, lesson 1 only. `word_cell()` handles `dieta (di-e-ta)` and `sede [thirst]`.

### 11j: main

```python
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
```

Opens the EPUB, applies `TEXT_FIXES`, walks each page, prints one line per lesson (with the empty-box count and any unread tables), writes the JSON, prints the totals.

## Part 12: what each kind of table becomes

Real rows from the pages, and the record each one turns into.

**Lesson 1, a word grid.** `h<strong>á</strong>` under rule 1.1:

```json
{
  "lesson": 1,
  "section": "Vowels- As vogais",
  "subsection": null,
  "heading": null,
  "number": "1.1",
  "table": 0,
  "type": "word",
  "rule": "1.1 [a] the “front a,” the most common sound represented by the letter a. Similar to the a of father.",
  "sound": "[a]",
  "word": "há",
  "bold": ["á"],
  "en": null
}
```

**Lesson 1, the same word twice.** `sede [thirst]` is under 1.4 (closed `[e]`) and `sede [headquarters]` is under 1.6 (open `[ɛ]`). The bracket goes in `en`.

**Lesson 1, rule 4.6.** `dieta (di-e-ta)` is a `syllable` record, with `stressed` null.

**Lesson 1, the consonant summary.** These two rows:

```html
<tr><td><strong>c</strong></td> <td>1)</td> <td><strong>[s] </strong></td> <td>Before <strong>e</strong>, <strong>i</strong>.</td> <td><strong>c</strong>inema</td> </tr>
<tr><td/><td>2)</td> <td><strong>[k] </strong></td> <td><p class="nonindent">a) Before <strong>a</strong>, <strong>o</strong>, <strong>u</strong>.</p> <p class="indent">b) Before another consonant.</p></td> <td><p class="nonindent"><strong>c</strong>ada</p> <p class="indent"><strong>c</strong>lasse</p></td> </tr>
```

The second one becomes:

```json
{
  "lesson": 1,
  "section": "Consonants- As consoantes",
  "subsection": "Summary of the consonants of the Portuguese alphabet and their sound values in Brazilian Portuguese- Resumo das consoantes do alfabeto português e seus valores sonoros em português brasileiro",
  "heading": null,
  "number": null,
  "table": 56,
  "type": "consonant",
  "letter": "c",
  "variant": "2",
  "sound": "[k]",
  "when": ["a) Before a, o, u.", "b) Before another consonant."],
  "examples": ["cada", "classe"]
}
```

**Lesson 1, Practice i.1.** One list item:

```json
{
  "lesson": 1,
  "section": "Consonants- As consoantes",
  "subsection": "Summary of the consonants of the Portuguese alphabet and their sound values in Brazilian Portuguese- Resumo das consoantes do alfabeto português e seus valores sonoros em português brasileiro",
  "heading": "Practice i.1- Prática i.1",
  "number": null,
  "table": null,
  "type": "practice_word",
  "prompt": "Pronounce the following words:",
  "word": "adeus"
}
```

**Lesson 2, word and split, four cells in a row.**

```html
<tr><td>falou</td> <td>fa-<strong>lou</strong></td> <td>dizei</td> <td>di-<strong>zei</strong></td> </tr>
```

Two records. The first:

```json
{
  "lesson": 2,
  "section": "Syllabification and Stress- Silabificação e acentuação",
  "subsection": "2. Stress- Acentuação",
  "heading": null,
  "number": "2.2",
  "table": 10,
  "type": "syllable",
  "rule": "2.2 When the last syllable has any other form it receives the stress:",
  "word": "falou",
  "syllables": "fa-lou",
  "bold": null,
  "stressed": ["lou"]
}
```

**Lesson 2, Portuguese with English.** `<strong>à</strong> = a + a` with `[at the]`:

```json
{
  "lesson": 2,
  "section": "Syllabification and Stress- Silabificação e acentuação",
  "subsection": "3. Diacritical signs- Os sinais diacríticos",
  "heading": null,
  "number": "3.3",
  "table": 31,
  "type": "pair",
  "rule": "3.3 The grave accent (`) indicates contractions between two as:",
  "pt": "à = a + a",
  "en": "at the",
  "bold": ["à"]
}
```

**Lesson 2, rule 3.4, three tables in one box** (first and last shortened).

```html
<div class="textbox shaded">
  <table> ... irm<strong>ã</strong> ... alem<strong>ã</strong>es ... </table>
  <p class="nonindent">
    <em>BUT:</em>
  </p>
  <table>
    <tbody>
      <tr><td>bênç<strong>ã</strong>o</td> <td><strong>ben</strong>-ção</td> </tr>
      <tr><td>órf<strong>ã</strong>o</td> <td><strong>or-</strong>não</td> </tr>
    </tbody>
  </table>
  <p class="indent">
    <em>or unless a syllable follows:</em>
  </p>
  <table> ... irm<strong>ã</strong>zinha ... </table>
</div>
```

The second table's words get `"rule": "BUT:"`, the third's get `"rule": "or unless a syllable follows:"`. All three keep `"number": "3.4"`. `or-não` is fixed to `or-fão`.

**Lesson 2, rule 3.5, a word outside its table.**

```html
<p class="indent">3.5 The cedilla (ç) under c indicates pronunciation as [s]:</p> <div class="textbox shaded">
  <p class="nonindent">içar</p>
  <table>
    <tbody>
      <tr><td>a<strong>ç</strong>úcar</td> <td>des<strong>ç</strong>o</td> </tr>
      <tr><td>fa<strong>ç</strong>o</td> <td/></tr>
    </tbody>
  </table>
</div>
```

`içar` is saved as a `word` with `"table": null`, and the three words in the table keep the 3.5 sentence as their rule.

**Lesson 3, the Spanish trick.**

```html
<tr><td>pan, pa<span class="strike"><strong>n</strong></span>es</td> <td>pão, p<strong>ães</strong></td> <td><em>[bread, breads]</em></td> </tr>
```

```json
{
  "lesson": 3,
  "section": "Formation of Plurals of Nouns and Adjectives- Formação de plurais de substantivos e adjectivos",
  "subsection": "2. Words ending in -ão form their plural by adding a -s or by changing -ão to -ães or -ões.",
  "heading": null,
  "number": "2",
  "table": 2,
  "type": "plural",
  "rule": "**For those speakers of Spanish, a trick that generally will give the plural in Portuguese is to pluralize the equivalent in Spanish and then take out the -n-.",
  "singular": "pão",
  "plural": "pães",
  "en": "bread, breads",
  "bold": ["ães"],
  "es_singular": "pan",
  "es_plural": "panes"
}
```

**Lesson 3, no comma.** `as férias` with `[vacation]` has no singular, so it's a `pair`, not a `plural`. Four of those.

**Lesson 4, a dialogue line.**

```json
{
  "lesson": 4,
  "section": "To express “you” in Brazilian Portuguese:",
  "subsection": null,
  "heading": null,
  "number": null,
  "table": 0,
  "type": "dialogue_line",
  "dialogue": 1,
  "line": 4,
  "pt": "– Vou bem, obrigada. E você?",
  "en": "-Fine, thank you. And you?",
  "bold": ["você"]
}
```

## Part 13: the test pass, and the three things it caught

Before the file went into the repo it ran against the four pages from Part 10. All 112 tables were read on the first pass, and the count was already 939. Reading the records showed three things wrong that a count doesn't show.

| What was wrong | What it looked like | The fix (already in the file) |
| --- | --- | --- |
| The 18 dialogue lines in lesson 4 had `"number": "4"` | The number is carried forward, and point 4 was the last number before the dialogues | In lesson 4, `self.number = None` before each paragraph, and again in `dialogue_table()` |
| `stressed` was `["or-"]` for `órfão` | The book's bold tag includes the hyphen: `<strong>or-</strong>` | `text(p).strip("-")` in `bold()` |
| The `x` row had five conditions instead of four | The book breaks condition d) across two `<p>` tags | In `pieces()`, a line that doesn't start with a letter and `)` is joined to the line before |

The `x` row before:

```
['a) Initial.', 'b) Before voiceless consonants.*', 'c) After another consonant.', 'd) Often between vowels (This is the most common', 'pronunciation of x between vowels).']
```

and after:

```
['a) Initial.', 'b) Before voiceless consonants.*', 'c) After another consonant.', 'd) Often between vowels (This is the most common pronunciation of x between vowels).']
```

## Part 14: run it and commit

```
python scripts/ppp_prelim.py
```

I should see:

```
Lesson 1:  630 records from 57 tables
Lesson 2:  235 records from 36 tables
Lesson 3:   49 records from 16 tables, 10 interactive practices not in the EPUB
Lesson 4:   25 records from 3 tables

  word            519
  note            124
  syllable        107
  practice_word    74
  consonant        42
  plural           39
  dialogue_line    18
  pair             16
  total           939

Tables: 112 read of 112
Wrote /Users/cravencraven/Developer/fsi-scraper/.cache/ppp/prelim.json
```

What to check:

- **`Tables: 112 read of 112`.** If a table matched no rule, its lesson line would end with `UNREAD tables [...]` and this number would be lower.
- **939 total.**
- **Lesson 3 says 10 interactive practices not in the EPUB.** That's right. See "Things to know".

How the types split by lesson:

| Lesson | Records | What |
| --- | --- | --- |
| 1 | 630 | 474 word, 66 note, 42 consonant, 39 practice_word, 9 syllable |
| 2 | 235 | 98 syllable, 45 word, 45 note, 35 practice_word, 12 pair |
| 3 | 49 | 39 plural, 6 note, 4 pair |
| 4 | 25 | 18 dialogue_line (5 + 5 + 8), 7 note |

```
git add scripts/ppp_prelim.py
```

```
git commit -m "P6-14: preliminary lessons to prelim.json"
```

```
git push
```

That's commit `bb99f87`. (`.cache/` is in `.gitignore`, so `prelim.json` never goes into Git. Only the script does.)

## Part 15: checks on the file, any time

These weren't part of the afternoon. They're how to check `prelim.json` later without reading all of it.

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

```
python -i
```

Wait for `>>>`, then one line at a time:

```
import json
```

```
from collections import Counter
```

```
records = json.load(open(".cache/ppp/prelim.json"))
```

```
len(records)
```

I should see: `939`. Every record.

```
sorted(Counter(r["lesson"] for r in records).items())
```

I should see: `[(1, 630), (2, 235), (3, 49), (4, 25)]`. Records per lesson.

```
len(set((r["lesson"], r["table"]) for r in records if r["table"] is not None))
```

I should see: `112`. Every one of the 112 tables has at least one record.

```
[r["word"] for r in records if r["type"] == "word" and r["word"] in ("avenida", "avendia")]
```

I should see: `['avenida']`. The typo fix took: `avenida` is there, `avendia` isn't.

```
sum(1 for r in records if r["lesson"] == 1 and r["type"] == "word" and r["sound"] is None)
```

I should see: `12`. The 12 words under the rule with no `[ ]` in it.

```
sorted(Counter(r["dialogue"] for r in records if r["type"] == "dialogue_line").items())
```

I should see: `[(1, 5), (2, 5), (3, 8)]`. Three dialogues: 5, 5 and 8 lines.

```
[(r["number"], r["sound"], r["word"], r["en"]) for r in records if r["type"] == "word" and r["word"] == "sede"]
```

I should see: `[('1.4', '[e]', 'sede', 'thirst'), ('1.6', '[ɛ]', 'sede', 'headquarters')]`. `sede` twice, two sounds, two meanings.

```
exit()
```

## Part 16: what happened to it after

On Dec 17 the loader (P6-17, `fsi-scraper load-ppp`, commit `f57c203`) put the whole book into the corpus database. The part that reads `prelim.json`, from `src/fsi_scraper/load_ppp.py`:

```python
    # Preliminary lessons.
    for r in _read(folder, "prelim"):
        location, title = PRELIM_TITLES[r["lesson"]]
        kind = "dialog" if r["type"] == "dialogue_line" else r["type"]
        lesson("prelim", r["lesson"], location, title).segments.append(Segment(
            kind=kind, spot=r["section"], pt=r.get("pt") or r.get("word"),
            en=r.get("en"), text=r.get("text"), target_sound=r.get("sound"),
            details=_details(r, {"lesson", "section", "type", "pt", "word", "en",
                                 "text", "sound"}),
        ))
```

- `dialogue_line` becomes `dialog`, the same kind as every other dialogue line.
- `sound` goes into the `target_sound` column.
- `pt` is the record's `pt`, or its `word` if it has no `pt`.
- `section` goes into `spot`. Everything else that isn't empty goes into `details`.

After the load, on the Mac and on the cluster: `prelim 4 939`. 4 lessons, 939 segments.

## Rebuild it from scratch

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

```
python scripts/ppp_prelim.py
```

I should see the same printout as Part 14. The script only needs Python itself (`re`, `html`, `json`, `zipfile`), no BeautifulSoup.

## What broke

1. **Started in the wrong folder with no venv** (Part 1). I started at `python -i`. Exited and redid it: `cd`, `source .venv/bin/activate`, then Python.
2. **I thought these lessons had audio.** The row says "pronunciation", and I had a note that about 21 word clips live outside the lições, "probably in the preliminary lessons or the readings". Zero `<audio>` tags and zero `.mp3` in all four pages (Parts 3, 4 and 7). In P6-16 it turned out every MP3 in the EPUB was already matched.
3. **I skipped the `page = ...` line** (Part 3). Two `NameError: name 'page' is not defined. Did you mean: 'pages'?` in a row. Fix: paste the skipped line, run the two after it again.
4. **`<td/>`.** The quick cell pattern from the outline, `<td[^>]*>(.*?)</td>`, reads a self-closing empty cell as the start of a cell and takes the next cell as its contents. Fine for an outline, wrong for the script, where it would shift a row's values one column over. `CELL` checks for `<td/>` first.
5. **A one-line `for` loop needs Enter twice** at `>>>`, or Python sits at `...` waiting.
6. **The file names in the Part 2 list aren't something to paste.**
7. **The "Practice iii" headings looked like my outline was dropping text.** It wasn't. The EPUB has nothing there.
8. **Three things wrong in the first test pass** (Part 13): a 4 on the dialogues, a hyphen in `stressed`, one condition saved as two.
9. **The row name is wrong.** Only lesson 1 is pronunciation. The name stays, because the Tracker keeps original names.

## Things to know

- **No audio in any of the four lessons.** 519 example words and 74 practice words with nothing to listen to.
- **Lesson 3 has 10 interactive practices that aren't in the EPUB.** Each one is an empty box, `<div class="h5p-content" data-content-id="42"/>` (IDs 42 to 51). On the website it's an exercise. The script counts them and prints the count. It doesn't save anything for them. The same empty boxes are in the readings (7, P6-15) and the lição exercises (92, P6-18).
- **`sound` comes from the `[ ]` in the rule sentence**, lesson 1 only. The rule "\*\*\*At the end of a syllable, l is like English w…" has no brackets, so `sound` is `null` for its 12 words (`mal`, `mel`, `sol`, `Portugal`, `Brasil`, `calvo`, `anel`, `fácil`, `azul`, `filme`, `calmo`, `Anselmo`).
- **Book typos fixed in code:** `avendia` → `avenida`, `or-não` → `or-fão` (`TYPOS`); `unstressedsyllables` and `di/deti/te` get their space back, sound `7.19` → `5.19`, `[situations, situations]` → `[situation, situations]`, `[months, months]` → `[month, months]` (`TEXT_FIXES`).
- **Kept as printed:** the `–` in front of the second speaker's lines in the lesson 4 dialogues (and the `-` in their English), the `*` on `meses*` and `ingleses*`, and `BUT:` as a rule.
- **Lesson 3's rules are headings.** `1. For words ending with a vowel…` is an `<h3>`, `2.1 All words ending in –ção…` is an `<h4>`. So in lesson 3 the rule is often the same text as `subsection` or `heading`.
- **The zip doesn't keep pages in order.** `epub.namelist()` comes back in the order the files went in.
- **`.cache/` is git-ignored.** The EPUB and the JSON stay off GitHub. Only the script goes in.

## Commits

| Repo | Commit | When (Dec 16) | What |
| --- | --- | --- | --- |
| `fsi-scraper` | `bb99f87` | 4:02 PM | P6-14: preliminary lessons to prelim.json |

## Results, Dec 16, 2026

| File | Records | Check |
| --- | --- | --- |
| `prelim.json` | 939 records from 4 lessons | 112 tables read of 112 ✓ |

P6-14 is Done. Next in order: P6-15, the readings.
