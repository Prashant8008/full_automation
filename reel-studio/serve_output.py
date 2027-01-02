"""Serve ONLY finished media from ./output (png/jpg/mp4) so Meta can fetch it.

The old pipeline ran `python -m http.server` in the project root, which exposed
.env, client_secret.json and youtube_token.pickle to anyone with the ngrok URL.
This server refuses everything except files directly inside ./output.
"""
import http.server
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
OUTPUT = os.path.join(ROOT, "output")
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".mp4"}


class OutputOnlyHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def _allowed(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if not path.startswith("/output/"):
            return False
        real = os.path.realpath(self.translate_path(path))
        return (os.path.dirname(real) == os.path.realpath(OUTPUT)
                and os.path.splitext(real)[1].lower() in ALLOWED_EXT
                and os.path.isfile(real))

    def do_GET(self):
        if not self._allowed():
            self.send_error(404)
            return
        super().do_GET()

    def do_HEAD(self):
        if not self._allowed():
            self.send_error(404)
            return
        super().do_HEAD()

    def list_directory(self, path):
        self.send_error(404)
        return None


def main(port=8000):
    os.makedirs(OUTPUT, exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), OutputOnlyHandler)
    print(f"Serving only ./output media on http://127.0.0.1:{port}/output/")
    srv.serve_forever()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8000)
