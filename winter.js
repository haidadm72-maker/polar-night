// Seasonal lights and snow share one switch on both pages.
(() => {
  const toggle = document.querySelector('.winterSwitch');
  const lights = document.querySelector('.garland');
  const snow = document.querySelector('.snowfall');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const ctx = snow?.getContext('2d');
  const colors = ['#ffb457','#ff6460','#ffdc87','#64eac5','#84cfff'];
  if (!ctx || !lights || !toggle) return;
  let preference, frame, previous = 0, time = 0, width, height, flakes;
  const key = 'pn-winter';
  try { preference = localStorage.getItem(key); } catch {}
  function choose(value) {
    preference = value;
    try { localStorage.setItem(key,value); } catch {}
  }
  // A direct opt-in wins over reduced motion, only for this site. Consume
  // the parameter once, so a later click on Off survives a reload.
  const url = new URL(location.href);
  if (url.searchParams.get('winter') === 'on') {
    choose('on');
    url.searchParams.delete('winter');
    history.replaceState(history.state,'',url);
  }
  function moving() {
    return preference === 'on' || (preference !== 'off' && !motion.matches);
  }
  function resize() {
    width = document.documentElement.clientWidth;
    height = innerHeight;
    const scale = Math.min(devicePixelRatio, 1.5, 2048/width, 1600/height);
    snow.width = width*scale;
    snow.height = height*scale;
    ctx.setTransform(scale,0,0,scale,0,0);
    const spans = Math.max(2,Math.round(width/295));
    const spacing = width/spans;
    const depth = width<761 ? 9 : 16;
    const bulbs = Math.max(5, Math.round(spacing/32));
    const svg = lights.querySelector('svg');
    svg.setAttribute('viewBox','0 0 '+width+' 42');
    let d='M0 1';
    for(let i=0;i<spans;i++) d+=' q '+spacing/2+' '+2*depth+' '+spacing+' 0';
    svg.firstElementChild.setAttribute('d',d);
    lights.querySelectorAll('i').forEach(node=>node.remove());
    for(let i=0;i<spans*bulbs;i++) {
      const u=(i+.5)/bulbs%1;
      const lamp=document.createElement('i');
      lamp.style.left=(i+.5)*spacing/bulbs+'px';
      lamp.style.top=5+4*depth*u*(1-u)+'px';
      lamp.style.color=colors[i%colors.length];
      lamp.style.transform='rotate('+Math.sin(i*7)*19+'deg)';
      lamp.style.animationDelay=-(i*.41)+'s';
      lights.append(lamp);
    }
    flakes=Array.from({length:Math.min(235,Math.max(50,Math.round(width*height/6200)))},()=>{
      const size=Math.random()**2;
      return {x:Math.random()*width,y:Math.random()*height,r:.65+size*1.95,
        speed:24+size*73,phase:Math.random()*Math.PI*2,alpha:.26+Math.random()*.57};
    });
    sync();
  }
  function draw(dt) {
    time+=dt;
    ctx.clearRect(0,0,width,height);
    ctx.fillStyle='#edfaff';
    for(const f of flakes) {
      f.x+=dt*(f.speed*.23+Math.sin(time*.88+f.phase)*19+Math.sin(time*.36)*11);
      f.y+=dt*f.speed;
      if(f.y>height+4){ f.y=-4; f.x=Math.random()*width; }
      if(f.x>width+4)f.x=-4;
      if(f.x< -4)f.x=width+4;
      ctx.globalAlpha=f.alpha*(.86+.14*Math.sin(time*2+f.phase));
      ctx.beginPath();
      ctx.arc(f.x,f.y,f.r,0,Math.PI*2);
      ctx.fill();
    }
  }
  function loop(now) {
    if(now-previous>=32) {
      draw(Math.min(.08,(now-previous)/1000));
      previous=now;
    }
    frame=requestAnimationFrame(loop);
  }
  function sync() {
    cancelAnimationFrame(frame);
    const paused = document.hidden || !!document.querySelector('dialog[open]');
    const active = preference !== 'off';
    const animated = moving();
    snow.hidden=!active||paused;
    lights.classList.toggle('still',!animated || paused);
    document.body.classList.toggle('winterMotion',animated);
    lights.hidden=!active;
    document.body.classList.toggle('winter',active);
    toggle.setAttribute('aria-pressed',String(animated));
    toggle.title = animated ? 'Выключить снег и гирлянду' : 'Включить снегопад и мерцание гирлянды';
    toggle.setAttribute('aria-label',toggle.title);
    if(snow.hidden) return;
    draw(0);
    previous=performance.now();
    if(animated)frame=requestAnimationFrame(loop);
  }
  toggle.onclick=()=>{
    choose(moving() ? 'off' : 'on');
    sync();
  };
  const observer=new MutationObserver(sync);
  document.querySelectorAll('dialog').forEach(d=>observer.observe(d,{attributes:true,attributeFilter:['open']}));
  window.addEventListener('resize',resize);
  document.addEventListener('visibilitychange',sync);
  motion.addEventListener('change',sync);
  resize();
})();
