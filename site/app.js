// 모든 페이지 공통 도우미
const DATA = window.DATA || [];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const NOW = new Date().getMonth() + 1;
const ORDER = Array.from({length: 12}, (_, i) => (NOW - 1 + i) % 12 + 1);
const firstMonth = d => d._months.length ? d._months.reduce((a, b) => ORDER.indexOf(a) <= ORDER.indexOf(b) ? a : b) : 0;
const rank = d => d._months.length ? ORDER.indexOf(firstMonth(d)) : 99;
const CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5 7 7-7 7"/></svg>';
function rowHTML(d) {
  const fm = firstMonth(d);
  const sub = [d["운영기관"], d._region, ...d._kind].join(" · ");
  return `<li class="row"><div class="ic${fm === NOW ? " now" : ""}">${fm ? `${fm}<small>월</small>` : "수시"}</div>
    <div><h3><a href="s/${esc(d["번호"])}.html">${esc(d["장학금명"])}</a></h3>
    <div class="sub">${esc(sub)}</div><div class="amt">${esc(d["지원금액"])}</div></div>${CHEV}</li>`;
}
