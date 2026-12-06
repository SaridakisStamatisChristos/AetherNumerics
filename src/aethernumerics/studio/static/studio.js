"use strict";
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="numerics-token"]').content;
let variantRules={},variantValues={},studyId=null;
let problem=null, result=null, resultId=null, job=null, capabilities=[], examples=[], saved=false, theme="paper", undo=[],redo=[], plotUrl=null, generation=0, views={}, currentView="overview", page=0, selected=null, zoom=null, plotState=null, timer=null, study=null;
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
function setButtons(){ $("publish").disabled=!!job||!resultId;$("publish-study").disabled=!!job||!studyId;$("png").disabled=!resultId; $("cancel").disabled=!job;$("run").disabled=!!job||!problem;$("compare").disabled=!!job||!problem; for(const id of ["csv","npz","json","svg"])$(id).disabled=!resultId; }
function changed(){if(result)status("Stale · problem edited");$("raw").value=JSON.stringify(problem,null,2);$("title").textContent=problem.title||problem.id;}
function remember(){undo.push(clone(problem));if(undo.length>50)undo.shift();redo=[];}
function choose(p,isSaved=false){if(job){message("Cancel the active run before switching projects.");return;}problem=clone(p);saved=isSaved;undo=[];redo=[];result=null;resultId=null;study=null;studyId=null;$("study-rows").replaceChildren();$("study-plot").hidden=true;$("study-export").disabled=true;$("publication-files").replaceChildren();generation++;views={};currentView="overview";$("view").replaceChildren(new Option("Scientific plate","overview"));$("interactive").hidden=true;$("frame").disabled=true;$("play").disabled=true;stopPlay();if(plotUrl)URL.revokeObjectURL(plotUrl);$("figure").hidden=true;$("empty").hidden=false;$("diagnostics").replaceChildren();$("rows").replaceChildren();$("field").replaceChildren();status("Ready");message();inspector();setButtons();}
function fieldEditor(root,obj,key,label){const val=obj[key],wrap=document.createElement("label");wrap.textContent=label;let el;
  if(typeof val==="boolean"){el=document.createElement("select");for(const v of [true,false]){const op=document.createElement("option");op.value=String(v);op.textContent=String(v);el.append(op);}el.value=String(val);}
  else if(typeof val==="number"){el=document.createElement("input");el.type="number";el.step="any";el.value=String(val);}
  else if(typeof val==="string"){el=document.createElement("input");el.value=val;}
  else{el=document.createElement("textarea");el.rows=Array.isArray(val)&&val.length>20?4:3;el.value=JSON.stringify(val);}
  el.addEventListener("change",()=>{try{let next;if(typeof val==="number"){if(el.value.trim()==="")throw Error("Number required");next=Number(el.value);if(!Number.isFinite(next))throw Error("Finite number required");}else if(typeof val==="boolean")next=el.value==="true";else if(typeof val==="string")next=el.value;else next=JSON.parse(el.value);remember();obj[key]=next;changed();message();}catch(e){message(e.message);}});wrap.append(el);root.append(wrap);
}
function inspector(){if(!problem)return;variantInspector();$("method").replaceChildren();for(const m of capabilities.filter(m=>m.kind===problem.kind)){const op=document.createElement("option");op.value=m.id;op.textContent=m.id;$("method").append(op);}$("method").value=problem.method.id;$("inputs").replaceChildren();for(const k of Object.keys(problem.inputs))fieldEditor($("inputs"),problem.inputs,k,k.replaceAll("_"," "));$("controls").replaceChildren();for(const key of ["tolerances","budget"]){for(const k of Object.keys(problem[key]||{}))fieldEditor($("controls"),problem[key],k,key+" · "+k);}$("sweep-parameter").replaceChildren();for(const [k,v] of Object.entries(problem.inputs))if(typeof v==="number")$("sweep-parameter").append(new Option(k,k));for(const [k,v] of Object.entries(problem.tolerances||{}))if(typeof v==="number")$("sweep-parameter").append(new Option("tolerance · "+k,"tolerances."+k));changed();}
function variantInspector(){
 const rules=variantRules[problem.id];$("variant-panel").hidden=!rules;if(!rules)return;
 const root=$("variant-fields");root.replaceChildren();variantValues={...problem.reference?.variant};
 for(const [key,rule] of Object.entries(rules)){
  const label=document.createElement("label");label.textContent=key;let el;
  if(rule.choices){el=document.createElement("select");rule.choices.forEach(x=>el.append(new Option(x,x)));}
  else{el=document.createElement("input");el.type="number";el.min=rule.min;el.max=rule.max;el.step=rule.type==="integer"?"1":"any";}
  el.value=variantValues[key]??rule.default;variantValues[key]=rule.choices?el.value:Number(el.value);
  el.onchange=()=>{variantValues[key]=rule.choices?el.value:Number(el.value);};label.append(el);root.append(label);
 }
}
$("apply-variant").onclick=async()=>{if(job||!problem)return;try{
 const next=await (await api("/gallery/"+encodeURIComponent(problem.id)+"/variant","POST",variantValues)).json();
 remember();next.revision=problem.revision;problem=next;inspector();message("Analytic fixture regenerated; run to refresh numerical evidence.");
}catch(e){message(e.message);}};
$("open").onclick=()=>{if(!job)$("open-file").click();};
$("open-file").onchange=async()=>{try{const f=$("open-file").files[0];if(!f)return;if(f.size>2*1024*1024)throw Error("Project exceeds size cap");const p=JSON.parse(await f.text());await api("/validate","POST",p);choose(p,false);}catch(e){message(e.message);}finally{$("open-file").value="";}};
function list(root,items,isSaved){root.replaceChildren();for(const p of items){const b=document.createElement("button");b.textContent=p.id+" · "+(p.title||p.kind);b.addEventListener("click",()=>choose(p,isSaved));root.append(b);}}
async function reloadProjects(){list($("projects"),await (await api("/projects")).json(),true);}
async function init(){try{capabilities=(await (await api("/capabilities")).json()).methods;examples=await (await api("/gallery")).json();variantRules=await (await api("/gallery/variants")).json();list($("gallery"),examples,false);await reloadProjects();choose(examples.find(p=>p.id==="Q01")||examples[0]);}catch(e){message(e.message);}}
$("method").addEventListener("change",()=>{remember();problem.method.id=$("method").value;changed();});
$("apply").onclick=()=>{try{const p=JSON.parse($("raw").value);remember();problem=p;inspector();message();}catch(e){message(e.message);}};
$("undo").onclick=()=>{if(undo.length){redo.push(clone(problem));problem=undo.pop();inspector();}};
$("redo").onclick=()=>{if(redo.length){undo.push(clone(problem));problem=redo.pop();inspector();}};
$("new").onclick=()=>{const p=clone(examples.find(p=>p.id==="Q01"));p.id="experiment-"+Date.now();p.title="New experiment";choose(p);};
$("clone").onclick=()=>{if(problem){const p=clone(problem);p.id="experiment-"+Date.now();p.revision=1;choose(p);}};
$("save").onclick=async()=>{try{problem=await (await api(saved?"/projects/"+encodeURIComponent(problem.id):"/projects",saved?"PUT":"POST",problem)).json();saved=true;inspector();await reloadProjects();message("Saved revision "+problem.revision);}catch(e){message(e.message);}};
$("validate").onclick=async()=>{try{const r=await (await api("/validate","POST",problem)).json();message("Valid scientific problem · "+r.digest.slice(0,16));}catch(e){message(e.message);}};
function diagnostics(r){$("diagnostics").replaceChildren();for(const [k,v] of Object.entries({termination:r.termination,acceptance:r.acceptance,...r.diagnostics,...r.resources})){const el=document.createElement("div");el.className="metric";const name=document.createElement("small");name.textContent=k;const value=document.createElement("span");value.textContent=v===null?"Unavailable":typeof v==="number"?Number(v.toPrecision(7)).toString():JSON.stringify(v);el.append(name,value);$("diagnostics").append(el);}}
function fillTable(){
 $("rows").replaceChildren();if(!result)return;const field=$("field").value,v=result.outputs[field];if(!Array.isArray(v))return;
 const size=100;page=Math.max(0,Math.min(page,Math.ceil(v.length/size)-1));$("page-label").textContent=v.length?((page*size+1)+"–"+Math.min((page+1)*size,v.length)+" / "+v.length):"No rows";
 $("prev-page").disabled=page===0;$("next-page").disabled=(page+1)*size>=v.length;
 v.slice(page*size,(page+1)*size).forEach((value,i)=>{const index=i+page*size,tr=document.createElement("tr"),a=document.createElement("td"),b=document.createElement("td");a.textContent=index;b.textContent=JSON.stringify(value);tr.append(a,b);tr.tabIndex=0;
 const select=()=>{selected={field,index};fillTable();drawPreview();};tr.onclick=select;tr.onkeydown=e=>{if(e.key==="Enter")select();};if(selected?.field===field&&selected.index===index)tr.classList.add("selected");$("rows").append(tr);});
}
$("field").onchange=()=>{page=0;selected=null;fillTable();drawPreview();};
$("prev-page").onclick=()=>{page--;fillTable();};$("next-page").onclick=()=>{page++;fillTable();};
function stopPlay(){if(timer){clearInterval(timer);timer=null;}$("play").textContent="Play observations";}
function setupViews(){
 views=NumericalPlot.views(result);$("view").replaceChildren(new Option("Scientific plate","overview"));
 for(const k of Object.keys(views))$("view").append(new Option(k.replaceAll("_"," "),k));
 currentView="overview";zoom=null;selected=null;page=0;stopPlay();$("interactive").hidden=true;$("frame").disabled=true;$("play").disabled=true;
}
function drawPreview(){
 if(!result||currentView==="overview")return;const v=views[currentView];if(!v)return;
 const frame=Number($("frame").value);
 const units=result.provenance?.units||{},u=k=>k+" ["+(units[k]||"unspecified")+"]";
 let data=v,opts={bounds:zoom,selected,scatter:currentView==="eigenvalues"||currentView==="evaluations"||currentView==="samples"&&result.trace.kind==="function_evaluations"};
 if(v.heat){const state=v.states[frame],all=v.states.flat();let lo=Infinity,hi=-Infinity;for(const x of all){lo=Math.min(lo,x);hi=Math.max(hi,x);}const p=Math.max((hi-lo)*.05,1e-9);
  data=[NumericalPlot.series(v.x,state,"recorded field","states")];if(v.reference)data.push(NumericalPlot.series(v.x,v.reference[frame],"analytic reference","reference_values"));opts.bounds=zoom||[v.x[0],v.x[v.x.length-1],lo-p,hi+p];$("plot-note").textContent="Recorded time "+v.times[frame]+" · no interpolated solver steps";
 }else{opts.reveal=frame;$("plot-note").textContent="Recorded data · display reveal only · long series preview decimated, full table/export preserved";}
 if(["trajectory","steps","energy","events"].includes(currentView)){opts.xlabel=u("t");opts.ylabel=currentView==="steps"?u("t"):"state / invariant (see unit metadata)";}
 else if(["samples","approximation","solution","heat","evaluations"].includes(currentView)){opts.xlabel=u("x");opts.ylabel=u(["solution","heat"].includes(currentView)?"solution":"f");}
 else if(currentView==="eigenvalues"){opts.xlabel="Re(lambda)";opts.ylabel="Im(lambda)";}
 plotState=NumericalPlot.plot($("interactive"),data,opts);
}
$("view").onchange=()=>{stopPlay();zoom=null;currentView=$("view").value;const v=views[currentView];$("interactive").hidden=!v;$("figure").hidden=!!v;$("frame").disabled=!v;$("play").disabled=!v;if(v){const n=v.heat?v.states.length:Math.max(...v.map(s=>s.x.length));$("frame").max=Math.max(0,n-1);$("frame").value=v.heat?0:n-1;drawPreview();}else{$("plot-note").textContent="";}};
$("frame").oninput=drawPreview;
$("play").onclick=()=>{if(timer){stopPlay();return;}$("frame").value=0;$("play").textContent="Pause";timer=setInterval(()=>{let i=Number($("frame").value);drawPreview();if(i>=Number($("frame").max))stopPlay();else $("frame").value=i+1;},80);};
$("reset-view").onclick=()=>{zoom=null;drawPreview();};
$("interactive").addEventListener("wheel",e=>{if(!plotState)return;e.preventDefault();const [a,b,c,d]=plotState.bounds,f=e.deltaY>0?1.2:.8,x=(a+b)/2,y=(c+d)/2;zoom=[x-(b-a)*f/2,x+(b-a)*f/2,y-(d-c)*f/2,y+(d-c)*f/2];drawPreview();},{passive:false});
$("interactive").onclick=e=>{if(!plotState)return;const rect=e.currentTarget.getBoundingClientRect(),x=(e.clientX-rect.left)*e.currentTarget.width/rect.width,y=(e.clientY-rect.top)*e.currentTarget.height/rect.height;let best=null,dist=100;
 for(const p of plotState.hit){const d=(p.x-x)**2+(p.y-y)**2;if(d<dist&&p.field){best=p;dist=d;}}
 if(best&&Array.isArray(result.outputs[best.field])){$("field").value=best.field;page=Math.floor(best.index/100);selected={field:best.field,index:best.index};fillTable();drawPreview();}
};
async function plot(){if(!resultId)return;if(currentView!=="overview"){drawPreview();return;}const r=await api("/results/"+resultId+"/figure?theme="+theme+"&view="+encodeURIComponent(currentView));if(plotUrl)URL.revokeObjectURL(plotUrl);plotUrl=URL.createObjectURL(await r.blob());$("figure").src=plotUrl;$("figure").hidden=false;$("empty").hidden=true;}
async function finish(record){if(record.publication_id){await finishPublication(record);return;}if(record.study_id){await finishStudy(record);return;}if(!record.result_id){message(record.message||record.state);status(record.state);return;}resultId=record.result_id;result=await (await api("/results/"+resultId+"/artifact/result.json")).json();diagnostics(result);setupViews();$("field").replaceChildren();for(const [k,v] of Object.entries(result.outputs)){if(Array.isArray(v)){const op=document.createElement("option");op.value=k;op.textContent=k;$("field").append(op);}}fillTable();await plot();let stale=false;try{const v=await (await api("/validate","POST",problem)).json();stale=v.digest!==result.problem_digest;}catch{stale=true;}status(stale?"Stale · "+result.acceptance:result.termination+" · "+result.acceptance);message((result.warnings||[]).join("\n"));}
async function runJob(path,payload){if(job||!problem)return;try{message();status("Running");const rec=await (await api(path,"POST",payload)).json();job=rec.id;setButtons();while(job){const r=await (await api("/jobs/"+job)).json();if(r.progress){const p=r.progress;if(p.completed!==undefined&&p.total!==undefined)status("Rendering "+p.completed+" / "+p.total);else if(p.evaluations!==undefined)status("Running · "+p.evaluations+" evaluations · "+p.iterations+" iterations");}if(!["running","cancelling"].includes(r.state)){job=null;await finish(r);break;}await new Promise(resolve=>setTimeout(resolve,300));}}catch(e){message(e.message);status("Error");}finally{job=null;setButtons();}}
$("run").onclick=()=>runJob("/jobs",problem);
$("cancel").onclick=async()=>{try{if(job)await api("/jobs/"+job+"/cancel","POST",{});}catch(e){message(e.message);}};
async function download(name,path){try{const r=await api(path),url=URL.createObjectURL(await r.blob()),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){message(e.message);}}
for(const [button,name] of [["csv","table.csv"],["npz","arrays.npz"],["json","result.json"]])$(button).onclick=()=>download(name,"/results/"+resultId+"/artifact/"+name);
$("svg").onclick=()=>download("figure.svg","/results/"+resultId+"/figure?theme="+theme+"&view="+encodeURIComponent(currentView));
$("theme").onclick=()=>{theme=theme==="paper"?"dark":"paper";document.body.classList.toggle("dark",theme==="dark");plot().catch(e=>message(e.message));};
async function finishStudy(record){
 studyId=record.study_id;study=await (await api("/studies/"+record.study_id)).json();$("study-export").disabled=false;
 const rows=study.rows.map(row=>row.level+"  |  "+(row.error===null?"FAILED · "+row.failure:row.error.toExponential(6)));
 $("study-rows").textContent="Observed slope: "+(study.slope===null?"undefined":study.slope.toFixed(5))+"\nNorm: "+study.norm+" · "+study.failure_count+" failed levels\n"+rows.join("\n");
 const pts=study.rows.map((r,i)=>[study.h[i],r.error]).filter(([h,e])=>h>0&&e>0);
 $("study-plot").hidden=false;NumericalPlot.plot($("study-plot"),[NumericalPlot.series(pts.map(p=>Math.log10(p[0])),pts.map(p=>Math.log10(p[1])),"measured errors",null)],{xlabel:"log10(h)",ylabel:"log10(error)"});
 status("Study · "+record.state);
}
$("compare").onclick=()=>{try{const levels=$("sweep-levels").value.split(",").map(x=>Number(x.trim())),ref=$("sweep-reference").value.trim();
 if(levels.length<3||levels.some(x=>!Number.isFinite(x)||x<=0))throw Error("At least three positive levels required");
 runJob("/experiments",{base:problem,parameter:$("sweep-parameter").value,levels,reference:ref?Number(ref):null,norm:$("sweep-norm").value,refinement:$("sweep-refinement").value,slope_window:[0,levels.length]});
}catch(e){message(e.message);}};
$("study-export").onclick=()=>{if(study){const u=URL.createObjectURL(new Blob([JSON.stringify(study,null,2)],{type:"application/json"})),a=document.createElement("a");a.href=u;a.download="experiment.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}};
function publicationPlan(){
 const [width,height]=$("pub-size").value.split("x").map(Number);
 return {timeline:{frames:Number($("pub-frames").value),fps:Number($("pub-fps").value),width,height,theme},encode_video:$("pub-video").checked};
}
$("publish").onclick=()=>runJob("/results/"+resultId+"/publish",publicationPlan());
$("publish-study").onclick=()=>runJob("/studies/"+studyId+"/publish",publicationPlan());
$("png").onclick=()=>download("figure.png","/results/"+resultId+"/figure?format=png&theme="+theme+"&view="+encodeURIComponent(currentView));
async function finishPublication(record){
 const ident=record.publication_id,m=await (await api("/publications/"+ident)).json();
 const root=$("publication-files");root.replaceChildren();
 const text=document.createElement("p");text.textContent="Verified publication · "+m.source_kind+" · "+m.result_digest.slice(0,16);root.append(text);
 for(const name of ["publication.json",...Object.keys(m.artifacts)]){
  const button=document.createElement("button");button.textContent=name;button.onclick=()=>download(name,"/publications/"+ident+"/artifact/"+name);root.append(button);
 }
 status("Publication completed");message(m.caption);
}
init();