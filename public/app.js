const $=s=>document.querySelector(s);
const chat=$("#chat"),msg=$("#msg"),sendBtn=$("#send"),preview=$("#preview");
let history=[],pendingImage=null,lastWorked=null;
const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
const render=s=>esc(s).replace(/\*\*([^*]+)\*\*/g,"<b>$1</b>").replace(/\n/g,"<br>");
function add(role,html){const d=document.createElement("div");d.className="bubble "+role;d.innerHTML=html;chat.appendChild(d);d.scrollIntoView({behavior:"smooth",block:"end"});return d;}
function shrink(file){return new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>{const k=Math.min(1,1600/Math.max(img.width,img.height)),c=document.createElement("canvas");c.width=img.width*k;c.height=img.height*k;c.getContext("2d").drawImage(img,0,0,c.width,c.height);const url=c.toDataURL("image/jpeg",.85);resolve({media_type:"image/jpeg",data:url.split(",")[1],url});};img.onerror=reject;img.src=URL.createObjectURL(file);});}
$("#file").addEventListener("change",async e=>{const f=e.target.files?.[0];if(!f)return;pendingImage=await shrink(f);preview.innerHTML='<img src="'+pendingImage.url+'" alt="attached">';preview.classList.remove("hidden");e.target.value="";});
function mathHtml(source){ if(window.katex){ try{return window.katex.renderToString(source,{throwOnError:false,displayMode:true});}catch(e){} } return esc(source); }
function workedHtml(w){
 if(!w)return "";
 const c=w.claim||{},items=(w.steps||[]).map(s=>{
 const good=s.check?.result===true,non=s.equivalence==="non-preserving";
 return '<li class="work-step"><div class="work-equation">'+mathHtml(s.equation_latex||"")+'</div>'<span class="rule-chip">'+esc(s.rule)+'</span><span class="check-badge '+(good?"ok":non?"warn":"fail")+'">'+(non?"⚠ non-preserving":good?"✓ verified":"✗ failed")+'</span><p>'+esc(s.justification||"")+'</p><small>'+esc(s.check?.substitution||"")+'</small></li>';
 }).join("");
 return '<section class="worked"><h3>Worked Solution</h3><p>Claim: '+(c.verified?"✓ verified":"✗ not verified")+'</p><button type="button" class="show-work">Show your work</button><ol class="worked-steps hidden">'+items+'</ol><button type="button" class="verify-work">Verify</button><p class="verify-result" aria-live="polite"></p><p>Solutions: '+esc(JSON.stringify(c.solution_set||[]))+'</p><p>Domain restrictions: '+esc((c.domain_restrictions||[]).join(", ")||"None detected")+'</p><p>Extraneous roots: '+esc(JSON.stringify(c.extraneous_roots||[]))+'</p><small>'+esc(w.limits||"Not machine-verified")+'</small></section>';
}
chat.addEventListener("click",e=>{
 if(e.target.matches(".show-work")){const list=e.target.parentElement.querySelector(".worked-steps");list.classList.toggle("hidden");e.target.textContent=list.classList.contains("hidden")?"Show your work":"Hide your work";}
 if(e.target.matches(".verify-work")){const out=e.target.parentElement.querySelector(".verify-result");const w=lastWorked;if(!w){out.textContent="No machine-generated trace.";return;}const ok=w.claim?.verified===true&&(w.steps||[]).every(s=>s.equivalence==="non-preserving"||s.check?.result===true);out.textContent=ok?"✓ Supplied SymPy check statuses are internally consistent. The browser does not independently run SymPy.":"✗ Failed or incomplete verification. Do not rely on this claim.";}
});
async function send(){
 const text=msg.value.trim();if(!text&&!pendingImage)return;sendBtn.disabled=true;
 add("user",(pendingImage?'<img src="'+pendingImage.url+'">':"")+esc(text));msg.value="";
 const content=pendingImage?[{type:"image",source:{type:"base64",media_type:pendingImage.media_type,data:pendingImage.data}},{type:"text",text:text||"Solve what is shown."}]:text;
 history.push({role:"user",content});
 history=history.map((m,i)=>i<history.length-1&&Array.isArray(m.content)?{role:m.role,content:m.content.filter(b=>b.type==="text").map(b=>b.text).join("\n")||"(image)"}:m);
 pendingImage=null;preview.classList.add("hidden");const wait=add("bot","Thinking…");
 try{
  const r=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages:history})}),d=await r.json();
  if(!r.ok)throw new Error(d.error||"Request failed");
  history.push({role:"assistant",content:d.reply});lastWorked=d.worked_solution||null;
  wait.innerHTML=render(d.reply)+(lastWorked?workedHtml(lastWorked):'<div class="tag">AI-generated / not machine-verified</div>')+(lastWorked?.ti84_program?'<pre>'+esc(lastWorked.ti84_program)+'</pre><div class="tag">TI-84 Plus CE · UNTESTED ON HARDWARE</div>':"");
 }catch(err){history.pop();wait.textContent="Error: "+err.message;}finally{sendBtn.disabled=false;}
}
sendBtn.addEventListener("click",send);msg.addEventListener("keydown",e=>{if(e.key==="Enter"&&(e.ctrlKey||e.metaKey))send();});
$("#new").addEventListener("click",()=>{history=[];chat.innerHTML="";pendingImage=null;lastWorked=null;preview.classList.add("hidden");});
