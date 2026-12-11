"""アバター動画の白い背景（縁につながった白）を黒に置き換える。
使い方: python -I -X utf8 blackbg.py <入力.mp4> <出力.mp4> [しきい値=232] [確認用PNG]
引数が無ければ何もしない。入力は書き換えない。"""
import subprocess
import sys

import numpy as np
from scipy import ndimage

sys.stdout.reconfigure(encoding="utf-8")
if len(sys.argv) < 3:
    print(__doc__)
    sys.exit(0)
src, dst = sys.argv[1], sys.argv[2]
th = int(sys.argv[3]) if len(sys.argv) > 3 else 232
png = sys.argv[4] if len(sys.argv) > 4 else None

probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate", "-of", "csv=p=0", src],
                       capture_output=True, text=True, check=True).stdout.strip().split(",")
w, h, rate = int(probe[0]), int(probe[1]), probe[2]
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{w}x{h}", "-r", rate, "-i", "-", "-c:v", "libx264", "-crf", "12",
                        "-pix_fmt", "yuv420p", dst], stdin=subprocess.PIPE)
n = 0
while True:
    buf = dec.stdout.read(w * h * 3)
    if len(buf) < w * h * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(h, w, 3).astype(np.float32)
    lo = f.min(axis=2)
    spread = f.max(axis=2) - lo
    white = (lo >= th) & (spread <= 20)
    lab, _ = ndimage.label(white)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, edge[edge > 0])
    # 縁のにじみ: 背景のすぐ外側 3px は、白いほど暗くする
    ring = ndimage.binary_dilation(bg, iterations=3) & ~bg
    k = np.ones((h, w), np.float32)
    k[bg] = 0.0
    k[ring] = np.clip((th + 10 - lo[ring]) / 60.0, 0.0, 1.0)
    out = (f * k[..., None]).clip(0, 255).astype(np.uint8)
    if png and n == 0:
        from PIL import Image
        Image.fromarray(out).save(png)
    enc.stdin.write(out.tobytes())
    n += 1
enc.stdin.close()
enc.wait()
dec.wait()
print(f"{src} → {dst}: {n} コマ（{w}x{h}・しきい値 {th}）")
