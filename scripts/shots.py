"""Dò điểm cắt cảnh trong từng cửa sổ, kèm 6 khung trải đều, để lấy a/b không dính cảnh khác.
    python shots.py ra.jpg video.mp4:<giây bắt đầu>:<số giây> [...]"""
import sys,subprocess,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
def one(a):
    f,s,l=a.rsplit(':',2); s=float(s); l=float(l); W,H=320,180
    p=subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str(s),'-t',str(l),'-i',f,'-an','-vf',f'fps=25,scale={W}:{H}','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
    v=np.frombuffer(p,np.uint8).reshape(-1,H,W,3); g=v[:,::4,::4].astype(np.int16)
    d=np.abs(g[1:]-g[:-1]).mean((1,2,3)); c=[k+1 for k in range(len(d)) if d[k]>18 and d[k]>2.2*np.median(d[max(0,k-6):k+7])]
    idx=np.linspace(0,len(v)-1,6).astype(int); r=np.hstack([v[i] for i in idx]).copy(); cv2.putText(r,f"{f.split('/')[-1][:6]} {s:.1f}-{s+l:.1f} cut {[round(s+k/25,2) for k in c]}",(5,172),0,.55,(0,255,255),2); return r
with ThreadPoolExecutor(5) as e: R=list(e.map(one,sys.argv[2:]))
cv2.imwrite(sys.argv[1],np.vstack(R))
