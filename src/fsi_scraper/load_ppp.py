"""Load Português para principiantes into the segments table (P6-17).

The six scripts in scripts/ppp_*.py read the EPUB and write JSON files into
.cache/ppp/. This module reads those JSON files and writes:

* one `course` row, `ppp`
* one `lesson` row per lição (part 'licao', 30), preliminary lesson
  (part 'prelim', 4) and reading (part 'reading', 15)
* one `segments` row per JSON record (6,974)
* one `segment_audio` row per mp3 a segment points to

Choices (Dec 17 2026):
* kind = the type the script wrote; prelim's `dialogue_line` becomes `dialog`.
* spot = the section. Sub-headings go in the details box as `subsection`.
* Words that mix English and Portuguese (explanations, notes) go in `text`.
* Inside a lição: grammar, then exercises, then vocabulary, then the Diálogo.
* A Diálogo's mp3 covers the whole dialogue, so it goes on its first line only.
* Every other field goes in `details`, except prelim `sound` -> target_sound.

Like `load`, running it twice leaves the database the same as running it once:
lessons are upserted and each lesson's segments are replaced wholesale.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import psycopg

COURSE = (
    "ppp",
    "Português para principiantes",
    "UW-Madison",
    "https://wisc.pb.unizin.org/portuguese",
    "CC BY-NC-SA 4.0",
    "Português para principiantes, Department of Spanish & Portuguese, "
    "University of Wisconsin-Madison. CC BY-NC-SA 4.0.",
)

# Where the mp3s will sit on the fsi-audio volume, in front of the EPUB path.
AUDIO_PREFIX = "ppp/"

PRELIM_TITLES = {
    1: ("front-matter-002-first-preliminary-lesson", "First Preliminary Lesson"),
    2: ("front-matter-003-second-preliminary-lesson", "Second Preliminary Lesson"),
    3: ("front-matter-004-third-preliminary-lesson", "Third Preliminary Lesson"),
    4: ("front-matter-005-fourth-preliminary-lesson", "Fourth Preliminary Lesson"),
}


@dataclass
class Segment:
    kind: str
    spot: str | None = None
    pt: str | None = None
    en: str | None = None
    text: str | None = None
    target_sound: str | None = None
    details: dict = field(default_factory=dict)
    audio: str | None = None          # path inside the EPUB, e.g. assets/x.mp3


@dataclass
class PppLesson:
    part: str                         # 'licao', 'prelim' or 'reading'
    number: int
    location: str
    title: str
    segments: list[Segment] = field(default_factory=list)


def _details(record: dict, used: set[str]) -> dict:
    """Every field not already in a column, with empty ones left out."""
    return {k: v for k, v in record.items() if k not in used and v is not None}


def _read(folder: Path, name: str):
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def build(folder: Path) -> list[PppLesson]:
    """Turn the six JSON files into lessons with their segments, in order."""
    lessons: dict[tuple[str, int], PppLesson] = {}

    def lesson(part, number, location, title):
        key = (part, number)
        if key not in lessons:
            lessons[key] = PppLesson(part, number, location, title)
        return lessons[key]

    # The 30 lições, created up front so they come out in number order.
    chapters = {r["licao"]: r["chapter"] for r in _read(folder, "exercises")}
    for n in range(1, 31):
        lesson("licao", n, chapters.get(n, f"licao-{n}"), f"Lição {n}")

    # 1. Grammar, in page order.
    grammar = sorted(_read(folder, "grammar"), key=lambda r: (r["licao"], r["order"]))
    for r in grammar:
        # Verb tables keep their Portuguese in `form` ("Eu creio", "-ei"),
        # diminutive tables in `diminutive`; it goes in pt like everything else.
        pt_field = next((f for f in ("pt", "form", "diminutive")
                         if r.get(f) is not None), "pt")
        lessons[("licao", r["licao"])].segments.append(Segment(
            kind=r["type"], spot=r["section"], pt=r.get(pt_field), en=r.get("en"),
            text=r.get("text"),
            details=_details(r, {"licao", "section", "type", pt_field, "en", "text"}),
        ))

    # 2. Exercises, in page order (the file is already in that order).
    for r in _read(folder, "exercises"):
        lessons[("licao", r["licao"])].segments.append(Segment(
            kind=r["type"], spot=f"Exercise {r['exercise']}", pt=r["pt"], en=r["en"],
            details=_details(r, {"licao", "chapter", "type", "pt", "en"}),
        ))

    # 3. Vocabulary, in the order the script wrote it.
    for r in _read(folder, "vocabulary"):
        lessons[("licao", r["licao"])].segments.append(Segment(
            kind="word", spot=r["section"], pt=r["pt"], en=r["en"],
            audio=r["audio"],
        ))

    # 4. The Diálogo, its mp3 on the first line only.
    for d in _read(folder, "dialogues"):
        lines = sorted(d["lines"], key=lambda x: x["order"])
        for i, line in enumerate(lines):
            lessons[("licao", d["number"])].segments.append(Segment(
                kind="dialog", spot=f"Diálogo {d['number']}", pt=line["text"],
                details=_details(line, {"text"}),
                audio=d["audio"] if i == 0 else None,
            ))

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

    # Readings, numbered by their place in the book.
    for r in _read(folder, "readings"):
        lesson("reading", r["order"], r["chapter"], r["reading"]).segments.append(
            Segment(
                kind=r["type"], spot=r["section"], pt=r["pt"], en=r["en"],
                details=_details(r, {"reading", "order", "chapter", "section",
                                     "type", "pt", "en"}),
            ))

    return list(lessons.values())


def audio_info(epub: Path, paths: set[str]) -> dict[str, tuple[str, int]]:
    """sha256 and size of each mp3, read straight out of the EPUB."""
    info = {}
    with zipfile.ZipFile(epub) as z:
        names = {n.split("/", 1)[-1]: n for n in z.namelist()}
        for path in sorted(paths):
            data = z.read(names[path])
            info[path] = (hashlib.sha256(data).hexdigest(), len(data))
    return info


UPSERT_COURSE = """
INSERT INTO course (slug, title, provider, url, license, credit)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (slug) DO UPDATE SET
    title = EXCLUDED.title, provider = EXCLUDED.provider, url = EXCLUDED.url,
    license = EXCLUDED.license, credit = EXCLUDED.credit
"""

UPSERT_LESSON = """
INSERT INTO lesson (course, part, number, location, title)
VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (course, part, number) DO UPDATE SET
    location = EXCLUDED.location, title = EXCLUDED.title
RETURNING id
"""

INSERT_SEGMENT = """
INSERT INTO segments (lesson_id, seq, kind, spot, pt, en, text, target_sound, details)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

INSERT_AUDIO = """
INSERT INTO segment_audio (segment_id, path, sha256, bytes)
SELECT id, %s, %s, %s FROM segments WHERE lesson_id = %s AND seq = %s
"""


def load(conn: psycopg.Connection, lessons: list[PppLesson],
         audio: dict[str, tuple[str, int]]) -> tuple[int, int, int]:
    """Write it all. Returns (lessons, segments, audio rows) written.

    The caller's `with psycopg.connect(...)` block is the transaction: if
    anything here fails, none of it is saved.
    """
    n_segments = n_audio = 0
    with conn.cursor() as cur:
        cur.execute(UPSERT_COURSE, COURSE)
        for ls in lessons:
            cur.execute(UPSERT_LESSON, (COURSE[0], ls.part, ls.number,
                                        ls.location, ls.title))
            (lesson_id,) = cur.fetchone()
            # Replace this lesson's segments wholesale; audio rows go with them.
            cur.execute("DELETE FROM segments WHERE lesson_id = %s", (lesson_id,))
            cur.executemany(INSERT_SEGMENT, [
                (lesson_id, seq, s.kind, s.spot, s.pt, s.en, s.text,
                 s.target_sound, json.dumps(s.details, ensure_ascii=False))
                for seq, s in enumerate(ls.segments, 1)
            ])
            n_segments += len(ls.segments)
            with_audio = [(seq, s.audio) for seq, s in enumerate(ls.segments, 1)
                          if s.audio]
            cur.executemany(INSERT_AUDIO, [
                (AUDIO_PREFIX + path, *audio[path], lesson_id, seq)
                for seq, path in with_audio
            ])
            n_audio += len(with_audio)
    return len(lessons), n_segments, n_audio
