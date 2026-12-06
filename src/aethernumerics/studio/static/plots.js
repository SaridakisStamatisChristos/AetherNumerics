"use strict";
/* Scientific preview draws only stored numerical arrays. Pan/zoom and frame reveal are presentation-only. */
window.NumericalPlot=(()=>{
const palette=["#167b91","#bc673b","#7674b8","#438957","#bf5778"];
const finite=v=>typeof v==="number"&&Number.isFinite(v);
const indices=n=>Array.from({length:n},(_,i)=>i);
const flatten=x=>Array.isArray(x)?x.flat(Infinity):[x];
function series(x,y,label,field,scatter=false){return {x,y,label,field,scatter};}
function views(r){
 const o=r.outputs,v={};
 if(o.nodes&&o.values)v.samples=[series(o.nodes,o.values,"samples","values")];
 if(o.queries&&o.approximation){v.approximation=[series(o.queries,o.approximation,"approximation","approximation")];if(Array.isArray(o.reference_values))v.approximation.push(series(o.queries,o.reference_values,"analytic reference","reference_values"));}
 if(o.nodes&&o.solution&&!o.states){v.solution=[series(o.nodes,o.solution,"solution","solution")];if(Array.isArray(o.reference_values))v.solution.push(series(o.nodes,o.reference_values,"analytic reference","reference_values"));}
 const states=o.states||o.accepted_states,times=o.times||o.accepted_times,stateField=o.states?"states":"accepted_states";
 if(times&&states?.length&&!o.nodes){
  v.trajectory=states[0].map((_,j)=>series(times,states.map(row=>row[j]),"state "+j,stateField));
  if(o.reference_values&&Array.isArray(o.reference_values[0]))o.reference_values[0].forEach((_,j)=>v.trajectory.push(series(times,o.reference_values.map(row=>row[j]),"reference "+j,"reference_values")));
  if(states[0].length>=2)v.phase=[series(states.map(y=>y[0]),states.map(y=>y[1]),"phase trajectory",stateField)];
  if(o.events?.some(e=>e.times.length)){
   v.events=[...v.trajectory];
   for(const e of o.events)if(e.times.length)for(let j=0;j<states[0].length;j++)v.events.push(series(e.times,e.states.map(row=>row[j]),"event "+e.event_index+" / state "+j,null,true));
  }
 }
 if(o.accepted_times?.length>1)v.steps=[series(o.accepted_times.slice(1),o.accepted_times.slice(1).map((t,i)=>Math.abs(t-o.accepted_times[i])),"actual accepted step sizes","accepted_times")];
 if(o.energy)v.energy=[series(o.times,o.energy,"declared oscillator energy","energy")];
 if(o.brackets?.length){v.brackets=[0,1,2].map((j)=>series(indices(o.brackets.length),o.brackets.map(row=>row[j]),["lower","upper","evaluated candidate"][j],"brackets"));}
 if(o.evaluations?.length)v.evaluations=[series(o.evaluations.map(a=>a[0]),o.evaluations.map(a=>a[1]),"observed evaluations","evaluations")];
 if(o.reference_error!==undefined){const e=flatten(o.reference_error);if(e.every(x=>x===null||finite(x))){v.error=[series(indices(e.length),e,"signed reference error","reference_error")];v.absolute_error=[series(indices(e.length),e.map(x=>x===null?null:Math.abs(x)),"absolute reference error","reference_error")];}}
 if(o.residual){const z=flatten(o.residual).map(x=>x&&typeof x==="object"&&finite(x.re)&&finite(x.im)?Math.hypot(x.re,x.im):x);if(z.every(x=>x===null||finite(x)))v.residual=[series(indices(z.length),z,"original residual (magnitude for complex)","residual")];}
 for(const field of ["history","residual_history"]){if(o[field]?.length)v[field]=[series(indices(o[field].length),o[field],"observed "+field,field)];}
 const singular=o.s||r.diagnostics.singular_values;if(singular?.length)v.spectrum=[series(indices(singular.length),singular,"singular values",o.s?"s":null)];
 if(o.eigenvalues?.length)v.eigenvalues=[series(o.eigenvalues.map(x=>typeof x==="number"?x:x.re),o.eigenvalues.map(x=>typeof x==="number"?0:x.im),"complex eigenvalues","eigenvalues")];
 if(o.nodes&&o.states?.length)v.heat={heat:true,x:o.nodes,states:o.states,times:o.times,reference:o.reference_values};
 return v;
}
function plot(canvas,seriesList,opts={}){
 const ctx=canvas.getContext("2d"),W=canvas.width,H=canvas.height,pad={l:80,r:25,t:30,b:65},dark=document.body.classList.contains("dark");
 const bg=dark?"#17263c":"#f8fafb",fg=dark?"#e2e8f0":"#1d3349";
 ctx.clearRect(0,0,W,H);ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);ctx.font="15px system-ui";ctx.fillStyle=fg;
 const points=seriesList.flatMap(s=>s.x.map((x,i)=>[x,s.y[i]]).filter(([x,y])=>finite(x)&&finite(y)));
 if(!points.length){ctx.fillText("No valid recorded values",pad.l,pad.t+30);return null;}
 let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
 for(const [x,y] of points){x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);}
 if(opts.bounds){[x0,x1,y0,y1]=opts.bounds;}
 if(x0===x1){x0-=.5;x1+=.5;}if(y0===y1){const p=Math.max(Math.abs(y0)*.05,1e-8);y0-=p;y1+=p;}
 const mapx=x=>pad.l+(x-x0)/(x1-x0)*(W-pad.l-pad.r),mapy=y=>H-pad.b-(y-y0)/(y1-y0)*(H-pad.t-pad.b);
 const fmt=x=>Number(x.toPrecision(4)).toString();
 ctx.strokeStyle=dark?"#34465a":"#dce4e9";ctx.lineWidth=1;
 for(let i=0;i<=5;i++){const x=x0+(x1-x0)*i/5,y=y0+(y1-y0)*i/5;ctx.beginPath();ctx.moveTo(mapx(x),pad.t);ctx.lineTo(mapx(x),H-pad.b);ctx.stroke();ctx.beginPath();ctx.moveTo(pad.l,mapy(y));ctx.lineTo(W-pad.r,mapy(y));ctx.stroke();ctx.fillText(fmt(x),mapx(x)-12,H-pad.b+23);ctx.fillText(fmt(y),5,mapy(y)+5);}
 ctx.fillText(opts.xlabel||"recorded coordinate / index",pad.l,H-12);ctx.fillText(opts.ylabel||"recorded value",pad.l,18);
 ctx.save();ctx.beginPath();ctx.rect(pad.l,pad.t,W-pad.l-pad.r,H-pad.t-pad.b);ctx.clip();
 const hit=[];
 seriesList.forEach((s,j)=>{
  const count=opts.reveal===undefined?s.x.length:Math.min(opts.reveal+1,s.x.length),stride=Math.max(1,Math.ceil(count/4000));ctx.strokeStyle=palette[j%palette.length];ctx.fillStyle=ctx.strokeStyle;ctx.lineWidth=2;ctx.beginPath();let started=false;
  for(let i=0;i<count;i+=stride){const x=s.x[i],y=s.y[i];if(!finite(x)||!finite(y)){started=false;continue;}if(i>0&&stride>1&&s.y.slice(Math.max(0,i-stride+1),i).some(v=>!finite(v)))started=false;const a=mapx(x),b=mapy(y);if(started)ctx.lineTo(a,b);else ctx.moveTo(a,b);started=true;hit.push({x:a,y:b,index:i,field:s.field});}
  if(!opts.scatter&&!s.scatter)ctx.stroke();if(count<=100||opts.scatter||s.scatter){for(let i=0;i<count;i+=stride){if(finite(s.x[i])&&finite(s.y[i])){ctx.beginPath();ctx.arc(mapx(s.x[i]),mapy(s.y[i]),3,0,Math.PI*2);ctx.fill();}}}
  if(opts.selected?.field===s.field&&finite(s.x[opts.selected.index])&&finite(s.y[opts.selected.index])){ctx.beginPath();ctx.arc(mapx(s.x[opts.selected.index]),mapy(s.y[opts.selected.index]),7,0,Math.PI*2);ctx.stroke();}
 });
 ctx.restore();let lx=pad.l;
 for(let j=0;j<seriesList.length;j++){const label=seriesList[j].label;ctx.fillStyle=palette[j%palette.length];ctx.fillRect(lx, H-38,12,4);ctx.fillStyle=fg;ctx.fillText(label,lx+16,H-31);lx+=ctx.measureText(label).width+35;if(lx>W-100)break;}
 return {hit,bounds:[x0,x1,y0,y1]};
}
return {views,plot,series};
})();