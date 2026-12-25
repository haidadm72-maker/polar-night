const strip = document.querySelector('.strip');
const frames = [...strip.querySelectorAll('a')];
const controls = document.querySelector('.gallery .controls');
const previous = controls.querySelector('.prev');
const next = controls.querySelector('.next');
const modal = document.querySelector('dialog');
const preview = modal.querySelector('img');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let index = 0;

function updateControls() {
  previous.disabled = strip.scrollLeft < 2;
  next.disabled = strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 2;
}
function move(direction) {
  const step = frames[1].offsetLeft - frames[0].offsetLeft;
  strip.scrollBy({left: direction * step, behavior: reduced.matches ? 'instant' : 'smooth'});
}
previous.onclick = () => move(-1);
next.onclick = () => move(1);
strip.addEventListener('scroll', updateControls, {passive: true});
window.addEventListener('resize', updateControls);
controls.hidden = false;
updateControls();

function showFrame(n) {
  index = (n + frames.length) % frames.length;
  const frame = frames[index];
  preview.src = frame.href;
  preview.alt = frame.querySelector('img').alt;
  modal.querySelector('span').textContent = (index + 1) + ' / ' + frames.length + ' — ' + preview.alt;
}
if (typeof modal.showModal === 'function') {
  frames.forEach((frame, n) => frame.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    showFrame(n);
    modal.showModal();
  }));
  modal.querySelector('.close').onclick = () => modal.close();
  modal.querySelector('.prev').onclick = () => showFrame(index - 1);
  modal.querySelector('.next').onclick = () => showFrame(index + 1);
  modal.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') showFrame(index - 1);
    if (event.key === 'ArrowRight') showFrame(index + 1);
  });
  modal.addEventListener('click', event => {
    if (event.target === modal) modal.close();
  });
}
const check = document.getElementById('check');
if (location.hash === '#check') check.open = true;
document.querySelector('.verify').onclick = () => { check.open = true; };

const player = document.querySelector('.player');
const video = player.querySelector('video');
document.querySelectorAll('[data-video]').forEach(link => {
  link.onclick = e => {
    if (!player.showModal || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    video.src = player.querySelector('a').href = link.href;
    player.showModal();
    video.play().catch(()=>{ /* Native controls remain available. */ });
  };
});
player.querySelector('.close').onclick = () => player.close();
player.onclick = e => { if (e.target === player) player.close(); };
player.onclose = () => { video.pause(); video.removeAttribute('src'); video.load(); };

const clod = document.querySelector('.clod');
const phrases = ['Мне за это не платят.', 'Автор спит, я работаю.', '«НУ ЧТО ТАМ», говорит. Работаю я!', 'Опять фичу просит…', 'Ещё одну правочку, ага.', 'Он на диване, я на кнопке.'];
let reply=0, timer;
clod.onclick = () => {
  clearTimeout(timer);
  clod.classList.add('talk');
  clod.querySelector('span').textContent = phrases[reply++ % phrases.length];
  timer = setTimeout(()=>{
    clod.classList.remove('talk');
    clod.querySelector('span').textContent = '';
  },3200);
};
const cover = document.querySelector('.cover');
const scenes = [frames[5], frames[0], frames[1]];
let scene=0;
function switchCover(step) {
  scene=(scene+step+scenes.length)%scenes.length;
  cover.src=scenes[scene].href;
  cover.alt=scenes[scene].querySelector('img').alt;
  document.querySelector('.scenes span').textContent='0'+(scene+1)+' / 03';
}
document.querySelector('.scenes .prev').onclick=()=>switchCover(-1);
document.querySelector('.scenes .next').onclick=()=>switchCover(1);
