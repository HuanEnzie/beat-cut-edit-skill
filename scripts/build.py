"""Dựng video cắt theo nhịp, 1920x1080, 30 khung/giây, mặc định 540 khung (18 giây).
    python build.py config.json                     xuất MP4 có nhạc + bản không nhạc
    python build.py config.json --stills 28,58,240  chỉ ghép vài khung ra <work>/stills.jpg để soát
    python build.py config.json --chu               chỉ xuất lại đoạn có dải chữ (sau khi đổi title)
    python build.py config.json --prof              đo mili giây mỗi khung
Chạy prep.py trước. Đường dẫn trong config tính từ thư mục đang đứng."""
import sys, os, json, cv2, numpy as np, subprocess, random
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS, N = 1920, 1080, 30, 540
X0, Y0, IW, IH = 68, 36, 1784, 1008          # khung hình nằm trong viền đen
GS = [0, 32, 64, 97]; GE = [30, 63, 95, 128]  # 4 cụm ảnh: khung bắt đầu / kết thúc
R0, R1 = 130, 205                             # loạt ảnh chớp, 3 khung một tấm, khung khép dần
CUTS = [274, 307, 342, 375, 410, 444, 479, 513, 540]   # điểm cắt 8 cảnh; mỗi cảnh 4 phách, cách nhau ~8,5 khung
CUTOUT = {274, 342, 410, 479}                 # cảnh có người trồi lên đè cảnh trước rồi chớp sáng
cfg = json.load(open(sys.argv[1], encoding='utf8')); D = cfg['work']
if 'cuts' in cfg:                             # video dài hơn mẫu: tự khai điểm cắt, cảnh chớp mạnh, cảnh có người trồi lên
    CUTS = cfg['cuts']; N = CUTS[-1]; STRONG = set(cfg.get('strong', CUTS[:-1:2])); CUTOUT = set(cfg.get('cutout', CUTS[:-1:2]))
else: STRONG = CUTOUT
NC = len(CUTS)-1
def find_font():
    """font nét cọ: ưu tiên cfg['font'], rồi STXingkai / Brush Script có sẵn trên máy"""
    for p in (cfg.get('font'), 'C:/Windows/Fonts/STXINGKA.TTF', 'C:/Windows/Fonts/BRUSHSCI.TTF', '/System/Library/AssetsV2/Xingkai.ttc', '/System/Library/Fonts/Supplemental/Brush Script.ttf'):
        if p and os.path.exists(p): return p
    sys.exit('Không thấy font nét cọ. Đặt "font" trong config bằng đường dẫn một file .ttf.')
def eo(t): t = min(max(t, 0), 1); return 1-(1-t)**3
def ei(t): t = min(max(t, 0), 1); return t*t
def face(im, p):
    """tâm mặt (cx, cy, rộng) theo tỉ lệ ảnh, ghi tay trong cfg['faces']"""
    f = cfg.get('faces', {}).get(os.path.splitext(os.path.basename(p))[0]); return (f[0]*im.shape[1], f[1]*im.shape[0], f[2]*im.shape[1]) if f else None
def cover(im, w, h, cy=None, zoom=1.0, cx=None, tx=.5):
    """cắt đầy khung; cy/cx = điểm ảnh muốn đưa về giữa"""
    s = max(w/im.shape[1], h/im.shape[0])
    if cx is not None: zoom = max(zoom, min(1.9, max(w*tx/(cx*s), w*(1-tx)/((im.shape[1]-cx)*s))))   # phóng vừa đủ để mặt về đúng chỗ
    s *= zoom
    r = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y = (r.shape[0]-h)/2 if cy is None else cy*s-h/2; x = (r.shape[1]-w)/2 if cx is None else cx*s-w*tx
    y = int(np.clip(y, 0, r.shape[0]-h)); x = int(np.clip(x, 0, r.shape[1]-w)); return r[y:y+h, x:x+w]
def grade(im, k=.35):
    x = im.astype(np.float32)/255; x = x*(1-k)+(x*x*(3-2*x))*k
    g = x.mean(2, keepdims=True); return (np.clip(g+(x-g)*1.08, 0, 1)*255).astype(np.uint8)
def paste(dst, src, x, y, a=None):
    h, w = src.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x+w, dst.shape[1]), min(y+h, dst.shape[0])
    if x1 <= x0 or y1 <= y0: return
    s = src[y0-y:y1-y, x0-x:x1-x]
    if a is None: dst[y0:y1, x0:x1] = s
    else:
        m = np.ascontiguousarray(a[y0-y:y1-y, x0-x:x1-x]).astype(np.float32); dst[y0:y1, x0:x1] = cv2.blendLinear(np.ascontiguousarray(s), np.ascontiguousarray(dst[y0:y1, x0:x1]), m, 1-m)
def cut_rgba(p, h):
    im = cv2.imread(p, -1); a = im[:, :, 3]
    ys = np.where(a.max(1) > 60)[0]; xs = np.where(a.max(0) > 60)[0]; im = im[ys[0]:ys[-1]+1, xs[0]:xs[-1]+1]
    s = h/im.shape[0]; im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    a = im[:, :, 3].astype(np.float32)/255; return grade(im[:, :, :3]), cv2.erode(a, np.ones((3, 3)))
# ---------- nạp ----------
A = {}
def load():
    cv2.setNumThreads(1); pw, ph = IW//2, IH//2
    A['g'] = []
    for g in cfg['groups']:
        ps = []
        for p in g['panels']:
            im = cv2.imread(p); f = face(im, p); tx, z = cfg.get('pos', {}).get(os.path.splitext(os.path.basename(p))[0], [None, 1])
            ps.append(grade(cover(im, pw, ph, cy=f[1]+f[2]*.18 if f else None, zoom=z, cx=f[0] if f and tx else None, tx=tx or .5)))
        A['g'].append((ps, cut_rgba(g['cut'], int(IH*g.get('h', .86)))))
    A['r'] = []
    for p in cfg['rapid']:
        im = cv2.imread(p); f = face(im, p)
        A['r'].append(grade(cover(im, IW, IH, cy=f[1]-f[2]*.05 if f else im.shape[0]*.4, zoom=1.12)))
    A['c'] = []
    for i, c in enumerate(cfg['clips']):
        n = CUTS[i+1]-CUTS[i]; d = f"{D}/clip{i}"; A['c'].append([f"{d}/{k:03d}.jpg" for k in range(n)])
    A['cc'] = {CUTS[i]: cv2.imread(f"{D}/clip{i}/cut.png", -1) for i in range(NC) if CUTS[i] in CUTOUT}
    A['t'] = title(cfg['title'])
def title(s):
    """từng chữ một: (tâm ngang, (nét, quầng sáng, bóng)); chữ Hán cách đều, chữ Latin theo bề rộng + kerning"""
    f = ImageFont.truetype(find_font(), cfg.get('fsize', 128)); out = []; S = 260; latin = s.isascii(); w = f.getlength(s)
    for n, ch in enumerate(s):
        if ch == ' ': continue
        im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
        if latin: cx = f.getlength(s[:n+1])-f.getlength(ch)/2-w/2; d.text((S/2-f.getlength(ch)/2, S/2+f.size*.26), ch, font=f, fill=255, anchor='ls', stroke_width=1, stroke_fill=255)
        else: cx = 0; d.text((S/2, S/2), ch, font=f, fill=255, anchor='mm', stroke_width=1, stroke_fill=255)
        g = np.array(im).astype(np.float32)/255
        if not latin: g = cv2.warpAffine(g, np.float32([[1, -.10, S*.05], [0, 1, 0]]), (S, S), flags=cv2.INTER_LINEAR)
        out.append((n-(len(s)-1)/2, cx, (cv2.GaussianBlur(g, (0, 0), .9), np.clip(cv2.GaussianBlur(g, (0, 0), 5)*1.25, 0, 1), cv2.GaussianBlur(g, (0, 0), 3.2))))
    return out
# ---------- từng đoạn ----------
def group(gi, t, L):
    ps, (c, ca) = A['g'][gi]; pw, ph = IW//2, IH//2; o = np.zeros((IH, IW, 3), np.uint8)
    q = lambda a, b: eo((t-a+1)/(b-a+1)) if t >= a else 0
    for im, k, dx, dy, x, y in [(ps[0], q(0, 5), -1, 0, 0, 0), (ps[1], q(6, 11), 0, -1, pw, 0), (ps[2], q(14, 19), 0, 1, 0, ph), (ps[3], q(20, 24), 1, 0, pw, ph)]:
        if k > 0:
            cell = np.zeros((ph, pw, 3), np.uint8); paste(cell, im, dx*(1-k)*pw, dy*(1-k)*ph); o[y:y+ph, x:x+pw] = np.maximum(o[y:y+ph, x:x+pw], cell)
    k = eo((t+1)/7); s = 1+.02*t/L
    c2 = cv2.resize(c, None, fx=s, fy=s); a2 = cv2.resize(ca, None, fx=s, fy=s)
    paste(o, c2, IW/2-c2.shape[1]/2+cfg['groups'][gi].get('dx', 0), IH-c2.shape[0]+(1-k)*IH*.45, a2)
    u = ei((t-(L-9))/9)
    if u > 0:      # nửa trái gập ra sau, nửa phải co lại
        lw, rw = pw*(1-.72*u), pw*(1-.34*u); d = ph*.30*u
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [pw, 0], [pw, IH], [0, IH]]), np.float32([[pw-lw, d], [pw, 0], [pw, IH], [pw-lw, IH-d]]))
        l = cv2.warpPerspective(o[:, :pw], M, (pw, IH), flags=cv2.INTER_LINEAR)
        r = np.zeros_like(l); rr = cv2.resize(o[:, pw:], (int(rw), IH), interpolation=cv2.INTER_AREA); r[:, :rr.shape[1]] = rr
        o = np.hstack([l, r])
    return cv2.convertScaleAbs(o, alpha=min(1, (t+1)/7))
def bars(o, half):
    y = np.abs(np.arange(IH)-IH/2+.5); m = np.clip((half-y)/max(2, min(26, half*.25)), 0, 1).astype(np.float32); return cv2.multiply(o, np.repeat(np.repeat(m[:, None], IW, 1)[:, :, None], 3, 2), dtype=cv2.CV_8U)
def rapid(f):
    i = min((f-R0)//3, len(A['r'])-1); o = A['r'][i]
    half = {202: 16, 203: 9, 204: 2.5}.get(f, IH/2*(1-max(0, f-136)/(R1-136))); return bars(o, half)
# nửa cao / bề rộng dải theo từng khung (đơn vị: khung hình rộng 960 px)
BH = {206: 1, 207: 4, 208: 9, 209: 12, 210: 15, 211: 18, 212: 21, 213: 23, 214: 25}
BW = {206: 70, 207: 210, 208: 330, 209: 470, 210: 610, 211: 740, 212: 860, 213: 980, 214: 1060}
def band(f):
    o = np.zeros((IH, IW, 3), np.uint8)
    if f < 206: return o, .16
    hh = 2.0*BH.get(f, 39); w = 2.0*BW.get(f, 0); x = np.abs(np.arange(IW)-IW/2+.5); y = np.abs(np.arange(IH)-IH/2+.5)
    if w: e = np.clip((w/2-x)/(w*.20), 0, 1)
    else: e = .30+.70*np.clip((IW/2-x)/92, 0, 1)**.8      # khi đã mở hết: hai đầu tối dần
    bulge = hh+3.5*np.clip((x-IW*.36)/(IW*.14), 0, 1)**2   # hai đầu phình nhẹ
    m = np.clip((bulge[None, :]-y[:, None])/6+.5, 0, 1)*e[None, :]
    return cv2.merge([(m*v).astype(np.uint8) for v in (210, 207, 207)]), {206: .55, 207: .9}.get(f, 1)
def txt(o, f, k):
    T = A['t']; S = 260; e = np.exp(-(f-205)/14); latin = cfg['title'].isascii(); tr = cfg.get('track', 7)+19*e if latin else 2*(53.6+22*e); y0 = IH//2-S//2
    L = [np.zeros((S, IW), np.float32) for _ in range(3)]
    for n, cx, g in T:
        x = IW/2+cx+n*tr-S/2; xi = int(np.floor(x)); M = np.float32([[1, 0, x-xi], [0, 1, 0]])
        for l, p in zip(L, g): l[:, xi:xi+S] = np.maximum(l[:, xi:xi+S], cv2.warpAffine(p, M, (S, S)))
    r = o[y0:y0+S].astype(np.float32); sh = np.roll(L[2], (6, 6), (0, 1))[:, :, None]*.42*k; r = r*(1-sh)+88*sh
    gl = L[1][:, :, None]*(.62 if f > 208 else .8)*k; r = r*(1-gl)+np.maximum(r, 238)*gl
    c = L[0][:, :, None]*k; o[y0:y0+S] = np.clip(r*(1-c)+254*c, 0, 255).astype(np.uint8)
def bbox(c):
    a = c[:, :, 3] > 8; ys = np.where(a.any(1))[0]; xs = np.where(a.any(0))[0]; return c[ys[0]:ys[-1]+1, xs[0]:xs[-1]+1], xs[0], ys[0]
def rise(o, f, cut, n=7):
    c = A['cc'].get(cut)
    if c is None or f < cut-n or not (c[:, :, 3] > 8).any(): return
    k = eo((f-(cut-n)+1)/n); c, x, y = bbox(c); paste(o, c[:, :, :3], x, y+(1-k)*IH, c[:, :, 3].astype(np.float32)/255)
def clip(f):
    i = next(j for j in range(NC) if f < CUTS[j+1]); t = f-CUTS[i]; o = cv2.imread(A['c'][i][t]); strong = CUTS[i] in STRONG
    if t < 11:
        u = 1-t/11
        if strong and t < 5: o = fblur(o, 34*(1-t/5)**1.3+.5)
        x = o.astype(np.float32)*(1+(1.7 if strong else .8)*max(.25, 1-o.mean()/165)*u*u)+(26 if strong else 10)*u*u
        b = fblur(np.clip(x-190, 0, 300), 22)*.6*u; o = np.clip(x+b, 0, 255).astype(np.uint8)
    h = cfg['clips'][i].get('hit', 17 if 'hit_at' in cfg['clips'][i] else None)                 # cú hạ gục rơi đúng phách: giật phóng + loé nhẹ
    if h is not None and h <= t < h+8:
        u = (1-(t-h)/8)**2; z = 1+.085*u; M = np.float32([[z, 0, IW/2*(1-z)], [0, z, IH/2*(1-z)]])
        o = cv2.convertScaleAbs(cv2.warpAffine(o, M, (IW, IH), flags=cv2.INTER_LINEAR), alpha=1+.55*u, beta=14*u)
    if i < NC-1: rise(o, f, CUTS[i+1], 6)
    return o
def dust(o, f):
    r = random.Random(f*7+1)
    for _ in range(r.randint(0, 4)):
        cv2.circle(o, (r.randint(0, W), r.randint(0, H)), 1, (150,)*3, -1, cv2.LINE_AA)
    if r.random() < .28:
        x = r.randint(80, W-80); y = r.randint(0, H//2); l = r.randint(200, 700); s = o[y:y+l, x:x+1].astype(np.int16)+r.randint(50, 120); o[y:y+l, x:x+1] = np.clip(s, 0, 255)
VX, VY = np.meshgrid(np.linspace(-1, 1, IW), np.linspace(-1, 1, IH)); VG = (1-.20*np.clip((VX**2+VY**2)-.6, 0, 1.4))[:, :, None].astype(np.float32); VG = np.ascontiguousarray(np.repeat(VG, 3, 2))
def fblur(x, sg):   # làm mờ mạnh ở 1/4 cỡ cho nhanh
    if sg < 6: return cv2.GaussianBlur(x, (0, 0), sg)
    return cv2.resize(cv2.GaussianBlur(cv2.resize(x, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), sg/4), (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)
def frame(f):
    o = None
    for i in range(4):
        if GS[i] <= f < GE[i]: o = group(i, f-GS[i], GE[i]-GS[i])
    if o is None and R0 <= f < R1: o = rapid(f)
    elif o is None and R1 <= f < CUTS[0]:
        o, k = band(f); rise(o, f, CUTS[0]); txt(o, f, k)
    elif o is None and f >= CUTS[0]: o = clip(f)
    if o is None: o = np.zeros((IH, IW, 3), np.uint8)
    o = cv2.multiply(o, VG, dtype=cv2.CV_8U); F = np.zeros((H, W, 3), np.uint8); F[Y0:Y0+IH, X0:X0+IW] = o; dust(F, f); return F
def chunk(a):
    k, s, e = a; p = f"{D}/part{k}.mp4"
    ff = subprocess.Popen(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-threads', '2', p], stdin=subprocess.PIPE)
    for f in range(s, e): ff.stdin.write(frame(f).tobytes())
    ff.stdin.close(); ff.wait(); return p
if __name__ == '__main__' and '--prof' in sys.argv:
    import time; load()
    for f in (18, 28, 60, 150, 240, 272, 276, 280, 300, 340):
        t = time.time()
        for _ in range(3): frame(f)
        print(f, int((time.time()-t)/3*1000), 'ms')
    sys.exit()
if __name__ == '__main__':
    os.makedirs(D, exist_ok=True)
    if '--stills' in sys.argv:
        load(); L = [int(x) for x in sys.argv[sys.argv.index('--stills')+1].split(',')]
        t = [cv2.resize(frame(f), (640, 360), interpolation=cv2.INTER_AREA) for f in L]
        while len(t) % 4: t.append(np.zeros_like(t[0]))
        cv2.imwrite(f'{D}/stills.jpg', np.vstack([np.hstack(t[i:i+4]) for i in range(0, len(t), 4)])); sys.exit()
    b = np.linspace(0, N, 5).astype(int)
    parts = [f'{D}/part{i}.mp4' for i in range(4)]
    todo = [i for i in range(4) if '--chu' not in sys.argv or (b[i] < 275 and b[i+1] > 203)]      # --chu: chỉ xuất lại đoạn có dải chữ
    with Pool(len(todo), initializer=load) as p: p.map(chunk, [(i, b[i], b[i+1]) for i in todo], chunksize=1)
    open(f'{D}/list.txt', 'w').write(''.join(f"file '{os.path.abspath(x)}'\n".replace('\\', '/') for x in parts))
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/list.txt']
    os.makedirs(os.path.dirname(cfg['out']) or '.', exist_ok=True)
    if cfg.get('audio'): subprocess.run(cmd+['-i', cfg['audio'], '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{N/FPS:.3f}', '-movflags', '+faststart', cfg['out']], check=True)
    subprocess.run(cmd+['-c', 'copy', '-movflags', '+faststart', cfg['out'].replace('.mp4', '-khong-nhac.mp4')], check=True)
    print('OK', cfg['out'])
