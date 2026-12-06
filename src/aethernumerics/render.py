"""Data-driven CPU figures and frame-addressed animations."""
from pathlib import Path
import math
import hashlib
import json
import shutil
import subprocess
import tempfile
from fractions import Fraction
import numpy as np
from .core import canonical,Result,Contract

class RenderSpec(Contract):
    theme: str = "paper"
    width: int = 1920
    height: int = 1080
    dpi: int = 120
    frame: int | None = None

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
    if "magnitude" in o:
        z=np.asarray(o["magnitude"],dtype=float)
        im=ax.pcolormesh(o["real"],o["imag"],np.ma.masked_invalid(z),shading="auto",cmap="viridis")
        ax.contour(o["real"],o["imag"],z,levels=[1],colors=["white"])
        fig.colorbar(im,ax=ax,label="|R(z)|");ax.set_xlabel("Re(z)");ax.set_ylabel("Im(z)")
    elif "nodes" in o and "states" in o:
        z=np.asarray(o["states"]);t=np.asarray(o["times"]);x=np.asarray(o["nodes"])
        if spec.frame is None:
            im=ax.pcolormesh(x,t,z,shading="auto",cmap="coolwarm",vmin=-max(np.max(abs(z)),1e-300),vmax=max(np.max(abs(z)),1e-300));fig.colorbar(im,ax=ax,label=_label(r,"solution"))
            ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"t"))
        else:
            i=min(spec.frame,len(t)-1);ax.plot(x,z[i],color=accent,label="numerical")
            if ref is not None:ax.plot(x,ref[i],"--",label="reference")
            lo,hi=float(z.min()),float(z.max());pad=max((hi-lo)*.05,1e-12);ax.set_ylim(lo-pad,hi+pad)
            ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"solution"));ax.set_title(f"Recorded time {t[i]:.6g}",color=fg)
    elif "accepted_times" in o:
        t=np.asarray(o["times"]);z=np.asarray(o["states"])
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
        ax.plot(k,b[:i,2],".-",color=accent,label="evaluated midpoint")
        ax.set_xlabel("observed bisection iteration");ax.set_ylabel(_label(r,"x"));ax.set_xlim(0,max(len(b)-1,1));ax.set_ylim(b[:,0].min(),b[:,1].max())
    elif "queries" in o:
        ax.plot(o["queries"],o["approximation"],color=accent,label="approximation")
        ax.scatter(o["nodes"],o["values"],s=18,label="samples")
        if ref is not None:ax.plot(o["queries"],ref,"--",label="reference")
        ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"f"))
    elif "matrix" in o:
        A=np.asarray(_complex(o["matrix"]));Z=abs(A) if np.iscomplexobj(A) else A
        im=ax.imshow(Z,aspect="auto",cmap="viridis");fig.colorbar(im,ax=ax,label="|A|" if np.iscomplexobj(A) else "A")
        ax.set_xlabel("column");ax.set_ylabel("row")
        if d.get("condition_2") is not None:ax.set_title(f"{r.method} · condition₂={d['condition_2']:.3g} · rank={d['rank']}",color=fg)
    elif "nodes" in o and "solution" in o:
        ax.plot(o["nodes"],o["solution"],color=accent,label="numerical")
        if ref is not None:ax.plot(o["nodes"],ref,"--",label="reference")
        ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"solution"))
    elif "nodes" in o and "values" in o:
        x=np.asarray(o["nodes"]);y=np.asarray(o["values"]);i=len(x) if spec.frame is None else min(spec.frame+1,len(x))
        if r.trace.get("kind")=="function_evaluations":ax.scatter(x[:i],y[:i],s=12,color=accent,label="observed evaluations")
        else:
            ax.plot(x[:i],y[:i],".-",color=accent,label="sampled values")
            if r.method=="trapezoid":ax.fill_between(x[:i],y[:i],0,alpha=.25,color=accent)
        if len(x)>1:ax.set_xlim(x.min(),x.max())
        ax.set_xlabel(_label(r,"x"));ax.set_ylabel(_label(r,"f"))
    elif "residual_history" in o or "history" in o:
        hist=np.asarray(o.get("residual_history",o.get("history",[])),dtype=float)
        if hist.size:
            valid=hist>0;ax.semilogy(np.arange(len(hist))[valid],hist[valid],color=accent,label="observed residual")
            ax.set_title(f"{r.method} · {np.count_nonzero(~valid)} nonpositive values omitted from log axis",color=fg)
        else:ax.plot(np.asarray(o.get("solution",[])),label="solution")
        ax.set_xlabel("observation index")
    elif "evaluations" in o:
        points=np.asarray(o["evaluations"]);ax.scatter(points[:,0],points[:,1],color=accent,label="observed evaluations")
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

def animate(result,out,*,frames=450,fps=30,width=1280,height=720,cancel=None):
    if type(frames) is not int or not 1<=frames<=1800 or type(fps) is not int or not 1<=fps<=60:raise ValueError("invalid timeline")
    r=Result.model_validate(result);o=r.outputs
    count=len(o.get("brackets") or o.get("times") or o.get("nodes") or [])
    if count<2:raise ValueError("result has no supported recorded sequence")
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".frames-",dir=out.parent));records=[]
    try:
        for i in range(frames):
            if cancel and cancel():raise InterruptedError("animation cancelled")
            source=(i*(count-1))//max(frames-1,1);name=f"frame-{i:06}.png"
            render(r,{"width":width,"height":height,"frame":source},stage/name)
            records.append({"index":i,"source_index":source,"file":name,"sha256":hashlib.sha256((stage/name).read_bytes()).hexdigest()})
        manifest={"schema":"numerics.frames/v1","result_digest":r.scientific_digest(),"problem_digest":r.problem_digest,"fps":fps,"frames":frames,"duration":str(Fraction(frames,fps)),
                  "width":width,"height":height,"interpolation":"none; recorded samples held","records":records}
        (stage/"manifest.json").write_bytes(canonical(manifest))
        if out.exists():raise FileExistsError(out)
        stage.rename(out)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return out

def video(frames,out):
    ffmpeg=shutil.which("ffmpeg");ffprobe=shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:raise RuntimeError("FFmpeg/ffprobe unavailable; PNG frames remain usable")
    root=Path(frames).resolve();out=Path(out).resolve()
    if out.suffix.lower()!=".mp4" or out.exists():raise ValueError("new MP4 destination required")
    m=json.loads((root/"manifest.json").read_bytes());n=m["frames"]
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
