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
            # Wikimedia'nın hız sınırına uyulur, sunucu süre bildirirse o kadar beklenir
            bildirilen = getattr(hata, "headers", None) and hata.headers.get("Retry-After")
            bekle = max(60 * (deneme + 1), int(bildirilen) if str(bildirilen).isdigit() else 0)
            print("bekleniyor", bekle, hata, flush=True)
            time.sleep(bekle)
    raise RuntimeError(f"indirilemedi {url}")


def kaydet(mesaj):
    """Yarıda kalırsa emek boşa gitmesin diye ara ara depoya gönderir."""
    subprocess.run(["git", "add", "erkek"], cwd=K, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=K).returncode:
        subprocess.run(["git", "commit", "-q", "-m", mesaj], cwd=K, check=True)
        subprocess.run(["git", "pull", "-q", "--rebase"], cwd=K, check=True)
        subprocess.run(["git", "push", "-q"], cwd=K, check=True)


def sure_sn(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


# Önce uygulamaya gömülecek kısa sureler ve ayet kesitleri, sonra kısadan uzuna gerisi
ONCE = [1, 103, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 14, 43, 2]
sira = ONCE + sorted((n for n in map(int, liste) if n not in ONCE), key=lambda n: liste[str(n)]["sn"])
eksik, yeni = [], 0
for n in sira:
    hedef = K / "erkek" / f"{n}.m4a"
    pencereler = [(ad, a) for ad, a in ayetler.items() if a["sure"] == n and not (K / "pencere" / f"{ad}.flac").exists()]
    if hedef.exists() and not pencereler:
        continue
    gecici = pathlib.Path("/tmp") / f"{n}{pathlib.Path(liste[str(n)]['url']).suffix}"
    try:
        indir(liste[str(n)]["url"], gecici)
    except RuntimeError as hata:
        print(hata, flush=True)
        eksik.append(n)
        continue
    beklenen, gelen = liste[str(n)]["sn"], sure_sn(gecici)
    # Commons süreyi dosya boyutundan tahmin ettiği için birkaç saniye şaşabilir, yarım inen dosya kısa kalır
    if gelen < beklenen - 3:
        print(f"{n}. sure kısa geldi, beklenen {beklenen}, gelen {gelen}", flush=True)
        eksik.append(n)
        continue
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(gecici), "-vn", "-map_metadata", "-1", "-af", "volume=-3dB",
                    "-ac", "1", "-ar", "24000", "-c:a", "aac", "-b:a", "36k", "-movflags", "+faststart", str(hedef)], check=True)
    for ad, a in pencereler:
        pay = max(60, gelen * 0.03)
        bas, son = max(0, a["oran"][0] * gelen - pay), min(gelen, a["oran"][1] * gelen + pay)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{bas:.2f}", "-to", f"{son:.2f}", "-i", str(gecici),
                        "-ac", "1", "-ar", "24000", str(K / "pencere" / f"{ad}.flac")], check=True)
    gecici.unlink()
    print(n, round(gelen), "sn", hedef.stat().st_size // 1024, "KB", flush=True)
    yeni += 1
    if yeni % 8 == 0:
        kaydet("Erkek sesiyle Kur'an kayıtlarını ekle")
    time.sleep(15)

kaydet("Erkek sesiyle Kur'an kayıtlarını ekle")
if eksik:
    sys.exit(f"eksik kalan sureler {eksik}")
