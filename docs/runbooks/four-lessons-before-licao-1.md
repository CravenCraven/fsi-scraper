# Runbook: P6-14, the four preliminary lessons of Português para principiantes

How I pulled the four preliminary lessons out of the *Português para principiantes* EPUB and into `prelim.json`. In order, with what I should see after each one. Run everything from `~/Developer/fsi-scraper` with the venv on.

| Thing | Value |
| --- | --- |
| Roadmap row | P6-14, preliminary lessons (4) |
| Repo | `fsi-scraper` (the scripts for this book live here. It is not the FSI course) |
| Book | *Português para principiantes*, UW-Madison, CC BY-NC-SA 4.0 |
| EPUB | `~/Developer/fsi-scraper/.cache/ppp/ppp.epub` (git-ignored). [Download page](https://openlibrary-repo.ecampusontario.ca/jspui/handle/123456789/861), the EPUB3 row |
| Pages | `OEBPS/front-matter-002-first-preliminary-lesson.xhtml` to `front-matter-005-fourth-preliminary-lesson.xhtml` |
| Script | [`scripts/ppp_prelim.py`](https://github.com/CravenCraven/fsi-scraper/blob/main/scripts/ppp_prelim.py) |
| Output | `.cache/ppp/prelim.json`, 939 records (git-ignored) |
| Commit | `bb99f87` |

## Part 1: get set up

Folder first, then the venv, then Python. I started at the `python -i` line in the wrong folder the first time, and nothing worked until I exited and did all three.

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

The prompt should start with `(.venv)` and show `fsi-scraper`.

```
ls -lh .cache/ppp/ppp.epub
```

I should see: one file, about 55M.

```
python -i scripts/ppp_helpers.py
```

Wait for `>>>`. The helpers open the EPUB as `epub`.

## Part 2: find the four pages

Every lição page has `-licao-` in its name, so list the pages that don't:

```
[n for n in epub.namelist() if n.endswith(".xhtml") and "-licao-" not in n]
```

I should see: one long list. In the middle of it, out of order:

```
'OEBPS/front-matter-004-third-preliminary-lesson.xhtml'
'OEBPS/front-matter-002-first-preliminary-lesson.xhtml'
'OEBPS/front-matter-005-fourth-preliminary-lesson.xhtml'
'OEBPS/front-matter-003-second-preliminary-lesson.xhtml'
```

Those are the four lessons. Nothing gets pasted from this list. It's only a printout.

## Part 3: look at lesson 1

One line at a time:

```
import re
```

```
page = epub.read("OEBPS/front-matter-002-first-preliminary-lesson.xhtml").decode("utf-8")
```

```
print(re.findall(r"<h[1-4][^>]*>(.*?)</h[1-4]>", page, re.S))
```

I should see: `'2'` (the chapter number), `'First Preliminary Lesson'`, then Vowels, Nasals, Diphthongs, Consonants, a Summary and `'Practice i.1- Prática i.1'`.

```
for tag in ["table", "ul", "ol", "audio"]: print(tag, len(re.findall("<" + tag + r"[\s>]", page)))
```

Press Enter twice. I should see:

```
table 57
ul 2
ol 0
audio 0
```

If I see `NameError: name 'page' is not defined. Did you mean: 'pages'?`, I skipped the `page = ...` line. Paste it, then run the next two again.

## Part 4: check for audio

```
print(len(re.findall(r"\.mp3", page)))
```

I should see: `0`. Then all four lessons at once:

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

Headings, tables, audio tags, MP3 links. 112 tables, no audio in any lesson.

## Part 5: look at a table

```
tables = re.findall(r"<table.*?</table>", page, re.S)
```

```
open("/tmp/prelim1.txt", "w").write("\n\n".join(tables[:3]))
```

I should see: `1284`.

```
import os; os.system("pbcopy < /tmp/prelim1.txt")
```

I should see: `0`. Paste it to read it. Example words, no English, no audio. The letter in bold is the sound being practiced:

```html
<tr><td>h<strong>á</strong></td> <td>m<strong>á</strong></td> </tr>
```

To see what sits around a table:

```
i = page.find("Vowels")
```

```
open("/tmp/prelim1.txt", "w").write(page[i:i+4000])
```

```
os.system("pbcopy < /tmp/prelim1.txt")
```

Each table comes after a sentence that names the sound: a number like `1.1`, the sound in `[ ]`, then a description.

## Part 6: outline all four lessons

Every heading, every sentence and the start of every table, in one file:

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

What the four lessons are:

| Lesson | Teaches | Tables |
| --- | --- | --- |
| 1 | The sounds: vowels, nasals, diphthongs, consonants | 57 (example words, plus one consonant summary) |
| 2 | Syllables, stress, accent marks | 36 (a word next to its split, like `mesa`, `me-sa`) |
| 3 | Plurals | 16 (`mesa, mesas` with `[table, tables]`) |
| 4 | How to say "you" | 3 (short dialogues) |

## Part 7: decide what gets saved

- The two "pronounce these words" lists stay in P6-14 (`practice_word`), not P6-18.
- Lesson 4's three dialogues stay in P6-14 (`dialogue_line`), not `dialogues.json`.
- All the explanation text is saved: every paragraph as a `note`, and each word keeps the rule sentence above its table.
- One file, `prelim.json`, with a `type` field: `note`, `word`, `syllable`, `pair`, `plural`, `consonant`, `dialogue_line`, `practice_word`.

## Part 8: copy the four full pages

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

Leave Python:

```
exit()
```

## Part 9: put the script in

With `ppp_prelim.py` saved to Downloads:

```
mv ~/Downloads/ppp_prelim.py scripts/ppp_prelim.py
```

No output means it worked. To read it:

```
nvim scripts/ppp_prelim.py
```

What it does:

- Reads the four pages with plain regular expressions. No BeautifulSoup.
- Walks each page top to bottom and remembers the last heading, number (`1.1`) and sentence. That sentence is the rule for the next table.
- Reads each table row by cell: `[English]` after a cell is a `pair`, a comma in lesson 3 is a `plural`, a hyphen split in lesson 2 is a `syllable`, anything else is a `word`.
- Saves the bold letters of each word in `bold`.
- Reads the five-column consonant summary on its own.
- Counts the empty practice boxes in lesson 3 and prints the count.
- Fixes the book's typos (list in "Things to know").

## Part 10: run it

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

Check:

- `Tables: 112 read of 112`. If a table was missed, its lesson line ends with `UNREAD tables [...]`.
- 939 total.
- Lesson 3 says 10 interactive practices. That's right (see "Things to know").

## Part 11: commit and push

```
git add scripts/ppp_prelim.py
```

```
git commit -m "P6-14: preliminary lessons to prelim.json"
```

```
git push
```

Only the script goes into Git. `.cache/` is ignored, so `prelim.json` stays on the Mac.

## Check the file later

```
python -i
```

```
import json
```

```
records = json.load(open(".cache/ppp/prelim.json"))
```

```
len(records)
```

I should see: `939`.

```
[(r["number"], r["sound"], r["word"], r["en"]) for r in records if r["type"] == "word" and r["word"] == "sede"]
```

I should see: `[('1.4', '[e]', 'sede', 'thirst'), ('1.6', '[ɛ]', 'sede', 'headquarters')]`. Same word, two sounds.

```
exit()
```

## When it breaks

| What I see | First thing to check |
| --- | --- |
| `No such file` for the EPUB | I'm not in `~/Developer/fsi-scraper`, or the venv isn't on |
| `NameError: name 'page' is not defined` | I skipped the `page = ...` line |
| Python sits at `...` | A one-line loop needs Enter twice |
| A lesson line ends with `UNREAD tables [...]` | A table no rule matched. Look at that table number in the page |
| Values shifted one column over | An empty `<td/>` cell. The script's cell pattern checks for it first; a quick outline pattern doesn't |

## Things to know

- No audio in any of the four lessons.
- Lesson 3 has 10 interactive practices that aren't in the EPUB. Each is an empty box (`h5p-content`). They're counted, not saved.
- `sound` comes from the `[ ]` in the rule sentence, lesson 1 only. The rule about `l` at the end of a syllable has no brackets, so 12 words have no `sound`.
- Only lesson 1 is really pronunciation. The row name stays as it is.
- **Typos fixed in the code:** `avendia` → `avenida`, `or-não` → `or-fão`, sound `7.19` → `5.19`, `[situations, situations]` → `[situation, situations]`, `[months, months]` → `[month, months]`, and two places where bold words ran together (`unstressedsyllables`, `di/deti/te`).
- **Kept as printed:** the dash on the second speaker's dialogue lines, the `*` on `meses*` and `ingleses*`, and `BUT:` as a rule.

## Results

| File | Records | Check |
| --- | --- | --- |
| `prelim.json` | 939 from 4 lessons | 112 tables read of 112 |

Next: P6-15, the readings.
