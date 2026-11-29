"""data/scholarships.csv -> dist/ (목록 페이지, 장학금별 상세 페이지, sitemap.xml, robots.txt)

사용법: SITE_URL=https://example.com python3 build.py
"""
import csv, json, re, os, shutil, html, pathlib, datetime

ROOT = pathlib.Path(__file__).parent
SITE = os.environ.get("SITE_URL", "").rstrip("/")
DIST = ROOT / "dist"
esc = lambda s: html.escape(str(s or ""), quote=True)

REG = ["은평구", "강서구", "달서구", "광산구", "아산", "용인", "논산", "영동", "성남", "진천", "서울"]
def region(t):
    if t in ("없음", "미기재", ""): return "전국"
    return next((k for k in REG if k in t), "지역")
def months(t):
    m = set()
    for a, b in re.findall(r"(\d{1,2})~(\d{1,2})월", t): m.update(range(int(a), int(b) + 1))
    for a in re.findall(r"(?<![~\d])(\d{1,2})월", t): m.add(int(a))
    return sorted(x for x in m if 1 <= x <= 12)
def via(t):
    return "학교 경유" if re.search(r"^학교|학교 추천|대학 추천|학교를 통해|학교 통해|총장", t) else "개인 신청"
def when(ms):
    if not ms: return "수시"
    if len(ms) > 2 and all(b == a + 1 for a, b in zip(ms, ms[1:])): return f"{ms[0]}–{ms[-1]}월"
    return "·".join(map(str, ms)) + "월"

rows = list(csv.DictReader(open(ROOT / "data" / "scholarships.csv", encoding="utf-8-sig")))
data = []
for r in rows:
    d = dict(r)
    d["_region"] = region(r["거주지역조건"]); d["_months"] = months(r["다음모집예상"])
    d["_via"] = via(r["신청방식"]); d["_kind"] = [k for k in ("등록금", "생활비") if k in r["지원성격"]]
    data.append(d)

if DIST.exists(): shutil.rmtree(DIST)
(DIST / "s").mkdir(parents=True)
shutil.copy(ROOT / "site" / "style.css", DIST / "style.css")

# 목록 페이지: 데이터 + 검색엔진용 기본 목록(자바스크립트가 바로 교체함)
def row(x, href):
    fm = x["_months"][0] if x["_months"] else 0
    sub = " · ".join([x["운영기관"], x["_region"]] + x["_kind"])
    return (f'<li class="row"><div class="ic">{f"{fm}<small>월</small>" if fm else "수시"}</div>'
            f'<div><h3><a href="{href}">{esc(x["장학금명"])}</a></h3><div class="sub">{esc(sub)}</div>'
            f'<div class="amt">{esc(x["지원금액"])}</div></div>'
            '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5 7 7-7 7"/></svg></li>')
pre = "".join(row(d, f's/{esc(d["번호"])}.html') for d in data)
idx = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
idx = idx.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
idx = idx.replace('<ul class="list" id="list"></ul>', f'<ul class="list" id="list">{pre}</ul>')
idx = idx.replace("__SITE__", SITE)
(DIST / "index.html").write_text(idx, encoding="utf-8")

# 상세 페이지
ELIG = [("대상학년", "학년"), ("전공조건", "전공"), ("거주지역조건", "거주 지역"), ("소득조건", "소득"), ("성적조건", "성적"), ("기타조건", "기타")]
INFO = [("지원성격", "지원 성격"), ("선발인원", "선발 인원"), ("최근모집기간", "최근 모집"), ("다음모집예상", "다음 모집"), ("신청방식", "신청 방법"), ("기관유형", "기관 유형")]
kv = lambda d, F: "".join(f"<li><span>{l}</span><b>{esc(d[k])}</b></li>" for k, l in F if d[k])
tpl = (ROOT / "site" / "detail.html").read_text(encoding="utf-8")
for d in data:
    n = d["번호"]
    desc = f'{d["장학금명"]}({d["운영기관"]}) 지원 대상: {d["대상학년"]}, 지원 금액: {d["지원금액"]}, 다음 모집 예상: {d["다음모집예상"]}. 자격 조건과 신청 방법을 확인하세요.'
    btn = ""
    if d["공식홈페이지"]: btn += f'<a class="btn" href="{esc(d["공식홈페이지"])}" target="_blank" rel="noopener">재단 홈페이지</a>'
    btn += f'<a class="btn p" href="{esc(d["출처"])}" target="_blank" rel="noopener">원문 공고 보기</a>'
    rel = [x for x in data if x is not d and (set(x["_months"]) & set(d["_months"]) or x["_region"] == d["_region"] != "전국")][:4]
    related = ""
    if rel:
        related = '<div class="gap"></div><section class="sec pad"><h2>비슷한 시기에 열리는 장학금</h2><ul class="list">' + "".join(
            row(x, f'{esc(x["번호"])}.html') for x in rel) + "</ul></section>"
    page = tpl
    for k, v in {"name": esc(d["장학금명"]), "desc": esc(desc), "url": f"{SITE}/s/{n}.html", "org": esc(d["운영기관"]),
                 "elig": kv(d, ELIG), "info": kv(d, INFO),
                 "when": esc(when(d["_months"])), "amount": esc(d["지원금액"]), "buttons": btn,
                 "checked": esc(d["확인일"]), "related": related}.items():
        page = page.replace("{{" + k + "}}", v)
    (DIST / "s" / f"{n}.html").write_text(page, encoding="utf-8")

# 사이트맵, robots.txt
today = datetime.date.today().isoformat()
urls = [f"{SITE}/"] + [f"{SITE}/s/{d['번호']}.html" for d in data]
(DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
(DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
print(f"{len(data)}개 장학금, {len(urls)}개 페이지 생성 -> {DIST}")
