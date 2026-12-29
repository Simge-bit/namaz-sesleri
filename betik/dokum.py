"""Uygulamaya gömülecek kısa sureleri ve ayet pencerelerini kelime zamanlarıyla yazıya döker."""
import json, pathlib
from faster_whisper import WhisperModel

K = pathlib.Path(__file__).resolve().parents[1]
KISA = [1, 103, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114]
model = WhisperModel("medium", device="cpu", compute_type="int8")
sonuc = {}
for p in [K / f"erkek/{n}.m4a" for n in KISA] + sorted((K / "pencere").glob("*.flac")):
    parcalar, _ = model.transcribe(str(p), language="ar", word_timestamps=True, beam_size=5)
    sonuc[p.stem] = [[round(w.start, 2), round(w.end, 2), w.word] for s in parcalar for w in s.words]
    print(p.stem, len(sonuc[p.stem]), flush=True)
(K / "pencere/dokum.json").write_text(json.dumps(sonuc, ensure_ascii=False))
