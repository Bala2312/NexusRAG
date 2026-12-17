"""Visual layer for the Streamlit app: global CSS theme and the interactive 3D hero.

Palette: Jet Black #0A0A0A, Cerulean Blue #007BA7, Neon Rose #FF2D95.
Purely presentational; no RAG logic lives here.
"""
import streamlit as st

JET_BLACK = "#0A0A0A"
CERULEAN = "#007BA7"
NEON_ROSE = "#FF2D95"

_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Space+Grotesk:wght@400;500;600&display=swap');

:root {{
  --jet: {JET_BLACK};
  --cerulean: {CERULEAN};
  --rose: {NEON_ROSE};
  --cerulean-soft: rgba(0, 123, 167, 0.35);
  --rose-soft: rgba(255, 45, 149, 0.35);
  --glass: rgba(255, 255, 255, 0.035);
}}

html, body, [class*="css"], .stMarkdown, .stChatMessage, button, input, textarea {{
  font-family: 'Space Grotesk', sans-serif !important;
}}

/* App background: jet black with slow-moving cerulean / rose glows */
.stApp {{
  background:
    radial-gradient(900px 500px at 8% -10%, rgba(0,123,167,0.22), transparent 60%),
    radial-gradient(800px 500px at 100% 110%, rgba(255,45,149,0.18), transparent 60%),
    var(--jet);
  background-attachment: fixed;
}}
.stApp::before {{
  content: "";
  position: fixed; inset: 0;
  background-image:
    linear-gradient(rgba(0,123,167,0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(0,123,167,0.06) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(ellipse at center, black 30%, transparent 80%);
  pointer-events: none;
  z-index: 0;
}}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.5rem; max-width: 1100px; }}

/* Sidebar */
section[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, #0d1217 0%, var(--jet) 100%);
  border-right: 1px solid var(--cerulean-soft);
  box-shadow: 4px 0 30px rgba(0,123,167,0.12);
}}
section[data-testid="stSidebar"] h2 {{
  font-family: 'Orbitron', sans-serif !important;
  letter-spacing: 0.12em;
  font-size: 1.05rem;
  text-transform: uppercase;
  background: linear-gradient(90deg, var(--cerulean), var(--rose));
  -webkit-background-clip: text; background-clip: text; color: transparent;
}}
[data-testid="stFileUploaderDropzone"] {{
  background: var(--glass);
  border: 1.5px dashed var(--cerulean) !important;
  border-radius: 16px;
  transition: all .25s ease;
}}
[data-testid="stFileUploaderDropzone"]:hover {{
  border-color: var(--rose) !important;
  box-shadow: 0 0 24px var(--rose-soft);
}}

/* Buttons */
.stButton > button {{
  background: linear-gradient(90deg, var(--cerulean), var(--rose));
  color: white; border: none; border-radius: 12px;
  font-weight: 600; letter-spacing: .04em;
  box-shadow: 0 6px 24px rgba(255,45,149,0.25);
  transition: transform .15s ease, box-shadow .2s ease;
}}
.stButton > button:hover {{
  transform: translateY(-2px) scale(1.01);
  box-shadow: 0 10px 32px rgba(255,45,149,0.45);
  color: white;
}}

/* Chat messages as 3D glass cards */
[data-testid="stChatMessage"] {{
  background: var(--glass);
  border: 1px solid rgba(0,123,167,0.30);
  border-radius: 18px;
  padding: 1rem 1.1rem;
  margin-bottom: .9rem;
  backdrop-filter: blur(10px);
  box-shadow: 0 10px 30px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.05);
  transform: perspective(900px) rotateX(0deg);
  transition: transform .25s ease, box-shadow .25s ease, border-color .25s ease;
  animation: rise .45s ease both;
}}
[data-testid="stChatMessage"]:hover {{
  transform: perspective(900px) rotateX(2deg) translateY(-2px);
  border-color: var(--cerulean);
  box-shadow: 0 16px 40px rgba(0,123,167,0.25);
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
  border-color: rgba(255,45,149,0.35);
  background: linear-gradient(135deg, rgba(255,45,149,0.08), rgba(255,255,255,0.02));
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]):hover {{
  border-color: var(--rose);
  box-shadow: 0 16px 40px rgba(255,45,149,0.22);
}}
[data-testid="stChatMessageAvatarAssistant"] {{
  background: linear-gradient(135deg, var(--cerulean), #00a6d6) !important;
  box-shadow: 0 0 16px var(--cerulean-soft);
}}
[data-testid="stChatMessageAvatarUser"] {{
  background: linear-gradient(135deg, var(--rose), #ff6fb7) !important;
  box-shadow: 0 0 16px var(--rose-soft);
}}
@keyframes rise {{
  from {{ opacity: 0; transform: translateY(10px); }}
  to   {{ opacity: 1; transform: translateY(0); }}
}}

/* Chat input with neon glow */
[data-testid="stChatInput"] {{
  border-radius: 16px !important;
  border: 1px solid var(--cerulean) !important;
  background: rgba(10,10,10,0.85) !important;
  box-shadow: 0 0 0 1px rgba(0,123,167,0.2), 0 0 28px rgba(0,123,167,0.25);
}}
[data-testid="stChatInput"]:focus-within {{
  border-color: var(--rose) !important;
  box-shadow: 0 0 0 1px rgba(255,45,149,0.3), 0 0 34px rgba(255,45,149,0.35);
}}
[data-testid="stChatInput"] button {{
  background: linear-gradient(135deg, var(--cerulean), var(--rose)) !important;
  border-radius: 10px !important;
}}
[data-testid="stBottom"] > div {{ background: transparent; }}

/* Source citations */
[data-testid="stExpander"] details {{
  border: 1px solid rgba(255,45,149,0.3);
  border-radius: 14px;
  background: rgba(255,45,149,0.04);
}}
[data-testid="stExpander"] summary {{ color: var(--rose); font-weight: 600; }}
[data-testid="stExpander"] a {{ color: #4fc3ef; }}

/* Section label above the chat */
.nx-label {{
  display: flex; align-items: center; gap: .6rem;
  margin: .6rem 0 1rem;
  font-family: 'Orbitron', sans-serif; font-size: .72rem;
  letter-spacing: .3em; color: #8fb9c9; text-transform: uppercase;
}}
.nx-label::after {{
  content: ""; flex: 1; height: 1px;
  background: linear-gradient(90deg, var(--cerulean), var(--rose), transparent);
}}
</style>
"""

# Self-contained 3D scene (no external libraries): a rotating "neural globe" of
# nodes and synapses that tilts toward the cursor and can be dragged to spin.
_HERO = """
<!DOCTYPE html>
<html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Space+Grotesk:wght@400;500&display=swap" rel="stylesheet">
<style>
  html,body{margin:0;height:100%;background:transparent;overflow:hidden;font-family:'Space Grotesk',sans-serif;}
  .hero{position:relative;height:calc(100% - 6px);margin-top:2px;border-radius:24px;overflow:hidden;
    background:radial-gradient(600px 300px at 75% 50%,rgba(255,45,149,.18),transparent 70%),
               radial-gradient(500px 300px at 20% 30%,rgba(0,123,167,.20),transparent 70%),#0A0A0A;
    border:1px solid rgba(0,123,167,.35);
    box-shadow:0 20px 60px rgba(0,0,0,.6), inset 0 0 80px rgba(0,123,167,.08);}
  .nav{position:absolute;top:0;left:0;right:0;display:flex;justify-content:space-between;align-items:center;
    padding:14px 26px;border-bottom:1px solid rgba(255,255,255,.08);font-size:10px;letter-spacing:.25em;color:#9bb4bf;z-index:2}
  .nav b{color:#fff;letter-spacing:.3em}
  .nav span{margin-left:22px}
  .copy{position:absolute;left:38px;top:50%;transform:translateY(-42%);z-index:2;pointer-events:none}
  .kicker{font-size:10px;letter-spacing:.35em;color:#9bb4bf;margin-bottom:10px}
  h1{font-family:'Orbitron',sans-serif;font-weight:800;margin:0;line-height:.95;font-size:clamp(34px,6.2vw,68px);letter-spacing:.02em}
  .l1{background:linear-gradient(90deg,#007BA7,#3cc6f0);-webkit-background-clip:text;background-clip:text;color:transparent;
      filter:drop-shadow(0 0 18px rgba(0,123,167,.55))}
  .l2{background:linear-gradient(90deg,#FF2D95,#ff7ac0);-webkit-background-clip:text;background-clip:text;color:transparent;
      filter:drop-shadow(0 0 18px rgba(255,45,149,.55))}
  .tag{margin-top:14px;font-size:11px;letter-spacing:.3em;color:#cfe3ea}
  .tag em{font-style:normal;color:#FF2D95}
  .chips{margin-top:18px;display:flex;gap:8px;flex-wrap:wrap}
  .chip{font-size:10px;letter-spacing:.12em;padding:6px 11px;border-radius:999px;color:#dff3fa;
        border:1px solid rgba(0,123,167,.6);background:rgba(0,123,167,.12)}
  .chip.r{border-color:rgba(255,45,149,.6);background:rgba(255,45,149,.10)}
  canvas{position:absolute;inset:0;width:100%;height:100%;cursor:grab}
  canvas:active{cursor:grabbing}
  .hint{position:absolute;right:22px;bottom:14px;font-size:9px;letter-spacing:.3em;color:#6f8a95;z-index:2}
</style></head>
<body>
<div class="hero">
  <div class="nav"><b>NEXUS&middot;RAG</b><div><span>HYBRID</span><span>RETRIEVAL</span><span>LIVE WEB</span></div></div>
  <canvas id="c"></canvas>
  <div class="copy">
    <div class="kicker">A CONVERSATIONAL</div>
    <h1><div class="l1">NEXUS</div><div class="l2">RAG</div></h1>
    <div class="tag">WHERE DOCUMENTS MEET <em>THE LIVE WEB</em></div>
    <div class="chips"><span class="chip">TYPESENSE VECTORS</span><span class="chip r">TAVILY WEB SEARCH</span><span class="chip">GROQ LLM</span></div>
  </div>
  <div class="hint">DRAG TO ROTATE</div>
</div>
<script>
(function(){
  const cv=document.getElementById('c'),ctx=cv.getContext('2d');
  let W,H,DPR=Math.min(window.devicePixelRatio||1,2);
  function size(){W=cv.clientWidth;H=cv.clientHeight;cv.width=W*DPR;cv.height=H*DPR;ctx.setTransform(DPR,0,0,DPR,0,0);}
  size();window.addEventListener('resize',size);

  // Fibonacci sphere of nodes
  const N=260,pts=[];
  for(let i=0;i<N;i++){const y=1-(i/(N-1))*2,r=Math.sqrt(1-y*y),t=i*2.399963;
    pts.push({x:Math.cos(t)*r,y:y,z:Math.sin(t)*r,p:Math.random()*6.28});}
  // Precompute synapses between near neighbours
  const links=[];
  for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){const a=pts[i],b=pts[j];
    const d=(a.x-b.x)**2+(a.y-b.y)**2+(a.z-b.z)**2; if(d<0.045)links.push([i,j]);}
  // Orbiting data packets on two tilted rings
  const rings=[{tilt:1.1,speed:.9,n:3,col:[0,123,167]},{tilt:-0.6,speed:-.6,n:3,col:[255,45,149]}];

  let rx=-0.25,ry=0,vx=0,vy=0.004,tx=0,ty=0,drag=false,lx=0,ly=0;
  cv.addEventListener('pointerdown',e=>{drag=true;lx=e.clientX;ly=e.clientY;cv.setPointerCapture(e.pointerId);});
  cv.addEventListener('pointerup',()=>drag=false);
  cv.addEventListener('pointermove',e=>{
    const r=cv.getBoundingClientRect();tx=((e.clientX-r.left)/W-.5);ty=((e.clientY-r.top)/H-.5);
    if(drag){vy=(e.clientX-lx)*0.0009;vx=(e.clientY-ly)*0.0009;lx=e.clientX;ly=e.clientY;}
  });
  cv.addEventListener('pointerleave',()=>{tx=0;ty=0;});

  function lerp(a,b,t){return a+(b-a)*t}
  function col(z){ // depth-mixed cerulean -> rose
    const t=(z+1)/2; return [lerp(0,255,t)|0,lerp(123,45,t)|0,lerp(167,149,t)|0];}

  let time=0;
  function frame(){
    time+=0.016;
    ry+=vy; rx+=vx; vx*=0.95; vy=lerp(vy,0.004,0.02);
    const cx=W*0.68+tx*30, cy=H*0.54+ty*20, R=Math.min(W,H)*0.36*(1+Math.sin(time*1.2)*0.015);
    const ax=rx+ty*0.5, ay=ry+tx*0.8, sx=Math.sin(ax),cxr=Math.cos(ax),sy=Math.sin(ay),cy_=Math.cos(ay);
    ctx.clearRect(0,0,W,H);

    // glow core
    const g=ctx.createRadialGradient(cx,cy,0,cx,cy,R*1.3);
    g.addColorStop(0,'rgba(255,45,149,0.22)');g.addColorStop(0.5,'rgba(0,123,167,0.10)');g.addColorStop(1,'rgba(0,0,0,0)');
    ctx.fillStyle=g;ctx.beginPath();ctx.arc(cx,cy,R*1.3,0,6.283);ctx.fill();

    const P=pts.map(p=>{let x=p.x*cy_-p.z*sy, z=p.x*sy+p.z*cy_; let y=p.y*cxr-z*sx; z=p.y*sx+z*cxr;
      const s=2.4/(2.4+z); return {X:cx+x*R*s,Y:cy+y*R*s,z:z,s:s,p:p.p};});

    ctx.lineWidth=0.7;
    for(const [i,j] of links){const a=P[i],b=P[j],z=(a.z+b.z)/2,c=col(-z),al=0.08+0.32*((1-z)/2);
      ctx.strokeStyle=`rgba(${c[0]},${c[1]},${c[2]},${al})`;ctx.beginPath();ctx.moveTo(a.X,a.Y);ctx.lineTo(b.X,b.Y);ctx.stroke();}

    P.sort((a,b)=>b.z-a.z);
    for(const q of P){const c=col(-q.z),pulse=0.6+0.4*Math.sin(time*2+q.p),r=(1.1+1.6*q.s)*pulse,al=0.35+0.65*((1-q.z)/2);
      ctx.fillStyle=`rgba(${c[0]},${c[1]},${c[2]},${al})`;ctx.shadowColor=`rgb(${c[0]},${c[1]},${c[2]})`;ctx.shadowBlur=8*q.s;
      ctx.beginPath();ctx.arc(q.X,q.Y,r,0,6.283);ctx.fill();}
    ctx.shadowBlur=0;

    // rings + packets
    for(const rg of rings){
      ctx.strokeStyle=`rgba(${rg.col[0]},${rg.col[1]},${rg.col[2]},0.35)`;ctx.lineWidth=1;
      ctx.beginPath();ctx.ellipse(cx,cy,R*1.35,R*1.35*Math.abs(Math.sin(rg.tilt+ax*0.5))*0.45+4,rg.tilt*0.4+ay*0.1,0,6.283);ctx.stroke();
      for(let k=0;k<rg.n;k++){const a=time*rg.speed+k*2.094,rot=rg.tilt*0.4+ay*0.1,
        ex=Math.cos(a)*R*1.35, ey=Math.sin(a)*(R*1.35*Math.abs(Math.sin(rg.tilt+ax*0.5))*0.45+4);
        const X=cx+ex*Math.cos(rot)-ey*Math.sin(rot),Y=cy+ex*Math.sin(rot)+ey*Math.cos(rot);
        ctx.fillStyle=`rgb(${rg.col[0]},${rg.col[1]},${rg.col[2]})`;ctx.shadowColor=ctx.fillStyle;ctx.shadowBlur=16;
        ctx.beginPath();ctx.arc(X,Y,3.2,0,6.283);ctx.fill();}
      ctx.shadowBlur=0;
    }
    requestAnimationFrame(frame);
  }
  frame();
})();
</script>
</body></html>
"""


def inject_theme() -> None:
    """Apply the global neon / glass CSS theme."""
    st.markdown(_CSS, unsafe_allow_html=True)


def render_hero(height: int = 380) -> None:
    """Render the interactive 3D hero banner."""
    st.iframe(_HERO, height=height)


def section_label(text: str) -> None:
    st.markdown(f'<div class="nx-label">{text}</div>', unsafe_allow_html=True)
