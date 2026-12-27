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
    if (!link.dataset.video || !player.showModal || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    video.src = player.querySelector('a').href = link.dataset.video;
    player.showModal();
    video.play().catch(()=>{ /* Native controls remain available. */ });
  };
});
player.querySelector('.close').onclick = () => player.close();
player.onclick = e => { if (e.target === player) player.close(); };
player.onclose = () => { video.pause(); video.removeAttribute('src'); video.load(); };

// The launcher draws Clodik in four-pixel blocks. Keep the canvas local to the
// download button and move only the small interactive target above its edge.
function setupClodik() {
  const button = document.querySelector('.clod');
  const home = button.parentElement;
  const canvas = home.querySelector('canvas');
  if (!canvas) return; // Older cached markup has only the static mascot.
  const ctx = canvas.getContext('2d');
  const bubble = button.querySelector('span');
  const mute = document.querySelector('.clodMute');
  const voice = new Audio(), impact = new Audio();
  const pokes = [
    ['cry1','АААА!'], ['say1','Ай, сука!'], ['say2','Да заебал!'],
    ['say3','Отъебись!'], ['say4','Какого хуя?!'], ['say7','Помогите!'],
    ['say6','Я работаю, блядь!'], ['cry2','ААААААА!!!'], ['say5','Пиздец…'],
    ['say8','Всё, сдаюсь. Поехали кататься?']
  ];
  const idle = ['walk','type','dance','nap','walk','prank','look','cup'];
  const comments = ['Мне за это не платят.', 'Автор спит, я работаю.', 'Ещё одну правочку, ага.', '«НУ ЧТО ТАМ», говорит. Работаю я!'];
  let enabled = false, visible = false, frame, last = 0;
  let act = 'walk', age = 0, duration = 4, step = 0, hits = 0, side = -1;
  let fume = [];
  let x = 0, pointer = null, ball = null, spoken = false;
  const passIdle = ['coupe','walk','dance','coupe','nap','cup','coupe','look'];
  const passComments = ['行くぞ！ Поехали!', 'Дрифт это состояние души.', '峠 значит «перевал». Запомни.', 'Тормоза придумали трусы.'];
  const jdm = () => document.body.classList.contains('pass');
  const ink = '#1e1512', skin = '#d97757', shade = '#b85e41';
  function resize() {
    const width = Math.round(home.clientWidth);
    x = width * (x ? x / canvas.width : .79);
    canvas.width = width;
    place();
  }
  function place() {
    x = Math.min(canvas.width-34, Math.max(34,x));
    button.style.left = Math.round(x-26)+'px';
    button.classList.toggle('fromRight', x > canvas.width/2);
  }
  function play(name, channel=voice) {
    if (!enabled || !visible || document.hidden || document.querySelector('dialog[open]')) return;
    channel.src = 'clod/'+name+'.wav';
    channel.volume = .64;
    channel.play().catch(err=>{
      if (err.name !== 'AbortError') console.warn('Клодик: звук недоступен',err.name);
    });
  }
  function sound(on) {
    enabled = on;
    mute.hidden = false;
    mute.textContent = on ? 'Отключить звук Клодика' : 'Включить звук Клодика';
    if (!on) { voice.pause(); impact.pause(); }
  }
  mute.onclick = () => { sound(!enabled); if (enabled) play('cry1'); };
  function start(next, seconds, words='') {
    act = next;
    age = 0;
    duration = seconds;
    spoken = false;
    bubble.textContent = words;
    if (act==='prank' || act==='cup') x = canvas.width*.72;
    if (words) x = x > canvas.width/2 ? canvas.width-38 : 38;
    place();
  }
  button.onclick = () => {
    if ((act==='cry' || act==='flag') && age < .65) return;
    if (mute.hidden) sound(true);
    const [name,words] = pokes[hits++ % pokes.length];
    const surrender = hits%10===0;
    start(surrender?'flag':'cry',surrender?2.4:1.28,words);
    play(name);
  };
  home.addEventListener('pointermove',e=>{pointer=e.clientX-home.getBoundingClientRect().left;});
  home.addEventListener('pointerleave',()=>{pointer=null;});
  const moving = () => !reduced.matches || document.body.classList.contains('winterMotion');
  function update(dt) {
    age+=dt;
    if (act==='walk' && moving() && !button.matches(':hover,:focus-visible')) {
      x+=side*42*dt;
      if (x<=34 || x>=canvas.width-34) side*=-1;
      place();
    }
    if (act==='coupe' && age>1.2 && moving()) {
      x+=side*(92+22*Math.sin(age*3))*dt;
      if (x<=52 || x>=canvas.width-52) { side*=-1; x=Math.min(canvas.width-52,Math.max(52,x)); }
      button.style.left=Math.round(x-26)+'px';
      if (Math.random()<dt*26) fume.push({x:x-side*44,y:canvas.height-4,r:3,a:.6});
    }
    fume=fume.filter(f=>{f.a-=dt*.9;f.r+=dt*7;f.y-=dt*16;f.x-=side*dt*14;return f.a>0;});
    if (act==='cry' && hits%4===0 && age>.83 && !spoken) {
      ball={x,age:0,dx:x<canvas.width/2?48:-48,hit:false};
      spoken=true;
    }
    if (age>.55 && !spoken && ['nap','type','prank','cup'].includes(act)) {
      spoken=true;
      play(({nap:'snore',type:'type'})[act] || 'jet');
    }
    if (age>=duration) {
      if (act==='cry'||act==='flag') start('hide',.65);
      else if (act==='hide') {
        x=canvas.width*(x > canvas.width/2 ? .25 : .75);
        side=x>canvas.width/2?-1:1;
        start('peek',.72);
      } else {
        const list=jdm()?passIdle:idle;
        step=(step+1)%list.length;
        const next=list[step];
        start(next, next==='coupe'?7:next==='prank'||next==='cup'?5.2:3.6,
          next==='type'||next==='look'?(jdm()?passComments:comments)[Math.floor(step/2+hits)%comments.length]:'');
      }
    }
  }
  function draw(dt) {
    ctx.clearRect(0,0,canvas.width,canvas.height);
    const t=moving()?age:0;
    const wave=Math.sin(t*10);
    const cry=act==='cry', dance=act==='dance';
    const left=Math.round(x)-24+(cry?Math.round(Math.sin(t*90)*2):0);
    let y=canvas.height-35;
    if (dance || cry) y-=Math.round(Math.abs(wave)*6);
    if (act==='hide') y+=Math.min(36,Math.round(age*160));
    if (act==='peek') y+=Math.round(18*(1-age/duration));
    const rect=(a,b,w,h,c)=>{
      ctx.fillStyle=c;
      ctx.fillRect(left+Math.round(a),y+Math.round(b),w,h);
    };
    const label=(str,a,b,color)=>{
      ctx.fillStyle=color;ctx.font='bold 12px Arial';ctx.fillText(str,left+a,y+b);
    };
    const pass=jdm(), rides=act==='coupe', cloth='#2a2d3a', cream='#f6e7c4', glove='#f0e6d0', red='#ee2a1e';
    fume.forEach(f=>{ctx.fillStyle=`rgba(217,210,200,${Math.max(0,f.a)})`;ctx.fillRect(f.x-f.r,f.y-f.r,f.r*2,f.r*2);});
    if (rides) y-=9;
    if (pass) for (let q=0;q<2;q++) for (let i=0;i<4;i++) rect(side>0?-4-i*4:44+i*4, 1+q*2+i*(q?2.4:.9)+Math.sin(t*8-i*.9+q*1.7)*1.3*i, 4,3, i&1?'#e9e1d2':'#ffffff');
    if (!rides) [8,16,28,36].forEach((a,i)=>{
      const lift=act==='walk'?Math.max(0,Math.sin(t*16+Math.PI*(i%2)))*5:0;
      rect(a,24,4,11-Math.round(lift),pass?'#1c1d26':shade);
      if (pass) rect(a,32-Math.round(lift),5,3,glove);
    });
    rect(4,0,40,20,skin);rect(4,20,40,4,shade);
    const armL=cry?-2:dance?4+wave*6:10, armR=cry?-2:dance?4-wave*6:10;
    rect(0,armL,4,8,pass?cloth:skin);
    rect(44,armR,4,8,pass?cloth:skin);
    if (pass) {
      const up=cry||dance;
      rect(0,armL+(up?-1:6),5,3,glove);rect(44,armR+(up?-1:6),5,3,glove);
      rect(4,16,40,8,cloth);rect(4,16,40,1,'#41455a');rect(4,19,40,2,cream);rect(23,16,2,8,'#b9b2a0');
      rect(4,0,40,5,'#ffffff');rect(4,4,40,1,'#d8d0c2');rect(20,1,8,3,red);rect(21,0,6,5,red);
    }
    if (cry) {
      for(const a of [12,32]) {
        rect(a,4,4,2,ink);rect(a+(a===12?2:-2),6,4,3,ink);rect(a,9,4,2,ink);
      }
      rect(20,12,8,9,ink);rect(22,18,5,3,'#e8506a');
    } else {
      const blink=act==='nap'||(t>2.4&&t<2.56);
      const look=pointer===null?0:Math.sign(pointer-x)*2;
      for(const a of [12,32]) rect(a+look,blink?10:6,blink?6:4,blink?2:8,ink);
    }
    if (document.body.classList.contains('winter') && !pass) {
      rect(7,-7,34,6,'#c52e42');rect(11,-11,26,4,'#e6454d');
      rect(18,-15,14,4,'#ed5355');rect(28,-13,10,4,'#e6454d');
      rect(36,-11,6,5,'#ca2e3a');rect(38,-9,7,7,'#fff9ec');
      rect(3,-3,42,5,'#fff9ec');
    }
    if (rides) {
      const base=canvas.height, open=Math.min(1,Math.max(0,(age-.6)*3)), dir=side;
      const b=(bx,by,bw,bh,c,al=1)=>{ctx.globalAlpha=al;ctx.fillStyle=c;const l=dir>0?bx:-bx-bw;ctx.fillRect(Math.round(x+l*4),Math.round(base-(by+bh)*4),Math.ceil(bw*4),Math.max(1,Math.round(bh*4)));ctx.globalAlpha=1;};
      b(-11,1.3,22,1.3,'#1b1a20');b(-11,2.6,21.6,1.9,cream);b(-11,2.6,21.6,.5,red);b(-10.6,4.5,4.6,.5,cream);b(-11.4,5.8,3,.5,'#1b1a20');b(-8.9,5,.5,.9,'#1b1a20');
      b(5.5,4.5,.5,1.5,'#bfe3ee',.9);b(5.05,5.9,.5,1.3,'#bfe3ee',.9);b(-11.2,3.2,.6,.9,'#ff3b2a');b(10.4,1.9,.8,1.4,'#1b1a20');b(10.5,2.9,.5,.5,'#ffb04a');b(-12.1,1.4,1.1,.5,'#9a9fa6');
      b(7.4,4.7,2.3,1.7*open,cream);b(9.1,4.95,.75,1.2*open,'#fff0b0');
      if (open>.9) for (let i=0;i<3;i++) b(9.8,4.9-i*.45,4.5+i*3,1.3+i*.75,'#ffd98a',.13);
      for (const q of [-6.7,6.7]) {b(q-2.1,.4,4.2,3.1,'#121115');b(q-1.6,0,3.2,4,'#121115');b(q-1.1,.85,2.2,2.2,'#d8d3c4');if(Math.floor(x/5)&1){b(q-.25,.85,.5,2.2,'#4a4648');b(q-1.1,1.7,2.2,.5,'#4a4648');}else b(q-.3,1.65,.6,.6,'#4a4648');}
    }
    if (act==='type') {
      rect(9,16,30,19,'#48505c');rect(11,18,26,15,'#242c35');rect(22,24,4,4,'#9fd8ff');
      const tap=Math.sin(t*31)*2;
      rect(5,22+tap,6,5,skin);rect(37,22-tap,6,5,skin);
    }
    if (act==='nap'||dance) label(dance?'♪':'Z',48,-Math.round(5+t%1*15),'white');
    if (act==='flag') {rect(49,-13,2,21,'#cbb79a');rect(51,-13,12,8,'white');}
    if (act==='prank'||act==='cup') {
      if (act==='prank') {
        rect(-66,21,4,14,'#8895a1');rect(-99,-1,70,23,'#eef3f8');label('ChatGPT',-91,15,ink);
      } else {
        rect(-78,13,28,22,'white');rect(-84,17,7,12,'white');
        const fill=Math.min(16,Math.floor(age*4));
        rect(-76,33-fill,24,fill,'#d9984e');
      }
      if(age>.55) for(let i=0;i<24;i++) {
        const q=(i/24+t*1.5)%1;
        rect(4-q*68,18-48*q*(1-q)+(act==='cup'?-5:14)*q,3,3,'#f4d75c');
      }
    }
    if (ball) {
      ball.age+=dt;
      const q=Math.min(1,ball.age/.36);
      if (q===1&&!ball.hit) { ball.hit=true; play('splat',impact); }
      const bx=ball.x+ball.dx*q,by=45-100*q*(1-q)+ball.age*5;
      ctx.fillStyle='#f4f9fe';ctx.globalAlpha=Math.min(1,2-ball.age);
      ctx.beginPath();ctx.arc(bx,by,4+q*9,0,Math.PI*2);ctx.fill();
      if(ball.hit) for(let i=0;i<9;i++)ctx.fillRect(bx+20*Math.cos(i*7),by+17*Math.sin(i*7),5,5);
      ctx.globalAlpha=1;
      if(ball.age>=2)ball=null;
    }
  }
  function tick(now) {
    const dt=last?Math.min(.1,(now-last)/1000):0;
    if(!last||dt>=1/36) {last=now; update(dt);draw(dt);}
    frame=requestAnimationFrame(tick);
  }
  function sync() {
    cancelAnimationFrame(frame);
    last=0;
    if(visible&&!document.hidden&&!document.querySelector('dialog[open]')) tick(performance.now());
    else {voice.pause();impact.pause();}
  }
  document.addEventListener('mode',()=>{step=-1;start('hide',.3);setTimeout(()=>{if(jdm()){x=canvas.width*.4;start('coupe',7);}else start('look',3.6,comments[0]);},320);});
  resize();
  new ResizeObserver(resize).observe(home);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync();}).observe(home);
  document.addEventListener('visibilitychange',sync);
  const observer=new MutationObserver(sync);
  document.querySelectorAll('dialog').forEach(d=>observer.observe(d,{attributes:true,attributeFilter:['open']}));
}
setupClodik();

const cover = document.querySelector('.cover');
const scenes = [frames[5], frames[0], frames[1]];
let scene=0;
function switchCover(step) {
  scene=(scene+step+scenes.length)%scenes.length;
  if (scene === 0) cover.srcset = 'img/aurora-small.webp 1000w, img/aurora.webp 2400w';
  else cover.removeAttribute('srcset');
  cover.src=scenes[scene].href;
  cover.alt=scenes[scene].querySelector('img').alt;
  document.querySelector('.scenes span').textContent='0'+(scene+1)+' / 03';
}
document.querySelector('.scenes .prev').onclick=()=>switchCover(-1);
document.querySelector('.scenes .next').onclick=()=>switchCover(1);

// The switch of the launcher: the snowy road or MIDNIGHT PASS. The choice is remembered, #pass opens the mode.
const modeButtons = [...document.querySelectorAll('.modeSwitch button')];
const roadCover = {src: cover.getAttribute('src'), srcset: cover.getAttribute('srcset'), alt: cover.alt};
function setMode(pass, save) {
  document.body.classList.toggle('pass', pass);
  modeButtons.forEach(b => b.setAttribute('aria-pressed', String((b.dataset.mode === 'pass') === pass)));
  if (pass) { cover.removeAttribute('srcset'); cover.src = 'img/pass-r33.webp'; cover.alt = 'Nissan Skyline GT-R R33 на ночном перевале'; }
  else { cover.srcset = roadCover.srcset; cover.src = roadCover.src; cover.alt = roadCover.alt; }
  if (save) { try { localStorage.setItem('mode', pass ? 'pass' : 'road'); } catch { /* private window */ } document.dispatchEvent(new Event('mode')); }
}
modeButtons.forEach(b => b.onclick = () => { if (b.getAttribute('aria-pressed') !== 'true') setMode(b.dataset.mode === 'pass', true); });
let lastMode = null;
try { lastMode = localStorage.getItem('mode'); } catch { /* private window */ }
setMode(location.hash === '#pass' || lastMode === 'pass', false);
