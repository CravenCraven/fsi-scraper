"""Pull the dialogues out of the Português para principiantes EPUB3.

Source: UW-Madison, CC BY-NC-SA 4.0. The EPUB stays in .cache/ and out of Git.
"""

import json
import re
import sys
import zipfile
from pathlib import Path

from bs4 import BeautifulSoup

EPUB = Path(".cache/ppp/ppp.epub")
OUT = Path(".cache/ppp/dialogues.json")


def main() -> None:
    book = zipfile.ZipFile(EPUB)
    pages = sorted(n for n in book.namelist() if "dialogo" in n)

    dialogues = []
    for name in pages:
        soup = BeautifulSoup(book.read(name).decode("utf-8"), "html.parser")

        number = int(re.search(r"dialogo-(\d+)", name).group(1))
        source = soup.find("source")
        audio = source["src"] if source else None

        lines = []
        for order, row in enumerate(soup.find_all("tr"), start=1):
            cells = row.find_all("td")
            lines.append(
                {
                    "order": order,
                    "speaker": cells[0].get_text(strip=True).rstrip(":"),
                    "text": cells[1].get_text(strip=True),
                }
            )

        dialogues.append({"number": number, "audio": audio, "lines": lines})

    OUT.write_text(json.dumps(dialogues, ensure_ascii=False, indent=2), encoding="utf-8")

    total = sum(len(d["lines"]) for d in dialogues)
    missing = [d["number"] for d in dialogues if d["audio"] is None]
    print(f"{len(dialogues)} dialogues, {total} lines, no audio: {missing}")
    print(f"saved to {OUT}")


if __name__ == "__main__":
    sys.exit(main())
