const get = id => document.getElementById(id);
const sides = JSON.parse(get('explorer').dataset.sides);
const field = get('name'), filter = get('show'), size = 24;
let all = [], page = 0;
function el(tag, text, style) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (style) node.className = style;
  return node;
}
function record([path, first, second, state]) {
  const card = el('article', '', 'file-row');
  const name = el('div');
  name.append(el('code', path), el('small', {
    same: 'Identical contents', different: 'Different contents',
    left: sides[0].label+' only', right: sides[1].label+' only'
  }[state], 'key '+state));
  card.append(name);
  for (const [i, bytes] of [first, second].entries()) {
    const box = el('div');
    box.append(el('small', sides[i].label));
    if (bytes == null) box.append(el('span', 'No file here'));
    else {
      const link = el('a', bytes.toLocaleString('en-CA')+' bytes ↗');
      link.href = sides[i].base + path.split('/').map(encodeURIComponent).join('/');
      link.setAttribute('aria-label', 'Open '+path+' in '+sides[i].label+', '+bytes+' bytes');
      box.append(link);
    }
    card.append(box);
  }
  return card;
}
function render() {
  const needle = field.value.trim().toLowerCase(), type = filter.value;
  const rows = all.filter(([path,x,y,state]) =>
    path.toLowerCase().includes(needle) && (!type || state === type || (type === 'both' && x !== null && y !== null)));
  page = Math.max(0, Math.min(Math.ceil(rows.length / size)-1, page));
  const start = page*size, end = Math.min(rows.length,start+size);
  get('list').replaceChildren(...rows.slice(start,end).map(record));
  get('count').textContent = rows.length
    ? 'Showing '+(start+1).toLocaleString('en-CA')+'–'+end.toLocaleString('en-CA')+' of '+rows.length.toLocaleString('en-CA')+' matching paths.'
    : 'No files match. Try a shorter name or reset the filters.';
  get('back').disabled = page === 0;
  get('next').disabled = end === rows.length;
  const url = new URL(location.href);
  for (const [key,value] of [['q',field.value],['show',type],['page',page ? String(page+1) : '']]) {
    if (value) url.searchParams.set(key,value);
    else url.searchParams.delete(key);
  }
  url.hash = 'files';
  get('share-filter').href = url.href;
}
function change() {
  render();
  history.replaceState(null,'',get('share-filter').href);
}
function readSelection() {
  const p = new URLSearchParams(location.search);
  field.value = (p.get('q') || '').slice(0,180);
  filter.value = p.get('show') || '';
  if (filter.selectedIndex < 0) filter.value = '';
  const n = Number(p.get('page'));
  page = Number.isSafeInteger(n) && n > 0 ? n-1 : 0;
  render();
}
function focusResults() {
  get('count').tabIndex = -1;
  get('count').focus({preventScroll:true});
  get('files').scrollIntoView();
}
async function start() {
  const response = await fetch('./files.json');
  if (!response.ok) throw new Error();
  all = await response.json();
  readSelection();
  get('explorer').hidden = false;
  get('fallback').hidden = true;
  if (location.hash === '#files' && window.scrollY === 0) get('files').scrollIntoView();
  field.addEventListener('input', () => { page=0; change(); });
  filter.addEventListener('change', () => { page=0; change(); });
  get('clear').onclick = () => { field.value=''; filter.value=''; page=0; change(); field.focus(); };
  get('back').onclick = () => { page--; change(); focusResults(); };
  get('next').onclick = () => { page++; change(); focusResults(); };
  for (const key of document.querySelectorAll('.legend a')) {
    key.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      history.pushState(null,'',key.href);
      readSelection();
      focusResults();
    });
  }
  window.addEventListener('popstate',readSelection);
}
start().catch(() => {
  get('fallback').firstChild.textContent = 'The saved file list could not load. You can browse ';
});
