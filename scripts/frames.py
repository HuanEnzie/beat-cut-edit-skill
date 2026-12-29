"""Tờ ảnh có ghi giây, để tìm cảnh rồi tìm đúng khoảnh khắc.
    python frames.py ra.jpg video.mp4 0 600 0.2            quét thô: 1 khung mỗi 5 giây
    python frames.py ra.jpg video.mp4 213 3.4 10 1160:652:480:118   soi kỹ: 10 khung/giây, có cắt khung"""
import sys, subprocess, cv2, numpy as np
out, src, s, l, fps = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6]); crop = sys.argv[6] if len(sys.argv) > 6 else None
W = 240 if fps < 1 else 384; H = W*9//16; cols = 10 if fps < 1 else 6
raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', *(['-skip_frame', 'nokey'] if fps < 1 else []), '-ss', str(s), '-t', str(l), '-i', src, '-an', '-vf', (f'crop={crop},' if crop else '')+f'fps={fps},scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:-1:-1', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).copy()
for k, f in enumerate(v): t = f'{s+k/fps:.1f}' if fps < 10 else f'{s+k/fps:.2f}'; cv2.putText(f, t, (4, 20), 0, .6, (0, 0, 0), 4); cv2.putText(f, t, (4, 20), 0, .6, (0, 255, 255), 1)
v = list(v)+[np.zeros((H, W, 3), np.uint8)]*(-len(v) % cols)
cv2.imencode('.jpg', np.vstack([np.hstack(v[i:i+cols]) for i in range(0, len(v), cols)]))[1].tofile(out)
