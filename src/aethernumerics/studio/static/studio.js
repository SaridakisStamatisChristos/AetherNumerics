"use strict";
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="numerics-token"]').content;
let problem=null, result=null, resultId=null, job=null, capabilities=[], examples=[], saved=false, theme="paper", undo=[],redo=[], plotUrl=null, generation=0;
const clone=x=>JSON.parse(JSON.stringify(x));
async function api(path,method="GET",body=null){
  const options={method,headers:{"X-Numerics-Token":token}};
  if(body!==null){options.headers["Content-Type"]="application/json";options.body=JSON.stringify(body);}
  const r=await fetch("/api/v1"+path,options);
  if(!r.ok){let msg=await r.text();try{const j=JSON.parse(msg);msg=j.detail?.message||j.message||msg;}catch{}throw Error(msg);}
  return r;
}
function message(text=""){ $("message").textContent=text; }
function status(text){$("status").textContent=text;}
function setButtons(){ $("cancel").disabled=!job;$("run").disabled=!!job||!problem; for(const id of ["csv","npz","json","svg"])$(id).disabled=!resultId; }
function changed(){if(result)status("Stale · problem edited");$("raw").value=JSON.stringify(problem,null,2);$("title").textContent=problem.title||problem.id;}
function remember(){undo.push(clone(problem));if(undo.length>50)undo.shift();redo=[];}
function choose(p,isSaved=false){if(job){message("Cancel the active run before switching projects.");return;}problem=clone(p);saved=isSaved;undo=[];redo=[];result=null;resultId=null;generation++;if(plotUrl)URL.revokeObjectURL(plotUrl);$("figure").hidden=true;$("empty").hidden=false;$("diagnostics").replaceChildren();$("rows").replaceChildren();$("field").replaceChildren();status("Ready");message();inspector();setButtons();}
function fieldEditor(root,obj,key,label){const val=obj[key],wrap=document.createElement("label");wrap.textContent=label;let el;
  if(typeof val==="boolean"){el=document.createElement("select");for(const v of [true,false]){const op=document.createElement("option");op.value=String(v);op.textContent=String(v);el.append(op);}el.value=String(val);}
  else if(typeof val==="number"){el=document.createElement("input");el.type="number";el.step="any";el.value=String(val);}
  else if(typeof val==="string"){el=document.createElement("input");el.value=val;}
  else{el=document.createElement("textarea");el.rows=Array.isArray(val)&&val.length>20?4:3;el.value=JSON.stringify(val);}
  el.addEventListener("change",()=>{try{let next;if(typeof val==="number"){if(el.value.trim()==="")throw Error("Number required");next=Number(el.value);if(!Number.isFinite(next))throw Error("Finite number required");}else if(typeof val==="boolean")next=el.value==="true";else if(typeof val==="string")next=el.value;else next=JSON.parse(el.value);remember();obj[key]=next;changed();message();}catch(e){message(e.message);}});wrap.append(el);root.append(wrap);
}
function inspector(){if(!problem)return;$("method").replaceChildren();for(const m of capabilities.filter(m=>m.kind===problem.kind)){const op=document.createElement("option");op.value=m.id;op.textContent=m.id;$("method").append(op);}$("method").value=problem.method.id;$("inputs").replaceChildren();for(const k of Object.keys(problem.inputs))fieldEditor($("inputs"),problem.inputs,k,k.replaceAll("_"," "));$("controls").replaceChildren();for(const key of ["tolerances","budget"]){for(const k of Object.keys(problem[key]||{}))fieldEditor($("controls"),problem[key],k,key+" · "+k);}changed();}
function list(root,items,isSaved){root.replaceChildren();for(const p of items){const b=document.createElement("button");b.textContent=p.id+" · "+(p.title||p.kind);b.addEventListener("click",()=>choose(p,isSaved));root.append(b);}}
async function reloadProjects(){list($("projects"),await (await api("/projects")).json(),true);}
async function init(){try{capabilities=(await (await api("/capabilities")).json()).methods;examples=await (await api("/gallery")).json();list($("gallery"),examples,false);await reloadProjects();choose(examples.find(p=>p.id==="Q01")||examples[0]);}catch(e){message(e.message);}}
$("method").addEventListener("change",()=>{remember();problem.method.id=$("method").value;changed();});
$("apply").onclick=()=>{try{const p=JSON.parse($("raw").value);remember();problem=p;inspector();message();}catch(e){message(e.message);}};
$("undo").onclick=()=>{if(undo.length){redo.push(clone(problem));problem=undo.pop();inspector();}};
$("redo").onclick=()=>{if(redo.length){undo.push(clone(problem));problem=redo.pop();inspector();}};
$("new").onclick=()=>{const p=clone(examples.find(p=>p.id==="Q01"));p.id="experiment-"+Date.now();p.title="New experiment";choose(p);};
$("clone").onclick=()=>{if(problem){const p=clone(problem);p.id="experiment-"+Date.now();p.revision=1;choose(p);}};
$("save").onclick=async()=>{try{problem=await (await api(saved?"/projects/"+encodeURIComponent(problem.id):"/projects",saved?"PUT":"POST",problem)).json();saved=true;inspector();await reloadProjects();message("Saved revision "+problem.revision);}catch(e){message(e.message);}};
$("validate").onclick=async()=>{try{const r=await (await api("/validate","POST",problem)).json();message("Valid scientific problem · "+r.digest.slice(0,16));}catch(e){message(e.message);}};
function diagnostics(r){$("diagnostics").replaceChildren();for(const [k,v] of Object.entries({termination:r.termination,acceptance:r.acceptance,...r.diagnostics,...r.resources})){const el=document.createElement("div");el.className="metric";const name=document.createElement("small");name.textContent=k;const value=document.createElement("span");value.textContent=v===null?"Unavailable":typeof v==="number"?Number(v.toPrecision(7)).toString():JSON.stringify(v);el.append(name,value);$("diagnostics").append(el);}}
function fillTable(){ $("rows").replaceChildren();if(!result)return;const v=result.outputs[$("field").value];if(!Array.isArray(v))return;v.slice(0,1000).forEach((value,i)=>{const tr=document.createElement("tr"),a=document.createElement("td"),b=document.createElement("td");a.textContent=i;b.textContent=JSON.stringify(value);tr.append(a,b);$("rows").append(tr);});}
$("field").onchange=fillTable;
async function plot(){if(!resultId)return;const r=await api("/results/"+resultId+"/figure?theme="+theme);if(plotUrl)URL.revokeObjectURL(plotUrl);plotUrl=URL.createObjectURL(await r.blob());$("figure").src=plotUrl;$("figure").hidden=false;$("empty").hidden=true;}
async function finish(record){resultId=record.result_id;if(!resultId){message(record.message||record.state);status(record.state);return;}result=await (await api("/results/"+resultId+"/artifact/result.json")).json();diagnostics(result);$("field").replaceChildren();for(const [k,v] of Object.entries(result.outputs)){if(Array.isArray(v)){const op=document.createElement("option");op.value=k;op.textContent=k;$("field").append(op);}}fillTable();await plot();let stale=false;try{const v=await (await api("/validate","POST",problem)).json();stale=v.digest!==result.problem_digest;}catch{stale=true;}status(stale?"Stale · "+result.acceptance:result.termination+" · "+result.acceptance);message((result.warnings||[]).join("\n"));}
$("run").onclick=async()=>{if(job||!problem)return;try{message();status("Running");const rec=await (await api("/jobs","POST",problem)).json();job=rec.id;setButtons();while(job){const r=await (await api("/jobs/"+job)).json();if(!["running","cancelling"].includes(r.state)){job=null;await finish(r);break;}await new Promise(resolve=>setTimeout(resolve,300));}}catch(e){message(e.message);status("Error");}finally{job=null;setButtons();}};
$("cancel").onclick=async()=>{try{if(job)await api("/jobs/"+job+"/cancel","POST",{});}catch(e){message(e.message);}};
async function download(name,path){try{const r=await api(path),url=URL.createObjectURL(await r.blob()),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){message(e.message);}}
for(const [button,name] of [["csv","table.csv"],["npz","arrays.npz"],["json","result.json"]])$(button).onclick=()=>download(name,"/results/"+resultId+"/artifact/"+name);
$("svg").onclick=()=>download("figure.svg","/results/"+resultId+"/figure?theme="+theme);
$("theme").onclick=()=>{theme=theme==="paper"?"dark":"paper";document.body.classList.toggle("dark",theme==="dark");plot().catch(e=>message(e.message));};
init();