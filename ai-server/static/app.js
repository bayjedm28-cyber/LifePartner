const $=s=>document.querySelector(s);
let who="lamia",voiceOn=false,unlocked={lamim:true,lamia:true};
const key="llai_secure_v3";
let vault=JSON.parse(localStorage.getItem(key)||'{"lamim":null,"lamia":null}');
let selectedVoice=null,lockMode="set";
function stamp(){return new Date().toLocaleString("bn-BD",{dateStyle:"medium",timeStyle:"short"})}
function save(){localStorage.setItem(key,JSON.stringify(vault))}
function name(){return who==="lamim"?"LAMIM":"LAMIA"}
function list(){return vault[who]?.messages||[]}
function setTheme(){
 document.body.className=who==="lamim"?"theme-boy":"theme-girl";
 $("#chatName").textContent=name();
 $("#chatSubtitle").textContent=who==="lamim"?"তোমার কিউট ছেলে বন্ধু":"তোমার মিষ্টি মেয়ে বন্ধু";
 $("#friendAvatar").textContent=who==="lamim"?"☁️":"🌷";
 document.querySelectorAll(".friend-card").forEach(b=>b.classList.toggle("active",b.dataset.who===who));
 $("#tick-lamim").textContent=who==="lamim"?"✓":"";
 $("#tick-lamia").textContent=who==="lamia"?"✓":"";
 render();
}
function render(){
 const box=$("#messages");box.innerHTML="";
 if(!unlocked[who]){box.innerHTML='<div class="welcome"><span class="welcome-art">🔒</span><strong>গল্পটি তালাবদ্ধ</strong>পাসওয়ার্ড দিয়ে খুলে নাও।</div>';$("#dateBar").textContent="🔐 ব্যক্তিগত কথোপকথন";return}
 const a=list();$("#dateBar").textContent=a.length?"সর্বশেষ সংরক্ষণ: "+a[a.length-1].time:"আজকের গল্প শুরু হোক ✨";
 if(!a.length){box.innerHTML=`<div class="welcome"><span class="welcome-art">${who==="lamim"?"☁️":"🌷"}</span><strong>হ্যালো! আমি ${name()}।</strong>আজ তোমার দিন কেমন যাচ্ছে? গল্প শুরু করি! 💗</div>`;return}
 a.forEach(m=>{let el=document.createElement("div");el.className="msg "+m.role;let t=document.createElement("div");t.textContent=m.text;let tm=document.createElement("time");tm.textContent=m.time;el.append(t,tm);box.append(el)});box.scrollTop=box.scrollHeight;
}
async function add(role,text){if(!vault[who])vault[who]={messages:[]};vault[who].messages.push({role,text,time:stamp()});save();render()}
document.querySelectorAll(".friend-card").forEach(b=>b.onclick=()=>{who=b.dataset.who;setTheme();refreshVoices()});
$("#sendBtn").onclick=send;$("#messageInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}});
async function send(){let inp=$("#messageInput"),msg=inp.value.trim();if(!msg||!unlocked[who])return;inp.value="";await add("user",msg);$("#sendBtn").disabled=true;try{let r=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({who,message:msg,history:list().slice(-12).map(m=>({role:m.role==="ai"?"assistant":m.role,content:m.text}))})});let d=await r.json();let reply=d.reply||"উত্তর পাওয়া যায়নি।";await add("ai",reply);speak(reply)}catch(e){await add("ai","সার্ভারের সঙ্গে সংযোগ করা যায়নি।")}finally{$("#sendBtn").disabled=false}}
function drawer(open){$("#drawer").classList.toggle("open",open);$("#shade").classList.toggle("show",open);if(open)renderSaved()}
$("#menuBtn").onclick=()=>drawer(true);$("#closeDrawer").onclick=()=>drawer(false);$("#shade").onclick=()=>drawer(false);
function renderSaved(){let box=$("#savedList");box.innerHTML="";["lamim","lamia"].forEach(w=>{let a=vault[w]?.messages||[],last=a[a.length-1],b=document.createElement("button");b.className="saved-card";let title=document.createElement("b"),sub=document.createElement("small");title.textContent=(w==="lamim"?"☁️ ":"🌷 ")+w.toUpperCase();sub.textContent=last?`${a.length}টি মেসেজ · ${last.time}`:"এখনও কোনো মেসেজ নেই";b.append(title,sub);b.onclick=()=>{who=w;setTheme();drawer(false);refreshVoices()};box.append(b)})}
$("#newChat").onclick=()=>{if(!unlocked[who])return;vault[who]={messages:[]};save();render();drawer(false)};
$("#lockBtn").onclick=()=>openLock();
function openLock(){let exists=!!vault[who]?.hash;lockMode=exists?"unlock":"set";$("#modalTitle").textContent=exists?"তালা খোলো":"গল্পে তালা দাও";$("#modalText").textContent=exists?"এই বন্ধুর মেসেজ দেখতে পাসওয়ার্ড দাও।":"এই বন্ধুর মেসেজের জন্য একটি পাসওয়ার্ড সেট করো।";$("#passwordSubmit").textContent=exists?"আনলক করো":"পাসওয়ার্ড সেট করো";$("#removeLock").style.display=exists?"block":"none";$("#passwordInput").value="";$("#passwordError").textContent="";$("#modalShade").classList.add("show")}
$("#modalClose").onclick=()=>$("#modalShade").classList.remove("show");
async function digest(s){let h=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s));return [...new Uint8Array(h)].map(x=>x.toString(16).padStart(2,"0")).join("")}
$("#passwordSubmit").onclick=async()=>{let p=$("#passwordInput").value;if(p.length<4){$("#passwordError").textContent="কমপক্ষে ৪ অক্ষরের পাসওয়ার্ড দাও।";return}let h=await digest(p);if(lockMode==="set"){if(!vault[who])vault[who]={messages:[]};vault[who].hash=h;save();unlocked[who]=true;$("#modalShade").classList.remove("show");render()}else if(h===vault[who].hash){unlocked[who]=true;$("#modalShade").classList.remove("show");render()}else $("#passwordError").textContent="পাসওয়ার্ড সঠিক হয়নি।"};
$("#removeLock").onclick=()=>{if(vault[who])delete vault[who].hash;save();unlocked[who]=true;$("#modalShade").classList.remove("show");render()};
function refreshVoices(){
 if(!("speechSynthesis"in window)){ $("#voiceHint").textContent="এই ব্রাউজারে TTS সাপোর্ট নেই।";return}
 const voices=speechSynthesis.getVoices();let bn=voices.filter(v=>/bn|bengali|bangla/i.test(v.lang+" "+v.name));
 const female=bn.filter(v=>/female|woman|zira|samantha|heera|google.*female|মহিলা|নারী/i.test(v.name));
 if($("#voiceSelect").value==="female"&&!female.length) $("#voiceHint").textContent="ফোনে বাংলা মেয়ে TTS কণ্ঠ পাওয়া যায়নি। Google Speech Services-এ কণ্ঠ ইনস্টল/নির্বাচন করতে হবে।";
 else $("#voiceHint").textContent=`পাওয়া গেছে ${voices.length}টি কণ্ঠ · বাংলা ${bn.length}টি · বাংলা মেয়ে কণ্ঠ ${female.length}টি`;
}
if("speechSynthesis"in window){speechSynthesis.onvoiceschanged=refreshVoices;setTimeout(refreshVoices,500)}
$("#refreshVoices").onclick=refreshVoices;
$("#voiceSelect").onchange=refreshVoices;
$("#voiceBtn").textContent="🚫 ভয়েস বন্ধ";
$("#voiceBtn").disabled=true;
$("#voiceSelect").disabled=true;
$("#refreshVoices").disabled=true;
$("#voiceHint").textContent="🚫 ভয়েস সাময়িকভাবে বন্ধ রাখা হয়েছে।";
function speak(text){return;}
function speak(text){
 if(!voiceOn||!("speechSynthesis"in window))return;
 const voices=speechSynthesis.getVoices(),bn=voices.filter(v=>/bn|bengali|bangla/i.test(v.lang+" "+v.name));
 const mode=$("#voiceSelect").value;
 let female=bn.filter(v=>/female|woman|zira|samantha|heera|google.*female|মহিলা|নারী/i.test(v.name));
 let male=bn.filter(v=>/male|man|david|alex|পুরুষ/i.test(v.name));
 let pool=mode==="female"?female:mode==="male"?male:(who==="lamia"?female:male);
 if(!pool.length && who!=="lamia" && mode!=="female")pool=bn;
 if(mode==="female"&&!female.length){$("#voiceHint").textContent="বাংলা মেয়ে কণ্ঠ ইনস্টল করা নেই—তাই ভুল করে ছেলের কণ্ঠ চালানো হচ্ছে না।";return}
 if(!pool.length){$("#voiceHint").textContent="LAMIA-এর মেয়ে কণ্ঠ পাওয়া যায়নি। Charvi ভয়েস মডেল প্রয়োজন।";return}
 let u=new SpeechSynthesisUtterance(text);u.voice=pool[0];u.lang=pool[0].lang||"bn-BD";u.rate=1;u.pitch=1;speechSynthesis.cancel();speechSynthesis.speak(u);
}
setTheme();refreshVoices();
