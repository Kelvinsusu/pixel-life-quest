"""Turn a photo into a low-colour pixel-art backdrop."""
import os, cv2, numpy as np

def pixelate(path, height=118, colors=18, sat=1.25):
    im = cv2.imread(path)
    if im is None: raise FileNotFoundError(path)
    h, w = im.shape[:2]; nw = max(8, int(round(w * height / h)))
    sm = cv2.resize(im, (nw, height), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255); hsv[..., 2] = np.clip((hsv[..., 2] - 128) * 1.1 + 132, 0, 255)
    sm = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    Z = sm.reshape(-1, 3).astype(np.float32)
    k = min(colors, len(np.unique(Z, axis=0)))
    _, lab, cen = cv2.kmeans(Z, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    q = cen[lab.flatten()].reshape(sm.shape).astype(np.uint8)
    return q[..., ::-1].copy()   # RGB

class PhotoBank:
    """Loads + caches pixelated photos from a folder."""
    def __init__(self, folder, height=118):
        self.folder, self.height, self.cache = folder, height, {}
    def get(self, name):
        if name not in self.cache:
            p = name if os.path.isabs(name) else os.path.join(self.folder, name)
            self.cache[name] = pixelate(p, self.height)
        return self.cache[name]
