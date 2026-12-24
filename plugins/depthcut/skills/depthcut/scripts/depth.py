"""Depth map for a still photo, used by the photo3d background (a photo becomes a moving 3D shot).
python depth.py salon.jpg  ->  salon.depth.png"""
import sys, pathlib, cv2, numpy as np
from common import session
s = session("depth.onnx")
for f in map(pathlib.Path, sys.argv[1:]):
    im = cv2.imread(str(f)); h, w = im.shape[:2]
    x = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), (518, 518), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    d = s.run(None, {s.get_inputs()[0].name: x})[0].squeeze(); lo, hi = np.percentile(d, [1, 99]); d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float32)
    k = 1080 / max(h, w); size = (max(2, int(w * k)), max(2, int(h * k))); d = cv2.resize(d, size)
    d = cv2.GaussianBlur(cv2.dilate(d, np.ones((9, 9))), (0, 0), 4)                   # wide soft edges = no tearing
    o = f.with_suffix(".depth.png"); cv2.imwrite(str(o), (d * 255).astype(np.uint8)); print("->", o)
