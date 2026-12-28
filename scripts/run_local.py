#!/usr/bin/env python3
"""Chay ca quy trinh tren may: cao Trending -> lich su 7 ngay -> trang bao cao.

  python scripts/run_local.py              # cao moi roi tao bao cao
  python scripts/run_local.py --no-scrape  # dung lai data/latest.json

Ghi chu danh gia (neu co) doc tu reports/YYYY-MM-DD.notes.json.
Ket qua: reports/YYYY-MM-DD.html va reports/index.html (ban moi nhat).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import report  # noqa: E402


def main():
    if "--no-scrape" not in sys.argv:
        subprocess.run([sys.executable, os.path.join(HERE, "scrape_trending.py")], check=True)
    latest = os.path.join(ROOT, "data", "latest.json")
    data = report.load(latest)
    out_dir = os.path.join(ROOT, "reports")
    os.makedirs(out_dir, exist_ok=True)
    notes_path = os.path.join(out_dir, f"{data['date']}.notes.json")
    notes = report.load(notes_path) if os.path.exists(notes_path) else {}
    if not notes:
        print(f"Chua co {os.path.relpath(notes_path, ROOT)}: bao cao se thieu mo ta tieng Viet va danh gia ecom.")
    page = report.render(data, notes, report.history(latest))
    for name in (f"{data['date']}.html", "index.html"):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            f.write(page)
    print(f"Da tao reports/{data['date']}.html va reports/index.html")


if __name__ == "__main__":
    main()
