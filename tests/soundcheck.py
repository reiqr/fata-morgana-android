"""Compare short emulator recordings with a local game cue. Produces numbers only."""
from pathlib import Path
import sys,subprocess
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from xp3 import archives
def pcm(src):
    data=subprocess.check_output(['ffmpeg','-v','error','-i',str(src) if not isinstance(src,bytes) else 'pipe:0','-vn','-af','asetpts=N/SR/TB','-ac','1','-ar','4000','-f','f32le','pipe:1'],input=src if isinstance(src,bytes) else None)
    return np.frombuffer(data,'<f4').astype(np.float64)
def match(clip, ref):
    # Windowed, level-independent waveform correlation at arbitrary time offsets.
    n=min(1600,len(clip),len(ref))
    if n<300:return 0,0
    L=1<<(len(ref)+n-2).bit_length()
    energy=np.r_[0,np.cumsum(ref**2)]
    rms=np.sqrt(np.maximum(energy[n:]-energy[:-n],1e-14))
    fft=np.fft.rfft(ref,L)
    best=0;good=0
    for i in range(0,len(clip)-n+1,max(400,min(len(ref)//5,len(clip)//13))):
        s=clip[i:i+n]
        if np.max(np.abs(s)) < .00005:continue
        prod=np.fft.irfft(fft*np.fft.rfft(s[::-1],L),L)[n-1:len(ref)]
        peak=float(np.max(prod/rms/np.linalg.norm(s)))
        best=max(best,peak)
        if peak>.5:good+=1
    return round(best,3),good
def check(path,key,stem):
    clip=pcm(path)
    for a in archives(key):
        for n in a.index:
            if Path(n).stem.lower()==stem.lower() and n.endswith(('.ogg','.mp3','.wav','.wmv')):
                ref=pcm(a.read(n))
                corr,windows=match(clip,ref)
                return dict(seconds=round(len(clip)/4000,1),peak_dB=round(float(20*np.log10(max(1e-10,np.max(abs(clip))))),1),match=corr,windows=windows,cue=n)
    raise ValueError(stem)
if __name__=='__main__':
    print(check(*sys.argv[1:]))
