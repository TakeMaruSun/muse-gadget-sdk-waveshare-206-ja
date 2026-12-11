"""動画のパック（.mav）を腕時計に入れる。SDK の avatar_clips.py install と同じ手順だが、
「いまのアバターと source が違う」での打ち切りをしない（差分の muse_avatar_motion.c の変更と組で使う）。
chat モジュールを使うので -I なしで動かす: python -X utf8 install_pack.py COM4 <pack.mav>"""
import base64
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
if len(sys.argv) != 3:
    print(__doc__)
    sys.exit(0)
import os
SDK = Path(os.environ.get("MUSE_SDK_ESP32", "esp32")) / "tools/muse"  # SDK の esp32 フォルダを MUSE_SDK_ESP32 で指す
sys.path.insert(0, str(SDK))
import avatar_clips  # noqa: E402
import chat  # noqa: E402

port, path = sys.argv[1], sys.argv[2]
data = Path(path).read_bytes()
with chat.Board(port) as b:
    if not b.status():
        raise RuntimeError("status に答えない")
    b.write(b"w")

    def command(cmd, timeout=20):
        b.write_line(cmd)
        r = avatar_clips.receive(b, "@avatar_install ", timeout)
        if r != "ok":
            raise RuntimeError(f"ファームが断った: {cmd.split('=')[0]} -> {r}")

    try:
        command("avatar.motion.begin=%d" % len(data))
        for off in range(0, len(data), 600):
            command("avatar.motion.chunk=%d:%s" % (off, base64.b64encode(data[off:off + 600]).decode()))
        command("avatar.motion.commit", 60)
    except BaseException:
        try:
            command("avatar.motion.abort")
        except Exception:
            pass
        raise
    b.write_line("avatar.motion")
    print(avatar_clips.receive(b, "@avatar_motion "))
