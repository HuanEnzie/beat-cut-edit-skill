"""Cắt các cảnh nửa sau ra khung hình + tách nền khung đầu cho cảnh có người trồi lên.
    python prep.py config.json [--only 1,3,5]
Một cảnh trong "clips" là một trong bốn kiểu (thêm được "crop": "rộng:cao:x:y"):
    {"src", "a", "b"}                đoạn a..b giây, tự kéo chậm cho đủ cảnh
    {"src", "hit_at"}                pha mấu chốt ở giây hit_at, rơi đúng phách mạnh giữa cảnh (khung 17), tốc độ thật
    {"src", "parts": [[a, n], [b, null]], "hit": 17}   nhiều mẩu nối nhau, n = số khung
    {"img", "tx", "z", "dy", "dx", "move", "flat"}     ảnh tĩnh, người và nền trượt lệch nhau
"""
import sys, os, json, subprocess, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
import build as B
from matte import alpha
cfg = B.cfg; D = cfg['work']
def still(c, n, d):
    """ảnh tĩnh -> cảnh có chiều sâu: nền và người phóng/trượt lệch nhau"""
    im = cv2.imread(c['img']); f = B.face(im, c['img']) or (im.shape[1]/2, im.shape[0]*.4, im.shape[1]*.15); W, H, K = B.IW, B.IH, 1.12
    b = B.cover(im, int(W*K), int(H*K), cy=f[1]+f[2]*c.get('dy', .5), zoom=c.get('z', 1), cx=f[0], tx=c.get('tx', .5)); b = B.grade(b)
    a = None if c.get('flat') else alpha(b); px, py = c.get('tx', .5)*W*K, H*K*.55; m = c.get('move', 'in'); dx = c.get('dx', 0)
    for k in range(n):
        u = k/(n-1); u = 1-(1-u)**1.8; v = u if m == 'in' else 1-u
        def mat(sc, sh): return np.float32([[sc/K, 0, W*px/(W*K)-px*sc/K+sh], [0, sc/K, H*py/(H*K)-py*sc/K]])
        o = cv2.warpAffine(b, mat(1.03+.05*v, dx*(u-.5)*.5), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if a is not None:
            M = mat(1.045+.13*v, dx*(u-.5)); F = cv2.warpAffine(b, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); A = cv2.warpAffine(a, M, (W, H)); o = cv2.blendLinear(F, o, A, 1-A)
        cv2.imwrite(f'{d}/{k:03d}.jpg', o, [cv2.IMWRITE_JPEG_QUALITY, 95])
def one(i):
    c = cfg['clips'][i]; n = B.CUTS[i+1]-B.CUTS[i]; d = f'{D}/clip{i}'; os.makedirs(d, exist_ok=True)
    if 'img' in c: return still(c, n, d)
    if 'hit_at' in c: c['parts'] = [[c['hit_at']-c.get('hit', 17)/30, None]]
    k = (n/30)/(c['b']-c['a']) if 'b' in c else 1
    if 'parts' in c:
        k0 = 0
        for a, m in c['parts']:
            m = n-k0 if m is None else m
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-i', c['src'], '-vf', (f"crop={c['crop']}," if 'crop' in c else '')+f"fps=30,scale={B.IW}:{B.IH}:force_original_aspect_ratio=increase:flags=lanczos,crop={B.IW}:{B.IH}", '-frames:v', str(m), '-start_number', str(k0), '-q:v', '2', f'{d}/%03d.jpg'], check=True); k0 += m
        return
    pre = (f"crop={c['crop']}," if 'crop' in c else "")+(c['eq']+"," if 'eq' in c else "")
    vf = pre+f"setpts={k:.4f}*(PTS-STARTPTS)," + ("minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1," if k > 1.05 else "fps=30,") + f"scale={B.IW}:{B.IH}:force_original_aspect_ratio=increase:flags=lanczos,crop={B.IW}:{B.IH},tpad=stop_mode=clone:stop=12"
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', str(c['a']), '-t', str(c['b']-c['a']), '-i', c['src'], '-vf', vf, '-frames:v', str(n), '-start_number', '0', '-q:v', '2', f'{d}/%03d.jpg'], check=True)
ONLY = [int(x) for x in sys.argv[sys.argv.index('--only')+1].split(',')] if '--only' in sys.argv else range(B.NC)
with ThreadPoolExecutor(3) as ex: list(ex.map(one, ONLY))
for i in range(B.NC):
    if B.CUTS[i] not in B.CUTOUT: continue
    im = cv2.imread(f'{D}/clip{i}/000.jpg'); a = alpha(im); cv2.imwrite(f'{D}/clip{i}/cut.png', np.dstack([im, (a*255).astype(np.uint8)]))
print('xong', B.NC, 'cảnh trong', D)
