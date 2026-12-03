const paths = {
  layers:'<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  chat:'<path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H5l1.5-3A7.5 7.5 0 1 1 20 11.5ZM9 12h.01M13 12h.01M17 12h.01"/>',
  book:'<path d="M12 6v15M3 5c4-1 7 0 9 2 2-2 5-3 9-2v14c-4-1-7 0-9 2-2-2-5-3-9-2V5Z"/>',
  quiz:'<rect x="5" y="4" width="14" height="17" rx="2"/><path d="m8 12 2 2 5-5M8 17h7"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 5h3m2 0h3"/>',
  chart:'<path d="M4 4v16h17M8 16v-3m4 3V9m4 7v-5m4 5V6"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  panel:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1"/>',
  moon:'<path d="M20 15A8.5 8.5 0 0 1 9 4a8.5 8.5 0 1 0 11 11Z"/>',
  spark:'<path d="M12 2c0 6-4 10-10 10 6 0 10 4 10 10 0-6 4-10 10-10-6 0-10-4-10-10Z"/>',
  clip:'<path d="m8 13 6-6a2 2 0 0 1 3 3l-7 7a4 4 0 0 1-6-6l8-8"/>',
  chevron:'<path d="m7 10 5 5 5-5"/>',
  send:'<path d="m3 10 18-7-7 18-3-8-8-3Zm8 3L21 3"/>',
  arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>',
  notes:'<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 8h8m-8 4h8m-8 4h5"/>'
};
const icon = name => '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'+paths[name]+'</svg>';
const el = id => document.getElementById(id);
const clean = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
function load(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
function save(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch {}
}
const sections = {
  chat:['Learning Agent','chat'],
  library:['Study Library','book'],
  practice:['Practice','quiz'],
  planner:['Study Planner','calendar'],
  progress:['My Progress','chart']
};
const actions = [
  ['Explain a concept','Break down a tricky topic','book','Tutor mode','Explain [topic] with a simple example.'],
  ['Quiz me','Practice what you’ve learned','quiz','Quiz mode','Quiz me on [topic].'],
  ['Make a study plan','Turn a goal into small steps','calendar','Study plan','Help me plan a study session for [topic].'],
  ['Summarize notes','Pull out the main points','notes','Summarize notes','']
];
const modeMap = {
  'Tutor mode': 'auto',
  'Quiz mode': 'practice',
  'Study plan': 'plan',
  'Summarize notes': 'docs'
};
let sessions = load('ZENO AI-sessions', []);
let view = 'chat';
let active = null;
let attachment = null;
let fileRequest = 0;
const prompt = el('prompt');
const mode = el('mode');
function closeOpenFences(text) {
  const fences = text.match(/```/g);
  return fences && fences.length % 2 === 1 ? text + '\n```' : text;
}
function renderMarkdown(raw) {
  const text = closeOpenFences(String(raw || ''));
  if (typeof marked === 'undefined' || typeof DOMPurify === 'undefined') {
    return clean(text);
  }
  const mathTokens = [];
  const stash = (match) => {
    const id = '@@MATH_' + mathTokens.length + '@@';
    mathTokens.push(match);
    return id;
  };
  let protectedText = text
    .replace(/\$\$[\s\S]+?\$\$/g, stash)
    .replace(/\\\[[\s\S]+?\\\]/g, stash)
    .replace(/\\\([\s\S]+?\\\)/g, stash)
    .replace(/(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)/g, stash);
  let html = marked.parse(protectedText, { gfm: true, breaks: true });
  html = html.replace(/@@MATH_(\d+)@@/g, (_, i) => clean(mathTokens[Number(i)] || ''));
  return DOMPurify.sanitize(html, { USE_PROFILES: { html: true } });
}
function enhanceMarkdown(root) {
  if (!root) return;
  root.querySelectorAll('.md-body pre').forEach(pre => {
    if (pre.parentElement && pre.parentElement.classList.contains('code-wrap')) return;
    const code = pre.querySelector('code');
    if (!code) return;
    const langMatch = code.className.match(/language-([\w-]+)/);
    const lang = langMatch ? langMatch[1].toLowerCase() : '';
    if (lang === 'mermaid') {
      const div = document.createElement('div');
      div.className = 'mermaid';
      div.textContent = code.textContent;
      pre.replaceWith(div);
      return;
    }
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    const head = document.createElement('div');
    head.className = 'code-head';
    const label = document.createElement('span');
    label.textContent = lang || 'code';
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'copy-code';
    btn.textContent = 'Copy';
    btn.onclick = async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        btn.textContent = 'Copied!';
        setTimeout(() => { btn.textContent = 'Copy'; }, 1600);
      } catch {}
    };
    head.append(label, btn);
    pre.replaceWith(wrap);
    wrap.append(head, pre);
    if (typeof hljs !== 'undefined') hljs.highlightElement(code);
  });
  if (typeof renderMathInElement === 'function') {
    root.querySelectorAll('.md-body').forEach(body => {
      renderMathInElement(body, {
        delimiters: [
          { left: '$$', right: '$$', display: true },
          { left: '\\[', right: '\\]', display: true },
          { left: '\\(', right: '\\)', display: false },
          { left: '$', right: '$', display: false }
        ],
        throwOnError: false
      });
    });
  }
  if (typeof mermaid !== 'undefined') {
    const nodes = root.querySelectorAll('.mermaid:not([data-processed])');
    if (nodes.length) {
      mermaid.run({ nodes }).catch(() => {});
    }
  }
}
const card = (symbol, title, desc, attrs) => '<button class="card" '+attrs+'><span class="tile">'+icon(symbol)+'</span><span><strong>'+clean(title)+'</strong><small>'+clean(desc)+'</small></span><span class="arrow">'+icon('arrow')+'</span></button>';
const action = index => {
  const [title, desc, symbol] = actions[index];
  return card(symbol, title, desc, 'data-action="'+index+'"');
};
function render() {
  el('title').textContent = sections[view][0];
  el('nav').innerHTML = Object.entries(sections).map(([key,[label,symbol]]) =>
    '<button class="nav-item '+(view===key?'selected':'')+'" data-view="'+key+'" '+(view===key?'aria-current="page"':'')+'>'+icon(symbol)+label+'</button>'
  ).join('');
  el('history').innerHTML = sessions.slice(0,12).map(session =>
    '<button class="history-item '+(view==='chat'&&active===session.id?'selected':'')+'" data-session="'+session.id+'">'+icon('chat')+'<span>'+clean(session.title)+'</span></button>'
  ).join('') || '<div class="empty-history">Your sessions will appear here.</div>';
  el('compose-wrap').hidden = view !== 'chat';
  const session = sessions.find(item => item.id === active);
  const content = el('content');
  if (view === 'chat' && !session) {
    content.innerHTML = '<section class="welcome"><div class="hero-mark">'+icon('spark')+'</div><h1>What will you <span>learn</span> today?</h1><p>Explore a topic, practice what you know, or build a plan for what’s next.</p><div class="card-grid">'+actions.map((_, index) => action(index)).join('')+'</div></section>';
  } else if (view === 'chat') {
    content.innerHTML = '<div class="messages" role="log">'+session.messages.map(message =>
      message.role === 'mine'
        ? '<div class="bubble mine"><strong>You</strong>'+clean(message.text)+'</div>'
        : '<div class="bubble agent"><strong>ZENO AI</strong><div class="md-body">'+renderMarkdown(message.text)+'</div></div>'
    ).join('')+'</div>';
    enhanceMarkdown(content);
    content.scrollTop = content.scrollHeight;
  } else {
    const intro = {
      library:'Revisit sessions and notes saved in this browser.',
      practice:'Use active recall to see what you remember.',
      planner:'Break your study goal into a session you can finish.',
      progress:'See how you’ve used your learning workspace.'
    };
    let body = '';
    if (view === 'library') {
      body = '<div class="result-list">'+(sessions.map(session => card('chat',session.title,session.mode,'data-session="'+session.id+'"')).join('') || '<p>Your study sessions will show up here after you send a message.</p>')+'</div>';
    } else if (view === 'practice' || view === 'planner') {
      body = '<div class="card-grid">'+action(view === 'practice' ? 1 : 2)+'</div>';
    } else {
      const count = sessions.reduce((sum, item) => sum + item.messages.filter(message => message.role === 'mine').length, 0);
      body = '<div class="card-grid"><div class="card"><span class="tile">'+icon('chat')+'</span><div><strong class="meter">'+sessions.length+'</strong><small>Study sessions</small></div></div><div class="card"><span class="tile">'+icon('chart')+'</span><div><strong class="meter">'+count+'</strong><small>Messages sent</small></div></div></div>';
    }
    content.innerHTML = '<section class="page"><h1>'+sections[view][0]+'</h1><p>'+intro[view]+'</p>'+body+'</section>';
  }
}
function resetComposer() {
  prompt.value = '';
  mode.selectedIndex = 0;
  setAttachment(null);
  resizePrompt();
}
function newSession() {
  active = null;
  view = 'chat';
  resetComposer();
  render();
  prompt.focus();
}
function applyAction(index) {
  const [, , , selectedMode, draft] = actions[index];
  view = 'chat';
  render();
  mode.value = selectedMode;
  prompt.value = draft;
  resizePrompt();
  prompt.focus();
  const brackets = draft.indexOf('[');
  if (brackets >= 0) prompt.setSelectionRange(brackets, draft.indexOf(']', brackets) + 1);
}
const mobile = matchMedia('(max-width: 760px)');
if (mobile.matches) document.body.classList.add('collapsed');
function closeMobile() {
  if (mobile.matches) document.body.classList.add('collapsed');
}
document.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  const data = button.dataset;
  if (data.view) {
    view = data.view;
    closeMobile();
    render();
  }
  if (data.session) {
    if (active !== data.session) resetComposer();
    const session = sessions.find(item => item.id === data.session);
    if (!session) return;
    active = session.id;
    mode.value = session.mode || 'Tutor mode';
    view = 'chat';
    closeMobile();
    render();
    if (!session.loaded) {
      fetch('/api/conversations/' + encodeURIComponent(session.id))
        .then(r => r.ok ? r.json() : null)
        .then(conv => {
          if (!conv) return;
          session.messages = (conv.messages || []).map(m => ({
            role: m.role === 'user' ? 'mine' : 'agent',
            text: m.content
          }));
          session.loaded = true;
          render();
        })
        .catch(() => {});
    }
  }
  if (data.action !== undefined) applyAction(Number(data.action));
});
el('new').onclick = () => { closeMobile(); newSession(); };
el('menu').onclick = () => document.body.classList.toggle('collapsed');
document.addEventListener('keydown', event => {
  if (event.key === '+' && !event.target.closest('textarea,input,select,[contenteditable]')) {
    event.preventDefault();
    closeMobile();
    newSession();
  }
});
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  el('theme').innerHTML = icon(theme === 'dark' ? 'moon' : 'sun');
  const darkCss = el('hljs-dark');
  const lightCss = el('hljs-light');
  if (darkCss && lightCss) {
    darkCss.disabled = theme !== 'dark';
    lightCss.disabled = theme === 'dark';
  }
  if (typeof mermaid !== 'undefined') {
    mermaid.initialize({ startOnLoad: false, theme: theme === 'dark' ? 'dark' : 'default' });
  }
  save('ZENO AI-theme', theme);
  drawWaves();
}
el('theme').onclick = () => setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
function setAttachment(value) {
  fileRequest++;
  attachment = value;
  const chip = el('file-chip');
  chip.hidden = !value;
  chip.replaceChildren();
  if (!value) return;
  chip.append(value.name+' ');
  const remove = document.createElement('button');
  remove.type = 'button';
  remove.textContent = '×';
  remove.setAttribute('aria-label','Remove attachment');
  remove.onclick = () => setAttachment(null);
  chip.append(remove);
}
el('attach').onclick = () => el('file').click();
el('file').onchange = async event => {
  const file = event.target.files[0];
  event.target.value = '';
  if (!file) return;
  const request = ++fileRequest;
  try {
    const text = await file.slice(0,50000).text();
    if (request === fileRequest) setAttachment({name:file.name,text});
  } catch {
    if (request === fileRequest) {
      const chip = el('file-chip');
      chip.hidden = false;
      chip.textContent = 'Could not read this file.';
    }
  }
};
function resizePrompt() {
  prompt.style.height = 'auto';
  if (prompt.value) prompt.style.height = Math.min(prompt.scrollHeight,115)+'px';
}
prompt.addEventListener('input', resizePrompt);
prompt.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    el('composer').requestSubmit();
  }
});
function demoReply(message, selectedMode, notes) {
  const topic = message.replace(/^(explain|quiz me on|help me plan a study session for)\s+/i,'').replace(/ with a simple example\.?$/i,'').replace(/[?.!]+$/,'').trim() || 'your topic';
  if (selectedMode === 'Summarize notes') {
    const source = (notes || message).trim();
    if (!source) return 'Paste or attach the notes you want to review.';
    const excerpts = source.split(/\n+|(?<=[.!?])\s+/).map(line => line.trim()).filter(Boolean).slice(0,5);
    return 'Key excerpts from your notes\n\n'+excerpts.map(line => '• '+line.slice(0,350)).join('\n')+'\n\nRecall check: close the notes and try to explain the main idea in one sentence.';
  }
  if (selectedMode === 'Quiz mode') return 'Quick recall practice for '+topic+'\n\n1. How would you define the main idea in one sentence?\n2. Can you give an example and explain why it fits?\n3. What’s one common mistake, and how would you avoid it?\n\nTry answering from memory, then check your notes.';
  if (selectedMode === 'Study plan') return 'A 25-minute study session for '+topic+'\n\n• 5 min — Write down what you know and pick one question.\n• 10 min — Study an example and explain each step.\n• 7 min — Do one practice task from memory.\n• 3 min — Check your work and choose what to review next.';
  if (/photosynthesis/i.test(topic)) return 'Photosynthesis is how plants use light energy to make sugar from water and carbon dioxide. Oxygen is released along the way.\n\nPicture a leaf as a tiny kitchen: sunlight powers it, water and carbon dioxide are the ingredients, and sugar is what it makes.\n\nQuick check: which ingredient comes from the air?';
  if (/fraction/i.test(topic)) return 'A fraction describes parts of a whole. In 3/4, the bottom number tells you the whole is split into four equal parts. The top number tells you that you have three of those parts.\n\nThink of a pizza cut into four equal slices. If you take three, you took 3/4 of the pizza.\n\nQuick check: what fraction is left?';
  return 'Let’s work through '+topic+'.\n\nStart by writing what you already know in one sentence. Then find one concrete example and identify the first step you can explain and the first step that feels unclear.\n\nDemo topics with worked explanations include fractions and photosynthesis.';
}
el('composer').onsubmit = async event => {
  event.preventDefault();
  const message = prompt.value.trim();
  if (!message && !attachment) return;
  if (message.includes('[topic]')) {
    const start = prompt.value.indexOf('[topic]');
    prompt.focus();
    prompt.setSelectionRange(start,start+7);
    return;
  }
  const attached = attachment;
  const selectedMode = mode.value;
  const fullMessage = attached
    ? (message ? message + '\n\n' : '') + '[Attached: ' + attached.name + ']\n' + attached.text
    : message;

  let session = sessions.find(item => item.id === active);
  const isLocalOnly = !session || session.localOnly;
  if (!session) {
    session = {id:'local-'+Date.now().toString(36),title:(message || attached.name).slice(0,62),mode:selectedMode,messages:[],loaded:true,localOnly:true};
    active = session.id;
  }
  session.mode = selectedMode;
  const agentMsg = {role:'agent',text:'Thinking…'};
  session.messages.push(
    {role:'mine',text:[message,attached && 'Attached: '+attached.name].filter(Boolean).join('\n')},
    agentMsg
  );
  sessions = [session,...sessions.filter(item => item.id !== session.id)];
  prompt.value = '';
  setAttachment(null);
  resizePrompt();
  render();
  el('send').disabled = true;

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        conversation_id: isLocalOnly ? null : session.id,
        message: fullMessage || 'Summarize these notes.',
        mode: modeMap[selectedMode] || 'auto',
        effort: 'balanced',
        depth_level: 'student'
      })
    });
    if (res.ok) {
      const data = await res.json();
      if (data.conversation_id) {
        session.id = data.conversation_id;
        session.localOnly = false;
        session.loaded = true;
        active = data.conversation_id;
      }
      agentMsg.text = data.reply;
    } else {
      agentMsg.text = demoReply(message, selectedMode, attached?.text);
    }
  } catch {
    agentMsg.text = demoReply(message, selectedMode, attached?.text);
  } finally {
    el('send').disabled = false;
    save('ZENO AI-sessions', sessions);
    render();
    prompt.focus();
  }
};

async function initBackend() {
  const statusEl = el('status');
  try {
    const h = await fetch('/api/health');
    if (h.ok) {
      const info = await h.json();
      if (statusEl) {
        statusEl.innerHTML = '<b></b> ' + (info.ollama_connected && info.model_available ? 'Local AI' : 'Demo mode');
      }
    }
  } catch {
    if (statusEl) statusEl.innerHTML = '<b></b> Demo mode';
  }
  try {
    const c = await fetch('/api/conversations');
    if (c.ok) {
      const list = await c.json();
      if (Array.isArray(list) && list.length > 0) {
        const remote = list.map(item => ({
          id: item.id,
          title: item.title || 'Untitled session',
          mode: 'Tutor mode',
          messages: [],
          loaded: false,
          localOnly: false
        }));
        const remoteIds = new Set(remote.map(r => r.id));
        sessions = [...remote, ...sessions.filter(s => s.localOnly && !remoteIds.has(s.id))];
        render();
      }
    }
  } catch {}
}
initBackend();
const stage = el('stage');
const canvas = el('waves');
const ctx = canvas.getContext('2d');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const cursor = {x: 0, y: 0, targetX: 0, targetY: 0, strength: 0, inside: false};
let frame = null;
let previousTime = null;
let time = 0;
let width = 0;
let height = 0;

function drawWaves() {
  if (!ctx || !width || !height) return;
  const dark = document.documentElement.dataset.theme === 'dark';
  const gradient = ctx.createLinearGradient(0, 0, width, 0);
  gradient.addColorStop(0, dark ? '#ffda4245' : '#dbad3360');
  gradient.addColorStop(.45, dark ? '#ffda4230' : '#dbad333d');
  gradient.addColorStop(1, dark ? '#ffda4266' : '#dbad3385');
  const radius = Math.min(215, width * .4);
  const glow = ctx.createLinearGradient(cursor.x - radius, 0, cursor.x + radius, 0);
  glow.addColorStop(0, '#ffd23600');
  glow.addColorStop(.5, dark ? '#ffe270' : '#e9b817');
  glow.addColorStop(1, '#ffd23600');
  ctx.clearRect(0, 0, width, height);

  for (let row = -90; row < height + 95; row += 30) {
    const phase = row / 215;
    const lift = 45 * Math.exp(-Math.pow((row - height * .49) / (height * .42), 2));
    const proximity = Math.exp(-Math.pow((row - cursor.y) / 110, 2));
    ctx.beginPath();
    for (let x = 0; x < width + 7; x += 7) {
      const wave = 15 * Math.sin(x / 117 + phase - time * .72)
        + 9 * Math.sin(x / 63 - phase * .65 + time * .9)
        - lift * Math.exp(-Math.pow((x - width * .72) / (width * .28), 2));
      const dx = x - cursor.x;
      const dy = row + wave - cursor.y;
      const distance = Math.hypot(dx, dy * 1.2);
      const envelope = Math.exp(-Math.pow(distance / radius, 2)) * cursor.strength;
      const ripple = envelope * (-41 * Math.exp(-Math.pow(dx / 92, 2))
        + 17 * Math.cos(distance / 24 - time * 5));
      const y = row + wave + ripple;
      if (x === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = gradient;
    ctx.lineWidth = 1.25;
    ctx.stroke();
    if (cursor.strength * proximity > .02) {
      ctx.save();
      ctx.globalAlpha = cursor.strength * proximity * .78;
      ctx.strokeStyle = glow;
      ctx.lineWidth = 2.4;
      ctx.shadowColor = '#ffc62a';
      ctx.shadowBlur = 11;
      ctx.stroke();
      ctx.restore();
    }
  }
}

function animateWaves(now) {
  frame = null;
  if (document.hidden || reducedMotion.matches) return;
  const elapsed = previousTime === null ? 0 : Math.min((now - previousTime) / 1000, .05);
  previousTime = now;
  time += elapsed;
  const follow = 1 - Math.exp(-elapsed * 12);
  cursor.x += (cursor.targetX - cursor.x) * follow;
  cursor.y += (cursor.targetY - cursor.y) * follow;
  cursor.strength += (Number(cursor.inside) - cursor.strength) * follow;
  drawWaves();
  frame = requestAnimationFrame(animateWaves);
}

function syncWaveMotion() {
  if (frame !== null) cancelAnimationFrame(frame);
  frame = null;
  previousTime = null;
  if (reducedMotion.matches) {
    cursor.strength = 0;
    time = 0;
    drawWaves();
  } else if (!document.hidden) {
    frame = requestAnimationFrame(animateWaves);
  }
}

function resizeWaves() {
  width = canvas.clientWidth;
  height = canvas.clientHeight;
  const scale = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  ctx?.setTransform(scale, 0, 0, scale, 0, 0);
  drawWaves();
}

stage.addEventListener('pointermove', event => {
  if (event.pointerType === 'touch' || reducedMotion.matches) return;
  const bounds = stage.getBoundingClientRect();
  cursor.targetX = event.clientX - bounds.left;
  cursor.targetY = event.clientY - bounds.top;
  if (!cursor.inside && cursor.strength < .02) {
    cursor.x = cursor.targetX;
    cursor.y = cursor.targetY;
  }
  cursor.inside = true;
}, {passive: true});
stage.addEventListener('pointerleave', () => { cursor.inside = false; });
document.addEventListener('visibilitychange', syncWaveMotion);
reducedMotion.addEventListener('change', syncWaveMotion);
document.querySelectorAll('[data-icon]').forEach(item => {item.innerHTML = icon(item.dataset.icon);});
new ResizeObserver(resizeWaves).observe(stage);
resizeWaves();
syncWaveMotion();
setTheme(load('ZENO AI-theme','light'));
render();
