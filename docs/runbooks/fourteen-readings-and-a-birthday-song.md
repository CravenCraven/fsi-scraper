# Runbook: P6-15, the readings of Português para principiantes

How I pulled the 14 readings out of the *Português para principiantes* EPUB, plus the song "Parabéns a você", into `readings.json`. In order, with what I should see after each one. Run everything from `~/Developer/fsi-scraper` with the venv on.

| Thing | Value |
| --- | --- |
| Roadmap row | P6-15, readings (4 short stories, 10 culture pages) |
| Repo | `fsi-scraper` |
| EPUB | `~/Developer/fsi-scraper/.cache/ppp/ppp.epub` (git-ignored) |
| Pages | `chapter-061` to `chapter-074`, plus the song from `chapter-035-licao-18` |
| Script | [`scripts/ppp_readings.py`](https://github.com/CravenCraven/fsi-scraper/blob/main/scripts/ppp_readings.py) |
| Output | `.cache/ppp/readings.json`, 571 records (git-ignored) |
| Commit | `80e478d` |

## Part 1: get set up

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

```
python -i scripts/ppp_helpers.py
```

Wait for `>>>`. The helpers open the EPUB as `epub`.

## Part 2: count what's on each page

```
import re, os
```

```
for n in sorted(x for x in epub.namelist() if re.search(r"chapter-0(6[1-9]|7[0-5])", x)): p = epub.read(n).decode("utf-8"); print(n, len(re.findall("<h2", p)), len(re.findall("<table", p)), len(re.findall("<p[ >]", p)), len(re.findall("<audio", p)), len(re.findall(r"\.mp3", p)))
```

Press Enter twice. The numbers are headings, tables, paragraphs, audio tags, MP3 links. I should see:

```
OEBPS/chapter-061-o-unico-animal.xhtml 2 0 36 0 0
OEBPS/chapter-062-o-alfaiate-joao.xhtml 3 0 20 0 0
OEBPS/chapter-063-o-pulo-do-gato.xhtml 3 0 28 0 0
OEBPS/chapter-064-o-homem-nu.xhtml 3 0 41 0 0
OEBPS/chapter-065-capoeira.xhtml 2 0 3 0 0
OEBPS/chapter-066-o-samba.xhtml 2 0 3 0 0
OEBPS/chapter-067-o-futebol.xhtml 2 0 4 0 0
OEBPS/chapter-068-portugal.xhtml 2 0 9 0 0
OEBPS/chapter-069-candomble.xhtml 2 0 2 0 0
OEBPS/chapter-070-a-diversidade-brasileira.xhtml 2 0 9 0 0
OEBPS/chapter-071-jogo-do-bicho.xhtml 2 0 5 0 0
OEBPS/chapter-072-a-comida.xhtml 2 0 2 0 0
OEBPS/chapter-073-as-festas-e-os-feriados.xhtml 2 0 0 0 0
OEBPS/chapter-074-o-meio-ambiente.xhtml 2 0 0 0 0
OEBPS/chapter-075-media-examples.xhtml 1 0 4 1 136
```

- No tables and no audio in the readings.
- 073 and 074 show 0 paragraphs. They're not empty (Part 4).
- 075 is the media examples page. It's not a reading (Part 4).

## Part 3: copy all the pages out

```
raw = "\n".join("=== " + n + "\n" + epub.read(n).decode("utf-8") for n in sorted(x for x in epub.namelist() if re.search(r"chapter-0(6[1-9]|7[0-5])", x)))
```

```
open("/tmp/readings_raw.txt", "w").write(raw)
```

I should see: `117078`.

```
os.system("pbcopy < /tmp/readings_raw.txt")
```

I should see: `0`. The pages are on the clipboard. Stay at `>>>`.

## Part 4: what's on the pages

- **073 and 074:** the text sits straight inside the shaded box, with no `<p>` tag. That's why they counted 0.

  ```html
  <div class="textbox shaded">O calendário brasileiro inclui numerosos feriados e dias santos. ...</div>
  ```

- **075, media examples:** one sentence and a playlist of lição 3 word clips. The 136 is one playlist written into the page twice. Nothing to read, so it goes to P6-16.
- **Footnotes** (O pulo do gato, O homem nu): a `<sup>` number in the text, and the footnote is its own paragraph starting with the same `<sup>`.
- **João's newspaper ad** (O alfaiate João): centered lines, one per paragraph.
- **Practice heading:** the book spells it "Pratice" on four pages, and on three of them it's a plain `<p>`, not a heading.
- **7 empty practice boxes** (`h5p`), the same kind as P6-14. The exercises aren't in the EPUB.

## Part 5: decide what gets saved

- Each reading keeps its **text, footnotes, vocabulary and practice questions together** in `readings.json`. The vocabulary doesn't go into `vocabulary.json` and the questions don't go to P6-18. They're used together, so they stay together.
- The media examples page goes to **P6-16**.
- The song **"Parabéns a você"** from Lição 18 comes here.
- One file, with a `type` field on every record: `paragraph`, `verse_line`, `footnote`, `word`, `note`, `question`.

## Part 6: get the song

```
song = [(n, t) for n in sorted(epub.namelist()) if n.endswith(".xhtml") for t in re.findall(r"<table.*?</table>", epub.read(n).decode("utf-8"), re.S) if "Parab" in t]
```

```
open("/tmp/song.txt", "w").write("\n".join(s[0] + "\n" + s[1] for s in song))
```

I should see: `334`.

```
os.system("pbcopy < /tmp/song.txt")
```

I should see: `0`. What comes out:

```html
OEBPS/chapter-035-licao-18.xhtml
<table>
    <tbody>
      <tr><td><strong>“Parabéns a você” – Happy Birthday to You</strong></td> </tr>
      <tr><td>Parabéns a você</td> </tr>
      <tr><td>Nesta data querida</td> </tr>
      <tr><td>Muitas felicidades</td> </tr>
      <tr><td>Muitos anos de vida</td> </tr>
    </tbody>
  </table>
```

## Part 7: put the script in

Leave Python:

```
exit()
```

With `ppp_readings.py` saved to Downloads:

```
mv ~/Downloads/ppp_readings.py scripts/ppp_readings.py
```

No output means it worked. To read it:

```
nvim scripts/ppp_readings.py
```

What it does:

- Opens each of the 14 pages with BeautifulSoup and walks it from top to bottom.
- Keeps track of which part it's in (`text`, `vocabulary`, `practice`) from the headings, including "Pratice".
- Reads a shaded box with only text in it as a paragraph (073 and 074).
- A paragraph that starts with `<sup>` is a footnote. A `<sup>` in the middle goes into `refs`.
- A centered line is a `verse_line`.
- Splits question boxes at `<br/>`. English questions (Portugal 1 B) go in `en`.
- Adds the song as reading 15.
- Counts the empty practice boxes and prints the count.
- Fixes the book's typos (`TEXT_FIXES`, list at the bottom).

## Part 8: run it

```
python scripts/ppp_readings.py
```

I should see:

```
 1. O único animal             35 paragraph, 1 interactive not in the EPUB
 2. O alfaiate João            4 paragraph, 12 verse_line, 61 word, 29 question, 2 interactive not in the EPUB
 3. O pulo do gato             14 paragraph, 7 footnote, 57 word, 14 question, 2 interactive not in the EPUB
 4. O homem nu                 28 paragraph, 9 footnote, 78 word, 20 question, 1 interactive not in the EPUB
 5. Capoeira                   3 paragraph, 15 word
 6. O samba                    3 paragraph, 20 word
 7. O futebol                  3 paragraph, 10 word
 8. Portugal                   1 paragraph, 16 word, 1 note, 12 question
 9. Candomblé                  1 paragraph, 6 word
10. A diversidade brasileira   5 paragraph, 16 word, 8 question, 1 interactive not in the EPUB
11. Jogo do Bicho              2 paragraph, 13 word
12. A comida                   2 paragraph, 23 word
13. As festas e os feriados    1 paragraph, 24 word
14. O meio ambiente            1 paragraph, 13 word
15. Parabéns a você            4 verse_line

  word           352
  paragraph      103
  question        83
  verse_line      16
  footnote        16
  note             1
  total          571

Readings: 15  Interactive practices not in the EPUB: 7
Wrote /Users/cravencraven/Developer/fsi-scraper/.cache/ppp/readings.json
```

Check:

- 15 readings, 571 total.
- 13 and 14 have 1 paragraph each. If they're missing, the loose text in the box isn't being read.
- 7 interactive practices.

## Part 9: commit and push

```
git add scripts/ppp_readings.py
```

```
git commit -m "P6-15: readings to readings.json"
```

```
git push
```

Only the script goes into Git. `.cache/` is ignored, so `readings.json` stays on the Mac.

## Check the file later

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

```
python -i
```

```
import json
```

```
records = json.load(open(".cache/ppp/readings.json"))
```

```
len(records)
```

I should see: `571`.

```
sorted({r["reading"] for r in records if r["section"] == "practice"})
```

I should see: `['A diversidade brasileira', 'O alfaiate João', 'O homem nu', 'O pulo do gato', 'Portugal']`. The readings that have questions.

```
exit()
```

## Rebuild from scratch

```
cd ~/Developer/fsi-scraper
```

```
source .venv/bin/activate
```

```
python scripts/ppp_readings.py
```

Same printout as Part 8. Run it from the `fsi-scraper` folder. From anywhere else it can't find the EPUB.

## When it breaks

| What I see | First thing to check |
| --- | --- |
| `No such file` for the EPUB | I'm not in `~/Developer/fsi-scraper`. The script looks for the EPUB from the folder I'm in |
| `ModuleNotFoundError: No module named 'bs4'` | The venv isn't on |
| 13 or 14 missing from the printout | Their text isn't in a `<p>`. The script has to read text that sits straight in the box |
| A reading has no questions when it should | The practice heading is spelled "Pratice", and sometimes it's a `<p>`, not a heading |
| A typo is still there | The fix in `TEXT_FIXES` doesn't match the book exactly (the capital E in "E o clima") |
| A word has no English | `têxtil – textile` uses a dash and a no-break space, not brackets |

## Things to know

- No audio in any reading.
- No English for the story text. Only the footnotes and the vocabulary have English.
- Story 1, O único animal, has no questions. Its only practice is an empty box.
- The 7 empty practice boxes are counted, not saved.
- **Typos fixed in the code:** decor → de cor, urn boneco infável → um boneco inflável, Jodo and Joao → João, ihe → lhe, isso A Onça → isso à Onça, nao → não, tao → tão, completarnente → completamente, lentarnente → lentamente, ser nem → sem nem, Iá → lá, pass por → passar por, o ano todos → o ano todo, intense → intensa, problems → problemas, "clima é clima é" → "clima é", entres → entre, temo → temos, com em → como em, cultural → cultura, aboute → about, em palo → em pêlo. `forte` had no English, so it got "strong".
- **Kept as printed:** the dashes on dialogue lines, the other missing accents (`ja`, `portugues`), and the author names.

## Results

| File | Records | Check |
| --- | --- | --- |
| `readings.json` | 571 from 15 readings | 7 empty practice boxes counted |

Next: P6-16, the word audio.
