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
