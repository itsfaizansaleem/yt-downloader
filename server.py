#!/usr/bin/env python3
"""YT Full Downloader - local server (localhost:8765)
Extension isko POST karti hai, ye yt-dlp + ffmpeg se full quality
video / poori playlist ko PC ke Downloads/YT-Downloader me save karta hai.
Koi external Python package nahi chahiye - sirf stdlib.
yt-dlp aur ffmpeg alag se install hone chahiye (start script khud install kar deta hai).
"""
import json, os, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

PORT = 8765
DOWNLOADS = Path.home() / "Downloads" / "YT-Downloader"
DOWNLOADS.mkdir(parents=True, exist_ok=True)

def which(name):
    return shutil.which(name)

def run_ytdlp(url, quality, fmt, is_playlist):
    ytdlp = which("yt-dlp")
    if not ytdlp:
        return {"ok": False, "error": "yt-dlp nahi mila. Terminal me chalao: pip install -U yt-dlp"}
    out = DOWNLOADS / ("%(playlist_title)s/%(title)s [%(id)s].%(ext)s" if is_playlist else "%(title)s [%(id)s].%(ext)s")
    cmd = [ytdlp, "--no-playlist" if not is_playlist else "--yes-playlist",
           "--no-warnings", "-o", str(out), url]
    if fmt == "mp3":
        cmd += ["-f", "bestaudio/best", "--extract-audio", "--audio-format", "mp3", "--audio-quality", "0"]
    else:
        q = quality or "1080"
        # best video <= quality + best audio, merge mp4 (ffmpeg chahiye)
        cmd += ["-f", f"bestvideo[height<={q}]+bestaudio/best[height<={q}]/best",
                "--merge-output-format", "mp4", "--remux-video", "mp4"]
    print("RUN:", " ".join(cmd), flush=True)
    # Background me chalao taake browser wait na kare
    def _run():
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
            print("DONE rc=", p.returncode, flush=True)
            if p.returncode != 0:
                print(p.stdout[-2000:], flush=True)
                print(p.stderr[-2000:], flush=True)
        except Exception as e:
            print("ERROR:", e, flush=True)
    threading.Thread(target=_run, daemon=True).start()
    return {"ok": True, "mode": "server", "quality": quality, "format": fmt,
            "playlist": bool(is_playlist),
            "folder": str(DOWNLOADS),
            "note": "Download background me chal raha hai. Folder: " + str(DOWNLOADS)}

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()
    def _json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if urlparse(self.path).path == "/ping":
            self._json(200, {"ok": True, "ytdlp": bool(which("yt-dlp")),
                             "ffmpeg": bool(which("ffmpeg")), "folder": str(DOWNLOADS)})
        else:
            self._json(404, {"ok": False, "error": "not found"})
    def do_POST(self):
        if urlparse(self.path).path != "/download":
            self._json(404, {"ok": False, "error": "not found"}); return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(n) or b"{}")
        except Exception as e:
            self._json(400, {"ok": False, "error": str(e)}); return
        url = data.get("url") or ""
        if "youtube.com" not in url and "youtu.be" not in url:
            self._json(400, {"ok": False, "error": "Ye YouTube URL nahi hai"}); return
        res = run_ytdlp(url, str(data.get("quality") or "1080"),
                        str(data.get("format") or "mp4"), bool(data.get("playlist")))
        self._json(200 if res.get("ok") else 500, res)
    def log_message(self, *a):
        sys.stderr.write("%s - %s\n" % (self.address_string(), a[0] if a else ""))

if __name__ == "__main__":
    print(f"YT Full Downloader server chal raha hai: http://127.0.0.1:{PORT}", flush=True)
    print(f"Download folder: {DOWNLOADS}", flush=True)
    print(f"yt-dlp: {which('yt-dlp') or 'NAHI MILA - pip install -U yt-dlp'}", flush=True)
    print(f"ffmpeg: {which('ffmpeg') or 'NAHI MILA - 1080p+ merge ke liye zaroori hai'}", flush=True)
    print("Band karne ke liye Ctrl+C dabao.", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
