"""Paralel, kaldigi yerden devam eden indirici.
Kullanim: python indir.py liste.txt
liste.txt her satir:  <url> <hedef dosya yolu>
Her dosya 8 parcaya bolunur; parcalar .partN olarak yazilir, bitince birlestirilir.
Ilerleme indir.log dosyasina yazilir.
"""
import os, sys, time, threading, urllib.request

SEG = 8
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "indir.log")
UA = {"User-Agent": "curl/8.0"}


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def final_url_and_size(url):
    req = urllib.request.Request(url, method="HEAD", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.geturl(), int(r.headers["Content-Length"])


def fetch_range(url, start, end, part, state, key):
    have = os.path.getsize(part) if os.path.exists(part) else 0
    state[key] = have
    while start + have <= end:
        try:
            req = urllib.request.Request(url, headers={**UA, "Range": f"bytes={start + have}-{end}"})
            with urllib.request.urlopen(req, timeout=60) as r, open(part, "ab") as f:
                while True:
                    buf = r.read(1 << 20)
                    if not buf:
                        break
                    f.write(buf)
                    have += len(buf)
                    state[key] = have
        except Exception as e:  # yeniden dene
            log(f"  tekrar deneniyor ({os.path.basename(part)}): {e}")
            time.sleep(3)


def download(url, dest):
    if os.path.exists(dest):
        log(f"VAR: {dest}")
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    real, size = final_url_and_size(url)
    log(f"BASLADI: {os.path.basename(dest)} ({size / 1e9:.2f} GB)")
    step = size // SEG
    state, threads, parts = {}, [], []
    for i in range(SEG):
        s = i * step
        e = size - 1 if i == SEG - 1 else (i + 1) * step - 1
        part = f"{dest}.part{i}"
        parts.append(part)
        t = threading.Thread(target=fetch_range, args=(real, s, e, part, state, i), daemon=True)
        t.start()
        threads.append(t)
    last, t0 = 0, time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(15)
        done = sum(state.values())
        log(f"  {os.path.basename(dest)}: {done / 1e9:.2f}/{size / 1e9:.2f} GB  {(done - last) / 15 / 1e6:.1f} MB/s")
        last = done
    with open(dest + ".tmp", "wb") as out:
        for p in parts:
            with open(p, "rb") as f:
                while True:
                    b = f.read(1 << 24)
                    if not b:
                        break
                    out.write(b)
    if os.path.getsize(dest + ".tmp") != size:
        log(f"HATA boyut tutmadi: {dest}")
        return
    os.replace(dest + ".tmp", dest)
    for p in parts:
        os.remove(p)
    log(f"BITTI: {os.path.basename(dest)} ({(time.time() - t0) / 60:.1f} dk)")


if __name__ == "__main__":
    for line in open(sys.argv[1], encoding="utf-8-sig"):
        line = line.strip()
        if line and not line.startswith("#"):
            u, d = line.split(" ", 1)
            download(u, d)
    log("HEPSI BITTI")
