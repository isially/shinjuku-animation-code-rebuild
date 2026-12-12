from __future__ import annotations
import json,subprocess,sys,time
import os
from pathlib import Path
import numpy as np
CV2_EXTRA_PATH = os.environ.get('CV2_EXTRA_PATH')
if CV2_EXTRA_PATH: sys.path.insert(0,CV2_EXTRA_PATH)
import cv2
FFMPEG=os.environ.get('FFMPEG_EXE','ffmpeg');FFPROBE=os.environ.get('FFPROBE_EXE','ffprobe')
W,H,FPS=960,540,30

def info(path):return json.loads(subprocess.run([FFPROBE,'-v','error','-show_streams','-show_format','-of','json',str(path)],text=True,encoding='utf-8',errors='replace',capture_output=True,check=True).stdout)
def reader(path):return subprocess.Popen([FFMPEG,'-hide_banner','-loglevel','error','-i',str(path),'-map','0:v:0','-vf',f'scale={W}:{H}:flags=area,format=bgr24','-fps_mode','passthrough','-f','rawvideo','pipe:1'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=4*1024*1024)
def frame(p):
 n=W*H*3; z=bytearray()
 while len(z)<n:
  b=p.stdout.read(n-len(z))
  if not b:return None
  z.extend(b)
 return np.frombuffer(z,dtype=np.uint8).reshape(H,W,3)
def score(a,b):
 a=a.astype(np.float32);b=b.astype(np.float32)
 x=cv2.GaussianBlur(a,(11,11),1.5);y=cv2.GaussianBlur(b,(11,11),1.5)
 vx=cv2.GaussianBlur(a*a,(11,11),1.5)-x*x;vy=cv2.GaussianBlur(b*b,(11,11),1.5)-y*y;vxy=cv2.GaussianBlur(a*b,(11,11),1.5)-x*y
 s=((2*x*y+6.5025)*(2*vxy+58.5225))/((x*x+y*y+6.5025)*(vx+vy+58.5225))
 mse=np.mean((a-b)**2);return float(s.mean()),float(10*np.log10(255**2/max(mse,1e-9)))
def main(ref,out):
 ri,oi=info(ref),info(out);rs=next(s for s in ri['streams'] if s['codec_type']=='video');os=next(s for s in oi['streams'] if s['codec_type']=='video');
 a,b=reader(ref),reader(out);items=[];idx=0;start=time.time()
 while True:
  x=frame(a);y=frame(b)
  if x is None or y is None:break
  if idx%30==0: s,p=score(x,y);items.append({'time_s':round(idx/30,3),'ssim':round(s,5),'psnr_db':round(p,2)})
  idx+=1
 ar=a.wait();br=b.wait()
 result={'reference':{'duration_s':float(rs.get('duration',ri['format']['duration'])),'width':rs['width'],'height':rs['height'],'fps':rs['r_frame_rate'],'frames':int(rs['nb_frames'])},'render':{'duration_s':float(os.get('duration',oi['format']['duration'])),'width':os['width'],'height':os['height'],'fps':os['r_frame_rate'],'frames':int(os['nb_frames']),'audio_streams':sum(s['codec_type']=='audio' for s in oi['streams'])},'decoded_pairs':idx,'sample_interval_frames':30,'samples':len(items),'mean_ssim':round(float(np.mean([v['ssim'] for v in items])),5),'mean_psnr_db':round(float(np.mean([v['psnr_db'] for v in items])),2),'elapsed_s':round(time.time()-start,1),'decode_exit_codes':[ar,br],'per_second':items}
 p=Path(out).with_suffix('.audit.json');p.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2));
 if ar or br or idx!=int(os['nb_frames']) or int(os['width'])!=1910 or int(os['height'])!=1080 or os['r_frame_rate']!='30/1' or not result['render']['audio_streams']:raise SystemExit('FAIL: full decode / format / audio contract did not pass')
 print('PASS: all frames decoded, 1080p/30fps, synthesized audio present')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('render',type=Path);a=p.parse_args();main(a.reference,a.render)

