const menu = document.querySelector('#menu-toggle');
const input = document.querySelector('#search');
const results = document.querySelector('#results');
const dialog = document.querySelector('#zoom');
const bookmarkKey = 'curiosity:last-section';

function toggle(button) {
  const expanded = button.getAttribute('aria-expanded') === 'true';
  button.setAttribute('aria-expanded', String(!expanded));
  if (button !== menu) document.getElementById(button.getAttribute('aria-controls')).hidden = expanded;
  else menu.setAttribute('aria-label', expanded ? '展开目录' : '收起目录');
}
for (const button of document.querySelectorAll('[aria-controls]')) {
  button.addEventListener('click', () => toggle(button));
}

let index;
function articles() {
  if (!index) {
    index = fetch('/index.json').then(response => response.json()).catch(error => {
      index = null;
      throw error;
    });
  }
  return index;
}

async function search() {
  const query = input.value.trim().toLowerCase();
  results.replaceChildren();
  if (!query) return;
  try {
    const list = await articles();
    if (query !== input.value.trim().toLowerCase()) return;
    results.replaceChildren();
    const compact = query.replaceAll(' ', '');
    const matchesLabel = s => s.toLowerCase().replaceAll(' ', '').includes(compact);
    const hits = list.filter(row => [row.title, row.topic, row.part || ''].some(matchesLabel)
      || row.text.toLowerCase().includes(query));
    hits.sort((a, b) => Number(matchesLabel(b.title)) - Number(matchesLabel(a.title)));
    for (const item of hits) {
      const a = document.createElement('a');
      a.href = item.url;
      a.textContent = item.title;
      results.append(a);
    }
    if (!hits.length) results.textContent = '没有找到相关的文章';
  } catch {
    if (query !== input.value.trim().toLowerCase()) return;
    results.textContent = '搜索暂时不可用，请从专题目录阅读。';
  }
}
input.addEventListener('input', search);
input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.isComposing) results.querySelector('a')?.click();
  if (event.key === 'Escape') {
    input.value = '';
    results.replaceChildren();
    input.blur();
  }
});
document.addEventListener('keydown', event => {
  if (dialog.open || event.target === input || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.key === '/') {
    event.preventDefault();
    if (!input.getClientRects().length) toggle(menu);
    input.focus();
  }
});

async function showBookmark() {
  const box = document.getElementById('bookmark');
  if (!box) return;
  box.replaceChildren();
  try {
    const saved = localStorage.getItem(bookmarkKey);
    if (!saved) return;
    const [key, section] = saved.split('/');
    const item = (await articles()).find(row => row.key === key);
    if (!item) return;
    const heading = item.sections.find(s => s.id === section);
    const link = document.createElement('a');
    link.className = 'resume-link';
    link.href = item.url + (heading ? '#' + heading.id : '');
    link.innerHTML = '<strong>继续阅读</strong><span class="resume-source"></span><span class="resume-section"></span>';
    const edition = item.chapter ? '第 ' + item.chapter + ' 篇' : item.key;
    link.querySelector('.resume-source').textContent = item.topic + ' · ' + edition;
    link.querySelector('.resume-section').textContent = (heading?.title || item.title) + ' →';
    box.replaceChildren(link);
  } catch { /* Browsers may block storage. The recent articles are still available. */ }
}
window.addEventListener('pageshow', showBookmark);
window.addEventListener('storage', showBookmark);

function trackReading(article) {
  const headings = [...document.querySelectorAll('.prose > h2[id]')];
  let furthest = 0;
  let marked;
  function remember(section) {
    if (!section) return;
    marked = section;
    try {
      localStorage.setItem(bookmarkKey, article.dataset.key + '/' + section.id);
    } catch { /* Reading also works with local storage disabled. */ }
  }
  function locate() {
    const id = location.hash.slice(1);
    furthest = scrollY;
    remember(headings.find(h => h.id === id));
  }
  window.addEventListener('hashchange', locate);
  window.addEventListener('pageshow', event => {
    if (!event.persisted && location.hash) locate();
  });
  document.querySelector('#outline').addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link) return;
    const button = document.querySelector('#toggle-outline');
    if (button) toggle(button);
    const section = document.getElementById(link.hash.slice(1));
    section.tabIndex = -1;
    section.focus({preventScroll: true});
    requestAnimationFrame(locate);
  });
  document.addEventListener('scroll', () => {
    // Keep the furthest section when looking back at an earlier formula.
    if (scrollY <= furthest || dialog.open) return;
    furthest = scrollY;
    const section = headings.findLast(h => h.getBoundingClientRect().top <= innerHeight * .2);
    if (section !== marked) remember(section);
  }, {passive: true});
}
const article = document.getElementById('article');
if (article) trackReading(article);

const pane = dialog.querySelector('.pane');
const smaller = dialog.querySelector('#smaller');
const larger = dialog.querySelector('#larger');
let ratio = 1;
function scale(amount) {
  const content = pane.firstElementChild;
  if (!content) return;
  const map = content.classList.contains('map-body');
  const narrow = map && pane.clientWidth < 704;
  const max = narrow ? 2 : 4;
  ratio = Math.max(1, Math.min(max, amount));
  if (map) {
    content.style.setProperty('--map-scale', ratio);
    content.style.width = narrow ? '100%' : 100 * ratio + '%';
  } else {
    const aspect = Number(content.getAttribute('width')) / Number(content.getAttribute('height'));
    const fit = Math.min(pane.clientWidth, parseFloat(getComputedStyle(pane).maxHeight) * aspect);
    content.style.width = fit * ratio + 'px';
  }
  smaller.disabled = ratio === 1;
  larger.disabled = ratio === max;
}
function enlarge(content, label) {
  dialog.classList.toggle('map-large', content.classList.contains('map-body'));
  document.querySelector('#zoom-label').textContent = label;
  const enlarged = content.cloneNode(true);
  if (enlarged instanceof HTMLImageElement) {
    enlarged.src = content.currentSrc;
    enlarged.width = content.naturalWidth || content.width;
    enlarged.height = content.naturalHeight || content.height;
  }
  pane.replaceChildren(enlarged);
  dialog.showModal();
  scale(1);
  pane.scrollTo(0, 0);
}
document.querySelector('.map-expand')?.addEventListener('click', () => enlarge(document.querySelector('.map-body'), '知识地图'));
for (const button of document.querySelectorAll('.illustration button')) {
  button.addEventListener('click', () => enlarge(button.closest('figure').querySelector('img'), '文章插图'));
}
smaller.onclick = () => scale(ratio - .5);
larger.onclick = () => scale(ratio + .5);
dialog.querySelector('#dismiss').onclick = () => dialog.close();
dialog.addEventListener('click', event => {
  if (event.target === dialog || event.target.closest('a')) dialog.close();
});
window.addEventListener('resize', () => { if (dialog.open) scale(ratio); });
