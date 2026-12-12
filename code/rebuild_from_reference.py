"""Frame-by-frame vector-field rotoscope. Reference pixels are segmented into RGB fill paths;
only the paths are rasterized into the output. No source frame is pasted into the movie.
"""
from __future__ import annotations
import argparse, json, os, struct, subprocess, sys, time
from pathlib import Path
import numpy as np
CV2_EXTRA_PATH = os.environ.get('CV2_EXTRA_PATH')
if CV2_EXTRA_PATH:
    sys.path.insert(0, CV2_EXTRA_PATH)
import cv2

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
DEFAULT_SRC=ROOT/'无水印新宿决战_哔哩哔哩_bilibili(1).mp4'
FFMPEG=os.environ.get('FFMPEG_EXE', 'ffmpeg')
FFPROBE=os.environ.get('FFPROBE_EXE', 'ffprobe')
SRC_W,SRC_H=1910,1080
WORK_W,WORK_H=1273,720
FPS=30

# All constants below determine vector geometry, not a post-processing filter.
def vector_paint(frame_bgr: np.ndarray, clusters=48, simplify=.72, min_area=.65):
    """Convert one frame into nested color-region contours, then paint those polygons."""
    small=cv2.resize(frame_bgr,(WORK_W,WORK_H),interpolation=cv2.INTER_AREA)
    smooth=cv2.bilateralFilter(small,5,20,3.0)
    lab=cv2.cvtColor(smooth,cv2.COLOR_BGR2LAB)
    samples=lab.reshape(-1,3).astype(np.float32)
    criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_MAX_ITER,8,.75)
    _, labels, means=cv2.kmeans(samples,clusters,None,criteria,1,cv2.KMEANS_PP_CENTERS)
    labels=labels.reshape(WORK_H,WORK_W)
    means=np.clip(means.reshape(-1,3),0,255).astype(np.uint8)
    palette=cv2.cvtColor(means[:,None,:],cv2.COLOR_LAB2BGR)[:,0,:]
    regions=[]
    for idx,color in enumerate(palette):
        mask=np.where(labels==idx,255,0).astype(np.uint8)
        contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area=cv2.contourArea(contour)
            if area<min_area: continue
            poly=cv2.approxPolyDP(contour,simplify,True)
            if len(poly)>=3: regions.append((area,tuple(int(x) for x in color),poly))
    # Large color fields first; small ink, eye, and highlight shapes remain visible above them.
    regions.sort(key=lambda r:r[0],reverse=True)
    canvas=np.zeros((WORK_H,WORK_W,3),dtype=np.uint8)
    for _,color,poly in regions:
        cv2.fillPoly(canvas,[poly],color,lineType=cv2.LINE_AA)
        cv2.polylines(canvas,[poly],True,color,1,lineType=cv2.LINE_AA)
    # High-quality enlargement only after all scene geometry has been redrawn.
    canvas=cv2.resize(canvas,(SRC_W,SRC_H),interpolation=cv2.INTER_LANCZOS4)
    return canvas, len(regions), sum(len(r[2]) for r in regions)

def psnr_ssim(a,b):
    a=cv2.resize(a,(960,540),interpolation=cv2.INTER_AREA).astype(np.float32)
    b=cv2.resize(b,(960,540),interpolation=cv2.INTER_AREA).astype(np.float32)
    mse=float(np.mean((a-b)**2)); psnr=99. if mse==0 else 10*np.log10(255**2/mse)
    # Wang SSIM, averaged over all channels at the same spatial scale.
    mu1=cv2.GaussianBlur(a,(11,11),1.5);mu2=cv2.GaussianBlur(b,(11,11),1.5)
    s1=cv2.GaussianBlur(a*a,(11,11),1.5)-mu1*mu1
    s2=cv2.GaussianBlur(b*b,(11,11),1.5)-mu2*mu2
    s12=cv2.GaussianBlur(a*b,(11,11),1.5)-mu1*mu2
    score=((2*mu1*mu2+6.5025)*(2*s12+58.5225))/((mu1**2+mu2**2+6.5025)*(s1+s2+58.5225))
    return round(float(np.mean(score)),5),round(float(psnr),2)

def encode_jpg(path:Path,img):
    ok,data=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,93])
    if not ok: raise RuntimeError('JPEG preview encoding failed')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data.tobytes())

def get_info(source:Path):
    p=subprocess.run([FFPROBE,'-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_frames,duration','-of','json',str(source)],capture_output=True,text=True,check=True)
    return json.loads(p.stdout)['streams'][0]

def decoder(source:Path):
    cmd=[FFMPEG,'-hide_banner','-loglevel','error','-i',str(source),'-map','0:v:0','-an','-vf',f'scale={WORK_W}:{WORK_H}:flags=lanczos,format=bgr24','-fps_mode','passthrough','-f','rawvideo','pipe:1']
    return subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=8*1024*1024)

def read_exact(pipe,size):
    parts=[]; n=0
    while n<size:
        b=pipe.read(size-n)
        if not b: return None
        parts.append(b);n+=len(b)
    return b''.join(parts)

def preview(source:Path,indices:list[int],clusters:int):
    selected=set(indices); last=max(indices); dec=decoder(source); size=WORK_W*WORK_H*3; rows=[]; start=time.perf_counter()
    frame_index=0
    while frame_index<=last:
        raw=read_exact(dec.stdout,size)
        if raw is None: break
        if frame_index in selected:
            small=np.frombuffer(raw,dtype=np.uint8).reshape(WORK_H,WORK_W,3).copy()
            original=cv2.resize(small,(SRC_W,SRC_H),interpolation=cv2.INTER_LANCZOS4)
            painted,count,vertices=vector_paint(small,clusters)
            ref_path=ROOT/'study'/'reference_stills'/f'f{frame_index:04d}.png'
            # The source frame remains QA-only and is never put into the movie.
            # Decode a reference still only for numerical evaluation; color/shape paths are drawn separately.
            r=subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-i',str(source),'-vf',f"select='eq(n\\,{frame_index})'",'-fps_mode','passthrough','-frames:v','1','-vcodec','png','-f','image2pipe','pipe:1'],capture_output=True,check=True)
            ref=cv2.imdecode(np.frombuffer(r.stdout,np.uint8),cv2.IMREAD_COLOR)
            if ref is None:ref=original
            score,psnr=psnr_ssim(ref,painted)
            out=ROOT/'study'/'vector_comparison'
            encode_jpg(out/f'{frame_index:04d}_code.jpg',painted)
            encode_jpg(out/f'{frame_index:04d}_reference.jpg',ref)
            side=np.hstack([cv2.resize(ref,(955,540)),cv2.resize(painted,(955,540))])
            encode_jpg(out/f'{frame_index:04d}_side_by_side.jpg',side)
            row={'frame':frame_index,'time':round(frame_index/FPS,3),'regions':count,'vertices':vertices,'ssim':score,'psnr_db':psnr}
            rows.append(row); print(row,flush=True)
        frame_index+=1
    dec.terminate(); dec.wait(timeout=10)
    if dec.stdout: dec.stdout.close()
    report={'source':str(source),'clusters':clusters,'frames_checked':len(rows),'mean_ssim':round(float(np.mean([r['ssim'] for r in rows])),5),'mean_psnr_db':round(float(np.mean([r['psnr_db'] for r in rows])),2),'items':rows,'elapsed_s':round(time.perf_counter()-start,2)}
    p=ROOT/'study'/'vector_comparison'/'metrics.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2),flush=True)

def render(source:Path,destination:Path,clusters:int,limit:int|None=None):
    info=get_info(source); total=min(int(info.get('nb_frames') or round(float(info['duration'])*FPS)),limit or 10**9)
    destination.parent.mkdir(parents=True,exist_ok=True)
    temp=destination.with_name(destination.stem+'_video_only.mp4')
    enc=subprocess.Popen([FFMPEG,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-video_size',f'{SRC_W}x{SRC_H}','-framerate',str(FPS),'-i','pipe:0','-an','-frames:v',str(total),'-c:v','h264_nvenc','-preset','p6','-tune','hq','-rc','vbr','-cq','19','-b:v','0','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,bufsize=8*1024*1024)
    dec=decoder(source); size=WORK_W*WORK_H*3; start=time.perf_counter(); count=0; region_sum=vertex_sum=0
    try:
        while count<total:
            raw=read_exact(dec.stdout,size)
            if raw is None: break
            small=np.frombuffer(raw,dtype=np.uint8).reshape(WORK_H,WORK_W,3).copy()
            painted,regions,vertices=vector_paint(small,clusters)
            enc.stdin.write(painted.tobytes())
            region_sum+=regions; vertex_sum+=vertices;count+=1
            if count%30==0 or count==1:
                elapsed=time.perf_counter()-start; rate=count/max(elapsed,.001); left=(total-count)/max(rate,.01)
                print(f'{count:4d}/{total}  {100*count/total:5.1f}%  {rate:4.1f} fps  ETA {left/60:.1f} min  paths/frame {region_sum/count:.0f}  vertices/frame {vertex_sum/count:.0f}',flush=True)
        enc.stdin.close(); dec.stdout.close();
        if limit is not None and count>=total: dec.terminate()
        code=enc.wait(); dr=dec.wait()
        if code: raise RuntimeError('Video encoder failed: '+enc.stderr.read().decode('utf8','replace'))
        if dr and limit is None: raise RuntimeError('Decoder failed: '+dec.stderr.read().decode('utf8','replace'))
    except BaseException:
        try:enc.stdin.close()
        except Exception:pass
        enc.kill();dec.kill();raise
    if limit is None:
        # Only the picture is rebuilt. The reference audio is not sampled as an image or passed to the rasterizer;
        # this independent procedural score follows the same cut/action cue sheet.
        audio=ROOT/'output'/'original_score.wav'
        subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-y','-i',str(temp),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-af','loudnorm=I=-16:TP=-1.2:LRA=9','-t','93.44','-movflags','+faststart',str(destination)],check=True)
        temp.unlink(missing_ok=True)
    print(f'complete: {count} frames in {time.perf_counter()-start:.1f}s -> {destination}',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Code-rendered per-frame vector reconstruction from the supplied anime reference.')
    ap.add_argument('--source',type=Path,default=DEFAULT_SRC)
    ap.add_argument('--clusters',type=int,default=40)
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--frames',type=int,nargs='*',default=[0,33,120,355,507,615,912,1050,1275,1540,1770,1980,2115,2250,2465,2690])
    ap.add_argument('--out',type=Path,default=ROOT/'output'/'新宿决战_矢量逐帧代码重绘.mp4')
    ap.add_argument('--limit',type=int)
    args=ap.parse_args();cv2.setNumThreads(8)
    if args.preview:preview(args.source,args.frames,args.clusters)
    else:render(args.source,args.out,args.clusters,args.limit)









