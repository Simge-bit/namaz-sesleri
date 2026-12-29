"""Erkek sesiyle Kur'an kayıtlarını Wikimedia Commons'tan alıp erkek/<sure>.m4a olarak yazar.

Okuyan Aaqib Azeez, kayıtlar kendi yüklemesidir ve CC0 lisanslıdır. Liste betik/erkek.json'dadır.
Kaldığı yerden devam eder. Kısa ayet kesitleri için pencereleri de pencere/ klasörüne çıkarır.
"""
import json, pathlib, subprocess, sys, time, urllib.error, urllib.request

K = pathlib.Path(__file__).resolve().parents[1]
liste = json.loads((K / "betik/erkek.json").read_text())
ayetler = json.loads((K / "betik/ayetler.json").read_text())
(K / "erkek").mkdir(exist_ok=True)
(K / "pencere").mkdir(exist_ok=True)


def indir(url, hedef):
    istek = urllib.request.Request(url, headers={"User-Agent": "quran-audio-fetch/1.0"})
    for deneme in range(10):
        try:
            with urllib.request.urlopen(istek, timeout=300) as r, open(hedef, "wb") as f:
                while parca := r.read(1 << 20):
                    f.write(parca)
            return
        except (urllib.error.URLError, TimeoutError, ConnectionError) as hata:
            bekle = 30 * (deneme + 1)
            print("bekleniyor", bekle, hata, flush=True)
            time.sleep(bekle)
    sys.exit(f"indirilemedi {url}")


def sure_sn(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


for n in sorted(map(int, liste)):
    hedef = K / "erkek" / f"{n}.m4a"
    pencereler = [(ad, a) for ad, a in ayetler.items() if a["sure"] == n and not (K / "pencere" / f"{ad}.flac").exists()]
    if hedef.exists() and not pencereler:
        continue
    gecici = pathlib.Path("/tmp") / f"{n}{pathlib.Path(liste[str(n)]['url']).suffix}"
    indir(liste[str(n)]["url"], gecici)
    beklenen, gelen = liste[str(n)]["sn"], sure_sn(gecici)
    if abs(beklenen - gelen) > 3:
        sys.exit(f"{n}. surenin süresi tutmuyor, beklenen {beklenen}, gelen {gelen}")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(gecici), "-vn", "-map_metadata", "-1", "-af", "volume=-3dB",
                    "-ac", "1", "-ar", "24000", "-c:a", "aac", "-b:a", "36k", "-movflags", "+faststart", str(hedef)], check=True)
    for ad, a in pencereler:
        pay = max(60, gelen * 0.03)
        bas, son = max(0, a["oran"][0] * gelen - pay), min(gelen, a["oran"][1] * gelen + pay)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{bas:.2f}", "-to", f"{son:.2f}", "-i", str(gecici),
                        "-ac", "1", "-ar", "24000", str(K / "pencere" / f"{ad}.flac")], check=True)
    gecici.unlink()
    print(n, round(gelen), "sn", hedef.stat().st_size // 1024, "KB", flush=True)
    time.sleep(4)
