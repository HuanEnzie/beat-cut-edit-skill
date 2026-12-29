"""Tạo bộ mẫu tự vẽ (hình, clip, nhạc đều sinh bằng mã) để chạy thử cả quy trình.
    python scripts/demo.py demo && cd demo && python ../scripts/prep.py config.json && python ../scripts/build.py config.json"""
import sys, os, json, wave, subprocess, cv2, numpy as np
O = sys.argv[1] if len(sys.argv) > 1 else 'demo'; [os.makedirs(f'{O}/{d}', exist_ok=True) for d in ('anh', 'clip', 'work', 'out')]
PAL = [((235, 170, 70), (120, 190, 90), (245, 245, 245)), ((60, 60, 70), (40, 45, 50), (70, 95, 80)), ((90, 150, 235), (60, 95, 170), (60, 90, 140)), ((150, 70, 60), (40, 30, 45), (45, 45, 50))]
def person(im, a, cx, top, s, shirt, look=0.0):
    """nhân vật khối đơn giản; a = lớp nền trong (hoặc None)"""
    P = lambda x, y: (int(cx+x*s), int(top+y*s)); A = cv2.LINE_AA
    for t, m in ((im, 0), (a, 1)):
        if t is None: continue
        c = (lambda v: 255) if m else (lambda v: v)
        cv2.ellipse(t, P(0, 3.55), (int(1.25*s), int(1.35*s)), 0, 180, 360, c(shirt), -1, A); cv2.rectangle(t, P(-1.25, 3.5), P(1.25, 7), c(shirt), -1)
        cv2.rectangle(t, P(-.27, 1.6), P(.27, 2.5), c((150, 180, 225)), -1); cv2.ellipse(t, P(0, 1.1), (int(.62*s), int(.8*s)), 0, 0, 360, c((165, 195, 238)), -1, A)
        cv2.ellipse(t, P(0, .85), (int(.72*s), int(.78*s)), 0, 180, 360, c((30, 26, 28)), -1, A); cv2.ellipse(t, P(-.1, .85), (int(.62*s), int(.22*s)), 0, 0, 360, c((30, 26, 28)), -1, A)
        if not m:
            for e in (-.24, .24): cv2.circle(t, P(e+look*.12, 1.2), max(2, int(.06*s)), (40, 35, 35), -1, A)
            cv2.line(t, P(-.13+look*.1, 1.58), P(.13+look*.1, 1.58), (110, 110, 190), max(2, int(.04*s)), A)
def scene(w, h, g, k):
    top, bot, _ = PAL[g]; y = np.linspace(0, 1, h)[:, None, None]; im = (np.array(top)*(1-y)+np.array(bot)*y).repeat(w, 1).astype(np.uint8); r = np.random.RandomState(g*10+k)
    for _ in range(9): x, yy, q = r.randint(0, w), r.randint(h//3, h), r.randint(40, 200); cv2.circle(im, (x, yy), q, tuple(int(v*r.uniform(.6, 1.3)) % 256 for v in bot), -1, cv2.LINE_AA)
    return cv2.GaussianBlur(im, (0, 0), 14)
faces, groups, S = {}, [], PAL
SPOT = [(.33, .34, 95), (.67, .30, 150), (.30, .40, 60), (.70, .36, 110)]      # vị trí mặt và cỡ người của 4 ô: khác nhau để đổi góc máy
for g in range(4):
    for k, (fx, fy, s) in enumerate(SPOT, 1):
        im = scene(1536, 1024, g, k); person(im, None, fx*1536, fy*1024-1.1*s, s, PAL[g][2], (-1, 1, .5, -.5)[k-1]); cv2.imwrite(f'{O}/anh/g{g+1}p{k}.jpg', im); faces[f'g{g+1}p{k}'] = [fx, fy, 1.2*s/1536]
    im = np.zeros((1500, 1000, 3), np.uint8)+205; a = np.zeros((1500, 1000), np.uint8); person(im, a, 500, 90, 210, PAL[g][2]); cv2.imwrite(f'{O}/anh/g{g+1}c.png', np.dstack([im, a]))
    groups.append(dict(panels=[f'anh/g{g+1}p{k}.jpg' for k in range(1, 5)], cut=f'anh/g{g+1}c.png', h=.88))
for g in range(4):                                    # clip: người đi ngang, quả bóng nổ đúng giây 2,0
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', '30', '-i', '-', '-pix_fmt', 'yuv420p', '-crf', '18', f'{O}/clip/c{g+1}.mp4'], stdin=subprocess.PIPE); bg = scene(1280, 720, g, 9)
    for f in range(120):
        im = bg.copy(); person(im, None, 520+f*1.6, 120, 115, PAL[g][2], np.sin(f/12)); d = f-60
        if d < 0: cv2.circle(im, (1000, 300), 36, (60, 200, 255), -1, cv2.LINE_AA)
        elif d < 14: [cv2.line(im, (1000, 300), (int(1000+np.cos(q)*(30+d*16)), int(300+np.sin(q)*(30+d*16))), (120, 230, 255), 9, cv2.LINE_AA) for q in np.arange(0, 6.28, .52)]
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
C = [274, 307, 342, 375, 410, 444, 479, 513, 540]; sr = 44100; m = np.zeros(sr*18); t = np.arange(sr//3)/sr         # nhạc: trống + tiếng gõ theo điểm cắt
kick = np.sin(2*np.pi*(45*t+22*(1-np.exp(-t*30))/30*9))*np.exp(-t*11); hat = np.random.RandomState(1).randn(len(t))*np.exp(-t*70)*.25
def hit(fr, s, v): i = int(fr/30*sr); n = min(len(s), len(m)-i); m[i:i+n] += s[:n]*v
for x in [0, 32, 64, 97, *C[:-1]]: hit(x, kick, .8)
for x in range(130, 205, 3): hit(x, hat, .8)
for s, e in zip(C, C[1:]): [hit(s+(e-s)*q/4, hat, 1) for q in range(4)]; hit((s+e)/2, kick, .5)
with wave.open(f'{O}/nhac.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(m*.7, -1, 1)*32767).astype(np.int16).tobytes())
L, R = .34, .67
json.dump(dict(title='Video by Demo', track=7, fsize=128, work='work', out='out/demo.mp4', audio='nhac.wav', faces=faces,
    pos={f'g{g}p{k}': [L if k % 2 else R, 1.05] for g in range(1, 5) for k in range(1, 5)}, groups=groups,
    rapid=[f'anh/g{1+i % 4}p{1+(i//4+i) % 4}.jpg' for i in range(25)],
    clips=[dict(src='clip/c1.mp4', a=.4, b=1.2), dict(src='clip/c2.mp4', hit_at=2.0), dict(src='clip/c3.mp4', a=.2, b=1.3), dict(src='clip/c4.mp4', hit_at=2.0, crop='960:540:320:60'),
           dict(img='anh/g1p2.jpg', tx=.5, dy=1.2), dict(src='clip/c1.mp4', parts=[[1.72, 17], [3.0, None]], hit=17), dict(img='anh/g3p4.jpg', tx=.6, dy=1, move='out'), dict(img='anh/g4p1.jpg', tx=.4, dy=1.5, dx=-50, flat=1)]),
    open(f'{O}/config.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False); print('OK', O)
