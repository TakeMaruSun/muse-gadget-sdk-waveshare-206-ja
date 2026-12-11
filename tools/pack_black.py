"""黒背景にした動画（clips/black/*.mp4）から、書き出し時の manifest の source に結びつけたパックを作る。
使い方: python -X utf8 pack_black.py <clips フォルダ> <出力.mav> [edge=240] [fps=16]
引数が無ければ何もしない。"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
if len(sys.argv) < 3:
    print(__doc__)
    sys.exit(0)
import os
sys.path.insert(0, str(Path(os.environ.get("MUSE_SDK_ESP32", "esp32")) / "tools/muse"))  # SDK の esp32 フォルダを MUSE_SDK_ESP32 で指す
from avatar_clips import convert_clip, make_pack, private_write  # noqa: E402

d = Path(sys.argv[1])
out = sys.argv[2]
edge = int(sys.argv[3]) if len(sys.argv) > 3 else 240
fps = int(sys.argv[4]) if len(sys.argv) > 4 else 16
manifest = json.loads((d / "manifest.json").read_text())
clips = {}
for kind in manifest.get("files", {}):
    p = d / "black" / (kind + ".mp4")
    if p.exists():
        clips[kind] = convert_clip(p, "ffmpeg", edge, fps, 20)
pack = make_pack(bytes.fromhex(manifest["source"]), clips, edge, fps)
private_write(out, pack)
print(json.dumps({"pack_bytes": len(pack), "edge": edge, "fps": fps, "clips": list(clips)}))
