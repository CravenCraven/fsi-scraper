"""Write discovered files and parsed lessons into Postgres.

Every write is an upsert, so running `load` twice leaves the database
exactly as running it once.

The connection string comes from DATABASE_URL. Locally that is the Docker
Compose Postgres; on the cluster the same code points at CloudNativePG by
changing only that variable.
"""

from __future__ import annotations

import dataclasses
import os
from pathlib import Path

import psycopg

from .fetch import sha256_of, target_path
from .models import Resource
from .parse_fast import Lesson
from .sources.base import CourseParser

DEFAULT_URL = "postgresql://postgres:postgres@localhost:5432/corpus"

UPSERT_RESOURCE = """
INSERT INTO resource (source, provider, course, kind, url, filename, title,
                      section, ordinal, part, declared_bytes, discovered_at)
VALUES (%(source)s, %(provider)s, %(course)s, %(kind)s, %(url)s, %(filename)s,
        %(title)s, %(section)s, %(ordinal)s, %(part)s, %(declared_bytes)s,
        %(discovered_at)s)
ON CONFLICT (url) DO UPDATE SET
    source = EXCLUDED.source,
    provider = EXCLUDED.provider,
    course = EXCLUDED.course,
    kind = EXCLUDED.kind,
    filename = EXCLUDED.filename,
    title = EXCLUDED.title,
    section = EXCLUDED.section,
    ordinal = EXCLUDED.ordinal,
    part = EXCLUDED.part,
    declared_bytes = EXCLUDED.declared_bytes
"""
# discovered_at is left out of the update on purpose: it keeps the date the
# file was FIRST seen, which is the useful one.

UPSERT_COURSE = """
INSERT INTO course (slug, title, provider, url, license, credit)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (slug) DO UPDATE SET
    title = EXCLUDED.title,
    provider = EXCLUDED.provider,
    url = EXCLUDED.url,
    license = EXCLUDED.license,
    credit = EXCLUDED.credit
"""

UPSERT_LESSON = """
INSERT INTO lesson (course, number, location, title)
VALUES (%s, %s, %s, %s)
ON CONFLICT (course, part, number) DO UPDATE SET
    location = EXCLUDED.location,
    title = EXCLUDED.title
RETURNING id
"""

SET_HASH = """
UPDATE resource SET sha256 = %s, fetched_bytes = %s WHERE url = %s
"""

INSERT_LINE = """
INSERT INTO dialog_line (lesson_id, seq, speaker, text, translation, page)
VALUES (%s, %s, %s, %s, %s, %s)
"""


def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)


def load(
    conn: psycopg.Connection,
    source: CourseParser,
    resources: list[Resource],
    lessons: list[Lesson],
    raw: Path,
) -> tuple[int, int, int]:
    """Upsert everything. Returns (resources, lessons, dialog lines) written.

    The caller's `with psycopg.connect(...)` block is the transaction: if
    anything here fails, none of it is saved.
    """
    course = source.course
    lines_written = 0
    with conn.cursor() as cur:
        # The course row first: lessons point at it.
        cur.execute(UPSERT_COURSE, (course, source.title, source.provider,
                                    source.page_url, source.license, source.credit))
        for resource in resources:
            cur.execute(UPSERT_RESOURCE, dataclasses.asdict(resource))
            path = target_path(raw, resource)
            if path.exists():
                cur.execute(SET_HASH, (sha256_of(path), path.stat().st_size,
                                       resource.url))

        for lesson in lessons:
            cur.execute(UPSERT_LESSON,
                        (course, lesson.number, lesson.location, lesson.title))
            (lesson_id,) = cur.fetchone()

            # The line count can change when the parser improves, so replace
            # this lesson's lines wholesale rather than matching them up.
            cur.execute("DELETE FROM dialog_line WHERE lesson_id = %s",
                        (lesson_id,))
            cur.executemany(INSERT_LINE, [
                (lesson_id, line.seq, line.speaker, line.text, line.translation,
                 line.page)
                for line in lesson.lines
            ])
            lines_written += len(lesson.lines)

    return len(resources), len(lessons), lines_written
