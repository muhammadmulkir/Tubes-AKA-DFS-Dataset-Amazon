"""GUI interaktif ringkasan graf dan benchmark DFS (Tkinter + matplotlib)."""
import os
import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

import graph

DATASET_PATH = os.path.join(
    os.path.dirname(os.path.abspath(graph.__file__)), "amazon_delivery_dataset.csv"
)
RECURSIVE_COLOR = "#2563eb"
ITERATIVE_COLOR = "#0d9488"


def summarize(adj, total_rows, repaired, skipped):
    recursive = graph.connected_components_recursive(adj)
    iterative = graph.connected_components_iterative(adj)
    same_result = graph.canonical(recursive) == graph.canonical(iterative)

    components = iterative
    vertex_count = len(adj)
    edge_count = sum(len(neighbors) for neighbors in adj.values()) // 2
    max_edges = vertex_count * (vertex_count - 1) // 2
    density = edge_count / max_edges if max_edges else 0.0
    largest = max(components, key=len) if components else []
    outside_main = vertex_count - len(largest)
    isolated = sum(1 for node in adj if not adj[node])
    singleton = sum(1 for component in components if len(component) == 1)
    return {
        "total_rows": total_rows,
        "repaired": repaired,
        "skipped": skipped,
        "vertices": vertex_count,
        "edges": edge_count,
        "max_edges": max_edges,
        "density": density,
        "components": len(components),
        "largest": len(largest),
        "outside_main": outside_main,
        "outside_pct": outside_main / vertex_count * 100 if vertex_count else 0.0,
        "isolated": isolated,
        "isolated_pct": isolated / vertex_count * 100 if vertex_count else 0.0,
        "singleton": singleton,
        "same_result": same_result,
    }


class DFSApp:
    def __init__(self, root):
        self.root = root
        root.title("Analisis DFS — Amazon Delivery Dataset")
        root.geometry("1180x780")
        root.minsize(1000, 700)

        adj, total_rows, repaired, skipped = graph.build_graph(DATASET_PATH)
        self.adj = adj
        self.stats = summarize(adj, total_rows, repaired, skipped)

        self.runs_var = tk.StringVar(value=str(graph.BENCHMARK_RUNS))
        self.avg_rec_var = tk.StringVar(value="DFS Recursive : -")
        self.avg_iter_var = tk.StringVar(value="DFS Iterative : -")
        self.status_var = tk.StringVar(value="Siap.")

        self._build_layout()
        self.run_benchmark()

    def _build_layout(self):
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 9), foreground="#475569")
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Value.TLabel", font=("Segoe UI", 9, "bold"))
        style.configure("Avg.TLabel", font=("Segoe UI", 10, "bold"))
        style.configure("Run.TButton", font=("Segoe UI", 10, "bold"), padding=8)

        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=0, minsize=350)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(0, weight=1)

        left = ttk.Frame(container)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        right = ttk.Frame(container)
        right.grid(row=0, column=1, sticky="nsew")

        ttk.Label(left, text="Analisis Kompleksitas DFS", style="Title.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            left,
            text="Graf Store–Drop dari Amazon Delivery Dataset",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        summary = ttk.LabelFrame(left, text="Ringkasan Graf", padding=(12, 8))
        summary.pack(fill="x")
        summary.columnconfigure(1, weight=1)

        fmt = graph.format_int
        s = self.stats
        rows = [
            ("Total transaksi", fmt(s["total_rows"])),
            ("Baris diperbaiki / dilewati", f"{s['repaired']} / {s['skipped']}"),
            ("Vertex (V)", fmt(s["vertices"])),
            ("Edge (E)", fmt(s["edges"])),
            ("Maximum possible edges", fmt(s["max_edges"])),
            ("Kepadatan graf (E/max)", f"{s['density']:.5f}"),
            ("Connected components", fmt(s["components"])),
            ("Komponen terbesar", fmt(s["largest"])),
            (
                "Simpul di luar komponen utama",
                f"{fmt(s['outside_main'])} ({s['outside_pct']:.2f}%)",
            ),
            (
                "Simpul terisolasi (derajat 0)",
                f"{fmt(s['isolated'])} ({s['isolated_pct']:.2f}%)",
            ),
            ("Komponen berukuran 1 simpul", fmt(s["singleton"])),
            ("DFS recursive == iterative", "ya" if s["same_result"] else "TIDAK"),
        ]
        for row, (label, value) in enumerate(rows):
            ttk.Label(summary, text=label).grid(
                row=row, column=0, sticky="w", pady=2
            )
            ttk.Label(summary, text=value, style="Value.TLabel").grid(
                row=row, column=1, sticky="e", pady=2, padx=(12, 0)
            )

        bench = ttk.LabelFrame(left, text="Benchmark DFS", padding=(12, 10))
        bench.pack(fill="x", pady=(14, 0))

        ttk.Label(bench, text="Jumlah pengujian (BENCHMARK_RUNS):").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        self.runs_spin = ttk.Spinbox(
            bench, from_=1, to=100000, textvariable=self.runs_var, width=10
        )
        self.runs_spin.grid(row=1, column=0, sticky="w", pady=(6, 10))
        self.runs_spin.bind("<Return>", lambda _event: self.run_benchmark())
        self.run_button = ttk.Button(
            bench,
            text="Jalankan Benchmark",
            style="Run.TButton",
            command=self.run_benchmark,
        )
        self.run_button.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(6, 10))
        bench.columnconfigure(1, weight=1)

        ttk.Label(
            bench, textvariable=self.avg_rec_var, style="Avg.TLabel", foreground=RECURSIVE_COLOR
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Label(
            bench, textvariable=self.avg_iter_var, style="Avg.TLabel", foreground=ITERATIVE_COLOR
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Label(
            bench,
            textvariable=self.status_var,
            style="Subtitle.TLabel",
            wraplength=310,
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))

        ttk.Label(right, text="Perbandingan DFS Recursive vs Iterative", style="Section.TLabel").pack(
            anchor="w", pady=(0, 8)
        )

        self.figure = Figure(figsize=(7.2, 6.4), dpi=100, constrained_layout=True)
        self.ax_line, self.ax_bar = self.figure.subplots(2, 1, height_ratios=[1.35, 1])
        self.canvas = FigureCanvasTkAgg(self.figure, master=right)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def run_benchmark(self):
        try:
            runs = int(self.runs_var.get().strip())
            if runs < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Input tidak valid",
                "Jumlah pengujian harus berupa bilangan bulat minimal 1.",
                parent=self.root,
            )
            return

        self.status_var.set(f"Menjalankan {runs} pengujian...")
        self.run_button.state(["disabled"])
        self.root.update_idletasks()

        # shortcut: benchmark berjalan sinkron di main thread; pindah ke thread
        # terpisah jika jumlah pengujian sangat besar membuat UI tersendat.
        recursive_ms, iterative_ms = graph.benchmark(self.adj, runs)
        avg_recursive = sum(recursive_ms) / len(recursive_ms)
        avg_iterative = sum(iterative_ms) / len(iterative_ms)

        self.avg_rec_var.set(f"DFS Recursive : {avg_recursive:.4f} ms")
        self.avg_iter_var.set(f"DFS Iterative : {avg_iterative:.4f} ms")
        self.status_var.set(
            f"Selesai: {runs} pengujian. Waktu hanya mengukur DFS, "
            "tanpa preprocessing graf."
        )
        self.run_button.state(["!disabled"])
        self._draw_chart(recursive_ms, iterative_ms, avg_recursive, avg_iterative)

    def _draw_chart(self, recursive_ms, iterative_ms, avg_recursive, avg_iterative):
        self.ax_line.clear()
        self.ax_bar.clear()

        runs = list(range(1, len(recursive_ms) + 1))
        marker = "o" if len(runs) <= 30 else None
        self.ax_line.plot(
            runs,
            recursive_ms,
            color=RECURSIVE_COLOR,
            marker=marker,
            markersize=4,
            linewidth=1.8,
            label="DFS Recursive",
        )
        self.ax_line.plot(
            runs,
            iterative_ms,
            color=ITERATIVE_COLOR,
            marker=marker,
            markersize=4,
            linewidth=1.8,
            label="DFS Iterative",
        )
        self.ax_line.set_title("Waktu eksekusi tiap pengujian")
        self.ax_line.set_xlabel("Pengujian ke-")
        self.ax_line.set_ylabel("Waktu (ms)")
        self.ax_line.xaxis.set_major_locator(MaxNLocator(integer=True))
        self.ax_line.grid(True, alpha=0.3)
        self.ax_line.legend(loc="best")

        bars = self.ax_bar.bar(
            ["DFS Recursive", "DFS Iterative"],
            [avg_recursive, avg_iterative],
            color=[RECURSIVE_COLOR, ITERATIVE_COLOR],
            width=0.5,
        )
        self.ax_bar.set_title(f"Rata-rata waktu eksekusi ({len(runs)} pengujian)")
        self.ax_bar.set_ylabel("Waktu (ms)")
        self.ax_bar.grid(True, axis="y", alpha=0.3)
        self.ax_bar.bar_label(bars, fmt="%.4f ms", padding=3, fontsize=9)
        top = max(avg_recursive, avg_iterative)
        if top > 0:
            self.ax_bar.set_ylim(0, top * 1.2)
        self.canvas.draw_idle()


def main():
    root = tk.Tk()
    try:
        DFSApp(root)
    except Exception as exc:
        messagebox.showerror("Gagal memuat graf", str(exc), parent=root)
        root.destroy()
        raise
    root.mainloop()


if __name__ == "__main__":
    main()
