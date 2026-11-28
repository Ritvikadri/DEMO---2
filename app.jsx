const {useState,useEffect,useRef,useMemo}=React;
const SAMPLE="Welcome to TextTone. Paste any text, pick a voice, and press play. Try changing the speed or pitch while it reads. You can also ask the AI tab to summarize, simplify, or translate your text before it speaks.";
const PRESETS={Natural:[1,1],"Slow reading":[.75,1],"Fast skim":[1.6,1],Deep:[.9,.6],Bright:[1.1,1.5]};
const OAI_VOICES=["alloy","ash","coral","echo","fable","nova","onyx","sage","shimmer"];
const AI_TASKS={Summarize:"Summarize the following text in a few clear sentences.",Simplify:"Rewrite the following text in simple, easy-to-understand language.","Fix grammar":"Fix grammar, spelling and punctuation. Keep the meaning and tone.",Conversational:"Rewrite the following text so it sounds natural when spoken aloud.","Prep for speech":"Rewrite the following text for text-to-speech: expand abbreviations, write numbers and symbols as words, remove markdown and URLs."};
const ls=(k,d)=>{try{const v=localStorage.getItem(k);return v?JSON.parse(v):d}catch{return d}};
const save=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}};

function splitSentences(t){const out=[];const re=/[^.!?\n]+[.!?]*\s*/g;let m;while((m=re.exec(t))){if(m[0].trim())out.push({start:m.index,text:m[0]})}return out}

async function askAI(prompt,{key,model}){
  const r=await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(key)}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({contents:[{parts:[{text:prompt}]}]})});
  const j=await r.json();if(j.error)throw new Error(j.error.message);
  return j.candidates?.[0]?.content?.parts?.map(p=>p.text).join("")||"";
}

let ENERGY=0;
const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v));
function useFX(){
  useEffect(()=>{
    const root=document.documentElement,$=q=>document.querySelector(q),ring=$(".cursor"),field=$(".field"),fx=field.getContext("2d"),vc=$(".viz").getContext("2d");
    const story=$(".story"),hs=$(".hs"),track=$(".htrack"),mani=$(".mani"),words=[...document.querySelectorAll(".mw")],cards=[...document.querySelectorAll(".scard")],letters=[...document.querySelectorAll(".ltr")];
    const reduce=matchMedia("(prefers-reduced-motion:reduce)").matches;
    let tx=innerWidth/2,ty=innerHeight/3,cx=tx,cy=ty,raf,W,H,P=[],t=0,lastY=scrollY,vel=0;
    const rs=()=>{W=field.width=innerWidth;H=field.height=innerHeight;P=Array.from({length:Math.min(90,Math.floor(W*H/16000))},()=>({x:Math.random()*W,y:Math.random()*H,vx:(Math.random()-.5)*.4,vy:(Math.random()-.5)*.4}))};
    const layout=()=>{rs();if(hs&&track)hs.style.height=(track.scrollWidth-innerWidth+innerHeight)+"px"};
    const mm=e=>{tx=e.clientX;ty=e.clientY;
      root.style.setProperty("--mx",tx+"px");root.style.setProperty("--my",ty+"px");
      root.style.setProperty("--px",(tx/innerWidth-.5)*2);root.style.setProperty("--py",(ty/innerHeight-.5)*2);
      const el=e.target.closest?e.target:null,c=el&&el.closest(".card");
      if(c){const r=c.getBoundingClientRect();c.style.setProperty("--x",e.clientX-r.left+"px");c.style.setProperty("--y",e.clientY-r.top+"px")}
      const tl=el&&el.closest(".tilt");
      if(tl){const r=tl.getBoundingClientRect();tl.style.setProperty("--ry",((e.clientX-r.left)/r.width-.5)*12+"deg");tl.style.setProperty("--rx",-((e.clientY-r.top)/r.height-.5)*12+"deg")}
      document.querySelectorAll(".mag").forEach(d=>{const r=d.getBoundingClientRect();if(r.bottom<0||r.top>innerHeight)return;const dx=e.clientX-(r.left+r.width/2),dy=e.clientY-(r.top+r.height/2);d.style.transform=Math.hypot(dx,dy)<110+r.width/2?`translate(${dx*.25}px,${dy*.25}px)`:""});
      ring&&ring.classList.toggle("hot",!!(el&&el.closest("button,a,select,input,textarea,.ltr")))};
    const out=e=>{const tl=e.target.closest&&e.target.closest(".tilt");if(tl){tl.style.setProperty("--rx","0deg");tl.style.setProperty("--ry","0deg")}};
    const click=e=>{ENERGY=1;const r=document.createElement("i");r.className="rip";r.style.left=e.clientX+"px";r.style.top=e.clientY+"px";document.body.appendChild(r);setTimeout(()=>r.remove(),900)};
    const loop=()=>{
      t++;ENERGY*=.94;
      const v=scrollY-lastY;lastY=scrollY;vel+=(v-vel)*.12;root.style.setProperty("--vel",vel.toFixed(2));
      const sp=document.body.dataset.speaking==="true",b=Math.max(ENERGY,sp?.22:0),rgb=root.dataset.theme==="light"?"11,143,131":"61,224,207";
      cx+=(tx-cx)*.18;cy+=(ty-cy)*.18;if(ring)ring.style.transform=`translate(${cx}px,${cy}px)`;
      fx.clearRect(0,0,W,H);
      for(const p of P){p.x+=p.vx;p.y+=p.vy-vel*.02;if(p.x<0)p.x=W;if(p.x>W)p.x=0;if(p.y<0)p.y=H;if(p.y>H)p.y=0;
        const dx=p.x-tx,dy=p.y-ty,d=Math.hypot(dx,dy);if(d<150&&d>0){p.x+=dx/d*(150-d)*.04;p.y+=dy/d*(150-d)*.04}
        fx.fillStyle=`rgba(${rgb},.6)`;fx.beginPath();fx.arc(p.x,p.y,1.4+b*2.5,0,6.283);fx.fill()}
      for(let i=0;i<P.length;i++)for(let j=i+1;j<P.length;j++){const d=Math.hypot(P[i].x-P[j].x,P[i].y-P[j].y);if(d<115){fx.strokeStyle=`rgba(${rgb},${(1-d/115)*(.18+b*.5)})`;fx.beginPath();fx.moveTo(P[i].x,P[i].y);fx.lineTo(P[j].x,P[j].y);fx.stroke()}}
      for(const l of letters){const r=l.getBoundingClientRect();if(r.bottom<0||r.top>innerHeight)continue;const k=Math.max(0,1-Math.hypot(tx-(r.left+r.width/2),ty-(r.top+r.height/2))/170);l.style.transform=`translateY(${-k*16}px) scale(${1+k*.22})`;l.style.color=k>.01?`color-mix(in srgb,var(--hot) ${Math.round(k*100)}%,var(--ink))`:""}
      vc.clearRect(0,0,640,64);const amp=sp?Math.max(ENERGY,.22):.05;
      for(let i=0;i<48;i++){const q=amp*(.55+.45*Math.sin(t*.09+i*.7)*Math.sin(t*.05+i*.31)),h=4+q*56;vc.fillStyle=`rgba(${rgb},.95)`;vc.beginPath();vc.roundRect(i*13.3,32-h/2,8,h,4);vc.fill()}
      raf=requestAnimationFrame(loop)};loop();
    const sc=()=>{const h=root.scrollHeight-innerHeight;root.style.setProperty("--sy",scrollY);root.style.setProperty("--prog",h>0?scrollY/h:0);document.body.classList.toggle("scrolled",scrollY>40);
      if(story){const r=story.getBoundingClientRect(),p=clamp(-r.top/(r.height-innerHeight)),st=Math.min(3,Math.floor(p*4));story.style.setProperty("--p",p);
        story.querySelectorAll(".cap").forEach((n,i)=>n.classList.toggle("on",i===st));story.querySelectorAll(".dots i").forEach((n,i)=>n.classList.toggle("on",i===st))}
      if(mani){const r=mani.getBoundingClientRect(),mp=clamp(-r.top/(r.height-innerHeight)),n=words.length;words.forEach((w,i)=>{const k=reduce?1:clamp(mp*(n+3)-i);w.style.opacity=.14+.86*k;w.style.textShadow=k>0&&k<1?"0 0 28px var(--brand)":""})}
      if(hs&&track){const r=hs.getBoundingClientRect(),p=clamp(-r.top/(r.height-innerHeight));track.style.transform=`translateX(${-p*(track.scrollWidth-innerWidth)}px)`;hs.style.setProperty("--hp",p)}
      cards.forEach((c,i)=>{const nx=cards[i+1];const k=nx?clamp((innerHeight*.85-nx.getBoundingClientRect().top)/(innerHeight*.5)):0;c.style.transform=`scale(${1-k*.07})`;c.firstChild.style.filter=`brightness(${1-k*.4})`})};
    const rz=()=>{layout();sc()};rz();
    if(document.fonts)document.fonts.ready.then(rz);addEventListener("load",rz);
    const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}}),{threshold:.12});
    document.querySelectorAll("[data-reveal]").forEach(n=>io.observe(n));
    addEventListener("mousemove",mm);addEventListener("mouseout",out);addEventListener("click",click);addEventListener("scroll",sc,{passive:true});addEventListener("resize",rz);
    return()=>{cancelAnimationFrame(raf);removeEventListener("mousemove",mm);removeEventListener("mouseout",out);removeEventListener("click",click);removeEventListener("scroll",sc);removeEventListener("resize",rz);io.disconnect()};
  },[]);
}
function useLoader(){
  useEffect(()=>{
    const n=document.querySelector(".ld-n"),bar=document.querySelector(".ld-bar i"),ld=document.querySelector(".loader");let raf;const st=performance.now();
    const step=t=>{const k=Math.min(1,(t-st)/1500),e=1-Math.pow(1-k,3);n.textContent=Math.round(e*100);bar.style.width=e*100+"%";
      if(k<1)raf=requestAnimationFrame(step);else{ld.classList.add("done");document.body.classList.remove("loading");document.body.classList.add("ready");setTimeout(()=>{ld.style.display="none"},1200)}};
    raf=requestAnimationFrame(step);return()=>cancelAnimationFrame(raf);
  },[]);
}
const MANI="Reading is slow. Listening is effortless. TextTone turns any text into natural speech and lets AI polish it for your ears.";
const LANGS="Hello ✦ नमस्ते ✦ Bonjour ✦ こんにちは ✦ Hola ✦ Hallo ✦ 안녕하세요 ✦ Ciao ✦ مرحبا ✦ Olá ✦ வணக்கம் ✦ ನಮಸ್ಕಾರ ✦ ";
const STORY=[["Your words","Everything starts as plain text."],["Broken into sounds","Text is split into sentences, words and sounds."],["Shaped by a voice","Voice, speed and pitch give every sound its character."],["Spoken","The sound plays while each word lights up as it is said."]];
const FEATURES=[["♪","Voices in every language","Use every voice your device has, or switch to OpenAI voices for studio quality."],["✦","Live word highlighting","Follow along as each sentence and word lights up while it is read."],["ϟ","AI rewrite tools","Summarize, simplify, fix grammar or prepare text so it sounds right aloud."],["⇄","Translate and auto-match","Translate to any language and let AI pick a voice that fits."],["↓","Download as MP3","Save cloud-voice audio to share or use in videos."],["◎","Private by default","Your text, history and keys stay in your own browser."]];
const STEPS=[["Write","Type, paste, or drop a text file into the studio."],["Shape","Pick a voice, set speed and pitch, or let AI polish the text."],["Listen","Press play, follow the highlights, and download if you want the file."]];
function Logo({size=38,id="lg"}){
  return(<svg className="logo-mark" width={size} height={size} viewBox="0 0 40 40" role="img" aria-label="TextTone logo">
    <defs><linearGradient id={id} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#3de0cf"/><stop offset="1" stopColor="#ff4f8b"/></linearGradient></defs>
    <rect width="40" height="40" rx="11" fill={"url(#"+id+")"}/>
    <rect x="9" y="9.5" width="22" height="5.5" rx="2.75" fill="#fff"/>
    <rect x="17.25" y="9.5" width="5.5" height="22" rx="2.75" fill="#fff"/>
    <rect x="9.5" y="19" width="4.5" height="8" rx="2.25" fill="#fff" opacity=".85"/>
    <rect x="26" y="19" width="4.5" height="8" rx="2.25" fill="#fff" opacity=".85"/>
  </svg>);
}
function App(){
  const [theme,setTheme]=useState(ls("theme","dark"));
  const [text,setText]=useState(ls("text",SAMPLE));
  const [voices,setVoices]=useState([]);
  const [cfg,setCfg]=useState(ls("cfg",{voice:"",rate:1,pitch:1,volume:1,provider:"browser",oaiVoice:"coral"}));
  const [keys,setKeys]=useState(ls("keys",{gemini:"",geminiModel:"gemini-2.5-flash",openai:""}));
  const [tab,setTab]=useState("voice");
  const [status,setStatus]=useState("idle");
  const [cur,setCur]=useState(-1);
  const [word,setWord]=useState(null);
  const [lang,setLang]=useState("all");
  const [hist,setHist]=useState(ls("hist",[]));
  const [aiOut,setAiOut]=useState("");const [aiBusy,setAiBusy]=useState(false);const [err,setErr]=useState("");
  const [target,setTarget]=useState("Hindi");
  const [audioUrl,setAudioUrl]=useState("");
  const token=useRef(0);const audio=useRef(null);const fileRef=useRef(null);

  useFX();useLoader();
  useEffect(()=>{document.body.dataset.speaking=String(status==="playing")},[status]);
  useEffect(()=>{document.documentElement.dataset.theme=theme;save("theme",theme)},[theme]);
  useEffect(()=>save("text",text),[text]);
  useEffect(()=>save("cfg",cfg),[cfg]);
  useEffect(()=>save("keys",keys),[keys]);
  useEffect(()=>{const load=()=>{const v=speechSynthesis.getVoices();setVoices(v);if(v.length&&!cfg.voice){const d=v.find(x=>x.default)||v[0];setCfg(c=>({...c,voice:d.name}))}};load();speechSynthesis.onvoiceschanged=load;return()=>{speechSynthesis.cancel()}},[]);

  const sentences=useMemo(()=>splitSentences(text),[text]);
  const langs=useMemo(()=>[...new Set(voices.map(v=>v.lang))].sort(),[voices]);
  const shown=voices.filter(v=>lang==="all"||v.lang===lang);
  const words=(text.trim().match(/\S+/g)||[]).length;
  const mins=Math.max(1,Math.round(words/(150*cfg.rate)));
  const set=(k,v)=>setCfg(c=>({...c,[k]:v}));

  function addHistory(){const h=[{t:text.slice(0,2000),at:Date.now()},...hist.filter(x=>x.t!==text)].slice(0,15);setHist(h);save("hist",h)}

  function stop(){token.current++;speechSynthesis.cancel();if(audio.current){audio.current.pause();audio.current=null}setStatus("idle");setCur(-1);setWord(null)}

  function speakAt(i,tk){
    if(tk!==token.current)return;
    if(i>=sentences.length){setStatus("idle");setCur(-1);setWord(null);return}
    const s=sentences[i];const u=new SpeechSynthesisUtterance(s.text);
    const v=voices.find(x=>x.name===cfg.voice);if(v){u.voice=v;u.lang=v.lang}
    u.rate=cfg.rate;u.pitch=cfg.pitch;u.volume=cfg.volume;
    u.onstart=()=>{setCur(i);setStatus("playing")};
    u.onboundary=e=>{ENERGY=1;if(e.name==="word"||e.charLength!==undefined)setWord({start:s.start+e.charIndex,len:e.charLength||(s.text.slice(e.charIndex).search(/\s/)+1||s.text.length-e.charIndex)})};
    u.onend=()=>speakAt(i+1,tk);
    u.onerror=e=>{if(e.error!=="interrupted"&&e.error!=="canceled"){setErr("Speech error: "+e.error);setStatus("idle")}};
    speechSynthesis.speak(u);
  }

  async function playOpenAI(){
    if(!keys.openai){setErr("Add your OpenAI key in Settings to use cloud voices.");return}
    setStatus("loading");
    try{
      const chunks=text.match(/[\s\S]{1,3800}(?=\s|$)/g)||[];const blobs=[];
      for(const c of chunks){
        const r=await fetch("https://api.openai.com/v1/audio/speech",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+keys.openai},body:JSON.stringify({model:"gpt-4o-mini-tts",voice:cfg.oaiVoice,input:c,speed:Math.min(4,Math.max(.25,cfg.rate))})});
        if(!r.ok)throw new Error((await r.json()).error?.message||"OpenAI request failed");
        blobs.push(await r.blob());
      }
      const url=URL.createObjectURL(new Blob(blobs,{type:"audio/mpeg"}));setAudioUrl(url);
      const a=new Audio(url);a.volume=cfg.volume;a.onended=()=>setStatus("idle");audio.current=a;await a.play();setStatus("playing");
    }catch(e){setErr(e.message);setStatus("idle")}
  }

  function play(from=0){
    if(!text.trim())return;setErr("");stop();addHistory();
    if(cfg.provider==="openai")return playOpenAI();
    const tk=++token.current;speakAt(from,tk);
  }
  function toggle(){
    if(status==="playing"){cfg.provider==="openai"?audio.current?.pause():speechSynthesis.pause();setStatus("paused")}
    else if(status==="paused"){cfg.provider==="openai"?audio.current?.play():speechSynthesis.resume();setStatus("playing")}
    else play();
  }
  function skip(d){if(cfg.provider!=="browser"||cur<0)return;const n=Math.max(0,cur+d);token.current++;speechSynthesis.cancel();const tk=++token.current;speakAt(n,tk)}

  useEffect(()=>{const h=e=>{if(e.ctrlKey&&e.key==="Enter")toggle();if(e.key==="Escape")stop()};window.addEventListener("keydown",h);return()=>window.removeEventListener("keydown",h)});

  function readFile(f){if(!f)return;const r=new FileReader();r.onload=()=>setText(String(r.result));r.readAsText(f)}
  async function runAI(task){
    if(!keys.gemini){setErr("Add your Gemini API key in Settings first.");setTab("settings");return}
    setErr("");setAiBusy(true);setAiOut("");
    try{setAiOut(await askAI(`${task}\nReturn only the result, no commentary.\n\nTEXT:\n${text}`,{key:keys.gemini,model:keys.geminiModel}))}
    catch(e){setErr(e.message)}setAiBusy(false);
  }
  async function detectVoice(){
    if(!keys.gemini){setTab("settings");return}
    setAiBusy(true);try{const c=(await askAI(`Give only the BCP-47 language code (like en-US, hi-IN, fr-FR) of this text:\n${text.slice(0,500)}`,{key:keys.gemini,model:keys.geminiModel})).trim();
      const v=voices.find(x=>x.lang.toLowerCase()===c.toLowerCase())||voices.find(x=>x.lang.toLowerCase().startsWith(c.slice(0,2).toLowerCase()));
      if(v){set("voice",v.name);setAiOut(`Switched to ${v.name} (${v.lang})`)}else setAiOut(`Detected ${c}, but no matching voice is installed.`)}catch(e){setErr(e.message)}setAiBusy(false)}

  const heroSpeak=()=>{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance("Give your words a voice. Welcome to Text Tone.");const v=voices.find(x=>x.name===cfg.voice);if(v)u.voice=v;u.onboundary=()=>{ENERGY=1};u.onend=()=>{document.body.dataset.speaking="false"};document.body.dataset.speaking="true";speechSynthesis.speak(u)};
  const s=cur>=0?sentences[cur]:null;
  const playing=status==="playing";
  return(<>
    <div className="progress"/><div className="loader"><div className="ld-in"><div className="ld-word"><Logo size={84} id="lgL"/><span>Text<b>Tone</b></span></div><div className="ld-bar"><i/></div><div className="ld-n">0</div></div></div><div className="spot"/>
    <div className="aurora"><i className="orb o1"/><i className="orb o2"/><i className="orb o3"/></div><canvas className="field"/><div className="cursor"/>
    <header id="top"><a className="logo" href="#top"><Logo size={38} id="lgH"/><span>Text<b>Tone</b></span></a>
      <nav><a href="#story">Story</a><a href="#studio">Studio</a><a href="#features">Features</a><a href="#how">How it works</a></nav>
      <button className="btn" onClick={()=>setTheme(theme==="light"?"dark":"light")}>{theme==="light"?"Dark mode":"Light mode"}</button></header>
    <main><section className="hero">
      <h1 aria-label="Give your words a voice.">{"Give your words a voice.".split(" ").map((w,wi)=><span key={wi} className="word" style={{"--i":wi}}>{[...w].map((c,i)=><span key={i} className="ltr" aria-hidden="true">{c}</span>)}</span>)}</h1>
      <p className="lede">Paste text, shape the sound, and let AI polish it before it speaks. Everything runs right in your browser.</p>
      <div className="cta"><a className="btn primary mag" href="#studio">Open the studio</a><button className="btn mag" onClick={heroSpeak}>Hear it speak</button></div>
      <div className="wave" aria-hidden="true">{Array.from({length:56},(_,i)=><i key={i} style={{"--h":(25+Math.abs(Math.sin(i*1.7))*75)+"%",animationDelay:(i%9)*-140+"ms",animationDuration:900+(i%5)*160+"ms"}}/>)}</div>
      <div className="scrollhint" aria-hidden="true"><i/></div>
    </section>
    <div className="marquee" aria-hidden="true"><div className="mq">{LANGS.repeat(3)}</div><div className="mq r">{[...LANGS.split(" ✦ ")].reverse().join(" ✦ ").repeat(3)}</div></div>
    <section className="mani"><div className="mpin"><p className="mtext">{MANI.split(" ").map((w,i)=><span key={i} className={"mw"+(/Listening|speech|AI/.test(w)?" hl":"")}>{w}</span>)}</p></div></section>
    <section className="story" id="story"><div className="pin">
      <div className="stage">
        <div className="s-letters" aria-hidden="true">{[..."Hello, world"].map((c,i)=><span key={i} style={{"--rx":Math.round(Math.sin(i*12.9)*260)+"px","--ry":Math.round(Math.cos(i*7.3)*170)+"px","--rr":Math.round(Math.sin(i*3.1)*90)+"deg"}}>{c===" "?"\u00a0":c}</span>)}</div>
        <div className="s-wave" aria-hidden="true">{Array.from({length:40},(_,i)=><i key={i} style={{"--h":(20+Math.abs(Math.sin(i*1.3))*80)+"%"}}/>)}</div>
        <div className="s-rings" aria-hidden="true"><i/><i/><i/></div>
      </div>
      <div className="caps">{STORY.map(([t,d])=><div key={t} className="cap"><h3>{t}</h3><p>{d}</p></div>)}</div>
      <div className="dots" aria-hidden="true"><i/><i/><i/><i/></div>
    </div></section>
    <div className="sec-h" id="studio" data-reveal><h2>The studio</h2><p>Write on the left, tune the voice on the right. Ctrl+Enter plays and pauses, Esc stops.</p></div>
    <section className="wrap">
      <div className="col" data-reveal="left">
        <div className="card" onDragOver={e=>{e.preventDefault();e.currentTarget.classList.add("drop")}} onDragLeave={e=>e.currentTarget.classList.remove("drop")} onDrop={e=>{e.preventDefault();e.currentTarget.classList.remove("drop");readFile(e.dataTransfer.files[0])}}>
          <textarea value={text} onChange={e=>setText(e.target.value)} placeholder="Type, paste, or drop a .txt file here" aria-label="Text to speak"/>
          <div className="row">
            <span className="mute">{words} words · {text.length} characters · about {mins} min</span><span className="sp"/>
            <input ref={fileRef} type="file" accept=".txt,.md" hidden onChange={e=>readFile(e.target.files[0])}/>
            <button className="btn" onClick={()=>fileRef.current.click()}>Open file</button>
            <button className="btn" onClick={async()=>setText(await navigator.clipboard.readText())}>Paste</button>
            <button className="btn" onClick={()=>navigator.clipboard.writeText(text)}>Copy</button>
            <button className="btn" onClick={()=>setText("")}>Clear</button>
          </div>
        </div>
        <div className={"card player "+(playing?"playing":"")}>
          <button className="disc mag" onClick={toggle} aria-label={playing?"Pause":"Play"}>{status==="loading"?"…":playing?"❚❚":"▶"}</button>
          <button className="btn" onClick={()=>skip(-1)} disabled={cfg.provider!=="browser"}>Prev</button>
          <button className="btn" onClick={()=>skip(1)} disabled={cfg.provider!=="browser"}>Next</button>
          <button className="btn" onClick={stop}>Stop</button>
          <canvas className="viz" width="640" height="64"/>
          {audioUrl&&cfg.provider==="openai"&&<a className="btn primary" href={audioUrl} download="texttone.mp3">Download MP3</a>}
        </div>
        {err&&<div className="err" role="alert">{err}</div>}
        {s&&<div className="card"><div className="reader">{text.slice(0,s.start)}<mark className="s">{word&&word.start>=s.start?<>{text.slice(s.start,word.start)}<mark className="w">{text.slice(word.start,word.start+word.len)}</mark>{text.slice(word.start+word.len,s.start+s.text.length)}</>:s.text}</mark>{text.slice(s.start+s.text.length)}</div></div>}
      </div>

      <div className="card" data-reveal="right" style={{alignSelf:"start"}}>
        <div className="tabs" role="tablist">{["voice","ai","history","settings"].map(t=><button key={t} role="tab" aria-selected={tab===t} className="tab" onClick={()=>setTab(t)}>{t==="ai"?"AI tools":t[0].toUpperCase()+t.slice(1)}</button>)}</div>

        {tab==="voice"&&<div className="panel" key="voice">
          <label>Voice engine</label>
          <select value={cfg.provider} onChange={e=>set("provider",e.target.value)}><option value="browser">Browser voices (free, offline)</option><option value="openai">OpenAI voices (downloadable MP3)</option></select>
          {cfg.provider==="browser"?<>
            <label>Language</label>
            <select value={lang} onChange={e=>setLang(e.target.value)}><option value="all">All languages</option>{langs.map(l=><option key={l}>{l}</option>)}</select>
            <label>Voice</label>
            <select value={cfg.voice} onChange={e=>set("voice",e.target.value)}>{shown.map(v=><option key={v.name} value={v.name}>{v.name} ({v.lang})</option>)}</select>
          </>:<><label>OpenAI voice</label><select value={cfg.oaiVoice} onChange={e=>set("oaiVoice",e.target.value)}>{OAI_VOICES.map(v=><option key={v}>{v}</option>)}</select></>}
          <label>Speed: {cfg.rate.toFixed(2)}x</label><input type="range" min=".5" max="2" step=".05" value={cfg.rate} onChange={e=>set("rate",+e.target.value)}/>
          <label>Pitch: {cfg.pitch.toFixed(2)}</label><input type="range" min=".5" max="2" step=".05" value={cfg.pitch} disabled={cfg.provider!=="browser"} onChange={e=>set("pitch",+e.target.value)}/>
          <label>Volume: {Math.round(cfg.volume*100)}%</label><input type="range" min="0" max="1" step=".05" value={cfg.volume} onChange={e=>set("volume",+e.target.value)}/>
          <label>Presets</label><div className="chips">{Object.entries(PRESETS).map(([n,[r,p]])=><button key={n} className="chip" onClick={()=>setCfg(c=>({...c,rate:r,pitch:p}))}>{n}</button>)}</div>
        </div>}

        {tab==="ai"&&<div className="panel" key="ai">
          <div className="chips">{Object.entries(AI_TASKS).map(([n,p])=><button key={n} className="chip" disabled={aiBusy} onClick={()=>runAI(p)}>{n}</button>)}</div>
          <label>Translate</label>
          <div className="row"><input type="text" value={target} onChange={e=>setTarget(e.target.value)} style={{flex:1}}/><button className="btn" disabled={aiBusy} onClick={()=>runAI(`Translate the following text to ${target}.`)}>Translate</button></div>
          <div className="row" style={{marginTop:12}}><button className="btn" disabled={aiBusy} onClick={detectVoice}>Detect language and pick voice</button></div>
          {aiBusy&&<p className="mute">Working…</p>}
          {aiOut&&<><div className="out">{aiOut}</div><div className="row" style={{marginTop:8}}><button className="btn primary" onClick={()=>{setText(aiOut);setAiOut("")}}>Use as text</button><button className="btn" onClick={()=>{setText(aiOut);setTimeout(()=>play(),0)}}>Use and speak</button></div></>}
        </div>}

        {tab==="history"&&<div className="panel" key="history">{hist.length===0&&<p className="mute">Texts you play will show up here.</p>}
          {hist.map((h,i)=><div key={i} className="hist" onClick={()=>setText(h.t)}>{h.t.slice(0,80)}{h.t.length>80&&"…"}<div className="mute">{new Date(h.at).toLocaleString()}</div></div>)}
          {hist.length>0&&<button className="btn" style={{marginTop:10}} onClick={()=>{setHist([]);save("hist",[])}}>Clear history</button>}</div>}

        {tab==="settings"&&<div className="panel" key="settings">
          <label>Gemini API key (for AI tools)</label><input type="password" value={keys.gemini} onChange={e=>setKeys({...keys,gemini:e.target.value})} placeholder="From aistudio.google.com"/>
          <label>Gemini model</label><input type="text" value={keys.geminiModel} onChange={e=>setKeys({...keys,geminiModel:e.target.value})}/>
          <label>OpenAI API key (for cloud voices)</label><input type="password" value={keys.openai} onChange={e=>setKeys({...keys,openai:e.target.value})} placeholder="sk-..."/>
          <p className="mute">Keys are stored only in this browser. For a public site, move these calls to a backend (Flask or FastAPI) so keys stay secret.</p>
        </div>}
      </div>
    </section>
    <section className="hs" id="features"><div className="hpin"><div className="htrack">
      <div className="hintro"><h2>Everything in one place</h2><p className="mute">Keep scrolling to see what is inside.</p></div>
      {FEATURES.map(([i,t,d])=><div key={t} className="card hcard"><b className="glyph" aria-hidden="true">{i}</b><div className="ico">{i}</div><h3>{t}</h3><p>{d}</p></div>)}
    </div><div className="hbar"><i/></div></div></section>
    <section className="stack" id="how"><div className="sec-h" data-reveal><h2>How it works</h2></div>
    {STEPS.map(([t,d],k)=><div key={t} className="scard" style={{"--i":k,"--c":["var(--brand)","var(--vio)","var(--hot)"][k]}}><div className="card"><span className="big-n" aria-hidden="true">{k+1}</span><h3>{t}</h3><p>{d}</p></div></div>)}</section>
    </main>
    <footer className="foot"><div className="giant" aria-label="TextTone">{[..."TextTone"].map((c,i)=><span key={i} className="ltr" aria-hidden="true">{c}</span>)}</div><a className="btn primary mag" href="#top">Back to the top</a><p className="mute">Built with HTML, CSS, JavaScript and React.</p></footer>
  </>);
}
ReactDOM.createRoot(document.getElementById("root")).render(<App/>);
