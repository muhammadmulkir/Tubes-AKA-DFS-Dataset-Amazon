# Benchmark DFS Amazon

Dari folder utama repo, jalankan `python3 -m http.server 8000 --bind 127.0.0.1` (Windows bisa memakai `py` sebagai pengganti `python3`). Buka http://127.0.0.1:8000/web/ dan pilih 1–1.000 pengujian. Membuka index.html dengan klik ganda bisa membuat browser memblokir worker dan data graf.

Sertakan seluruh folder web saat commit, termasuk runtime/python_stdlib.zip dan berkas .wasm. Jika repo mengabaikan file ZIP, gunakan `git add -f web/runtime/python_stdlib.zip`.

Browser menjalankan functions.py melalui Pyodide di worker.js. adjacency.json berisi graf yang sudah diproses. Perubahan pada CSV atau graph.py di luar folder web tidak otomatis memperbarui data dan fungsi di sini.
