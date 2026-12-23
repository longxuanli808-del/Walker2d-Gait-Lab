(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const records = JSON.parse(el('clips').textContent);
  const fps = 25, count = records[0][0].length;
  const steps = records[0].map((_,index) => el('step' + index));
  const rates = [.25, .5, 1, 2];
  const views = records.map((_,arm) => ({
    motion: el('scene' + arm), trace: el('ribbon' + arm), cursor: el('cursor' + arm),
    episode: el('ep' + arm), reset: el('reset' + arm), speed: el('speed' + arm),
    contact: el('contact' + arm), height: el('height' + arm), tilt: el('tilt' + arm),
  }));
  let playing = false, speed = 1, checkpoint = steps.length - 1, position = 0, last = null, frame = -1;
  const playOnOpen = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const selected = (b, state) => b.setAttribute('aria-pressed',String(state));

  function setPlaying(on) {
    playing = !!on;
    last = null;
    el('playText').textContent = playing ? 'Pause' : 'Play';
    el('symbol').setAttribute('d',playing ? 'M4 3h4v14H4zM12 3h4v14h-4z' : 'M5 3v14l12-7Z');
  }

  function drawRibbon(canvas, track) {
    const ctx = canvas.getContext('2d');
    const w = canvas.width / count;
    ctx.clearRect(0,0,canvas.width,canvas.height);
    for (const [side,y,color] of [[1,0,'#4ea9ff'],[0,24,'#ff812e']]) {
      ctx.fillStyle = '#e9f0f6';
      ctx.fillRect(0,y,canvas.width,18);
      ctx.fillStyle = color;
      for (let i=0; i<count; i++) if(track[i].contact[side]) ctx.fillRect(w*i,y,w,18);
    }
    ctx.fillStyle='#a82b33';
    for (let i=1; i<count; i++) if(track[i-1].episode !== track[i].episode) {
      ctx.fillRect(w*i-2,0,4,canvas.height);
    }
  }

  function draw(force = false) {
    const i = Math.min(count - 1, Math.floor(position));
    if (frame === i && !force) return;
    frame = i;
    const seconds = (frame/fps).toFixed(2);
    el('now').textContent = seconds;
    el('scrub').value = frame;
    el('scrub').setAttribute('aria-valuetext', seconds + ' seconds');
    el('scrub').style.setProperty('--filled', (100 * frame / (count-1)) + '%');
    views.forEach((view,arm) => {
      const track = records[arm][checkpoint];
      const pose = track[frame];
      const c = view.motion;
      // One position sample drives both figures, including the first frame of each new episode.
      window.drawAB(c.getContext('2d'), c.width, c.height, pose, 'both');
      view.episode.textContent = 'Episode ' + pose.episode;
      view.reset.hidden = pose.episode === track[Math.max(0, frame-10)].episode;
      view.speed.textContent = pose.speed.toFixed(2);
      const [right,left] = pose.contact;
      view.contact.textContent = right ? (left ? 'Both' : 'Right') : (left ? 'Left' : 'None');
      view.height.textContent = ((pose.hip[1] + pose.shoulder[1]) / 2).toFixed(2);
      view.tilt.textContent = (Math.abs(pose.tilt) < .05 ? 0 : pose.tilt).toFixed(1) + '°';
      view.cursor.style.left = (100 * (frame + .5) / count) + '%';
    });
  }

  function select(index) {
    checkpoint = index;
    steps.forEach((button, i) => selected(button, index === i));
    views.forEach((view,arm) => drawRibbon(view.trace, records[arm][index]));
    const total = steps[index].textContent;
    for(const arm of [0,1]) {
      el('stepCount'+arm).textContent = total;
      el('lr'+arm).textContent = arm && index ? 'LR 0.0001' : 'LR 0.0003';
      for(let j=0; j<steps.length; j++) {
        const m = 6+2*j;
        for(const held of (m===10 ? [0,1] : [0])) {
          el('score'+arm+m+held).setAttribute('data-selected', j===index ? 'yes' : 'no');
        }
      }
    }
    el('description').textContent = 'R0 · ' + total + ' steps each · ' +
      (index === 0 ? 'Shared starting policy before the learning rate changed' : 'Same reward · Plan A restarted at 6M with a lower learning rate');
    // Retain the selected time when comparing snapshots at a fixed point.
    draw(true);
  }

  function seek(index) {
    setPlaying(false);
    position = Math.max(0,Math.min(count - 1,Math.floor(index)));
    draw(true);
  }

  function resize() {
    const dpr = Math.min(2,window.devicePixelRatio||1);
    for (const view of views) {
      const w = Math.max(1,Math.round(view.motion.clientWidth*dpr));
      view.motion.width = w;
      view.motion.height = Math.round(w * .6);
    }
    draw(true);
  }

  function tick(t) {
    if (playing && !document.hidden) {
      if (last !== null) position = (position + (t - last) * speed * fps / 1000) % count;
      last = t;
      draw();
    } else last = null;
    window.requestAnimationFrame(tick);
  }

  steps.forEach((b,i) => b.onclick = () => select(i));
  rates.forEach((r,i) => el('rate' + i).onclick = () => {
    speed = r;
    last = null;
    rates.forEach((v,k) => selected(el('rate' + k), v===speed));
  });
  el('play').onclick = () => setPlaying(!playing);
  el('back').onclick = () => seek((frame+count-1)%count);
  el('next').onclick = () => seek((frame+1)%count);
  el('scrub').oninput = e => seek(Number(e.target.value));
  for (const view of views) {
    const jump = e => {
      const box = view.trace.getBoundingClientRect();
      seek((e.clientX-box.left)*count/box.width);
    };
    view.trace.onpointerdown = e => {view.trace.setPointerCapture(e.pointerId); jump(e)};
    view.trace.onpointermove = e => {if(view.trace.hasPointerCapture(e.pointerId)) jump(e)};
  }
  document.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.defaultPrevented) return;
    if (e.code==='Space' && !['BUTTON','SUMMARY'].includes(e.target.tagName)) {
      e.preventDefault();
      setPlaying(!playing);
    } else if (e.code==='ArrowLeft' || e.code==='ArrowRight') {
      e.preventDefault();
      seek((frame+count+(e.code==='ArrowRight' ? 1 : -1))%count);
    }
  });
  document.addEventListener('visibilitychange',() => {last=null});
  window.addEventListener('resize',resize);
  window.addEventListener('ab-ready',() => draw(true));
  select(checkpoint);
  resize();
  window.renderFrame = seek;
  window.replayReady = true;
  setPlaying(playOnOpen);
  window.requestAnimationFrame(tick);
})();
