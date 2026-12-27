"""Server lokal untuk benchmark DFS."""
import io
import json
import os
import traceback
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
import graph

ASSETS = {"/index.html": "text/html; charset=utf-8", "/styles.css": "text/css",
          "/app.js": "text/javascript", "/mark.svg": "image/svg+xml",
          "/fonts/dm-400.ttf": "font/ttf", "/fonts/dm-700.ttf": "font/ttf"}


def benchmark(runs):
    # HTTPServer handles one request at a time, including stdout capture.
    original = graph.BENCHMARK_RUNS
    output = io.StringIO()
    try:
        graph.BENCHMARK_RUNS = runs
        with redirect_stdout(output):
            graph.main()
    finally:
        graph.BENCHMARK_RUNS = original

    # Use the script's own printed statistics, times and averages.
    fields = {}
    times = []
    for line in output.getvalue().splitlines():
        if line.startswith("  ") and ":" in line:
            label, value = line.split(":", 1)
            fields[label.strip()] = value.strip()
        elif line.startswith("|"):
            label, rec, itr = map(str.strip, line.strip("|").split("|"))
            if label.isdigit():
                times.append((float(rec), float(itr)))
            elif label.startswith("Average"):
                averages = [float(rec), float(itr)]
    if len(times) != runs:
        raise ValueError("Unexpected graph.py table format")

    def number(key):
        return int(fields[key].split()[0].replace(".", ""))

    stats = dict(transactions=number("Total transaksi"), repaired=number("Baris diperbaiki"),
                 skipped=number("Baris dilewati"), vertices=number("Jumlah vertex (V)"),
                 edges=number("Jumlah edge (E)"), maxEdges=number("Maximum possible edges"),
                 density=float(fields["Kepadatan graf (E/max)"]),
                 components=number("Connected components"), largest=number("Komponen terbesar"),
                 outside=number("Simpul di luar komponen utama"),
                 isolated=number("Simpul terisolasi (derajat 0)"),
                 singletons=number("Komponen berukuran 1 simpul"),
                 identical=fields["DFS recursive == iterative"] == "ya")
    return dict(stats=stats, recursive=[r for r, i in times], iterative=[i for r, i in times],
                averages=averages, environment=" · ".join(
                    k + " " + fields[k] for k in ("OS", "Python", "CPU", "pandas")))


class Handler(BaseHTTPRequestHandler):
    def send_data(self, content, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        path = "/index.html" if self.path == "/" else self.path
        if path not in ASSETS:
            return self.send_error(404)
        self.send_data((ROOT / path[1:]).read_bytes(), ASSETS[path])

    def do_POST(self):
        if self.path != "/benchmark":
            return self.send_error(404)
        if self.headers.get("Content-Type") != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 128:
                raise ValueError
            runs = json.loads(self.rfile.read(size))["runs"]
            if type(runs) is not int or not 1 <= runs <= 1000:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        try:
            result = benchmark(runs)
        except Exception:
            traceback.print_exc()
            return self.send_error(500)
        self.send_data(json.dumps(result).encode(), "application/json")


if __name__ == "__main__":
    os.chdir(ROOT)
    with HTTPServer(("127.0.0.1", 8000), Handler) as server:
        print("Buka http://127.0.0.1:8000/  |  Ctrl+C untuk berhenti", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
