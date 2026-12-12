import numpy as np, wave, os
from math import pi
sr=48000; dur=93.44; n=int(sr*dur); t=np.arange(n,dtype=np.float32)/sr
rng=np.random.default_rng(240612)
# cinematic score in D minor: bowed-synth pads, low pulses, breathy noise and original impacts
progress=[(0,146.83,174.61,220.00),(5.8,116.54,146.83,174.61),(13.8,130.81,155.56,196.00),(19.5,110.00,130.81,164.81),(28.8,98.00,123.47,146.83),(37.0,116.54,146.83,174.61),(44.6,130.81,155.56,196.00),(51.0,103.83,130.81,155.56),(61.1,116.54,146.83,174.61),(70.3,98.00,123.47,146.83),(79.2,110.00,130.81,164.81),(88.1,130.81,164.81,196.00)]
idx=np.zeros(n,np.int16)
for k,(tm,*_) in enumerate(progress): idx[t>=tm]=k
freqs=np.array([x[1:] for x in progress],np.float32)[idx]
# slow swelling pad chords, sine fundamentals + softly bowed upper partials
mod=(.52+.24*np.sin(2*pi*.115*t)+.14*np.sin(2*pi*.071*t+1)).astype(np.float32)
pad=np.zeros(n,np.float32)
for j in range(3):
 f=freqs[:,j]
 pad+=np.sin(2*pi*f*t+.28*np.sin(2*pi*.07*t+j))*.075
 pad+=np.sin(2*pi*f*2.004*t+0.5*np.sin(2*pi*.05*t+j))*0.018
pad*=mod
# pulse train every 0.77 sec; accents loosen and widen into action sections
period=.77; beat=(t%period); beatno=np.floor(t/period).astype(np.int32)
# low cinematic thump: exponentially bending oscillator
kickenv=np.exp(-beat*10.5)*(beat<.39)
kick=np.sin(2*pi*(47*beat-9*beat**2))*kickenv*.25
# controlled upper heartbeat/snare noise, only alternating accented pulse
noise=rng.normal(0,1,n).astype(np.float32)
sm=np.convolve(noise,np.ones(24,np.float32)/24,mode='same')
accent=((beatno%4)==0).astype(np.float32)
thump=kick*(.46+.45*accent)
# breathy distant metallic texture, filtered by slow spatial swells
air=(np.sin(2*pi*311*t)+.42*np.sin(2*pi*466.16*t+.4*np.sin(2*pi*.13*t)))*.018
air+=sm*.12*(.3+.7*np.sin(2*pi*.037*t+1)**2)
# crescendos across confrontation + finale
level=np.interp(t,[0,4,9,14,21,29,31,38,44,51,55,61,68,71,76,82,89,93.44],[.68,.53,.48,.6,.55,.78,.96,.73,.66,.79,1,.75,.88,.96,.73,.68,.92,.2]).astype(np.float32)
mono=(pad+thump+air)*level
# authored impacts / airy swishes near narrative hits, no sampled effects
impacts=[1.45,2.0,5.8,6.1,8.5,11.55,13.75,15.25,16.2,20.9,22.0,24.65,25.7,27.55,28.8,30.0,31.1,32.0,33.0,34.6,36.4,39.15,40.4,42.8,44.55,46.0,47.0,49.1,50.95,53.0,54.9,56.8,58.5,61.0,63.8,65.4,66.6,68.8,70.3,72.0,73.4,75.0,76.5,78.0,79.2,82.1,84.3,86.3,88.1,89.1,90.35,92.8]
for i,hit in enumerate(impacts):
 start=max(0,int((hit-.09)*sr)); end=min(n,int((hit+1.05)*sr)); tt=np.arange(end-start,dtype=np.float32)/sr
 amp= .13 if i%5 else .22
 f0=86+17*(i%5)
 tone=np.sin(2*pi*(f0*tt-22*tt**2))*np.exp(-tt*(8 if i%3 else 4.5))
 # short noise attack with a loose, rising resonant whoosh tail
 ix=rng.normal(0,1,end-start).astype(np.float32)
 env=np.exp(-tt*15)*.8 + np.exp(-np.maximum(0,tt-.12)*3.4)*(tt>.12)*.22
 swoosh=ix*env*.08
 swoosh+=np.sin(2*pi*(230+360*np.clip(tt/.35,0,1))*tt)*np.exp(-tt*6)*.035
 mono[start:end]+=amp*(tone*.5+swoosh)
# centered ambience; narrow and dark, then brighter blue/purple final rise
pan=.10*np.sin(2*pi*.019*t)
st=np.column_stack([mono*(.96-pan),mono*(.96+pan)])
# fade to intentional quiet ending, avoid abrupt cut
fade=np.ones(n,np.float32); a=int(92.7*sr); fade[a:]=np.linspace(1,0,n-a,dtype=np.float32)
st*=fade[:,None]
peak=np.max(np.abs(st)); st=np.clip(st*(.82/max(peak,1e-6)),-.99,.99)
out=os.path.join(os.path.dirname(__file__),'../output/original_score.wav')
os.makedirs(os.path.dirname(out),exist_ok=True)
pcm=(st*32767).astype('<i2')
with wave.open(out,'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(pcm.tobytes())
print(out,peak,os.path.getsize(out))
