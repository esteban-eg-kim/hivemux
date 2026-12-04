// The pages' languages beyond Korean and English, as bin/hivemux_i18n.py does it: the English text is the key into
// share/lang/XX.json (served as /lang/XX.json); a missing line shows the English. Text with values in it is found as
// its pattern ("Closing {0} in {1}s"). The table loads once; a page redraws on the "hm-lang" event.
// 한국어와 영어 밖의 페이지 언어. bin/hivemux_i18n.py 와 같다: 영어 문장이 share/lang/XX.json (/lang/XX.json 으로
// 나감) 의 키이고, 줄이 없으면 영어로 나온다. 값이 들어간 문장은 그 꼴로 찾는다 ("Closing {0} in {1}s"). 표는 한 번만
// 읽고, 다 읽으면 페이지가 "hm-lang" 이벤트에서 다시 그린다.
'use strict';
(() => {
  const tables = {}, loading = {};
  let memo = new Map();    // text with values -> its translation, kept small / 값이 든 문장 -> 번역. 작게 둔다
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function compile(t) {
    const pats = [];
    for (const [k, v] of Object.entries(t)) {
      if (typeof v !== 'string' || !k.includes('{0}') || k.startsWith('_')) continue;
      const parts = k.split(/\{(\d+)\}/);
      if (parts.filter((_, i) => i % 2 === 0).join('').trim().length < 3) continue;   // matches anything / 아무것에나 맞는다
      const names = [];
      const rx = parts.map((p, i) => i % 2 ? (names.push(p), '([\\s\\S]*?)') : esc(p)).join('');
      pats.push({ rx: new RegExp('^' + rx + '$'), names, v, fixed: parts.filter((_, i) => i % 2 === 0).join('').length });
    }
    pats.sort((a, b) => b.fixed - a.fixed);   // the most specific first / 가장 꼭 맞는 꼴 먼저
    // the words a value can be ({'week' : 'five hours'}); other values (names) stay as they are
    // 값이 될 수 있는 낱말. 다른 값 (이름) 은 그대로 둔다
    return { t, pats, values: new Set(Array.isArray(t._values) ? t._values : []) };
  }
  function load(code) {
    if (tables[code] || loading[code]) return;
    loading[code] = fetch('/lang/' + encodeURIComponent(code) + '.json', { cache: 'no-store' })
      .then(r => r.ok ? r.json() : {}).catch(() => ({}))
      .then(t => { tables[code] = compile(t); dispatchEvent(new Event('hm-lang')); });
  }
  // English text in language `code` / 영어 문장을 언어 code 로
  function tx(code, en) {
    if (typeof en !== 'string' || !en) return en;
    const T = tables[code];
    if (!T) { load(code); return en; }
    if (Object.prototype.hasOwnProperty.call(T.t, en)) return T.t[en];
    const key = code + '\0' + en;
    if (memo.has(key)) return memo.get(key);
    let out = en;
    for (const p of T.pats) {
      const m = p.rx.exec(en);
      if (m) {
        const vals = {};   // a value that is itself a line / 값 자체가 한 줄일 때
        p.names.forEach((n, i) => { const x = m[i + 1]; vals[n] = T.values.has(x) && typeof T.t[x] === 'string' ? T.t[x] : x; });
        out = p.v.replace(/\{(\d+)\}/g, (all, n) => n in vals ? vals[n] : all);
        break;
      }
    }
    if (memo.size > 2000) memo = new Map();
    memo.set(key, out);   // the next time is a plain lookup, a miss too / 다음에는 바로 찾는다. 없는 것도
    return out;
  }
  globalThis.hmTr = (L, ko, en) => L === 'ko' ? ko : L === 'en' ? en : tx(L, en);
})();
