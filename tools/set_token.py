# Send the Muse SDK token to the gadget over USB serial (">sdk_token=..."). The token is typed by the user
# with getpass (not shown on screen, not saved anywhere, not printed). Prints only the device's @sdk_token reply.
# Usage: python -I -X utf8 set_token.py COM4
import getpass
import sys
import time

import serial

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
if len(sys.argv) < 2:
    print("使い方: set_token.py COM4")
    sys.exit(2)
tok = getpass.getpass("SDK トークン（mgst_…）を貼り付けて Enter（画面には出ません）: ").strip()
if not tok.startswith("mgst_"):
    print("mgst_ で始まっていないので送りません")
    sys.exit(1)
s = serial.Serial()
s.port, s.baudrate, s.timeout = sys.argv[1], 115200, 0.2
s.dtr, s.rts = True, False
s.open()
time.sleep(0.5)
s.reset_input_buffer()
s.write((">sdk_token=" + tok + "\n").encode("ascii"))
s.flush()
tok = None
end = time.time() + 5
buf = b""
while time.time() < end:
    buf += s.read(4096)
    if b"@sdk_token" in buf and buf.rstrip().endswith(b"\n") is False:
        pass
s.close()
reply = [l for l in buf.decode("utf-8", "replace").splitlines() if l.startswith("@sdk_token")]
print("本体の返事:", reply[-1] if reply else "（@sdk_token の返事なし）")
