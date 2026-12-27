// Streamlit component: the NEXUS robot.
//
// The robot is the Figma artwork cut into layers (scene, body, arms, head) so
// the parts can move, with the eyes and mouth drawn live on the visor. It
// watches the page to see what the chat is doing: it listens while you type,
// looks around while it searches, and talks in time with the words as they
// appear, or with the browser's voice when that is switched on.

const ART_W = 840;
const ART_H = 544;
const ASSETS = 'app/static/robot/';
const GLOW = '#2ff0ff';

// Layer positions in artwork pixels: [x, y, width, height], and where each part pivots.
const VIEWS = {
  front: {
    body: [419, 242.5, 256.5, 176.5], armL: [325, 241.5, 94.5, 111.5], armR: [672, 241.5, 94.5, 111.5], head: [365.5, 44, 361.5, 216.5],
    eyes: [[479, 177, 34], [618, 177, 34]], mouth: [548, 206], tilt: 0,
  },
  orbit: {
    body: [429, 241.5, 242.5, 177.5], armL: [347, 239, 100.5, 108.5], armR: [651.5, 241.5, 101.5, 115.5], head: [396, 42.5, 328.5, 219.5],
    eyes: [[439, 180, 18.5], [521, 173, 31]], mouth: [484, 203], tilt: -0.05,
  },
};
const NECK = [547, 250];
const PARTS = ['scene', 'body', 'armL', 'armR', 'head'];

const CAPTIONS = {
  idle: 'Ask me something else.',
  listening: "I'm listening.",
  thinking: "I'm looking for sources that answer this.",
  error: "I couldn't answer that one.",
};
const LABELS = { talking: 'talking', thinking: 'thinking', listening: 'listening', idle: 'smiling', error: 'looking puzzled' };

const approach = (from, to, speed, dt) => from + (to - from) * (1 - Math.exp(-dt * speed));
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

/** The last couple of lines of what has been said so far, cut at a word. */
function subtitle(text, limit) {
  const clean = text.replace(/\s+/g, ' ').trim();
  if (clean.length <= limit) return clean;
  const tail = clean.slice(-limit);
  return tail.slice(tail.indexOf(' ') + 1);
}

/** Optional speech with the browser's own voices. Off until switched on. */
class Voice {
  constructor(button) {
    this.button = button;
    this.synth = window.speechSynthesis;
    this.speaking = false;
    this.between = false;
    this.heard = '';
    this.run = 0;
    try { this.on = Boolean(this.synth) && localStorage.getItem('nexus-voice') === 'on'; } catch { this.on = false; }
    button.hidden = !this.synth;
    this.show();
    button.onclick = () => {
      this.on = !this.on;
      try { localStorage.setItem('nexus-voice', this.on ? 'on' : 'off'); } catch { /* storage blocked */ }
      if (!this.on) this.stop();
      this.show();
    };
  }

  show() {
    this.button.classList.toggle('on', this.on);
    this.button.querySelector('span').textContent = this.on ? 'Voice on' : 'Voice off';
  }

  say(text) {
    this.stop();
    if (!this.on || !text.trim()) return;
    const run = this.run;
    // One utterance per sentence, because Chrome cuts long ones off.
    const parts = text.match(/[^.!?\n]+[.!?]*\s*/g) || [text];
    let before = '';
    this.speaking = true;
    this.between = true;
    parts.forEach((part, i) => {
      const start = before;
      before += part;
      const line = new SpeechSynthesisUtterance(part);
      line.rate = 1.05;
      line.pitch = 1.15;
      const current = (fn) => (e) => { if (run === this.run) fn(e); };
      line.onstart = current(() => { this.between = false; this.heard = start + part; });
      line.onboundary = current((e) => {
        const end = part.indexOf(' ', e.charIndex);
        this.heard = start + part.slice(0, end < 0 ? undefined : end);
      });
      line.onend = current(() => { this.between = true; if (i === parts.length - 1) this.stop(); });
      line.onerror = current(() => this.stop());
      this.synth.speak(line);
    });
    // Some browsers have no voices and never start. Fall back to the text.
    setTimeout(() => { if (run === this.run && !this.heard) this.stop(); }, 3000);
  }

  stop() {
    this.run += 1;
    if (this.speaking) this.synth.cancel();
    this.speaking = false;
    this.heard = '';
  }
}

class Robot {
  constructor(root) {
    this.stage = root.querySelector('.stage');
    this.canvas = root.querySelector('.scene');
    this.ctx = this.canvas.getContext('2d');
    this.caption = root.querySelector('.caption');
    this.index = root.querySelector('.view-index');
    this.name = root.querySelector('h1');
    this.title = root.querySelector('h2');
    this.angles = [...root.querySelectorAll('[data-view]')];
    this.voice = new Voice(root.querySelector('.voice'));
    this.calm = window.matchMedia('(prefers-reduced-motion: reduce)');
    this.cleanup = new AbortController();

    this.mode = 'idle';
    this.pointer = { x: 0, y: 0 };
    this.look = { x: 0, y: 0 };
    this.mouth = 0;
    this.gesture = 0;
    this.blinkAt = 2;
    this.said = 0;
    this.saidAt = 0;
    this.turn = null;
    this.visible = true;

    this.images = {};
    for (const view of Object.keys(VIEWS)) {
      this.images[view] = {};
      for (const part of PARTS) {
        const img = new Image();
        img.src = new URL(`${ASSETS}${view}-${part}.webp`, document.baseURI).href;
        this.images[view][part] = img;
      }
    }
    this.view = 'front';
    this.blend = 0; // 0 front, 1 orbit
    this.setView('front');

    this.listen();
    this.poll = setInterval(() => this.watchChat(), 60);
    this.tick = this.tick.bind(this);
    this.frame = requestAnimationFrame(this.tick);
  }

  listen() {
    const { signal } = this.cleanup;
    window.addEventListener('pointermove', (e) => {
      const r = this.canvas.getBoundingClientRect();
      this.pointer.x = clamp((e.clientX - (r.left + r.width * 0.65)) / 600, -1, 1);
      this.pointer.y = clamp((e.clientY - (r.top + r.height * 0.35)) / 450, -1, 1);
      if (this.dragFrom != null && Math.abs(e.clientX - this.dragFrom) > 48) {
        this.dragFrom = null;
        this.setView(this.view === 'front' ? 'orbit' : 'front');
      }
    }, { signal });
    this.canvas.addEventListener('pointerdown', (e) => { this.dragFrom = e.clientX; }, { signal });
    for (const type of ['pointerup', 'pointercancel']) {
      window.addEventListener(type, () => { this.dragFrom = null; }, { signal });
    }
    for (const b of this.angles) b.addEventListener('click', () => this.setView(b.dataset.view), { signal });

    // Copy buttons on the answers live in Streamlit's page, outside this component.
    document.addEventListener('click', async (e) => {
      const button = e.target.closest?.('.px-copy');
      if (!button) return;
      const text = button.closest('[class*="st-key-px_answer"]')?.querySelector('[data-testid="stMarkdown"]')?.innerText;
      try {
        await navigator.clipboard.writeText(text || '');
        button.dataset.done = 'Copied';
      } catch {
        button.dataset.done = 'Copy failed';
      }
      setTimeout(() => { delete button.dataset.done; }, 1600);
    }, { signal });

    this.sizes = new ResizeObserver(() => this.resize());
    this.sizes.observe(this.stage);
    this.sight = new IntersectionObserver(([e]) => { this.visible = e.isIntersecting; });
    this.sight.observe(this.stage);
  }

  update({ name, title }) {
    this.name.textContent = `Meet ${name}.`;
    this.title.textContent = title || '';
    this.stage.classList.toggle('compact', Boolean(title));
    this.resize();
  }

  setView(view) {
    this.view = view;
    this.index.textContent = `VIEW ${view === 'front' ? '01' : '02'} / 02`;
    for (const b of this.angles) b.setAttribute('aria-pressed', String(b.dataset.view === view));
  }

  resize() {
    const { clientWidth: w } = this.stage;
    if (!w) return;
    const narrow = w < 560;
    this.stage.classList.toggle('narrow', narrow);
    const h = this.stage.clientHeight;
    const compact = this.stage.classList.contains('compact');
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    if (this.canvas.width !== Math.round(w * ratio) || this.canvas.height !== Math.round(h * ratio)) {
      this.canvas.width = Math.round(w * ratio);
      this.canvas.height = Math.round(h * ratio);
    }
    // Scale, then the canvas position of the artwork's top left corner
    let s, x, y;
    if (compact) {
      s = h / 300;
      x = w * (narrow ? 0.79 : 0.78) - 547 * s;
      y = -38 * s;
    } else if (narrow) {
      s = Math.min(w / 450, (h - 130) / 494); // keeps the head below the text
      x = w / 2 - 546 * s;
      y = h - ART_H * s;
    } else {
      s = h / ART_H;
      x = w - ART_W * s;
      if (x < 0) x = Math.max(x, w * 0.65 - 546 * s);
      y = 0;
    }
    this.shot = { s, x, y, ratio };
    this.narrow = narrow;
  }

  /** Read the chat's state from the page. */
  watchChat() {
    const cue = document.querySelector('.px-cue');
    const state = cue?.dataset.state;
    const now = performance.now();
    if (cue && cue.dataset.turn !== this.turn) {
      this.turn = cue.dataset.turn;
      this.said = 0;
      this.spoke = false;
      this.voice.stop();
      this.follow = true;
      this.pageTop = null;
    }
    if (cue && state !== 'error') this.cuedAt = now;
    this.keepInView(now - (this.cuedAt ?? -Infinity) < 900); // a moment longer, for the sources row
    // The words to say aloud come once the whole answer has been written
    if (state === 'talking' && cue.dataset.say && !this.spoke) {
      this.spoke = true;
      this.voice.say(cue.dataset.say);
    }

    let mode = 'idle';
    let words = '';
    if (this.voice.speaking) {
      mode = 'talking';
      words = this.voice.heard;
      this.sounding = !this.voice.between;
    } else if (state === 'talking') {
      mode = 'talking';
      words = document.querySelector('.st-key-px_live [data-testid="stMarkdown"]')?.textContent || '';
      if (words.length !== this.said) {
        this.said = words.length;
        this.saidAt = now;
      }
      this.sounding = now - this.saidAt < 180;
    } else if (state === 'thinking' || state === 'error') {
      mode = state;
    } else {
      const box = document.querySelector('[data-testid="stChatInputTextArea"]');
      if (box?.value && box === document.activeElement) mode = 'listening';
    }

    if (mode !== this.mode) {
      this.mode = mode;
      this.stage.dataset.mode = mode;
    }
    this.canvas.setAttribute('aria-label', `${this.name.textContent.slice(5, -1)} the robot, ${LABELS[mode]}`);
    const line = mode === 'talking' ? subtitle(words, this.narrow ? 62 : 96) : CAPTIONS[mode];
    if (line !== this.caption.textContent) this.caption.textContent = line;
  }

  /** Keep the newest words on screen, unless the reader has scrolled away. */
  keepInView(active) {
    const page = document.querySelector('[data-testid="stMain"]');
    if (!page || !active || !this.follow) return;
    if (this.pageTop != null && page.scrollTop < this.pageTop - 4) {
      this.follow = false;
      this.pageTop = null;
      return;
    }
    page.scrollTop = page.scrollHeight;
    this.pageTop = page.scrollTop;
  }

  tick(ms) {
    this.frame = requestAnimationFrame(this.tick);
    if (!this.visible || document.hidden || !this.shot) return;
    const t = ms / 1000;
    const dt = Math.min(0.05, t - (this.last ?? t));
    this.last = t;
    const still = this.calm.matches;
    const sounding = this.mode === 'talking' && this.sounding;

    if (t > this.blinkAt + 0.16) this.blinkAt = t + 2.4 + Math.random() * 3;
    const blink = t > this.blinkAt ? Math.abs((t - this.blinkAt) / 0.08 - 1) : 1;
    // Two uneven beats read as syllables; a single sine reads as chewing.
    const syllable = still ? 0.5 : Math.abs(Math.sin(t * 10.5) * 0.7 + Math.sin(t * 17.3 + 1) * 0.45);
    this.mouth = approach(this.mouth, sounding ? Math.min(1, 0.15 + syllable) : 0, 24, dt);
    this.gesture = approach(this.gesture, sounding && !still ? 1 : 0, 5, dt);
    this.blend = still ? Number(this.view === 'orbit') : clamp(this.blend + (this.view === 'orbit' ? dt : -dt) * 3.4, 0, 1);

    let to = this.pointer;
    if (still) to = { x: 0, y: 0 };
    else if (this.mode === 'thinking') to = { x: Math.sin(t * 1.4) * 0.8, y: -0.7 };
    else if (this.mode === 'listening') to = { x: -0.35, y: 0.8 };
    else if (this.mode === 'talking') to = { x: this.pointer.x * 0.3 + Math.sin(t * 0.9) * 0.25, y: 0 };
    this.look.x = approach(this.look.x, to.x, 5, dt);
    this.look.y = approach(this.look.y, to.y, 5, dt);
    this.draw(t, blink, still);
  }

  draw(t, blink, still) {
    const { ctx, shot } = this;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.fillStyle = '#0a0a0a';
    ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
    const k = shot.s * shot.ratio;
    ctx.setTransform(k, 0, 0, k, shot.x * shot.ratio, shot.y * shot.ratio);

    const eased = this.blend * this.blend * (3 - 2 * this.blend);
    if (eased < 1) this.drawView('front', 1, t, blink, still);
    if (eased > 0) this.drawView('orbit', eased, t, blink, still);

    // Where the artwork ends, fade it into the stage instead of showing an edge
    ctx.globalAlpha = 1;
    if (shot.x > 0) {
      const fade = ctx.createLinearGradient(0, 0, 150, 0);
      fade.addColorStop(0, '#0a0a0a');
      fade.addColorStop(1, '#0a0a0a00');
      ctx.fillStyle = fade;
      ctx.fillRect(-1, 0, 151, ART_H);
    }
    if (shot.y > 0) {
      const fade = ctx.createLinearGradient(0, 0, 0, 60);
      fade.addColorStop(0, '#0a0a0a');
      fade.addColorStop(1, '#0a0a0a00');
      ctx.fillStyle = fade;
      ctx.fillRect(0, -1, ART_W, 61);
    }
  }

  drawView(name, alpha, t, blink, still) {
    const { ctx, look, gesture, mode } = this;
    const view = VIEWS[name];
    const art = this.images[name];
    if (PARTS.some((p) => !art[p].complete || !art[p].naturalWidth)) return;
    const live = still ? 0 : 1;
    const hover = live * Math.sin(t * 1.5) * 2.5;
    ctx.globalAlpha = alpha;
    ctx.drawImage(art.scene, 0, 0, ART_W, ART_H);

    const part = (key, dx, dy, angle, pivot, after) => {
      const [x, y, w, h] = view[key];
      const [px, py] = pivot || [x + w / 2, y + h / 2];
      ctx.save();
      ctx.translate(px + dx, py + dy);
      ctx.rotate(angle);
      ctx.translate(-px, -py);
      ctx.drawImage(art[key], x, y, w, h);
      after?.();
      ctx.restore();
    };

    part('body', look.x * 1.5, hover, 0);
    const sway = live * Math.sin(t * 1.5 + 0.7) * 2;
    const lift = (speed, phase) => gesture * (9 + Math.sin(t * speed + phase) * 9);
    part('armL', look.x * 2 - gesture * 3, hover + sway - lift(3.3, 0), gesture * (0.16 + Math.sin(t * 3.3) * 0.2));
    part('armR', look.x * 2 + gesture * 3, hover + sway - lift(2.7, 1.6), -gesture * (0.16 + Math.sin(t * 2.7 + 1.6) * 0.2));
    const nod = live * (gesture * Math.sin(t * 5.1) * 0.012 + (mode === 'thinking' ? 0.045 : 0) + look.x * 0.022);
    part('head', look.x * 6, hover * 1.3 + look.y * 4 - this.mouth * 2 * live, nod, NECK, () => this.drawFace(view, t, blink));
  }

  drawFace(view, t, blink) {
    const { ctx, look, mode, mouth } = this;
    ctx.fillStyle = GLOW;
    ctx.shadowColor = '#00c8f0';
    ctx.shadowBlur = 13 * this.shot.s * this.shot.ratio;
    const dx = look.x * 5;
    const dy = look.y * 4 - (mode === 'talking' ? 11 : 0);

    view.eyes.forEach(([x, y, w], i) => {
      ctx.save();
      ctx.translate(x + dx, y + dy);
      ctx.rotate(view.tilt);
      ctx.beginPath();
      if (mode === 'thinking' || mode === 'listening') {
        const r = w * 0.52;
        const h = Math.max(2.5, (mode === 'thinking' ? 15 : 22) * blink);
        ctx.roundRect(-r, -h, r * 2, h * 2, Math.min(r, h));
      } else if (mode === 'error') {
        ctx.rotate(i ? 0.22 : -0.22);
        ctx.roundRect(-w * 0.8, -4 * blink - 1, w * 1.6, 8 * blink + 2, 4 * blink + 1);
      } else {
        // The crescent from the artwork
        ctx.scale(w / 34, 0.12 + 0.88 * blink);
        ctx.moveTo(-34, 5);
        ctx.bezierCurveTo(-32, -8, -17, -14, 0, -14);
        ctx.bezierCurveTo(17, -14, 32, -8, 34, 5);
        ctx.bezierCurveTo(34.5, 12, 27, 13, 20, 11);
        ctx.bezierCurveTo(8, 7.5, -8, 7.5, -20, 11);
        ctx.bezierCurveTo(-27, 13, -34.5, 12, -34, 5);
      }
      ctx.fill();
      ctx.restore();
    });

    const [mx, my] = view.mouth;
    const squeeze = view.tilt ? 0.8 : 1;
    if (mode === 'talking') {
      const w = (21 - mouth * 4 + Math.sin(t * 4.1) * 3) * squeeze;
      const h = 3 + mouth * 20;
      ctx.beginPath();
      ctx.roundRect(mx + dx - w, my - 3 - h * 0.35, w * 2, h, [Math.min(w, h * 0.35), Math.min(w, h * 0.35), Math.min(w, h * 0.65), Math.min(w, h * 0.65)]);
      ctx.fill();
    } else if (mode === 'thinking') {
      const alpha = ctx.globalAlpha;
      for (let i = -1; i <= 1; i++) {
        const up = Math.max(0, Math.sin(t * 5 - i * 0.8));
        ctx.globalAlpha = alpha * (0.35 + 0.65 * up);
        ctx.beginPath();
        ctx.arc(mx + i * 14 * squeeze, my + 4 - up * 4, 3.2, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = alpha;
    }
    ctx.shadowBlur = 0;
  }

  dispose() {
    cancelAnimationFrame(this.frame);
    clearInterval(this.poll);
    this.cleanup.abort();
    this.sizes.disconnect();
    this.sight.disconnect();
    this.voice.stop();
  }
}

const robots = new WeakMap();

export default function ({ data, parentElement }) {
  let robot = robots.get(parentElement);
  if (!robot) {
    robot = new Robot(parentElement);
    robots.set(parentElement, robot);
  }
  robot.update(data);
  return () => {
    robot.dispose();
    robots.delete(parentElement);
  };
}
