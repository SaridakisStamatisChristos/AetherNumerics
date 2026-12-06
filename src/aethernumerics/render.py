"""Data-driven CPU figures and frame-addressed animations."""
from pathlib import Path
import math
import hashlib
import json
import shutil
import subprocess
import tempfile
from fractions import Fraction
from typing import Literal,Annotated
from pydantic import Field,StrictInt
import numpy as np
from .core import canonical,Result,Contract

class RenderSpec(Contract):
    theme: str = "paper"
    width: int = 1920
    height: int = 1080
    dpi: int = 120
    frame: int | None = None
    view: str = "overview"

class FramePlan(Contract):
    frames: Annotated[StrictInt,Field(ge=1,le=1800)] = 450
    fps: Annotated[StrictInt,Field(ge=1,le=60)] = 30
    width: Annotated[StrictInt,Field(ge=320,le=3840)] = 1280
    height: Annotated[StrictInt,Field(ge=240,le=2160)] = 720
    theme: Literal["paper","dark"] = "paper"

def _mpl():
    import matplotlib
    matplotlib.use("Agg",force=True)
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    return Figure,FigureCanvasAgg

def _label(result,name):
    return name+" ["+result.provenance.get("units",{}).get(name,"unspecified")+"]"

def _complex(v):
    if isinstance(v,dict):return complex(v["re"],v["im"])
    if isinstance(v,list):return [_complex(x) for x in v]
    return v

def frame_sequence(result):
    o=result.outputs
    for field,kind in (("convergence_h","recorded_refinements"),("brackets","observed_brackets"),
                       ("times","recorded_output_samples"),("accepted_times","observed_accepted_steps"),("magnitude","sampled_stability_rows"),
                       ("queries","approximation_query_reveal"),("nodes","recorded_node_reveal"),
                       ("evaluations","observed_evaluations"),("residual_history","observed_residuals"),
                       ("history","observed_residuals")):
        v=o.get(field)
        if isinstance(v,(list,tuple)) and len(v)>=2:return kind,len(v)
    raise ValueError("result has no supported recorded sequence")

def _fixed_range(ax,x,y):
    x=np.asarray(x,dtype=float);y=np.asarray(y,dtype=float)
    x=x[np.isfinite(x)];y=y[np.isfinite(y)]
    if x.size:
        lo,hi=float(x.min()),float(x.max());pad=max((hi-lo)*.025,abs(lo)*1e-12,1e-15)
        ax.set_xlim(lo-pad,hi+pad)
    if y.size:
        lo,hi=float(y.min()),float(y.max());pad=max((hi-lo)*.05,abs(lo)*1e-12,1e-15)
        ax.set_ylim(lo-pad,hi+pad)

def plot_series(result,view):
    """Coordinates for the exported linked-data views, without new solver calls."""
    o=result.outputs;d=result.diagnostics
    def series(x,y,label,field):
        return {"x":list(x),"y":list(y),"label":label,"field":field}
    def indices(x):return list(range(len(x)))
    if view=="samples" and "nodes" in o and "values" in o:
        return [series(o["nodes"],o["values"],"recorded samples","values")]
    if view=="approximation" and "queries" in o:
        z=[series(o["queries"],o["approximation"],"approximation","approximation")]
        if isinstance(o.get("reference_values"),(list,tuple)):z.append(series(o["queries"],o["reference_values"],"analytic reference","reference_values"))
        return z
    if view=="solution" and "nodes" in o and "solution" in o and "states" not in o:
        z=[series(o["nodes"],o["solution"],"solution","solution")]
        if isinstance(o.get("reference_values"),(list,tuple)):z.append(series(o["nodes"],o["reference_values"],"analytic reference","reference_values"))
        return z
    if view in ("trajectory","phase","events") and ("times" in o or "accepted_times" in o) and "nodes" not in o:
        t=o.get("times",o.get("accepted_times"));v=np.asarray(o.get("states",o.get("accepted_states")))
        if v.ndim!=2 or not v.size:raise ValueError("empty trajectory")
        if view=="phase":
            if v.shape[1]<2:raise ValueError("phase plot requires two states")
            return [series(v[:,0],v[:,1],"state 0 / state 1","states" if "states" in o else "accepted_states")]
        z=[series(t,v[:,j],"state "+str(j),"states" if "states" in o else "accepted_states") for j in range(v.shape[1])]
        if "reference_values" in o:
            ref=np.asarray(o["reference_values"])
            if ref.shape==v.shape:z.extend(series(t,ref[:,j],"reference "+str(j),"reference_values") for j in range(v.shape[1]))
        if view=="events":
            for event in o.get("events",[]):
                if event["times"]:
                    for j in range(v.shape[1]):
                        item=series(event["times"],[row[j] for row in event["states"]],"event "+str(event["event_index"])+" / state "+str(j),"events")
                        item["scatter"]=True;z.append(item)
        return z
    if view=="steps" and len(o.get("accepted_times",[]))>1:
        t=o["accepted_times"];return [series(t[1:],np.abs(np.diff(t)),"actual accepted step sizes","accepted_times")]
    if view=="energy" and "energy" in o:return [series(o["times"],o["energy"],"declared energy","energy")]
    if view=="brackets" and o.get("brackets"):
        b=np.asarray(o["brackets"]);return [series(indices(b),b[:,j],label,"brackets") for j,label in enumerate(("lower","upper","evaluated candidate"))]
    if view=="evaluations" and o.get("evaluations"):
        e=np.asarray(o["evaluations"]);return [series(e[:,0],e[:,1],"observed evaluations","evaluations")]
    if view=="eigenvalues" and "eigenvalues" in o:
        v=np.asarray(_complex(o["eigenvalues"]));return [series(v.real,v.imag,"complex eigenvalues","eigenvalues")]
    if view=="spectrum":
        v=o.get("s",d.get("singular_values"))
        if v:return [series(indices(v),v,"singular values","s" if "s" in o else "singular_values")]
    field={"error":"reference_error","absolute_error":"reference_error","residual":"residual",
           "history":"history","residual_history":"residual_history"}.get(view)
    if field and field in o:
        v=np.asarray(_complex(o[field]))
        if np.iscomplexobj(v):v=np.abs(v)
        elif view=="absolute_error":v=np.abs(v)
        v=v.ravel()
        return [series(indices(v),v,"absolute reference error" if view=="absolute_error" else field,field)]
    raise ValueError("unsupported view for this result")

def figure(result,spec=None):
    spec=RenderSpec.model_validate(spec or {})
    if not (320<=spec.width<=3840 and 240<=spec.height<=2160 and 72<=spec.dpi<=200):raise ValueError("invalid render dimensions")
    if spec.theme not in ("paper","dark"):raise ValueError("unsupported theme")
    r=Result.model_validate(result);o=r.outputs;d=r.diagnostics
    Figure,Canvas=_mpl();dark=spec.theme=="dark"
    bg="#101a2d" if dark else "#f7f6f1";fg="#e2e8f0" if dark else "#17263c";accent="#4fb6c5" if dark else "#145f7a"
    fig=Figure(figsize=(spec.width/spec.dpi,spec.height/spec.dpi),dpi=spec.dpi,facecolor=bg);Canvas(fig)
    ax=fig.add_subplot(111);ax.set_facecolor(bg)
    ax.tick_params(colors=fg);ax.xaxis.label.set_color(fg);ax.yaxis.label.set_color(fg)
    for spine in ax.spines.values():spine.set_color(fg)
    ax.grid(alpha=.15)
    ax.set_title(r.method.replace("-"," ").title()+" · "+r.termination+" / "+r.acceptance,color=fg)
    ref=o.get("reference_values")
    if spec.frame is not None:
        kind,count=frame_sequence(r)
        if not 0<=spec.frame<count:raise ValueError("frame outside recorded sequence")
    if spec.view not in ("overview","heat"):
        data=plot_series(r,spec.view)
        for k,item in enumerate(data):
            x=np.asarray(item["x"],dtype=float);y=np.asarray(item["y"],dtype=float)
            scatter=spec.view in ("eigenvalues","evaluations") or item.get("scatter",False)
            ax.plot(x,y,marker="o" if scatter else None,
                    linestyle="none" if scatter else "-",label=item["label"])
        if spec.view in ("eigenvalues",):ax.set_xlabel("Re(lambda)");ax.set_ylabel("Im(lambda)")
        elif spec.view in ("samples","approximation","solution","evaluations"):
            ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"solution" if spec.view=="solution" else "f"))
        elif spec.view in ("trajectory","steps","energy","events"):
            ax.set_xlabel(_label(r,"t"));ax.set_ylabel("state / step / invariant (see unit metadata)")
        elif spec.view=="phase":ax.set_xlabel("state 0");ax.set_ylabel("state 1")
        else:ax.set_xlabel("recorded index");ax.set_ylabel(spec.view.replace("_"," "))
    elif "convergence_h" in o:
        x=np.asarray(o["convergence_h"],dtype=float);e=np.asarray(o["convergence_error"],dtype=float)
        ok=np.isfinite(e)&(e>0)&(x>0);i=len(x) if spec.frame is None else spec.frame+1
        y=np.where(ok,e,np.nan)
        ax.loglog(x[:i],y[:i],".-",color=accent,label="observed error")
        if np.any(ok):
            ax.set_xlim(x[ok].min()*.8,x[ok].max()*1.25)
            lo,hi=y[ok].min(),y[ok].max();ax.set_ylim(lo*.8,hi*1.25)
        ax.set_xlabel("declared refinement scale h");ax.set_ylabel("declared error norm")
        ax.set_title(f"Recorded refinement · slope {d.get('slope')} · {int(np.count_nonzero(~ok))} invalid/nonpositive excluded",color=fg)
    elif "magnitude" in o:
        z=np.asarray(o["magnitude"],dtype=float)
        finite_z=z[np.isfinite(z)]
        vmax=max(float(finite_z.max()),1.) if finite_z.size else 1.
        shown=z.copy()
        if spec.frame is not None:shown[spec.frame+1:,:]=np.nan
        im=ax.pcolormesh(o["real"],o["imag"],np.ma.masked_invalid(shown),shading="auto",cmap="viridis",vmin=0,vmax=vmax)
        if spec.frame is None:ax.contour(o["real"],o["imag"],z,levels=[1],colors=["white"])
        else:ax.set_title("Recorded stability grid rows revealed; not solver iterations",color=fg)
        fig.colorbar(im,ax=ax,label="|R(z)|");ax.set_xlabel("Re(z)");ax.set_ylabel("Im(z)")
    elif "nodes" in o and "states" in o:
        z=np.asarray(o["states"]);t=np.asarray(o["times"]);x=np.asarray(o["nodes"])
        if spec.frame is None and spec.view!="heat":
            im=ax.pcolormesh(x,t,z,shading="auto",cmap="coolwarm",vmin=-max(np.max(abs(z)),1e-300),vmax=max(np.max(abs(z)),1e-300));fig.colorbar(im,ax=ax,label=_label(r,"solution"))
            ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"t"))
        else:
            i=len(t)-1 if spec.frame is None else spec.frame;ax.plot(x,z[i],color=accent,label="numerical")
            if ref is not None:ax.plot(x,ref[i],"--",label="reference")
            lo,hi=float(z.min()),float(z.max());pad=max((hi-lo)*.05,1e-12);ax.set_ylim(lo-pad,hi+pad)
            ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"solution"));ax.set_title(f"Recorded time {t[i]:.6g}",color=fg)
    elif "accepted_times" in o:
        accepted=spec.frame is not None and kind=="observed_accepted_steps"
        t=np.asarray(o["accepted_times"] if accepted else o.get("times",o["accepted_times"]))
        z=np.asarray(o["accepted_states"] if accepted else o.get("states",o.get("accepted_states")))
        if accepted:ref=None
        i=len(t) if spec.frame is None else min(spec.frame+1,len(t))
        for j in range(z.shape[1] if z.ndim==2 else 0):
            ax.plot(t[:i],z[:i,j],label=f"state {j}")
            if ref is not None:ax.plot(t[:i],np.asarray(ref)[:i,j],"--",alpha=.7,label=f"reference {j}")
        ax.set_xlabel(_label(r,"t"));ax.set_ylabel("state (see unit metadata)")
        if len(t)>1:ax.set_xlim(min(t),max(t))
        if z.size:
            lo,hi=float(z.min()),float(z.max());pad=max((hi-lo)*.05,1e-12);ax.set_ylim(lo-pad,hi+pad)
    elif "brackets" in o and o["brackets"]:
        b=np.asarray(o["brackets"]);i=len(b) if spec.frame is None else min(spec.frame+1,len(b))
        k=np.arange(i);ax.fill_between(k,b[:i,0],b[:i,1],alpha=.25,color=accent,label="retained bracket")
        if i==1:ax.vlines(0,b[0,0],b[0,1],color=accent,linewidth=4,alpha=.65)
        ax.plot(k,b[:i,2],".-",color=accent,label="evaluated midpoint")
        ax.set_xlabel("observed bisection iteration");ax.set_ylabel(_label(r,"x"));ax.set_xlim(0,max(len(b)-1,1));ax.set_ylim(b[:,0].min(),b[:,1].max())
    elif "queries" in o:
        i=len(o["queries"]) if spec.frame is None else spec.frame+1
        ax.plot(o["queries"][:i],o["approximation"][:i],color=accent,label="approximation")
        ax.scatter(o["nodes"],o["values"],s=18,label="samples")
        if ref is not None:ax.plot(o["queries"],ref,"--",label="reference")
        _fixed_range(ax,o["queries"],list(o["approximation"])+list(o["values"])+(list(ref) if ref is not None else []))
        ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"f"))
    elif "matrix" in o:
        A=np.asarray(_complex(o["matrix"]));Z=abs(A) if np.iscomplexobj(A) else A
        im=ax.imshow(Z,aspect="auto",cmap="viridis");fig.colorbar(im,ax=ax,label="|A|" if np.iscomplexobj(A) else "A")
        ax.set_xlabel("column");ax.set_ylabel("row")
        if d.get("condition_2") is not None:ax.set_title(f"{r.method} · condition₂={d['condition_2']:.3g} · rank={d['rank']}",color=fg)
    elif "nodes" in o and "solution" in o:
        i=len(o["nodes"]) if spec.frame is None else spec.frame+1
        ax.plot(o["nodes"][:i],o["solution"][:i],color=accent,label="numerical")
        if ref is not None:ax.plot(o["nodes"],ref,"--",label="reference")
        _fixed_range(ax,o["nodes"],list(o["solution"])+(list(ref) if ref is not None else []))
        ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"solution"))
    elif o.get("nodes") and o.get("values"):
        x=np.asarray(o["nodes"]);y=np.asarray(o["values"]);i=len(x) if spec.frame is None else min(spec.frame+1,len(x))
        if r.trace.get("kind")=="function_evaluations":ax.scatter(x[:i],y[:i],s=12,color=accent,label="observed evaluations")
        else:
            ax.plot(x[:i],y[:i],".-",color=accent,label="sampled values")
            if r.method=="trapezoid":ax.fill_between(x[:i],y[:i],0,alpha=.25,color=accent)
        if len(x)>1:_fixed_range(ax,x,np.r_[y,0.] if r.method=="trapezoid" else y)
        ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"f"))
    elif "residual_history" in o or "history" in o:
        hist=np.asarray(o.get("residual_history",o.get("history",[])),dtype=float)
        if hist.size:
            valid=hist>0;i=len(hist) if spec.frame is None else spec.frame+1
            ax.semilogy(np.arange(len(hist))[:i],np.where(valid,hist,np.nan)[:i],color=accent,label="observed residual")
            ax.set_xlim(0,max(1,len(hist)-1))
            if np.any(valid):ax.set_ylim(hist[valid].min()*.8,hist[valid].max()*1.25)
            ax.set_title(f"{r.method} · {np.count_nonzero(~valid)} nonpositive values omitted from log axis",color=fg)
        else:ax.plot(np.asarray(o.get("solution",[])),label="solution")
        ax.set_xlabel("observation index")
    elif o.get("evaluations"):
        points=np.asarray(o["evaluations"]);i=len(points) if spec.frame is None else spec.frame+1
        ax.scatter(points[:i,0],points[:i,1],color=accent,label="observed evaluations");_fixed_range(ax,points[:,0],points[:,1])
        ax.axhline(0,color=fg,alpha=.5);ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"f"))
    else:
        ax.axis("off");ax.text(.5,.55,r.termination,ha="center",va="center",fontsize=24,color=fg,transform=ax.transAxes)
        ax.text(.5,.35,"\n".join(r.warnings)[:300] or "No plottable data in this result.",ha="center",wrap=True,color=fg,transform=ax.transAxes)
    handles,labels=ax.get_legend_handles_labels()
    if handles:ax.legend(loc="best")
    fig.text(.02,.015,"Scientific result "+r.problem_digest[:16]+" · "+str(d.get("reference_formula","no analytic comparison"))+" · "+r.acceptance,color=fg,fontsize=9)
    fig.tight_layout(rect=(0,.04,1,1))
    return fig

def render(result,spec,out):
    out=Path(out)
    if out.suffix.lower() not in (".svg",".png"):raise ValueError("render supports SVG or PNG")
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    fig=figure(result,spec)
    with tempfile.NamedTemporaryFile(suffix=out.suffix,dir=out.parent,delete=False) as f:tmp=Path(f.name)
    try:
        fig.savefig(tmp,format=out.suffix[1:],facecolor=fig.get_facecolor(),metadata={"Date":None} if out.suffix==".svg" else {"Software":"AetherNumerics"})
        if out.exists():raise FileExistsError(out)
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True);fig.clear()
    return out

def animate(result,out,*,frames=450,fps=30,width=1280,height=720,theme="paper",cancel=None,progress=None):
    plan=FramePlan(frames=frames,fps=fps,width=width,height=height,theme=theme)
    r=Result.model_validate(result);kind,count=frame_sequence(r)
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".frames-",dir=out.parent));records=[];previous_source=None;previous_file=None;total_bytes=0
    disk_limit=1024**3
    if shutil.disk_usage(out.parent).free<min(disk_limit,frames*width*height//4):
        shutil.rmtree(stage);raise OSError("insufficient free disk for requested frame plan")
    try:
        for i in range(frames):
            if cancel and cancel():raise InterruptedError("animation cancelled")
            source=(i*(count-1))//max(frames-1,1);name=f"frame-{i:06}.png"
            if source==previous_source:shutil.copyfile(previous_file,stage/name)
            else:render(r,{"width":width,"height":height,"frame":source,"theme":theme},stage/name)
            previous_source=source;previous_file=stage/name
            total_bytes+=(stage/name).stat().st_size
            if total_bytes>disk_limit:raise OSError("frame output exceeded 1 GiB disk budget")
            records.append({"index":i,"source_index":source,"file":name,"sha256":hashlib.sha256((stage/name).read_bytes()).hexdigest()})
            if progress:progress({"completed":i+1,"total":frames})
        manifest={"schema":"numerics.frames/v1","result_digest":r.scientific_digest(),"problem_digest":r.problem_digest,"fps":fps,"frames":frames,"duration":str(Fraction(frames,fps)),
                  "width":width,"height":height,"theme":theme,"source_kind":kind,"source_count":count,"frame_bytes":total_bytes,"interpolation":"none; recorded samples held","records":records}
        (stage/"manifest.json").write_bytes(canonical(manifest))
        if out.exists():raise FileExistsError(out)
        stage.rename(out)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return out

def verify_frames(root,result=None):
    root=Path(root)
    if root.is_symlink():raise ValueError("symlink frame directory")
    mf=root/"manifest.json"
    if mf.is_symlink() or mf.stat().st_size>2*1024*1024:raise ValueError("invalid frame manifest")
    m=json.loads(mf.read_bytes())
    if m.get("schema")!="numerics.frames/v1":raise ValueError("unsupported frame manifest")
    p=FramePlan.model_validate({k:m[k] for k in ("frames","fps","width","height","theme")})
    n=p.frames;count=m["source_count"]
    if type(count) is not int or count<2 or len(m["records"])!=n or m["duration"]!=str(Fraction(n,p.fps)):
        raise ValueError("frame timeline mismatch")
    if result is not None:
        r=Result.model_validate(result);kind,expected=frame_sequence(r)
        if m["result_digest"]!=r.scientific_digest() or m["problem_digest"]!=r.problem_digest or count!=expected or m["source_kind"]!=kind:
            raise ValueError("frame scientific source mismatch")
    from PIL import Image
    names={"manifest.json"}
    for i,rec in enumerate(m["records"]):
        name=f"frame-{i:06}.png";names.add(name);f=root/name
        expected=i*(count-1)//max(n-1,1)
        if rec["index"]!=i or rec["source_index"]!=expected or rec["file"]!=name or f.is_symlink() or f.stat().st_size>32*1024*1024:
            raise ValueError("invalid frame record")
        if hashlib.sha256(f.read_bytes()).hexdigest()!=rec["sha256"]:raise ValueError("frame integrity failure")
        with Image.open(f) as im:
            if im.format!="PNG" or im.size!=(p.width,p.height):raise ValueError("frame image format or dimensions mismatch")
            im.verify()
    if {x.name for x in root.iterdir()}!=names:raise ValueError("unexpected frame directory members")
    return m

def video(frames,out):
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:raise RuntimeError("FFmpeg/ffprobe unavailable; PNG frames remain usable")
    root=Path(frames).resolve();out=Path(out).resolve()
    if out.suffix.lower()!=".mp4" or out.exists():raise ValueError("new MP4 destination required")
    m=verify_frames(root);n=m["frames"]
    if m["schema"]!="numerics.frames/v1" or type(n) is not int or not 1<=n<=1800 or len(m["records"])!=n:raise ValueError("invalid frame manifest")
    fps=m["fps"]
    if type(fps) is not int or not 1<=fps<=60 or any(m[k]%2 for k in ("width","height")):raise ValueError("invalid video profile")
    for i,rec in enumerate(m["records"]):
        name=f"frame-{i:06}.png";f=root/name
        if rec["index"]!=i or rec["file"]!=name or f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest()!=rec["sha256"]:raise ValueError("frame integrity failure")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dest=Path(tmp)/"video.mp4"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-framerate",str(fps),"-i",str(root/"frame-%06d.png"),
                        "-frames:v",str(n),"-c:v","libx264","-pix_fmt","yuv420p","-an",str(dest)],check=True,timeout=300)
        raw=subprocess.check_output([ffprobe,"-v","error","-select_streams","v:0","-count_frames","-show_streams","-of","json",str(dest)],timeout=30)
        s=json.loads(raw)["streams"][0]
        if int(s["nb_read_frames"])!=n or s["width"]!=m["width"] or s["height"]!=m["height"] or abs(float(s["duration"])-n/fps)>1/fps:raise ValueError("encoded video disagrees with timeline")
        dest.replace(out)
    return {"path":str(out),"frames":n,"duration":float(s["duration"]),"width":s["width"],"height":s["height"]}
