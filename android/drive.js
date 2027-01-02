const one = selector => document.querySelector(selector);
const shots = Array.from(document.querySelectorAll('.grid a'));
const viewer = one('dialog');
let current = 0;
function showFrame(index) {
  current = (index + shots.length) % shots.length;
  const shot = shots[current];
  one('dialog img').src = shot.href;
  one('dialog img').alt = shot.querySelector('img').alt;
  one('dialog span').textContent = (current+1) + ' / ' + shots.length + '　' + shot.textContent;
}
if (typeof viewer.showModal === 'function') {
  shots.forEach((a,i) => a.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    showFrame(i);
    viewer.showModal();
  });
  one('#prev').onclick = () => showFrame(current - 1);
  one('#next').onclick = () => showFrame(current + 1);
  viewer.onkeydown = event => {
    if (event.key === 'ArrowLeft') showFrame(current - 1);
    if (event.key === 'ArrowRight') showFrame(current + 1);
  };
}
if (/iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)) one('#ios').hidden = false;
async function refreshDownload() {
  const res = await fetch('./latest.json',{cache:'no-store'});
  if (!res.ok) throw Error('HTTP ' + res.status);
  const m = await res.json();
  const v = /^([0-9]+(?:\.[0-9]+){1,3})-debug$/.exec(m.versionName)?.[1];
  if (!v || !Number.isSafeInteger(m.versionCode) || m.versionCode < 31 ||
      !Number.isSafeInteger(m.size) || m.size <= 0 || typeof m.notesRu !== 'string' ||
      !/^[a-f0-9]{64}$/.test(m.sha256) ||
      m.url !== 'https://github.com/haidadm72-maker/polar-night/releases/download/android-'+v+'/PolarNight-'+v+'-debug.apk') throw Error('Invalid APK metadata');
  one('.apk').href = m.url;
  one('#release').textContent = one('#version').textContent = v;
  one('#size').textContent = (m.size/1e6).toFixed(1).replace('.',',') + ' МБ';
  one('#hash').textContent = m.sha256;
  one('#notes').textContent = m.notesRu;
}
refreshDownload().catch(error => console.warn('APK metadata unavailable',error.message));
