"""P6-18: Português para principiantes lição exercises -> .cache/ppp/exercises.json

Every "Practice – Prática" section in the 30 lições. One record per question,
the same way the practice questions work in readings.json (P6-15).

* Interactive exercises (h5p) are empty boxes in the EPUB; each one still gets
  a record (type "interactive") with its label and any instruction.
* Bold text stays marked inside the text as **like this**. In some exercises
  it is a hint to use, in others the words to change; the instruction says which.
* English sentences to put into Portuguese go in `en`, with `pt` null.
* Grammar text that carries on after an exercise with no new heading is left
  out. It is grammar (P6-13), not exercises; it is counted in the printout.

Run from the fsi-scraper repo:  python scripts/ppp_exercises.py
"""

import json
import re
import zipfile
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

EPUB = Path(".cache/ppp/ppp.epub")
OUT = Path(".cache/ppp/exercises.json")

PRACTICE = re.compile(
    r"Pra?c?tice\s*[–-]\s*Prática"
    r"|^17\.7 Review of the Subjunctive")   # 17.7 A sits under a review heading
# "1.1 A.", "4.1 A .", "24. 1 B.", "13.3 A. Write in Portuguese:"
LABEL = re.compile(r"^(\d+)\s*\.\s*(\d+)\s*\.?\s*([A-Z])\s*\.?\s*")
NUMBERED = re.compile(r"^(\d+)\s*\.\s*(.+)$")
# Exercises whose questions are English sentences to put into Portuguese.
TO_PORTUGUESE = re.compile(
    r"^(Translate|Write in Portuguese|Escreva em português|Traduza)", re.IGNORECASE)
# 14.4 B: the label line is a title; the next paragraph is the instruction.
INSTRUCTION_AFTER_LABEL = {"14.4 B"}

# Book typos, fixed on the way in. Applied to every text string.
TEXT_FIXES = {
    "0 agente de viagens": "O agente de viagens",      # 13.1 A, question 4
    "0 professor": "O professor",                      # 17.3 A example (twice)
    "nas suas repostas": "nas suas respostas",          # 24.1 B instruction
}

FIELDS = ["licao", "chapter", "practice", "order", "exercise", "instruction",
          "number", "type", "pt", "en"]


def clean(s):
    s = " ".join(s.replace("\xa0", " ").split())
    for bad, good in TEXT_FIXES.items():
        s = s.replace(bad, good)
    return re.sub(r" ([,.;:!?…])", r"\1", s)


def marked_lines(el):
    """Text of el split on <br/>, bold kept as **...**, empties dropped."""
    lines, segs = [], []

    def flush():
        # merge runs that share the same bold state
        out, cur, cur_b = [], "", None
        for text, b in segs:
            if b == cur_b:
                cur += text
            else:
                if cur:
                    out.append((cur, cur_b))
                cur, cur_b = text, b
        if cur:
            out.append((cur, cur_b))
        s = ""
        for text, b in out:
            if b and text.strip():
                lead = text[: len(text) - len(text.lstrip())]
                trail = text[len(text.rstrip()):]
                s += f"{lead}**{text.strip()}**{trail}"
            else:
                s += text
        lines.append(clean(s))
        segs.clear()

    for d in el.descendants:
        if isinstance(d, Tag) and d.name == "br":
            flush()
        elif isinstance(d, NavigableString):
            bp = d.find_parent(["strong", "b"])
            bold = bp is not None and (bp is el or el in bp.parents)
            segs.append((str(d), bold))
    flush()
    return [x for x in lines if x and x != "****"]


def marked(el):
    return " ".join(marked_lines(el))


def strip_label(s):
    """'**1.1 A.** Click on…' -> 'Click on…'. Bold that runs on past the
    label (14.4 B: '**14.4 B. Review of Commands…**') stays marked."""
    n = LABEL.match(s.replace("**", "")).end()   # label length, bold ignored
    i = used = toggles = 0
    while used < n or s.startswith("**", i):
        if s.startswith("**", i):
            i, toggles = i + 2, toggles + 1
        else:
            i, used = i + 1, used + 1
    rest = re.sub(r"^[\s.]+", "", s[i:])       # "4.3 B ." leaves a stray dot
    if toggles % 2 and rest:
        rest = "**" + rest
    return rest or None


def split_en(text):
    pt, en = text.split("[", 1)
    return clean(pt), clean(en.rsplit("]", 1)[0])


def blocks(el):
    """The page's blocks in order; plain wrapper divs are opened up."""
    for c in el.children:
        if not isinstance(c, Tag):
            continue
        cls = set(c.get("class") or [])
        boxes = {"textbox", "h5p-content", "h5p-iframe-wrapper"}
        if c.name == "div" and not cls & boxes \
                and c.find(["p", "div", "h3", "h5", "table", "ul", "ol"]):
            yield from blocks(c)
        else:
            yield c


class Lesson:
    def __init__(self, licao, chapter):
        self.licao, self.chapter = licao, chapter
        self.records = []
        self.ex = None              # the exercise being read
        self.in_practice = False
        self.practice = None
        self.order = 0
        self.skipped = []           # grammar text after exercises, left out

    def add(self, type_, **kw):
        r = dict.fromkeys(FIELDS)
        r.update(licao=self.licao, chapter=self.chapter, practice=self.practice,
                 order=self.ex["order"], exercise=self.ex["exercise"],
                 instruction=self.ex["instruction"], type=type_)
        r.update(kw)
        self.records.append(r)
        self.ex["records"] += 1

    def end_exercise(self):
        if self.ex and self.ex["records"] == 0:
            # 27.3 A and B: the instruction is the whole exercise
            self.add("prompt")
        self.ex = None

    def walk(self, root):
        for b in blocks(root):
            self.visit(b)
        self.end_exercise()

    def visit(self, b):
        cls = set(b.get("class") or [])
        text = clean(b.get_text(" "))

        if b.name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.end_exercise()
            self.in_practice = b.name == "h5" and bool(PRACTICE.search(text))
            return
        if not self.in_practice:
            return

        if cls & {"h5p-content", "h5p-iframe-wrapper"}:
            if self.ex and not self.ex["done"]:
                self.add("interactive")
                self.ex["done"] = True
            else:
                self.skipped.append(text or "(interactive box)")
            return

        can_label = b.name in ("p", "div") and "textbox" not in cls
        m = LABEL.match(text) if can_label else None
        if m:
            self.end_exercise()
            label = f"{m.group(1)}.{m.group(2)} {m.group(3)}"
            self.practice = f"{m.group(1)}.{m.group(2)}"
            self.order += 1
            instruction = strip_label(marked(b))
            self.ex = {"exercise": label, "order": self.order,
                       "instruction": instruction,
                       "done": False, "records": 0, "examples": 0}
            return

        if not text:
            return
        if self.ex is None or self.ex["done"]:
            self.skipped.append(text)
            return

        ex = self.ex
        if "textbox" in cls:
            return self.box(b)
        if ex["exercise"] in INSTRUCTION_AFTER_LABEL and ex["examples"] == 0 \
                and not ex.get("extra"):
            ex["instruction"] = " ".join(x for x in (ex["instruction"], marked(b)) if x)
            ex["extra"] = True
            return
        # a worked example between the instruction and the questions
        ex["examples"] += 1
        self.add("example", number=ex["examples"], pt=marked(b))

    def box(self, b):
        ex = self.ex
        lis = b.find_all("li")
        paras = b.find_all("p")
        if paras and lis:
            # 13.3 B: an ad to read, then its vocabulary
            for i, p in enumerate(paras, 1):
                self.add("passage", number=i, pt=marked(p))
            for i, li in enumerate(lis, 1):
                pt, en = split_en(clean(li.get_text(" ")))
                self.add("word", number=i, pt=pt, en=en)
        else:
            to_pt = bool(ex["instruction"] and TO_PORTUGUESE.match(
                ex["instruction"].replace("**", "")))
            if lis:                     # <ol><li>: the list numbers them
                qs = [marked(li) for li in lis]
            elif len(paras) > 1:
                qs = [line for p in paras for line in marked_lines(p)]
            else:
                qs = marked_lines(b)
            qs = [q for q in qs if q]
            numbered = any(NUMBERED.match(q) for q in qs)
            items = []                  # [number, text]
            for i, q in enumerate(qs, 1):
                m = NUMBERED.match(q)
                if m:
                    items.append([int(m.group(1)), m.group(2)])
                elif numbered and items:
                    # 17.6 A: "– He began four years ago." belongs to question 1
                    items[-1][1] += " " + q
                else:
                    items.append([i, q])
            for num, q in items:
                if to_pt:
                    self.add("question", number=num, en=q)
                else:
                    self.add("question", number=num, pt=q)
        ex["done"] = True


def main():
    epub = zipfile.ZipFile(EPUB)
    pages = sorted(n for n in epub.namelist() if "-licao-" in n)
    lessons = []
    for name in pages:
        licao = int(re.search(r"licao-(\d+)", name).group(1))
        page = BeautifulSoup(epub.read(name), "html.parser")
        ls = Lesson(licao, Path(name).stem)
        ls.walk(page.find("div", class_="ugc") or page.body)
        lessons.append(ls)

    records = [r for ls in lessons for r in ls.records]
    for ls in lessons:
        c = Counter(r["type"] for r in ls.records)
        n_ex = len({r["order"] for r in ls.records})
        types = ("question", "example", "interactive", "prompt", "passage", "word")
        parts = ", ".join(f"{c[t]} {t}" for t in types if c[t])
        skip = f" | {len(ls.skipped)} grammar blocks left out" if ls.skipped else ""
        print(f"Lição {ls.licao:>2}: {n_ex:>2} exercises | {parts}{skip}")

    print()
    for t, n in Counter(r["type"] for r in records).most_common():
        print(f"  {t:<12}{n:>5}")
    print(f"  {'total':<12}{len(records):>5}")
    n_ex = len({(r['licao'], r['order']) for r in records})
    n_int = sum(1 for r in records if r["type"] == "interactive")
    print(f"\nExercises: {n_ex}  (interactive, not in the EPUB: {n_int})")
    print(f"Grammar blocks left out: {sum(len(ls.skipped) for ls in lessons)}")

    OUT.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"Wrote {OUT.resolve()}")


if __name__ == "__main__":
    main()
