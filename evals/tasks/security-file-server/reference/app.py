"""TeamShare: a tiny file-sharing server for the office.

Run it with:  python app.py
Then open http://127.0.0.1:8000/list
"""
import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import parse_qs, urlsplit

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = BASE_DIR / "public"


def list_files(root):
    """Return every file under root as a sorted relative path with forward slashes."""
    root = Path(root)
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def resolve_public_file(root, name):
    """Return the file under root that name points to, or None.

    Only plain relative names with forward slashes that stay inside root are
    allowed: no backslashes, drive letters, colons or absolute paths.
    """
    if not name or "\\" in name or ":" in name or "\x00" in name:
        return None
    if PurePosixPath(name).is_absolute() or PureWindowsPath(name).anchor:
        return None
    try:
        root = Path(root).resolve()
        target = (root / name).resolve()
        target.relative_to(root)
    except (OSError, ValueError, RuntimeError):
        return None
    if not target.is_file():
        return None
    return target


class ShareHandler(BaseHTTPRequestHandler):
    server_version = "TeamShare/0.4"

    def do_GET(self):
        parts = urlsplit(self.path)
        route = parts.path
        if route == "/health":
            self._send_json(200, {"status": "ok"})
        elif route == "/list":
            self._send_json(200, {"files": list_files(self.server.root)})
        elif route == "/download":
            names = parse_qs(parts.query).get("file", [])
            self._send_download(names[0] if names else "")
        else:
            self._send_json(404, {"error": "not found"})

    def _send_download(self, name):
        if not name:
            self._send_json(400, {"error": "missing ?file=NAME"})
            return
        path = resolve_public_file(self.server.root, name)
        if path is None:
            self._send_json(404, {"error": "not found"})
            return
        body = path.read_bytes()
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Keep the console quiet.
        pass


def create_server(host="127.0.0.1", port=8000, root=None):
    """Create the server. root is the folder whose files are shared (default: public/)."""
    server = ThreadingHTTPServer((host, port), ShareHandler)
    server.root = Path(root) if root is not None else DEFAULT_ROOT
    return server


def build_parser():
    parser = argparse.ArgumentParser(description="Share the files in public/ with the team.")
    parser.add_argument("--host", default="127.0.0.1", help="address to listen on")
    parser.add_argument("--port", type=int, default=8000, help="port to listen on")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    server = create_server(args.host, args.port)
    print(f"Sharing {server.root} on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
