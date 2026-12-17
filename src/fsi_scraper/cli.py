"""fsi-scraper command line interface.

`discover` walks a course and reports every downloadable asset. It writes
nothing and downloads no course material.

`fetch` runs the same walk, then downloads each asset into data/raw/.

`parse` reads the downloaded FAST student texts and prints the dialogs.

`load` writes the file list and the parsed lessons into Postgres.

`load-ppp` writes Português para principiantes (the JSON files the
scripts/ppp_*.py scripts made) into the segments table.

`export` reads a small sample back out of Postgres as JSON for the demo page.

Some courses are one page; others are an index plus a page per unit. The
crawl handles both: it follows whatever `parser.follow()` yields, visits each
page once, and sleeps between requests.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path
from urllib import robotparser
from urllib.parse import urlparse

import requests

from . import export, fetch, load, load_ppp, parse_cob, parse_fast
from .models import Resource
from .sources import base, coerll_cob, fsi_fast, fsi_programmatic  # noqa: F401

USER_AGENT = (
    "fsi-scraper/0.1 (+https://github.com/CravenCraven/fsi-scraper) "
    "personal study corpus"
)
DEFAULT_DELAY = 1.0


class Fetcher:
    """HTTP with a shared session, a delay between requests, and a page cache."""

    def __init__(self, delay: float = DEFAULT_DELAY, cache: Path | None = None):
        self.delay = delay
        self.cache = cache
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._last = 0.0
        self.requests_made = 0
        self._robots: dict[str, robotparser.RobotFileParser] = {}

    def _cache_path(self, url: str) -> Path | None:
        if not self.cache:
            return None
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in url)[-150:]
        return self.cache / f"{safe}.html"

    def _wait(self) -> None:
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)

    def allowed(self, url: str) -> bool:
        """True if the site's robots.txt lets us fetch this URL."""
        parts = urlparse(url)
        site = f"{parts.scheme}://{parts.netloc}"
        if site not in self._robots:
            rules = robotparser.RobotFileParser()
            lines: list[str] = []
            try:
                response = self.session.get(f"{site}/robots.txt", timeout=30)
                if response.status_code == 200:
                    lines = response.text.splitlines()
            except requests.RequestException:
                pass
            rules.parse(lines)
            self._robots[site] = rules
        return self._robots[site].can_fetch(USER_AGENT, url)

    def get(self, url: str) -> str:
        cached = self._cache_path(url)
        if cached and cached.exists():
            return cached.read_text(encoding="utf-8")

        if not self.allowed(url):
            raise requests.RequestException(f"blocked by robots.txt: {url}")
        self._wait()
        response = self.session.get(url, timeout=30)
        self._last = time.monotonic()
        self.requests_made += 1
        response.raise_for_status()

        if cached:
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_text(response.text, encoding="utf-8")
        return response.text

    def stream(self, url: str, headers: dict | None = None) -> requests.Response:
        """GET a large file. Same session and delay; the body is read later."""
        if not self.allowed(url):
            raise requests.RequestException(f"blocked by robots.txt: {url}")
        self._wait()
        response = self.session.get(url, timeout=60, stream=True, headers=headers)
        self._last = time.monotonic()
        self.requests_made += 1
        response.raise_for_status()
        return response


def crawl(
    parser: base.CourseParser,
    fetcher: Fetcher,
    start: str,
    max_pages: int = 200,
    progress: bool = True,
) -> list[Resource]:
    queue = [start]
    visited: set[str] = set()
    by_url: dict[str, Resource] = {}

    while queue and len(visited) < max_pages:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)

        try:
            html = fetcher.get(url)
        except requests.RequestException as exc:
            print(f"  ! {url}: {exc}", file=sys.stderr)
            continue

        for resource in parser.parse(html, url):
            by_url.setdefault(resource.url, resource)

        for follow_url in parser.follow(html, url):
            if follow_url not in visited:
                queue.append(follow_url)

        if progress:
            print(f"  [{len(visited)}] {len(by_url)} assets  {url}", file=sys.stderr)

    if len(visited) >= max_pages and queue:
        print(
            f"  ! stopped at --max-pages {max_pages}, {len(queue)} still queued",
            file=sys.stderr,
        )

    return sorted(
        by_url.values(),
        key=lambda r: (r.section or "", r.ordinal or 0, r.kind, r.filename),
    )


def print_table(resources: list[Resource]) -> None:
    width = max((len(r.title) for r in resources), default=10)
    for r in resources:
        print(f"{r.kind:<5}  {r.section or '-':<9}  {r.title:<{width}}  {r.filename}")


def summarise(resources: list[Resource]) -> str:
    counts: dict[str, int] = {}
    for r in resources:
        counts[r.kind] = counts.get(r.kind, 0) + 1
    parts = ", ".join(f"{n} {k}" for k, n in sorted(counts.items()))
    ordinals = {r.ordinal for r in resources if r.ordinal}
    span = f"; units {min(ordinals)}-{max(ordinals)}" if ordinals else ""
    return f"{len(resources)} assets: {parts}{span}"


def cmd_discover(args: argparse.Namespace) -> int:
    parser = base.get(args.course)

    if args.page and not args.page.startswith(("http://", "https://")):
        resources = sorted(
            {r.url: r for r in parser.parse(
                Path(args.page).read_text(encoding="utf-8"), parser.page_url
            )}.values(),
            key=lambda r: (r.section or "", r.ordinal or 0, r.kind),
        )
    else:
        fetcher = Fetcher(delay=args.delay,
                          cache=Path(args.cache) if args.cache else None)
        resources = crawl(
            parser, fetcher, args.page or parser.page_url,
            max_pages=args.max_pages,
        )
        print(f"  {fetcher.requests_made} requests made", file=sys.stderr)

    if not resources:
        print("no resources found -- page markup may have changed", file=sys.stderr)
        return 1

    if args.format == "json":
        print(json.dumps(
            [dataclasses.asdict(r) for r in resources], indent=2, default=str
        ))
    else:
        print_table(resources)

    print(f"\n{summarise(resources)}", file=sys.stderr)
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    parser = base.get(args.course)
    fetcher = Fetcher(delay=args.delay,
                      cache=Path(args.cache) if args.cache else None)
    resources = crawl(parser, fetcher, parser.page_url, max_pages=args.max_pages)
    if args.kind:
        resources = [r for r in resources if r.kind in args.kind]
    if not resources:
        print("nothing to fetch", file=sys.stderr)
        return 1

    root = Path(args.out)
    got = have = failed = 0
    total_bytes = 0
    for i, resource in enumerate(resources, 1):
        try:
            result = fetch.download(fetcher, resource, root)
        except (requests.RequestException, OSError) as exc:
            failed += 1
            print(f"  ! {resource.filename}: {exc}", file=sys.stderr)
            continue
        total_bytes += result.bytes
        if result.downloaded:
            got += 1
        else:
            have += 1
        status = "got " if result.downloaded else "have"
        print(f"  [{i}/{len(resources)}] {status} {result.bytes / 1e6:7.1f} MB  "
              f"{result.path}", file=sys.stderr)

    print(f"\n{got} downloaded, {have} already on disk, {failed} failed; "
          f"{total_bytes / 1e6:.1f} MB in {root}", file=sys.stderr)
    return 1 if failed else 0


# course -> function that turns that course's PDFs into lessons
TEXT_PARSERS = {
    "brazilian-portuguese-fast": parse_fast.parse_books,
    "conversa-brasileira": parse_cob.parse_books,
}


def cmd_parse(args: argparse.Namespace) -> int:
    folder = Path(args.raw) / args.course / "pdf"
    books = sorted(folder.glob("*.pdf"))
    if not books:
        print(f"no PDFs in {folder} -- run `fsi-scraper fetch --kind pdf` first",
              file=sys.stderr)
        return 1

    lessons = TEXT_PARSERS[args.course](books)
    if args.lesson:
        lessons = [lesson for lesson in lessons if lesson.number == args.lesson]

    if args.format == "json":
        print(json.dumps([dataclasses.asdict(lesson) for lesson in lessons],
                         indent=2, ensure_ascii=False))
    else:
        for lesson in lessons:
            print(f"\nLesson {lesson.number}: {lesson.location} / {lesson.title}")
            for line in lesson.lines:
                print(f"  {line.speaker or '':<3} {line.text}")
                if line.translation:
                    print(f"  {'':<3} = {line.translation}")

    total = sum(len(lesson.lines) for lesson in lessons)
    empty = [lesson.number for lesson in lessons if not lesson.lines]
    print(f"\n{len(lessons)} lessons, {total} dialog lines"
          + (f"; no dialog found in {empty}" if empty else ""), file=sys.stderr)
    return 1 if empty else 0


def cmd_load(args: argparse.Namespace) -> int:
    import psycopg

    course = args.course
    books = sorted((Path(args.raw) / course / "pdf").glob("*.pdf"))
    if not books:
        print("no PDFs to parse -- run `fsi-scraper fetch --kind pdf` first",
              file=sys.stderr)
        return 1

    fetcher = Fetcher(delay=args.delay,
                      cache=Path(args.cache) if args.cache else None)
    parser = base.get(course)
    resources = crawl(parser, fetcher, parser.page_url, progress=False)
    lessons = TEXT_PARSERS[course](books)

    with psycopg.connect(load.database_url()) as conn:
        counts = load.load(conn, parser, resources, lessons, Path(args.raw))

    print(f"{course}: loaded %d resources, %d lessons, %d dialog lines" % counts,
          file=sys.stderr)
    return 0


def cmd_load_ppp(args: argparse.Namespace) -> int:
    import psycopg

    folder = Path(args.dir)
    epub = folder / "ppp.epub"
    missing = [f for f in ("dialogues", "vocabulary", "grammar", "prelim",
                           "readings", "exercises")
               if not (folder / f"{f}.json").exists()]
    if missing or not epub.exists():
        print(f"missing in {folder}: "
              + ", ".join([f"{m}.json" for m in missing]
                          + ([] if epub.exists() else ["ppp.epub"]))
              + " -- run the scripts/ppp_*.py scripts first", file=sys.stderr)
        return 1

    lessons = load_ppp.build(folder)
    paths = {s.audio for ls in lessons for s in ls.segments if s.audio}
    audio = load_ppp.audio_info(epub, paths)

    with psycopg.connect(load.database_url()) as conn:
        counts = load_ppp.load(conn, lessons, audio)

    n_lessons, n_segments, n_audio = counts
    print(f"ppp: loaded {n_lessons} lessons, {n_segments} segments, "
          f"{n_audio} audio files", file=sys.stderr)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    import psycopg

    with psycopg.connect(load.database_url()) as conn:
        data = export.export(conn, limit=args.limit)

    if not data["lessons"]:
        print("database has no lessons -- run `fsi-scraper load` first",
              file=sys.stderr)
        return 1

    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    Path(args.out).write_text(text, encoding="utf-8")
    t = data["totals"]
    print(f"wrote {args.out}: {len(data['lessons'])} sample lessons from "
          f"{len(data['courses'])} courses (of {t['lessons']} lessons, "
          f"{t['dialog_lines']} lines, {t['files']} files)", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fsi-scraper")
    sub = ap.add_subparsers(dest="command", required=True)

    d = sub.add_parser("discover", help="list downloadable assets for a course")
    d.add_argument("--course", default="brazilian-portuguese-fast",
                   choices=base.registered())
    d.add_argument("--page", help="override the start URL, or a path to saved HTML")
    d.add_argument("--format", choices=("table", "json"), default="table")
    d.add_argument("--delay", type=float, default=DEFAULT_DELAY,
                   help="seconds between HTTP requests (default 1.0)")
    d.add_argument("--cache", help="directory to cache fetched pages in")
    d.add_argument("--max-pages", type=int, default=200)
    d.set_defaults(func=cmd_discover)

    f = sub.add_parser("fetch", help="download a course's assets into data/raw")
    f.add_argument("--course", default="brazilian-portuguese-fast",
                   choices=base.registered())
    f.add_argument("--kind", action="append", choices=("pdf", "audio", "zip"),
                   help="only this kind; repeat for more (default: all)")
    f.add_argument("--out", default="data/raw", help="where files go")
    f.add_argument("--delay", type=float, default=DEFAULT_DELAY,
                   help="seconds between HTTP requests (default 1.0)")
    f.add_argument("--cache", help="directory to cache fetched pages in")
    f.add_argument("--max-pages", type=int, default=200)
    f.set_defaults(func=cmd_fetch)

    p = sub.add_parser("parse", help="print the FAST dialogs from downloaded PDFs")
    p.add_argument("--course", default="brazilian-portuguese-fast",
                   choices=sorted(TEXT_PARSERS))
    p.add_argument("--raw", default="data/raw", help="where fetch put the files")
    p.add_argument("--lesson", type=int, help="only this lesson number")
    p.add_argument("--format", choices=("table", "json"), default="table")
    p.set_defaults(func=cmd_parse)

    lo = sub.add_parser("load", help="write a course's files and lessons into Postgres")
    lo.add_argument("--course", default="brazilian-portuguese-fast",
                    choices=sorted(TEXT_PARSERS))
    lo.add_argument("--raw", default="data/raw", help="where fetch put the files")
    lo.add_argument("--delay", type=float, default=DEFAULT_DELAY,
                    help="seconds between HTTP requests (default 1.0)")
    lo.add_argument("--cache", help="directory to cache fetched pages in")
    lo.set_defaults(func=cmd_load)

    pp = sub.add_parser("load-ppp",
                        help="write Português para principiantes into segments")
    pp.add_argument("--dir", default=".cache/ppp",
                    help="where the JSON files and ppp.epub are")
    pp.set_defaults(func=cmd_load_ppp)

    ex = sub.add_parser("export", help="write a JSON sample for the demo page")
    ex.add_argument("--out", default="corpus-sample.json")
    ex.add_argument("--limit", type=int, default=3,
                    help="how many lessons per course (default 3)")
    ex.set_defaults(func=cmd_export)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
