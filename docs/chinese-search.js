(() => {
  const field = document.getElementById('mkdocs-search-query');
  const original = document.getElementById('mkdocs-search-results');
  if (!field || !original) return;
  const panel = document.createElement('section');
  panel.lang = 'zh-CN';
  panel.id = 'zh-matches';
  panel.setAttribute('aria-live', 'polite');
  original.before(panel);
  let index, revision = 0;
  const normalize = value => value.normalize('NFKC').toLowerCase();
  async function render() {
    const request = ++revision;
    const q = normalize(field.value.trim());
    panel.replaceChildren();
    original.hidden = false;
    if (!/[一-鿿]/u.test(q)) return;
    const words = q.split(/\s+/);
    try {
      index ??= fetch('./search/search_index.json').then(response => {
        if (!response.ok) throw Error('index unavailable');
        return response.json();
      });
      const {docs} = await index;
      if (request !== revision) return;
      const results = new Map();
      for (const doc of docs) {
        const title = normalize(doc.title), body = normalize(doc.text);
        if (!words.every(w => title.includes(w) || body.includes(w))) continue;
        const url = new URL(doc.location || './', location.href);
        if (url.origin !== location.origin) continue;
        const score = words.reduce((n,w) => n + (title.includes(w) ? 10 : 1),0) + (url.hash ? 1 : 0);
        if (score <= (results.get(url.pathname)?.score ?? 0)) continue;
        const start = Math.max(0,body.indexOf(words[0])-32);
        results.set(url.pathname,{score,url,title:doc.title,text:doc.text.slice(start,start+145)});
      }
      if (!results.size) return;
      original.hidden = true;
      for (const item of [...results.values()].sort((a,b)=>b.score-a.score)) {
        const heading = document.createElement('h3'), link = document.createElement('a');
        link.href = item.url.href;
        link.textContent = item.title;
        heading.append(link);
        const detail = document.createElement('p');
        detail.textContent = item.text;
        panel.append(heading,detail);
      }
    } catch { index = undefined; }
  }
  // MkDocs initializes asynchronously. Never restore a stale URL query over typed text.
  let edited = false;
  // The theme loads extra scripts before main.js, which defines the URL helper.
  function preserveInput() {
    const initialTerm = window.getSearchTermFromLocation;
    if (typeof initialTerm === 'function') {
      window.getSearchTermFromLocation = () => edited ? field.value : initialTerm();
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', preserveInput, {once:true});
  } else preserveInput();
  field.addEventListener('input',() => { edited = true; render(); });
  field.addEventListener('compositionend',render);
  const query = new URLSearchParams(location.search).get('q');
  if (query && !field.value) field.value = query;
  render();
})();
