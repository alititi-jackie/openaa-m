#!/usr/bin/env python3
"""Synchronize or verify embedded offline project documents."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATTERN = re.compile(r'(<script type="application/json" id="archive-data">)(.*?)(</script>)', re.S)
FILES = ("specification.md", "revision.md", "tasks.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    failed = False
    counts = {}
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir() or (folder.name != "template" and "." not in folder.name):
            continue
        try:
            data = {name: (folder / name).read_text(encoding="utf-8") for name in FILES}
            counts[folder.name] = len(re.findall(r"^状态：(?:待讨论|待开发|开发中|待验收)\s*$", data["tasks.md"], re.M))
            page = folder / "index.html"
            html = page.read_text(encoding="utf-8")
            matches = list(PATTERN.finditer(html))
            if len(matches) != 1:
                raise ValueError("expected exactly one archive-data block")
            match = matches[0]
            if json.loads(match[2]) == data:
                print(f"OK {folder.name}")
                continue
            if args.check:
                raise ValueError("embedded documents differ from source")
            payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
            page.write_text(html[:match.start(2)] + payload + html[match.end(2):], encoding="utf-8")
            print(f"Updated {folder.name}")
        except (OSError, ValueError) as error:
            failed = True
            print(f"ERROR {folder.name}: {error}")
    try:
        home = ROOT / "index.html"
        original = home.read_text(encoding="utf-8")
        def update_count(match):
            domain = match[2]
            if domain not in counts:
                return match[0]
            return match[1] + "待开发任务：" + str(counts[domain]) + "项" + match[3]
        updated = re.sub(r'(<a\b[^>]*\bdata-task-count="([^"]+)"[^>]*>)[^<]*(</a>)', update_count, original)
        if updated != original:
            if args.check:
                raise ValueError("homepage task counts differ from source")
            home.write_text(updated, encoding="utf-8")
    except (OSError, ValueError) as error:
        failed = True
        print(f"ERROR homepage: {error}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
