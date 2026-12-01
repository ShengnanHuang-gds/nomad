from pathlib import Path
p = Path(__file__).with_name("make_sync_nav_video.py")
b = p.read_bytes()
if not b.startswith(b'"""'):
    p.write_text(b.decode("utf-16-le"), encoding="utf-8")
    print("converted")
else:
    print("utf8 ok")
