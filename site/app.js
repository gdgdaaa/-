// 모든 페이지 공통 도우미
const DATA = window.DATA || [];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const NOW = new Date().getMonth() + 1;
const ORDER = Array.from({length: 12}, (_, i) => (NOW - 1 + i) % 12 + 1);
const firstMonth = d => d._months.length ? d._months.reduce((a, b) => ORDER.indexOf(a) <= ORDER.indexOf(b) ? a : b) : 0;
const rank = d => status(d).key;
const CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5 7 7-7 7"/></svg>';
// 남은 기간 계산: 공고로 확정된 올해 모집 기간만 D-day로 세요.
// 지난해 날짜를 올해로 옮겨 D-day를 만들면 아직 공고가 없는데도 "D-2"처럼 보여서, 그런 경우는 "N월 모집 예상"으로만 보여줘요.
const DAY = 864e5;
const TODAY = (() => { const n = new Date(); return new Date(n.getFullYear(), n.getMonth(), n.getDate()); })();
const parseD = s => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
const shift = (dt, k) => new Date(dt.getFullYear() + k, dt.getMonth(), dt.getDate());
function status(d) {
  let best = null;
  for (const [s0, e0] of d._win || []) {
    for (let k = 0; k < 1; k++) {
      const s = shift(parseD(s0), k), e = shift(parseD(e0), k);
      if (e < TODAY) continue;
      const open = s <= TODAY;
      const c = open ? {type: "open", est: k > 0, days: Math.round((e - TODAY) / DAY)} : {type: "soon", est: k > 0, days: Math.round((s - TODAY) / DAY)};
      c.key = open ? c.days - 1000 : c.days;
      if (!best || c.key < best.key) best = c;
      break;
    }
  }
  if (best) return best;
  if (d._months.length) {
    const fm = firstMonth(d), gap = (fm - NOW + 12) % 12;
    return {type: "month", est: true, month: fm, gap, key: gap * 30 + 15};
  }
  return {type: "none", key: 9999};
}
// 확정: 올해 공고가 실제로 나와 날짜가 정해진 것 (모집 중이거나 시작 전)
const sure = d => { const st = status(d); return (st.type === "open" || st.type === "soon") && !st.est; };
// 특정 대학 장학금: 재단이 정한 대학(예: 관정 지원대학 44곳) 학생만 낼 수 있어요. 추천 목록에서는 빼고 '특정 대학' 탭에만 보여줘요.
const uniOnly = d => d._uni === "지정 대학";
const general = d => !uniOnly(d);
// 급한 것: 마감 7일 이내, 또는 14일 안에 모집 시작
const URGENT_CLOSE = 7, URGENT_OPEN = 14;
const urgent = st => (st.type === "open" && st.days <= URGENT_CLOSE) || (st.type === "soon" && st.days <= URGENT_OPEN);
function badge(st) {
  if (urgent(st)) {
    const t = st.type === "open" ? (st.days === 0 ? "오늘 마감" : `마감 D-${st.days}`) : `곧 열려요 D-${st.days}`;
    return `<span class="dd hot">${t}${st.est ? "<em>예상</em>" : "<em>공고 확정</em>"}</span>`;
  }
  if (st.type === "open") {
    const t = st.days === 0 ? "오늘 마감" : `마감 D-${st.days}`;
    return st.est ? `<span class="dd est-open">${t}<em>예상</em></span>` : `<span class="dd open">${t}<em>공고 확정</em></span>`;
  }
  if (st.type === "soon") return `<span class="dd soon">열리기까지 D-${st.days}${st.est ? "<em>예상</em>" : "<em>공고 확정</em>"}</span>`;
  if (st.type === "month") return `<span class="dd soon">${st.gap === 0 ? "이번 달" : st.gap === 1 ? "다음 달" : st.month + "월"} 모집 예상</span>`;
  return `<span class="dd none">일정 확인 필요</span>`;
}
const BY_ID = Object.fromEntries(DATA.map(d => [d["번호"], d]));
// 카드에 쓰는 도우미: 재단 머리글자, 재단 종류별 색, 1년 지원금
const ORG_STRIP = /^(\(재\)|\(사\)|재단법인|사단법인|\(재단\))\s*/;
function orgMark(name) {
  const n = String(name || "").replace(ORG_STRIP, "").trim();
  const en = /^[A-Za-z&]+/.exec(n);
  if (en) return en[0].replace("&", "").slice(0, 2).toUpperCase();
  return n.slice(0, 1) || "장";
}
function orgTone(t) {
  t = t || "";
  if (/지자체/.test(t)) return "gov";
  if (/기업/.test(t)) return "biz";
  if (/개인|민간/.test(t)) return "pri";
  if (/언론|공익/.test(t)) return "pub";
  return "etc";
}
function rowHTML(d, href, opt) {
  const st = status(d);
  // 달력처럼 배지·모집 기간을 바꿔 보여줄 때만 opt를 줘요 (map이 넘기는 배열은 무시)
  if (!opt || Array.isArray(opt) || typeof opt !== "object") opt = {};
  // Array.map(rowHTML)처럼 부르면 두 번째 인자로 순번(숫자)이 들어와 주소가 "1", "2"가 되니, 글자 주소만 받아요
  if (typeof href !== "string" || !href) href = `s/${esc(d["번호"])}.html`;
  const chip = k => (d._chips.find(c => c[0] === k) || [])[1];
  const type = d["기관유형"] && d["기관유형"] !== "미기재" ? d["기관유형"] : "";
  const multi = d._tags.sup.includes("여러 학기 계속 지원");
  // 1년 지원액이 비어 있어도 "연 800만원 + …"처럼 금액으로 시작하면 그 금액을 크게 보여줘요
  const lead = !d._amt && /^(?:연|1인)\s*([\d,]+)만원/.exec(d["지원금액"]);
  const money = d._amt || lead
    ? `<div class="cm"><small>${d._amt ? "1년 최대" : "지원 금액"}</small><b class="num">${d._amt ? d._amt.toLocaleString() : lead[1]}<span>만원</span></b></div>`
    : `<div class="cm none"><small>지원 금액</small><b>공고에서 확인</b></div>`;
  const meta = [["대상", chip("g") || "확인 필요"], ["지역", d._region === "전국" ? "전국" : (chip("r") || d._region)], ["신청", d._via === "학교 경유" ? "학교 추천" : "직접 신청"]];
  const tags = (multi ? '<span class="rq m">여러 학기 지원</span>' : "") + d._chips.filter(([k]) => !"grv".includes(k)).map(([k, v]) => `<span class="rq ${k}">${esc(v)}</span>`).join("");
  return `<li class="row card${(opt.hot ?? urgent(st)) ? " urgent" : ""}" data-id="${esc(d["번호"])}">
    <div class="ctop"><span class="logo t-${orgTone(d["기관유형"])}" aria-hidden="true">${esc(orgMark(d["운영기관"]))}</span>
      <div class="corg"><span>${esc(d["운영기관"])}</span>${type ? `<em>${esc(type)}</em>` : ""}</div>${heartBtn(d["번호"])}</div>
    <h3><a href="${href}">${esc(d["장학금명"])}</a></h3>
    <div class="cmrow">${money}${opt.tag || badge(st)}</div>
    ${/^미기재|^(?:1인|연|대학생)?\s*(?:최대\s*)?[\d,]+만원$/.test(d["지원금액"].trim()) ? "" : `<p class="cdesc">${esc(d["지원금액"])}</p>`}
    ${opt.period ? `<p class="period">${opt.period}</p>` : ""}
    <dl class="cmeta">${meta.map(([a, b]) => `<div${a === "신청" && d._via === "학교 경유" ? ' class="warn"' : ""}><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join("")}</dl>
    ${tags ? `<div class="req">${tags}</div>` : ""}</li>`;
}
// 서버에서 만든 목록(달력, 상세의 관련 장학금)을 같은 모양으로 바꿔요
function enhanceRows(root) {
  (root || document).querySelectorAll("li.row[data-href]").forEach(li => {
    const d = BY_ID[li.dataset.id]; if (d) li.outerHTML = rowHTML(d, li.dataset.href);
  });
}

// 내 조건 (이 브라우저에만 저장)
const ME_KEY = "me";
// 사는 곳: 시/도(me.sido)와 시/군/구(me.sgg)로 나눠 저장해요. me.sgg가 "__other"면 '그 외 지역'(그 시·도의 동네 장학금은 빼고 보기)
const SIDO = ["서울", "경기", "인천", "강원", "충북", "충남", "대전", "세종", "전북", "전남", "광주", "경북", "경남", "대구", "울산", "부산", "제주"];
const splitReg = r => { const [s, ...g] = String(r || "").split(" "); return [s, g.join(" ")]; };
const regionLabel = me => me.sido ? me.sido + (me.sgg ? " " + (me.sgg === "__other" ? "그 외 지역" : me.sgg) : "") : "";
const loadMe = () => {
  let me; try { me = JSON.parse(localStorage.getItem(ME_KEY)) || {}; } catch (e) { me = {}; }
  // 예전 방식(한 칸짜리 '사는 곳' 선택)으로 저장된 값을 새 방식으로 옮겨요
  if ("region" in me || "regionSet" in me) {
    if (me.region === "서울 그 외 구") { me.sido = "서울"; me.sgg = "__other"; }
    else if (me.region) [me.sido, me.sgg] = splitReg(me.region);
    delete me.region; delete me.regionSet;
  }
  return me;
};
const UNI_LABEL = {"4년제": "4년제 대학", "전문대": "전문대", "원격대": "사이버·방송통신대"};
const meOn = me => !!(me.level || me.born || me.grade || (me.inc ?? "") !== "" || me.sido || (me.uni && me.level !== "고등학생"));
const saveMe = me => { try { localStorage.setItem(ME_KEY, JSON.stringify(me)); } catch (e) {} };
function fits(d, me) {
  if (me.level && !d._school.includes(me.level)) return false;
  if (me.born && d._born && +me.born < d._born) return false;
  if (me.level !== "고등학생" && me.grade && d._grades.length && !d._grades.includes(me.grade)) return false;
  if (me.inc != null && me.inc !== "" && d._cap != null && +me.inc > d._cap) return false;
  // 다니는 학교: 4년제만 받는 장학금, 원격대(사이버·방송대)를 빼는 장학금, 재단이 정한 대학만 받는 장학금을 걸러요.
  // 공고에 학교 종류 제한이 없는 장학금은 모두 남겨요.
  if (me.uni && me.level !== "고등학생") {
    if (!d._school.includes("대학생")) return false;
    const u = d._uni || "";
    if (me.uni === "전문대" && (u === "4년제" || u === "지정 대학")) return false;
    if (me.uni === "원격대" && (u === "4년제" || u === "4년제·전문대" || u === "지정 대학")) return false;
  }
  // 전국 장학금은 어디에 살든 남기고, 지역 장학금은 고른 시·도(와 시·군·구)에 맞는 것만 남겨요.
  // 시·도 전체에 열린 장학금(예: 서울, 대전)은 그 시·도 안의 어느 동네를 골라도 보여요.
  if (me.sido && d._region !== "전국") {
    const [s, g] = splitReg(d._region);
    if (s !== me.sido) return false;
    if (g && me.sgg && g !== me.sgg) return false;
  }
  return true;
}

// 찜하기 (이 브라우저에만 저장)
const SAVE_KEY = "saved";
const loadSaved = () => { try { return new Set(JSON.parse(localStorage.getItem(SAVE_KEY)) || []); } catch (e) { return new Set(); } };
let SAVED = loadSaved();
const isSaved = id => SAVED.has(String(id));
const HEART = '<svg viewBox="0 0 24 24"><path d="M12 20.5s-7.5-4.6-9.3-9.2C1.4 7.9 3.6 4.5 7 4.5c2 0 3.5 1.1 5 2.9 1.5-1.8 3-2.9 5-2.9 3.4 0 5.6 3.4 4.3 6.8-1.8 4.6-9.3 9.2-9.3 9.2z"/></svg>';
const heartBtn = (id, big) => `<button type="button" class="heart${big ? " big" : ""}" data-save="${esc(id)}" aria-pressed="${isSaved(id)}" aria-label="찜하기">${HEART}${big ? "<span>찜</span>" : ""}</button>`;
function toast(msg) {
  let t = document.getElementById("toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
  t.textContent = msg; t.classList.add("on"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("on"), 1800);
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-save]"); if (!b) return;
  e.preventDefault(); e.stopPropagation();
  const id = b.dataset.save, on = !isSaved(id);
  on ? SAVED.add(id) : SAVED.delete(id);
  try { localStorage.setItem(SAVE_KEY, JSON.stringify([...SAVED])); } catch (err) {}
  document.querySelectorAll(`[data-save="${CSS.escape(id)}"]`).forEach(x => x.setAttribute("aria-pressed", on));
  toast(on ? "찜했어요. 장학금 탭의 '찜한 것'에서 다시 볼 수 있어요" : "찜을 해제했어요");
  document.dispatchEvent(new CustomEvent("saved-change"));
}, true);

// 다음 모집 기간 (지난해 날짜를 옮긴 예상값 포함)
function nextWin(d) {
  let best = null;
  for (const [s0, e0] of d._win || []) for (let k = 0; k < 4; k++) {
    const s = shift(parseD(s0), k), e = shift(parseD(e0), k);
    if (e < TODAY) continue;
    if (!best || e < best.e) best = {s, e, est: k > 0};
    break;
  }
  return best;
}

// 중요도: 임박한 장학금 뒤에 나머지를 줄 세울 때 써요. 점수가 높을수록 위에 와요.
// - 1년에 받는 돈 (가장 큰 비중, 1,500만원 이상은 같은 점수)  최대 100점
// - 여러 학기 계속 받을 수 있음 +20 · 등록금과 생활비를 함께 줌 +10
// - 누가 신청할 수 있나: 전국 누구나 직접 +20, 학교 추천만 받으면 누구나 +10 (지역·지정 대학 한정은 0)
// - 뽑는 인원이 100명 이상 +10
function importance(d) {
  let s = Math.min(d._amt || 0, 1500) / 15;
  if (d._tags.sup.includes("여러 학기 계속 지원")) s += 20;
  if (d._kind.length === 2 && /\+/.test(d["지원성격"])) s += 10;
  s += {"전국 누구나 직접 신청": 20, "학교 추천 필요": 10}[d._scope] || 0;
  const n = /([\d,]+)\s*명/.exec(d["선발인원"] || "");
  if (n && +n[1].replace(/,/g, "") >= 100) s += 10;
  return s;
}
const byImportance = (a, b) => importance(b) - importance(a) || rank(a) - rank(b);
