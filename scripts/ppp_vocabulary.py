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
