#!/usr/bin/env python3
"""Tao trang bao cao HTML tu du lieu Trending + ghi chu danh gia.

  python3 report.py history latest.json > history.json   # repo da len Trending 7 ngay truoc (doc tu repo nay)
  python3 report.py render latest.json notes.json history.json > index.html

notes.json:
{
 "headline": "...", "summary": "...",
 "repos": {"owner/name": {"vi": "mo ta 1 cau", "fit": "Cao|Trung bình|Thấp", "why": "ap dung vao ecom the nao"}},
 "picks": [{"full_name": "...", "verdict": "Nên thử|Đáng theo dõi|Tham khảo", "use_case": "...", "how": "..."}]
}
"""
import datetime as dt
import html
import json
import os
import sys
import urllib.request

RAW = "https://raw.githubusercontent.com/hanhivmaster-code/github-trending-daily/main/data"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def load(path):
    # Luon doc UTF-8: tren Windows open() mac dinh dung cp1252 va hong tieng Viet
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def E(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def history(latest_path, days=7):
    """Tap repo da xuat hien tren Trending trong `days` ngay truoc ngay cua latest."""
    d0 = dt.date.fromisoformat(load(latest_path)["date"])
    seen = {}
    for i in range(1, days + 1):
        d = d0 - dt.timedelta(days=i)
        local = os.path.join(DATA, str(d.year), f"{d.isoformat()}.json")
        try:
            if os.path.exists(local):  # uu tien ban co san tren may
                data = load(local)
            else:
                with urllib.request.urlopen(f"{RAW}/{d.year}/{d.isoformat()}.json", timeout=20) as r:
                    data = json.load(r)
        except Exception:
            continue
        for lst in data["lists"].values():
            for x in lst["repos"]:
                seen.setdefault(x["full_name"], d.isoformat())
    return seen


FIT_CLS = {"Cao": "f1", "Trung bình": "f2", "Thấp": "f3"}
V_CLS = {"Nên thử": "v1", "Đáng theo dõi": "v2", "Tham khảo": "v3"}


def render(data, notes, seen):
    info = notes.get("repos", {})
    allr = data["lists"]["all"]["repos"]
    by = {}
    for lst in data["lists"].values():
        for x in lst["repos"]:
            by.setdefault(x["full_name"], x)
    new = lambda fn: '<span class="new">Mới</span>' if fn not in seen else ""

    # The goi y
    cards = []
    for i, p in enumerate(notes.get("picks", []), 1):
        x = by.get(p["full_name"])
        if not x:
            continue
        n = info.get(x["full_name"], {})
        v = p.get("verdict", "")
        # Tach phan tu tuy chon ra bien rieng: f-string long nhau cung dau nhay chi chay tu Python 3.12
        verdict = '<span class="verdict %s">%s</span>' % (V_CLS.get(v, "v3"), E(v)) if v else ""
        how = '<p class="how"><b>Cách bắt đầu:</b> %s</p>' % E(p["how"]) if p.get("how") else ""
        cards.append(
            f'<article class="card"><div class="top"><span class="rank">{i}</span>'
            f'<a href="{E(x["url"])}">{E(x["full_name"])}</a>{new(x["full_name"])}'
            f'{verdict}</div>'
            f'<p class="desc">{E(n.get("vi") or x["description"])}</p>'
            f'<p class="use"><b>Áp dụng:</b> {E(p.get("use_case", ""))}</p>'
            f'{how}'
            f'<div class="meta"><span>★ {x["stars"]:,}</span><span>+{x["stars_period"]:,} sao</span>'
            f'<span>{E(x["language"] or "—")}</span></div></article>')

    def row(x):
        n = info.get(x["full_name"], {})
        fit = n.get("fit", "")
        fit_html = '<span class="fit %s">%s</span>' % (FIT_CLS.get(fit, "f3"), E(fit)) if fit else ""
        why_html = '<div class="why">%s</div>' % E(n["why"]) if n.get("why") else ""
        return (f'<tr><td class="n">{x["rank"]}</td>'
                f'<td class="name"><a href="{E(x["url"])}">{E(x["full_name"])}</a> {new(x["full_name"])}</td>'
                f'<td>{E(n.get("vi") or x["description"])}</td>'
                f'<td class="n">+{x["stars_period"]:,}</td><td class="n">{x["stars"]:,}</td><td>{E(x["language"] or "—")}</td>'
                f'<td>{fit_html}{why_html}</td></tr>')

    head = ('<thead><tr><th class="n">#</th><th>Repo</th><th>Mô tả</th><th class="n">Sao mới</th>'
            '<th class="n">Tổng sao</th><th>Ngôn ngữ</th><th>Phù hợp ecom</th></tr></thead>')
    main_table = f'<table class="stack">{head}<tbody>{"".join(row(x) for x in allr)}</tbody></table>'

    others = []
    for key, lst in data["lists"].items():
        if key == "all" or not lst["repos"]:
            continue
        others.append(f'<details><summary>{E(lst["label"])} · {len(lst["repos"])} repo</summary>'
                      f'<table class="stack">{head}<tbody>{"".join(row(x) for x in lst["repos"])}</tbody></table></details>')

    high = sum(1 for x in allr if info.get(x["full_name"], {}).get("fit") == "Cao")
    n_new = sum(1 for x in allr if x["full_name"] not in seen)
    mx = max([x["stars_period"] for x in allr] + [1])
    top3 = "".join(
        f'<div class="bar"><span>{E(x["full_name"].split("/")[1])}</span>'
        f'<i style="width:{x["stars_period"] / mx * 100:.0f}%"></i>'
        f'<b>+{x["stars_period"]:,}</b></div>' for x in sorted(allr, key=lambda r: -r["stars_period"])[:6])
    summary = f'<p class="sum">{E(notes["summary"])}</p>' if notes.get("summary") else ""

    return f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>GitHub Trending cho Ecom</title>
<meta name="claude:search" content="Báo cáo hằng ngày danh sách repo trên trang GitHub Trending, mỗi repo có mô tả tiếng Việt, số sao mới và đánh giá mức phù hợp với công việc ecommerce như nghiên cứu thị trường, làm video và ảnh quảng cáo, viết kịch bản. Có phần gợi ý repo nên thử. Giống bản tin GitHub Trending được biên tập lại cho người bán hàng online.">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0b0b0b);--ink:light-dark(#0b0b0b,#f2f2f2);--mut:light-dark(#555,#a8a8a8);--line:light-dark(#e4e4e4,#262626);--mint:#b8f5d0}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
a{{color:inherit}}h1,h2{{font-family:"Space Grotesk",sans-serif;line-height:1.05;margin:0}}
.wrap{{max-width:1240px;margin:0 auto;padding:0 20px}}
header{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
.field{{background:var(--mint);color:#0b0b0b;padding:40px 28px}}
.big{{font:700 clamp(64px,12vw,128px)/1 "Space Grotesk",sans-serif}}
.field p{{margin:6px 0 0;font-weight:600}}
.bars{{margin-top:24px;display:grid;gap:6px}}
.bar{{display:grid;grid-template-columns:9em minmax(0,1fr) 4.5em;align-items:center;gap:8px;font-size:14px}}
.bar span{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}.bar i{{display:block;height:10px;background:#0b0b0b}}.bar b{{text-align:end}}
.hd{{padding:40px 28px}}h1{{font-size:clamp(30px,4.5vw,48px)}}
.date{{color:var(--mut);margin:0 0 12px}}.sum{{margin:16px 0 0;max-width:62ch}}
h2{{font-size:30px;margin:48px 0 18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,360px),1fr));gap:16px}}
.card{{border-top:2px solid var(--ink);padding:14px 0 6px}}
.top{{display:flex;flex-wrap:wrap;gap:8px;align-items:baseline}}
.top a{{font:700 19px "Space Grotesk",sans-serif;overflow-wrap:anywhere}}
.rank{{font:700 15px "Space Grotesk",sans-serif;color:var(--mut)}}
.new{{background:var(--mint);color:#0b0b0b;font-size:12px;font-weight:600;padding:1px 7px;white-space:nowrap}}
.verdict{{font-size:13px;font-weight:600;padding:1px 8px;border:1px solid var(--ink)}}.verdict.v1{{background:var(--ink);color:var(--bg)}}
.desc{{margin:8px 0}}.use,.how{{margin:6px 0;font-size:15px}}.how{{color:var(--mut)}}
.meta{{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:13px;color:var(--mut);margin-top:8px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:start;padding:9px 6px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-weight:600}}.n{{text-align:end;white-space:nowrap}}td.name a{{font-weight:600;overflow-wrap:anywhere}}
.fit{{font-size:12px;font-weight:600;padding:1px 7px;border:1px solid var(--ink);white-space:nowrap}}.fit.f1{{background:var(--ink);color:var(--bg)}}.fit.f3{{border-color:var(--line);color:var(--mut)}}
.why{{font-size:13px;color:var(--mut);margin-top:4px}}
details{{margin-top:14px;border-top:1px solid var(--line)}}summary{{cursor:pointer;padding:14px 0;font-weight:600;min-height:44px}}
footer{{color:var(--mut);font-size:13px;padding:40px 0}}
@media(max-width:720px){{header{{grid-template-columns:1fr}}.field,.hd{{padding:28px 20px}}}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:7em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:6.5em;margin-inline-start:-7em;white-space:normal;color:var(--mut)}}.stack td:empty{{display:none}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<header><div class="field"><div class="big">{len(allr)}</div><p>repo trên GitHub Trending hôm nay · {n_new} repo mới lên · {high} repo phù hợp cao với ecom</p>
<div class="bars">{top3}</div></div>
<div class="hd"><p class="date">Báo cáo ngày {E(data["date"])}</p><h1>{E(notes.get("headline", "GitHub Trending hôm nay"))}</h1>{summary}</div></header>
<main class="wrap">
<h2>Gợi ý cho công việc ecom</h2><div class="grid">{"".join(cards) or "<p>Hôm nay không có repo nào thật sự hợp với ecom.</p>"}</div>
<h2>Top Trending hôm nay</h2>{main_table}
<h2>Các bảng Trending khác</h2>{"".join(others)}
<footer>Nguồn: <a href="https://github.com/trending">github.com/trending</a>, lấy lúc {E(data["scraped_at"].replace("T", " "))} UTC bằng GitHub Actions. "Sao mới" là số sao tăng trong ngày (bảng Cả tuần: trong tuần). "Mới" là lần đầu lên Trending trong 7 ngày qua.</footer>
</main></body></html>"""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows: tranh UnicodeEncodeError khi ghi ra file
    if sys.argv[1] == "history":
        json.dump(history(sys.argv[2]), sys.stdout)
    elif sys.argv[1] == "render":
        data = load(sys.argv[2])
        notes = load(sys.argv[3]) if len(sys.argv) > 3 else {}
        seen = load(sys.argv[4]) if len(sys.argv) > 4 else {}
        sys.stdout.write(render(data, notes, seen))
