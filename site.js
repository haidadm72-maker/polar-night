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
