"""data/scholarships.csv -> dist/

페이지: 홈(index), 장학금 목록(list), 모집 달력(calendar), 안내(about), 장학금별 상세(s/N.html),
그리고 sitemap.xml, robots.txt.  사용법: SITE_URL=https://example.com python3 build.py
"""
import csv, json, re, os, shutil, html, pathlib, datetime

ROOT = pathlib.Path(__file__).parent
SITE = os.environ.get("SITE_URL", "").rstrip("/")
# 방문자 집계: GoatCounter에서 만든 코드(예: sumeun)를 GOATCOUNTER에 넣으면 켜져요. 비어 있으면 아무것도 안 붙여요.
GC = os.environ.get("GOATCOUNTER", "").strip()
ANALYTICS = (f'<script data-goatcounter="https://{GC}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>' if re.fullmatch(r"[a-z0-9-]+", GC) else "")
# 정보 오류 제보 주소: 구글폼 주소를 REPORT_URL에 넣으면 그걸 써요. 없으면 GitHub 이슈 작성 화면으로 보내요.
REPORT = os.environ.get("REPORT_URL", "").strip() or "https://github.com/gdgdaaa/-/issues/new"
DIST = ROOT / "dist"
T = lambda name: (ROOT / "site" / name).read_text(encoding="utf-8")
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
    return "학교 경유" if re.search(r"^학교|학교 추천|학과 추천|대학 추천|학교를 통해|학교 통해|총장", t) else "개인 신청"
def grade_label(g):
    if not g: return "학년 무관"
    if g == [2, 3, 4]: return "2학년 이상"
    if len(g) > 1: return f"{g[0]}~{g[-1]}학년"
    return f"{g[0]}학년"
MAJ = [("이공계", r"이공|공학|공과|이과|과학|전기|엔지니어|반도체|AI|인공지능|화학|화공|물리|생명|신소재|재료|로봇|에너지"),
       ("인문·사회", r"인문|사회|상경|문과"), ("예체능", r"예체능|음악|발레|무용|미술"),
       ("의약·보건", r"의생명|의학|의료|의대|수의|약대|간호|보건"), ("농업", r"농학|농업")]
def tags(d, r):
    T = {}
    m = r["전공조건"]
    pm = re.search(r"\(([^)]*제외[^)]*)\)", m)
    if pm: neg, pos = pm.group(1), m.replace(pm.group(0), "")
    else:
        segs = re.split(r"[,/]", m)
        neg = " ".join(x for x in segs if "제외" in x); pos = " ".join(x for x in segs if "제외" not in x)
    hit = [k for k, p in MAJ if re.search(p, pos) and not re.search(r"우대", pos)]
    T["major"] = hit if hit else [k for k, p in MAJ if not re.search(p, neg)]
    txt = " ".join(r[c] for c in ("기타조건", "소득조건", "대상표시", "소득표시"))
    fam = [("기초·차상위", r"기초|차상위|수급"), ("한부모", r"한부모|결손"), ("다자녀", r"다자녀"), ("다문화", r"다문화"), ("장애", r"장애"),
           ("보훈·유공자", r"유공자|보훈|4·3|직업군인"), ("자립준비청년", r"자립준비"), ("북한이탈", r"북한이탈|탈북"), ("사고 유가족", r"사고로 사망")]
    T["fam"] = [k for k, p in fam if re.search(p, txt)]
    allx = " ".join(r.values())
    sel = []
    if not re.search(r"면접|인터뷰", allx): sel.append("면접 없음")
    if re.search(r"중복 가능|이중수혜 가능|수혜자도 지원 가능", allx): sel.append("다른 장학금과 중복 가능")
    if "성적 무관" in r["성적표시"] or r["성적조건"].strip() in ("없음", "무관"): sel.append("성적 안 봄")
    if re.search(r"^(없음|제한 없음|소득 무관)", r["소득조건"].strip()) or r["소득표시"] == "소득 무관": sel.append("소득 안 봄")
    if d["_via"] == "개인 신청" and not re.search(r"추천", r["신청방식"] + r["기타조건"]): sel.append("추천서 없이 신청")
    T["sel"] = sel
    sup = []
    if re.search(r"교환|해외|콩쿠르", allx): sup.append("해외·교환")
    if re.search(r"졸업까지|졸업 시까지|최대 \d+학기|최대 3년|2년간|2년 과정|계속 지원|\d학기\)", r["지원금액"] + r["기타조건"]): sup.append("여러 학기 계속 지원")
    if (d["_amt"] or 0) >= 500: sup.append("연 500만원 이상")
    T["sup"] = sup
    return T
def scope(d, r):
    if re.search(r"지정 대학|지원대학", r["대상표시"]): return "지정 대학 학생만"
    if d["_region"] != "전국": return "지역 주민·출신만"
    if d["_via"] == "학교 경유": return "학교 추천 필요"
    return "전국 누구나 직접 신청"
# 학교 종류 칸: ""(공고에 제한 없음), 전체(원격대까지 명시), 4년제·전문대(원격대 제외), 4년제, 지정 대학, 고교
UNICHIP = {"4년제": "4년제만", "4년제·전문대": "원격대 제외", "지정 대학": "지정 대학만", "전체": "사이버·방송대도 가능"}
def chips(x):
    return '<div class="req">' + "".join(f'<span class="rq {k}">{esc(v)}</span>' for k, v in x["_chips"]) + "</div>"
def when(ms):
    if not ms: return "수시"
    if len(ms) > 2 and all(b == a + 1 for a, b in zip(ms, ms[1:])): return f"{ms[0]}–{ms[-1]}월"
    return "·".join(map(str, ms)) + "월"

data = []
for r in csv.DictReader(open(ROOT / "data" / "scholarships.csv", encoding="utf-8-sig")):
    d = dict(r)
    d["_region"] = r["지역"] or region(r["거주지역조건"]); d["_months"] = months(r["다음모집예상"])
    d["_win"] = []
    for y1, m1, d1, y2, m2, d2 in re.findall(r"(\d{4})\.(\d{1,2})\.(\d{1,2})~(?:(\d{4})\.)?(\d{1,2})\.(\d{1,2})", r["최근모집기간"]):
        d["_win"].append([f"{y1}-{int(m1):02d}-{int(d1):02d}", f"{y2 or y1}-{int(m2):02d}-{int(d2):02d}"])
    d["_amt"] = int(r["연간지원액"]) if r["연간지원액"].strip() else None
    d["_grades"] = [int(x) for x in r["요건학년"].split(",") if x.strip()]
    d["_cap"] = int(r["소득상한"]) if r["소득상한"].strip() else None
    d["_via"] = via(r["신청방식"]); d["_kind"] = [k for k in ("등록금", "생활비") if k in r["지원성격"]]
    d["_school"] = [x for x in ("고등학생", "대학생") if x in r.get("대상학교", "대학생")]
    d["_born"] = int(r["출생연도하한"]) if r.get("출생연도하한", "").strip() else None
    d["_scope"] = scope(d, r)
    d["_uni"] = r.get("학교종류", "")
    d["_tags"] = tags(d, r)
    hs_only = d["_school"] == ["고등학생"]
    d["_chips"] = ([["v", "학교 추천 필요"]] if d["_via"] == "학교 경유" else []) + [["g", r["대상학년"] if hs_only else grade_label(d["_grades"])]] + [[k, r[c]] for k, c in (("i", "소득표시"), ("r", "지역표시"), ("s", "성적표시"), ("a", "연령표시"), ("t", "대상표시")) if r.get(c) and not (c == "대상표시" and r[c] == "4년제")] + ([["u", UNICHIP[d["_uni"]]]] if UNICHIP.get(d["_uni"]) else []) + ([["h", "고등학생" if hs_only else "고등학생도 가능"]] if "고등학생" in d["_school"] else [])
    data.append(d)
COUNT = str(len(data)); CHECKED = max((d["확인일"] for d in data if d["확인일"]), default="")
JSON = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5 7 7-7 7"/></svg>'

def row(x, href, fm=None):
    if fm is None: fm = x["_months"][0] if x["_months"] else 0
    return (f'<li class="row" data-id="{esc(x["번호"])}" data-href="{href}"><div class="ic">{f"{fm}<small>월</small>" if fm else "수시"}</div>'
            f'<div><h3><a href="{href}">{esc(x["장학금명"])}</a></h3>'
            f'<div class="amt">{esc(x["지원금액"])}</div>{chips(x)}</div>{CHEV}</li>')

def fill(t, **kw):
    for k, v in kw.items(): t = t.replace("{{" + k + "}}", v)
    return t

import hashlib
VER = {f: hashlib.md5((ROOT / "site" / f).read_bytes()).hexdigest()[:8] for f in ("style.css", "app.js")}

def page(body, title, desc, path, base="", tab=None):
    tabbar = "" if tab is None else fill(T("_tabbar.html"), base=base or "./",
        **{f"on_{k}": ("on" if k == tab else "") for k in ("home", "list", "cal", "about")})
    head = fill(T("_head.html"), title=esc(title), desc=esc(desc), canonical=f"{SITE}/{path}", base=base, site=SITE, analytics=ANALYTICS)
    out = head + fill(body, tabbar=tabbar, count=COUNT, checked=esc(CHECKED), report=esc(REPORT)).replace("__DATA__", JSON)
    # 파일이 바뀌면 주소도 바뀌게 해서 휴대폰에 남은 옛 디자인 파일을 쓰지 않게 해요
    out = out.replace('style.css"', f'style.css?v={VER["style.css"]}"').replace('app.js"', f'app.js?v={VER["app.js"]}"')
    f = DIST / path if path else DIST / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(out, encoding="utf-8")

if DIST.exists(): shutil.rmtree(DIST)
DIST.mkdir()
for f in ("style.css", "app.js", "favicon.svg", "apple-touch-icon.png", "og.png"): shutil.copy(ROOT / "site" / f, DIST / f)

uni_only = lambda d: d["학교종류"] == "지정 대학"  # 특정 대학 학생만: 추천(홈·관련 장학금)에서 빼요
byfirst = sorted(data, key=lambda d: (d["_months"][0] if d["_months"] else 99))
page(fill(T("home.html"), soon="".join(row(d, f's/{d["번호"]}.html') for d in [x for x in byfirst if not uni_only(x)][:5])),
     "숨은장학금 | 잘 알려지지 않은 대학생 민간 장학금 모음",
     "국가장학금 말고, 잘 알려지지 않은 대학생 민간 장학금을 자격 조건과 모집 시기별로 모았습니다.", "", tab="home")
page(fill(T("list.html"), all="".join(row(d, f's/{d["번호"]}.html') for d in byfirst)),
     "전체 장학금 목록 | 숨은장학금", "생활비·등록금, 전국·지역, 개인 신청·학교 추천으로 대학생 민간 장학금을 찾아보세요.", "list.html", tab="list")
cal = ""
for m in range(1, 13):
    xs = [d for d in data if m in d["_months"]]
    items = f'<ul class="list">{"".join(row(d, "s/" + d["번호"] + ".html", m) for d in xs)}</ul>' if xs else '<p class="none">아직 등록된 장학금이 없어요.</p>'
    cal += f'<section class="month pad" id="m{m}" data-m="{m}" data-n="{len(xs)}"><h2>{m}월 <small>{len(xs)}개</small></h2>{items}</section>'
page(fill(T("calendar.html"), months=cal), "월별 장학금 모집 달력 | 숨은장학금",
     "1월부터 12월까지, 대학생 민간 장학금이 언제 모집하는지 달력으로 확인하세요.", "calendar.html", tab="cal")

ELIG = [("대상학교", "대상"), ("학교조건", "다니는 학교"), ("연령조건", "나이"), ("대상학년", "학년"), ("전공조건", "전공"), ("거주지역조건", "거주 지역"), ("소득조건", "소득"), ("성적조건", "성적"), ("기타조건", "기타")]
INFO = [("지원성격", "지원 성격"), ("선발인원", "선발 인원"), ("최근모집기간", "최근 모집"), ("다음모집예상", "다음 모집"), ("신청방식", "신청 방법"), ("기관유형", "기관 유형")]
from urllib.parse import urlparse, quote
SRCNAME = {"www.insight.co.kr": "인사이트 기사", "futurechosun.com": "더나은미래(조선일보) 기사", "www.naewoeilbo.com": "내외일보 기사", "cse.snu.ac.kr": "서울대 컴퓨터공학부 공지", "mse.snu.ac.kr": "서울대 재료공학부 공지", "www.mju.ac.kr": "명지대 장학 공지",
           "www.yonsei.ac.kr": "연세대 장학 공지", "yonsei.ac.kr": "연세대 장학 공지", "studygov.kr": "장학금 정리 글 (studygov)",
           "www.inews24.com": "아이뉴스24 기사", "www.newsis.com": "뉴시스 기사", "m.seoul.co.kr": "서울신문 기사", "www.seoul.co.kr": "서울신문 기사", "www.heraldk.com": "헤럴드경제 기사", "www.fnnews.com": "파이낸셜뉴스 기사", "m.go.seoul.co.kr": "서울신문 기사", "www.syu.ac.kr": "삼육대 장학 공지", "www.hknu.ac.kr": "한경국립대 장학 공지", "www.youthdaily.co.kr": "청년일보 기사", "news.mtn.co.kr": "머니투데이방송 기사"}
def srcname(u):
    h = urlparse(u).netloc
    return SRCNAME.get(h, h) + (" (PDF)" if u.lower().endswith(".pdf") else "")
def srclink(u, label=None):
    return (f'<a class="srcl" href="{esc(u)}" target="_blank" rel="noopener"><b>{esc(label or srcname(u))}</b>'
            f'<span>{esc(u)}</span></a>')
kv = lambda d, F: "".join(f"<li><span>{l}</span><b>{esc(d[k])}</b></li>" for k, l in F if d[k])
for d in data:
    n = d["번호"]
    desc = f'{d["장학금명"]}({d["운영기관"]}) 지원 대상: {d["대상학년"]}, 지원 금액: {d["지원금액"]}, 다음 모집 예상: {d["다음모집예상"]}. 자격 조건과 신청 방법을 확인하세요.'
    btn = (f'<a class="btn" href="{esc(d["공식홈페이지"])}" target="_blank" rel="noopener">재단 홈페이지</a>' if d["공식홈페이지"] else "")
    btn += f'<a class="btn p" href="{esc(d["출처"])}" target="_blank" rel="noopener">원문 공고 보기</a>'
    rel = [x for x in data if x is not d and not uni_only(x) and (set(x["_months"]) & set(d["_months"]) or x["_region"] == d["_region"] != "전국")][:4]
    related = ('<div class="gap"></div><section class="sec pad a-rel"><h2>비슷한 시기에 열리는 장학금</h2><ul class="list">'
               + "".join(row(x, f'{x["번호"]}.html') for x in rel) + "</ul></section>") if rel else ""
    cells = [("지원할 때 학년", d["대상학년"] if d["_school"] == ["고등학생"] else grade_label(d["_grades"])), ("소득", d["소득표시"] or "확인 필요"), ("지역", d["지역표시"]), ("성적", d["성적표시"] or "확인 필요")]
    summary = '<div class="sum">' + "".join(f'<div><span>{a}</span><b>{esc(v)}</b></div>' for a, v in cells) + "</div>"
    if d["대상표시"]: summary += f'<p class="tgt">대상: {esc(d["대상표시"])}</p>'
    srcnote = ("학교 추천이 필요한 장학금이에요. 아래 공지는 정보를 확인한 곳이고, 실제 신청은 다니는 학교의 장학 공지에서 추천 일정을 확인하세요." if d["_via"] == "학교 경유"
               else "아래 공지는 정보를 확인한 곳일 뿐이에요. 그 학교 학생이 아니어도 조건만 맞으면 신청할 수 있어요.")
    if d["_scope"] == "지정 대학 학생만": srcnote = "재단이 정한 대학의 학생만 신청할 수 있어요. 대상 대학은 원문 공고에서 확인하세요."
    src = f'<div class="gap"></div><section class="sec pad a-src"><h2>근거 자료</h2><p class="desc">{srcnote}</p><div class="srcs">'
    src += srclink(d["출처"])
    if d["공식홈페이지"]: src += srclink(d["공식홈페이지"], d["운영기관"] + " 홈페이지")
    src += "</div>"
    rep = REPORT + ("?title=" + quote(f'[정보 수정] {d["장학금명"]}') if REPORT.startswith("https://github.com/") else "")
    src += f'<p class="desc report">마감일이나 조건이 틀렸나요? <a href="{esc(rep)}" target="_blank" rel="noopener">알려주세요</a></p></section>'
    body = fill(T("detail.html"), src=src, id=esc(n), summary=summary, name=esc(d["장학금명"]), org=esc(d["운영기관"]), elig=kv(d, ELIG), info=kv(d, INFO),
                when=esc(when(d["_months"])), amount=esc(d["지원금액"]), buttons=btn, related=related)
    page(body, f'{d["장학금명"]} 자격 조건·지원 금액·신청 방법 | 숨은장학금', desc, f"s/{n}.html", base="../")

today = datetime.date.today().isoformat()
SCOPES = [("전국 누구나 직접 신청", "어느 학교든, 사는 곳 상관없이 본인이 재단에 바로 신청해요."),
          ("학교 추천 필요", "어느 학교 학생이든 지원할 수 있지만, 다니는 학교의 추천을 받아야 해요. 학교 장학 공지에서 추천 일정을 확인하세요."),
          ("지역 주민·출신만", "그 지역에 살거나 그 지역 출신이면 어느 학교에 다니든 신청할 수 있어요."),
          ("지정 대학 학생만", "재단이 정한 대학의 학생만 신청할 수 있어요.")]
srclist = ""
for sc, note in SCOPES:
    items = [d for d in data if d["_scope"] == sc]
    if not items: continue
    srclist += f'<details class="sg"{" open" if sc == SCOPES[0][0] else ""}><summary><b>{esc(sc)}</b><em>{len(items)}개</em></summary><p class="sgn">{esc(note)}</p><div class="ss"><ul>'
    srclist += "".join(f'<li><a class="sl" href="s/{esc(d["번호"])}.html">{esc(d["장학금명"])}</a>'
                       f'<a class="sd" href="{esc(d["출처"])}" target="_blank" rel="noopener">근거: {esc(srcname(d["출처"]))} ↗</a></li>' for d in items)
    srclist += "</ul></div></details>"
page(fill(T("about.html"), srclist=srclist), "숨은장학금 소개 | 숨은장학금", "숨은장학금은 잘 알려지지 않은 대학생 민간 장학금을 한곳에 모아 정리하는 서비스입니다.", "about.html", tab="about")
# 없는 주소로 오면 안내 문구 없이 바로 홈으로 보내요 (GitHub Pages가 404.html을 대신 보여줘요)
_bp = urlparse(SITE).path.rstrip("/") + "/"
(DIST / "404.html").write_text(f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex"><title>숨은장학금</title>
<meta http-equiv="refresh" content="0;url={_bp}"><script>location.replace("{_bp}")</script></head><body></body></html>""", encoding="utf-8")
urls = [f"{SITE}/", f"{SITE}/list.html", f"{SITE}/calendar.html", f"{SITE}/about.html"] + [f"{SITE}/s/{d['번호']}.html" for d in data]
(DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
(DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
print(f"{len(data)}개 장학금, {len(urls)}개 페이지 생성 -> {DIST}")
