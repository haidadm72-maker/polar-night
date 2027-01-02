const burger = document.querySelector('.burger');
const nav = document.querySelector('nav');
function setMenu(open) {
  nav.classList.toggle('open', open);
  burger.setAttribute('aria-expanded', String(open));
  burger.setAttribute('aria-label', open ? 'Закрыть меню' : 'Открыть меню');
}
burger.onclick = () => setMenu(!nav.classList.contains('open'));
nav.onclick = () => setMenu(false);
document.addEventListener('keydown', e => { if (e.key === 'Escape') setMenu(false); });

const repo = 'haidadm72-maker/polar-night';
const numbers = new Intl.NumberFormat('ru-RU');
function element(tag,text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}
function renderReleases(data, live) {
  if (!data.length) return;
  const set = (key,value) => document.querySelector('[data-'+key+']').textContent = value;
  set('version',data[0].version);
  set('count',numbers.format(data.length));
  set('launcher',numbers.format(data.reduce((sum,r)=>sum+r.launcher,0)));
  if (live) set('status','Данные GitHub · ' + new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'}));
  const chart = document.getElementById('chart');
  if (!chart) return;
  const bars = data.filter(r=>Number.isInteger(r.block)).slice(0,8);
  const max = Math.max(1,...bars.map(r=>r.block));
  chart.replaceChildren(...bars.map(r=>{
    const bar = element('div');
    const fill = element('i');
    fill.style.width = (100*r.block/max)+'%';
    bar.append(element('span','v'+r.version),fill,element('b',numbers.format(r.block)));
    return bar;
  }));
}
function revealVersion() {
  if (/^#v[0-9.]+$/.test(location.hash)) {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.closest('details')) target.closest('details').open = true;
    target?.scrollIntoView({behavior:'instant'});
  }
}
async function publicReleases() {
  const all = [];
  for (let page=1; ;page++) {
    const response = await fetch('https://api.github.com/repos/'+repo+'/releases?per_page=100&page='+page, {
      credentials:'omit', signal:AbortSignal.timeout(8000)
    });
    if (!response.ok) throw new Error('GitHub '+response.status);
    const list = await response.json();
    for (const r of list) {
      if (r.draft || r.prerelease || !r.published_at || !/^v\d+\.\d+(\.\d+)?$/.test(r.tag_name)) continue;
      const version = r.tag_name.slice(1);
      const count = name => r.assets.find(a=>a.name===name)?.download_count;
      all.push({version,date:r.published_at,launcher:count('PolarNight-Launcher.exe') || 0,block:count('blocks-'+version+'-1.bin')});
    }
    if (list.length<100) break;
  }
  return all.sort((a,b)=>Date.parse(b.date)-Date.parse(a.date));
}
async function startFeed() {
  try {
    const local = await fetch('releases.json?v=b4329a674b');
    if (local.ok) renderReleases(await local.json(),false);
  } catch (error) { console.warn('Снимок релизов недоступен',error); }
  try { renderReleases(await publicReleases(),true); }
  catch (error) { console.warn('Нет свежих данных GitHub',error); }
}
if (document.querySelector('[data-news]')) {
  revealVersion();
  window.addEventListener('hashchange', revealVersion);
  startFeed();
}
