"""Đo điểm nhấn của nhạc trong từng cảnh (đơn vị: khung 30 fps tính từ đầu cảnh) để chọn "hit".
    python beats.py nhac.mp3 [274,307,342,375,410,444,479,513,540]"""
import sys, subprocess, numpy as np
C = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [274, 307, 342, 375, 410, 444, 479, 513, 540]
a = np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', '22050', '-f', 's16le', '-'], capture_output=True).stdout, np.int16)/32768
h, n = 245, 1024; S = np.array([np.abs(np.fft.rfft(a[i:i+n]*np.hanning(n))) for i in range(0, len(a)-n, h)])
o = np.maximum(0, np.diff(np.log1p(30*S), axis=0)).sum(1); o = o/(np.percentile(o, 99)+1e-9)
for s, e in zip(C, C[1:]):
    r = [(round(k/3-s+.7, 1), round(float(o[k]), 2)) for k in range(max(0, s*3-4), min(len(o), e*3-4)) if o[k] == o[max(0, k-7):k+8].max() and o[k] > .45]
    print(f'cảnh {s}-{e}:', '  '.join(f'khung {f} (mạnh {v})' for f, v in r) or 'không rõ phách')
