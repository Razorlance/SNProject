from __future__ import annotations

import io
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    from PIL import Image

    HAVE_PIL = True
except Exception:
    HAVE_PIL = False

BACKEND = Path(__file__).resolve().parent.parent
SNAPSHOT = BACKEND / "data" / "exercises_seed.json"
OUT_DIR = BACKEND / "data" / "exercise_images"
MAX_WIDTH = 360
QUALITY = 78


def download_one(ex: dict) -> tuple[str, str]:
    eid = ex["id"]
    url = ex.get("gifUrl", "")
    if not url.startswith("http"):
        return ("skip", eid)
    dst = OUT_DIR / f"{eid}.jpg"
    if dst.exists():
        return ("exists", eid)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=30).read()
        if HAVE_PIL:
            img = Image.open(io.BytesIO(data)).convert("RGB")
            if img.width > MAX_WIDTH:
                height = int(img.height * MAX_WIDTH / img.width)
                img = img.resize((MAX_WIDTH, height))
            img.save(dst, "JPEG", quality=QUALITY, optimize=True)
        else:
            dst.write_bytes(data)
        return ("ok", eid)
    except Exception as exc:
        return ("fail", f"{eid}: {exc}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    stats = {"ok": 0, "exists": 0, "skip": 0, "fail": 0}
    fails: list[str] = []

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(download_one, ex) for ex in data]
        for i, fut in enumerate(as_completed(futures), 1):
            status, info = fut.result()
            stats[status] += 1
            if status == "fail":
                fails.append(info)
            if i % 100 == 0:
                print(f"{i}/{len(data)} ...", flush=True)

    print("Готово:", stats)
    if fails:
        print("Примеры ошибок:", fails[:5])


if __name__ == "__main__":
    main()
