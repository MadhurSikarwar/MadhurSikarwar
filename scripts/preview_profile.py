"""Build an untracked, GitHub-width preview. Requires the Python markdown package.

python scripts/preview_profile.py
python -m http.server 8768 --bind 127.0.0.1
Open http://127.0.0.1:8768/output/profile/ in a browser.
This is a local review aid; GitHub renders README.md itself.
"""

from pathlib import Path
import argparse
import hashlib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import re
import threading
from urllib.request import urlopen
import webbrowser
import markdown

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "profile"
URL = "http://127.0.0.1:8768/output/profile/"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serve', action='store_true', help='Keep the local preview server running')
    parser.add_argument('--open', action='store_true', help='Open the preview in your browser and serve it if needed')
    args = parser.parse_args()
    source = (ROOT / "README.md").read_text(encoding="utf-8")
    source = source.replace("<details>", '<details markdown="1">')
    body = markdown.markdown(source, extensions=["extra"])
    def image_url(match):
        key, name = match.groups()
        version = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:10]
        return f'{key}="../../{name}?v={version}"'
    body = re.sub(r'(src|srcset)="(assets/[^\"]+)"', image_url, body)
    OUT.mkdir(parents=True, exist_ok=True)
    page = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Madhur Sikarwar · RDR2 profile preview</title><style>
*{box-sizing:border-box}html{color-scheme:dark}body{margin:0;background:#0d1117;color:#e6edf3;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}
.preview-tools{max-width:896px;margin:22px auto 12px;display:flex;gap:16px;align-items:center;padding:0 16px;font-size:13px;color:#9198a1}
article{max-width:896px;margin:0 auto 40px;padding:32px;border:1px solid #3d444d;border-radius:6px}
p{margin:0 0 16px}img{max-width:100%;height:auto;vertical-align:middle}picture{display:block}a{color:#79c0ff;text-decoration:none}a:hover{text-decoration:underline}
h2{font-size:24px;font-weight:600;margin:28px 0 16px;padding-bottom:8px;border-bottom:1px solid #3d444d}h3{font-size:20px;margin:24px 0 12px}strong{font-weight:600}
details{margin:24px 0}summary{cursor:pointer}table{border-collapse:collapse;display:block;overflow:auto;margin-bottom:16px;font-size:14px}td,th{padding:8px 12px;border:1px solid #3d444d;text-align:left}tr:nth-child(2n){background:#161b22}hr{height:1px;border:0;background:#3d444d;margin:28px 0}sub{font-size:13px}
@media(max-width:640px){article{padding:16px;border:0;border-radius:0;margin-bottom:0}.preview-tools{margin-top:12px}h2{margin-top:24px}td,th{min-width:150px}td:nth-child(2){min-width:260px}}
</style></head><body><nav class="preview-tools" aria-label="Preview tools"><span>RDR2 edition · GitHub README width</span></nav><article class="markdown-body">BODY</article></body></html>'''
    (OUT / "index.html").write_text(page.replace("BODY", body), encoding="utf-8")
    print("Preview: " + URL, flush=True)
    if args.open:
        try:
            with urlopen(URL, timeout=1) as response:
                already_serving = b'RDR2 profile preview' in response.read()
        except OSError:
            already_serving = False
        if already_serving:
            webbrowser.open(URL)
            return
    if args.serve or args.open:
        server = ThreadingHTTPServer(('127.0.0.1', 8768), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
        if args.open:
            threading.Timer(.2, lambda: webbrowser.open(URL)).start()
        print('Keep this window open while viewing the preview. Press Ctrl+C to stop.', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
