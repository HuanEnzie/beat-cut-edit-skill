"""Tờ ảnh có vạch thước 10% ở mép trên và trái, để đọc tâm mặt (cx, cy) điền vào "faces".
    python grid.py ra.jpg anh1.jpg anh2.png ..."""
import sys, os, cv2, numpy as np
from PIL import Image
T = []
for p in sys.argv[2:]:
    i = np.array(Image.open(p).convert('RGB'))[:, :, ::-1]; k = min(400/i.shape[1], 300/i.shape[0]); j = cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); h, w = j.shape[:2]; c = np.zeros((330, 400, 3), np.uint8); c[:h, :w] = j
    for q in range(1, 10): L = 14 if q == 5 else 6; cv2.line(c, (w*q//10, 0), (w*q//10, L), (0, 255, 0), 1); cv2.line(c, (0, h*q//10), (L, h*q//10), (0, 255, 0), 1)
    cv2.putText(c, f'{os.path.splitext(os.path.basename(p))[0][:22]} {i.shape[1]}x{i.shape[0]}', (5, 322), 0, .5, (0, 255, 255), 1); T.append(c)
T += [np.zeros((330, 400, 3), np.uint8)]*(-len(T) % 5)
cv2.imencode('.jpg', np.vstack([np.hstack(T[i:i+5]) for i in range(0, len(T), 5)]))[1].tofile(sys.argv[1])
