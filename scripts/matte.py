"""Tách nền người: u2net_human_seg (ONNX) + guided filter cho mép tóc.
    python matte.py vao.jpg ra.png [vao2.jpg ra2.png ...]"""
import sys, os, cv2, numpy as np, onnxruntime as ort
NAME = 'u2net_human_seg.onnx'
URL = 'https://github.com/danielgatis/rembg/releases/download/v0.0.0/'+NAME
def model():
    for p in (os.environ.get('MATTE_MODEL'), '~/.u2net/'+NAME, '~/.cache/hyperframes/background-removal/models/'+NAME):
        if p and os.path.exists(os.path.expanduser(p)): return os.path.expanduser(p)
    sys.exit(f'Thiếu mô hình tách nền. Tải {URL} (176 MB) vào ~/.u2net/ hoặc đặt biến MATTE_MODEL.')
_s = None
def box(x, r): return cv2.blur(x, (2*r+1, 2*r+1))
def guided(I, p, r, e):
    mI, mp = box(I, r), box(p, r); a = (box(I*p, r)-mI*mp)/(box(I*I, r)-mI*mI+e); b = mp-a*mI
    return box(a, r)*I+box(b, r)
def alpha(im):
    global _s
    if _s is None:
        o = ort.SessionOptions(); o.intra_op_num_threads = 4
        _s = ort.InferenceSession(model(), o, providers=['CPUExecutionProvider'])
    x = cv2.resize(im, (320, 320), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32); x /= x.max()
    x = (x-np.array([.485, .456, .406], np.float32))/np.array([.229, .224, .225], np.float32)
    y = _s.run(None, {_s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    y = (y-y.min())/(y.max()-y.min()+1e-6)
    y = np.clip(cv2.resize(y, im.shape[1::-1], interpolation=cv2.INTER_CUBIC), 0, 1).astype(np.float32)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    r = max(6, im.shape[1]//110)
    a = np.clip((guided(g, y, r, 2e-4)-.2)/.62, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > .3).astype(np.uint8))
    if n > 1:
        k = 1+int(np.argmax(st[1:, 4])); a *= cv2.dilate((lab == k).astype(np.uint8), np.ones((9, 9), np.uint8))
    return a
if __name__ == '__main__':
    for i in range(1, len(sys.argv), 2):
        im = cv2.imread(sys.argv[i]); a = alpha(im)
        cv2.imwrite(sys.argv[i+1], np.dstack([im, (a*255).astype(np.uint8)]))
