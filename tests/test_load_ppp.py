"""load-ppp tests: a tiny copy of each JSON file, loaded into corpus_test.

The database test is skipped when the local Docker Postgres is not running,
like test_load.py. The build test needs no database.
"""

import hashlib
import json
import zipfile

import psycopg
import pytest
from test_load import db  # noqa: F401  (the same corpus_test database)

from fsi_scraper import load_ppp

FILES = {
    "dialogues": [{"number": 1, "audio": "assets/licao01.mp3", "lines": [
        {"order": 1, "speaker": "Luísa", "text": "Como é o seu nome?"},
        {"order": 2, "speaker": "Pedro", "text": "O meu nome é Pedro, e o seu?"},
    ]}],
    "vocabulary": [{"licao": 1, "section": "Countries – Países", "pt": "a Alemanha",
                    "en": "Germany", "audio": "assets/L01_001.mp3"}],
    "grammar": [
        {"licao": 1, "order": 2, "table": 5, "section": "Irregular Verbs",
         "subsection": None, "type": "form", "verb": "crer", "person": "eu",
         "form": "Eu creio"},
        {"licao": 1, "order": 1, "table": None, "section": "Irregular Verbs",
         "subsection": "Crer", "type": "explanation", "text": "**Crer** means"},
    ],
    "exercises": [{"licao": 1, "chapter": "chapter-001-licao-1", "practice": "1.1",
                   "order": 1, "exercise": "1.1 A", "instruction": "Answer.",
                   "number": 1, "type": "question", "pt": "Quem é você?",
                   "en": None}],
    "prelim": [{"lesson": 4, "section": "To express “you”", "subsection": None,
                "type": "dialogue_line", "dialogue": 1, "line": 1,
                "pt": "Bom dia, Teresa.", "en": "Good morning, Teresa."},
               {"lesson": 1, "section": "Vowels", "type": "word", "word": "há",
                "sound": "[a]", "rule": "1.1 [a]"}],
    "readings": [{"reading": "O único animal", "kind": "story", "order": 1,
                  "chapter": "chapter-061-o-unico-animal", "section": "text",
                  "type": "paragraph", "pt": "O homem é o único animal.",
                  "en": None, "author": "Luís Veríssimo"}],
}
MP3 = {"assets/licao01.mp3": b"dialogue audio", "assets/L01_001.mp3": b"word audio"}


@pytest.fixture
def folder(tmp_path):
    for name, records in FILES.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(records), encoding="utf-8")
    with zipfile.ZipFile(tmp_path / "ppp.epub", "w") as z:
        for path, data in MP3.items():
            z.writestr(f"OEBPS/{path}", data)
    return tmp_path


def test_build_puts_each_field_where_she_chose(folder):
    lessons = {(ls.part, ls.number): ls for ls in load_ppp.build(folder)}
    assert len([k for k in lessons if k[0] == "licao"]) == 30

    licao1 = lessons[("licao", 1)].segments
    # grammar in page order, then exercises, then vocabulary, then the Diálogo
    assert [s.kind for s in licao1] == [
        "explanation", "form", "question", "word", "dialog", "dialog"]
    explanation, form, question, word, line1, line2 = licao1

    assert explanation.text == "**Crer** means" and explanation.pt is None
    assert explanation.spot == "Irregular Verbs"
    assert explanation.details["subsection"] == "Crer"
    assert form.pt == "Eu creio" and form.details["verb"] == "crer"
    assert "form" not in form.details
    assert question.spot == "Exercise 1.1 A"
    assert word.audio == "assets/L01_001.mp3"
    assert line1.spot == "Diálogo 1" and line1.audio == "assets/licao01.mp3"
    assert line2.audio is None                    # first line only

    prelim_line = lessons[("prelim", 4)].segments[0]
    assert prelim_line.kind == "dialog"
    vowel = lessons[("prelim", 1)].segments[0]
    assert vowel.pt == "há" and vowel.target_sound == "[a]"

    reading = lessons[("reading", 1)]
    assert reading.title == "O único animal"
    assert reading.segments[0].details["author"] == "Luís Veríssimo"


def test_load_twice_leaves_database_unchanged(db, folder):  # noqa: F811
    lessons = load_ppp.build(folder)
    audio = load_ppp.audio_info(folder / "ppp.epub",
                                {s.audio for ls in lessons for s in ls.segments
                                 if s.audio})
    with psycopg.connect(db) as conn:
        first = load_ppp.load(conn, lessons, audio)
    with psycopg.connect(db) as conn:
        second = load_ppp.load(conn, lessons, audio)

    # 30 lições + prelim 1 and 4 + 1 reading; 9 segments; 2 mp3s
    assert first == second == (33, 9, 2)

    with psycopg.connect(db) as conn:
        counts = conn.execute(
            "select (select count(*) from lesson),"
            "       (select count(*) from segments),"
            "       (select count(*) from segment_audio)"
        ).fetchone()
        path, sha256, size = conn.execute(
            "select a.path, a.sha256, a.bytes from segment_audio a"
            " join segments s on s.id = a.segment_id where s.kind = 'dialog'"
        ).fetchone()

    assert counts == (33, 9, 2)
    assert path == "ppp/assets/licao01.mp3"
    assert sha256 == hashlib.sha256(b"dialogue audio").hexdigest()
    assert size == len(b"dialogue audio")
