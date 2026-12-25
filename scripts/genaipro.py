#!/usr/bin/env python3
"""genaipro.io istemcisi — film hattının tüm üretim çağrıları buradan geçer.

API anahtarı: GENAIPRO_API_KEY ortam değişkeni ya da repo kökündeki .env dosyası.
(genaipro.io → avatar → Manage Account → API Key)

Tekil komutlar (sonucu indirir, JSON özet basar):
  credits                                           Veo + Voice AI kredi durumu
  fetch TASK_ID --out x.png                         Tamamlanmış görevi yeniden indir (kredisiz)
  image  --prompt P [--ref a.png ...] --out x.png   Görsel (Nano Banana Pro / Imagen / GPT)
  video  --start k.png [--end e.png] --prompt P --out x.mp4    Veo frames-to-video
  ingredients --ref a.png [...] --prompt P --out x.mp4         Veo, referanslardan video
  video/ingredients ... --omni [--omni-duration 4|6|8|10] [--omni-resolution 720p]
                                                    Omni 1.1 (omni_flash), video başına ücretli
  dance-options                                     Seedance (dance_*) modelleri, süre ve fiyatları (kredisiz)
  dance  --prompt-file P.txt --duration 10 --resolution 480p --max-credits 5 --out x.mp4
         [--model happywanx|dance_2_5] [--ref a.png b.mp4 c.mp3 ...] [--start k.png [--end e.png]]
                                                    HappyWan (2-45 sn) / Seedance (4-30 sn): çok çekimli, sesli
  dance-image --prompt P [--ref a.png ...] --max-credits 1.5 --out x.png
                                                    Seedream görsel (karakter sayfası, mekân)
  voices [--search S] [--language tr] [--gender female]        ElevenLabs ses kataloğu
  voice-design --instructions "..."                 Sirius ses tasarımı önizlemesi (ücretsiz)
  voice-design-save ID --name AD                    Önizlemeyi kaydet → voice_design_id
  tts --engine labs --voice-id V --text T --out x.mp3
  tts --engine sirius (--voice V | --voice-design-id D) [--style S] --text T --out x.mp3

Çekim listesi üzerinde toplu komutlar (03_cekim_listesi.json'ı günceller):
  keyframes projects/<slug> [--ids S01,S02] [--variants 2]
  clips     projects/<slug> [--ids S01,S02] [--variants 2]
  happywan  projects/<slug> [--ids K01] --resolution 480p --max-credits 5   (scripts/cekim.py planından)

Kredi: API 1/100 kredi biriminde sayı döndürür (465 → sitede 4,65 kredi). Buradaki çıktı ve
--max-credits hep SİTEDEKİ kredidir.
"""
import argparse
import http.client
import json
import math
import mimetypes
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import cekim

BASE = os.environ.get("GENAIPRO_BASE_URL", "https://genaipro.io/api")
ROOT = Path(__file__).resolve().parent.parent
# urllib'in varsayılan "Python-urllib/x.y" kimliği yerine istemciyi açıkça tanıtan User-Agent
USER_AGENT = "aifilm-genaipro-client/1.0 (+https://github.com/aytacerdem26-commits/aifilm)"

IMAGE_AR = {
    "16:9": "IMAGE_ASPECT_RATIO_LANDSCAPE",
    "4:3": "IMAGE_ASPECT_RATIO_LANDSCAPE_FOUR_THREE",
    "1:1": "IMAGE_ASPECT_RATIO_SQUARE",
    "3:4": "IMAGE_ASPECT_RATIO_PORTRAIT_THREE_FOUR",
    "9:16": "IMAGE_ASPECT_RATIO_PORTRAIT",
}
VIDEO_AR = {"16:9": "VIDEO_ASPECT_RATIO_LANDSCAPE", "9:16": "VIDEO_ASPECT_RATIO_PORTRAIT"}

# Omni 1.1 (model=omni_flash): aynı Veo uç noktalarında; süre ve çözünürlük seçilebilir, sesli.
# Fiyat video başına (genaipro.io site tablosu / /api/config OMNI_GOOGLE_RATIO, 2026-10 itibarıyla 4).
OMNI_DURATIONS = (4, 6, 8, 10)
OMNI_RESOLUTIONS = ("360p", "720p", "1080p")
OMNI_PRICE_TABLE = {"360p": {4: 4, 6: 5, 8: 6, 10: 7}, "720p": {4: 7, 6: 10, 8: 12, 10: 15},
                    "1080p": {4: 7, 6: 10, 8: 12, 10: 15}}


UNIT = 100  # API birimi / site kredisi


# ─── HTTP ───────────────────────────────────────────────────────────────────

def api_key():
    key = os.environ.get("GENAIPRO_API_KEY")
    if not key:
        env = ROOT / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("GENAIPRO_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip("'\"")
    if not key:
        sys.exit("GENAIPRO_API_KEY yok: ortam değişkeni olarak ya da .env dosyasına ekleyin.")
    return key


def multipart(fields, files):
    """fields: [(ad, değer)], files: [(ad, yol)] → (gövde, content-type)."""
    boundary = uuid.uuid4().hex
    out = bytearray()
    for name, value in fields:
        out += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n"
                f"{value}\r\n").encode()
    for name, path in files:
        path = Path(path)
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        out += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; "
                f"filename=\"{path.name}\"\r\nContent-Type: {ctype}\r\n\r\n").encode()
        out += path.read_bytes() + b"\r\n"
    out += f"--{boundary}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={boundary}"


def request(method, path, *, json_body=None, fields=None, files=None, params=None, retry=True):
    """retry=False: ücretli isteklerde; yanıt kaybolursa aynı iş ikinci kez başlatılmaz."""
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    headers = {"Authorization": f"Bearer {api_key()}", "Accept": "application/json",
               "User-Agent": USER_AGENT}
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode()
        headers["Content-Type"] = "application/json"
    elif fields is not None or files:
        data, headers["Content-Type"] = multipart(fields or [], files or [])
    for attempt in range(6):
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            if retry and (e.code == 429 or e.code >= 500):
                wait = 2 ** attempt * 5
                reset = e.headers.get("X-RateLimit-Reset", "")
                if reset.isdigit():  # epoch saniye ya da kalan saniye olabilir
                    wait = int(reset) - int(time.time()) if int(reset) > 1e9 else int(reset)
                print(f"  HTTP {e.code}, {wait}s sonra tekrar denenecek…", file=sys.stderr)
                time.sleep(min(max(wait, 1), 90))
                continue
            sys.exit(f"genaipro {method} {path} → HTTP {e.code}: {text}")
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError) as e:
            if not retry:
                sys.exit(f"genaipro {method} {path}: bağlantı hatası ({e}). İş başlamış olabilir: "
                         "yeniden göndermeden önce geçmişe ve krediye bakın.")
            print(f"  bağlantı hatası ({e}), tekrar deneniyor…", file=sys.stderr)
            time.sleep(2 ** attempt * 2)
    sys.exit(f"genaipro {method} {path}: tekrar denemeler tükendi")


def download(url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        r = urllib.request.urlopen(req, timeout=300)
    except urllib.error.HTTPError as e:
        if e.code not in (401, 403):
            raise
        req.add_header("Authorization", f"Bearer {api_key()}")
        r = urllib.request.urlopen(req, timeout=300)
    with r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    return dest


# ─── Görev takibi ───────────────────────────────────────────────────────────

def wait_tasks(ids, kind="veo", interval=15, timeout=1800):
    """Veo / gt-mage görevlerini tamamlanana kadar bekler. {id: görev} döndürür.

    Tek istekte hepsini görmek için histories uç noktasını kullanır (30 istek/dk limiti).
    """
    pending, done = set(ids), {}
    start = time.time()
    while pending:
        if time.time() - start > timeout:
            for i in pending:
                done[i] = {"id": i, "status": "failed", "error": "zaman aşımı", "file_urls": []}
            break
        if len(pending) == 1:
            items = [request("GET", f"/v2/{kind}/tasks/{next(iter(pending))}")]
        else:
            items = request("GET", f"/v2/{kind}/histories", params={"page": 1, "page_size": 100}).get("data", [])
            seen = {t.get("id") for t in items}
            # histories'in ilk sayfasında görünmeyen görevleri tek tek sor
            items += [request("GET", f"/v2/{kind}/tasks/{tid}") for tid in list(pending - seen)[:5]]
        for t in items:
            if t.get("id") in pending and t.get("status") in ("completed", "failed"):
                done[t["id"]] = t
                pending.discard(t["id"])
                print(f"  {t['id'][:8]} → {t['status']}", file=sys.stderr)
        if pending:
            time.sleep(interval)
    return done


def task_id(resp):
    """Oluşturma yanıtından görev ID'si (video: histories[0].id, görsel: id)."""
    if "histories" in resp:
        return resp["histories"][0]["id"]
    return resp["id"]


# ─── Üretim çağrıları ───────────────────────────────────────────────────────

def submit_image(prompt, refs=(), aspect="16:9", n=1, model="nano_banana_pro", engine="veo", upscale=""):
    if engine == "gpt":
        fields = [("prompt", prompt), ("size", aspect), ("n", str(n))]
        return task_id(request("POST", "/v2/gt-mage/create-image", fields=fields,
                               files=[("reference_images", r) for r in refs[:3]])), "gt-mage"
    fields = [("prompt", prompt), ("aspect_ratio", IMAGE_AR[aspect]),
              ("number_of_images", str(n)), ("model", model)]
    if upscale:
        fields.append(("upscale_resolution", upscale))
    return task_id(request("POST", "/v2/veo/create-image", fields=fields,
                           files=[("reference_images", r) for r in refs[:5]])), "veo"


def omni_duration(seconds):
    """İstenen süreyi kapsayan en kısa Omni süresi (4/6/8/10)."""
    return next((d for d in OMNI_DURATIONS if d >= seconds), OMNI_DURATIONS[-1])


def omni_cost(duration, resolution, n=1, ratio=4):
    return max(1, OMNI_PRICE_TABLE[resolution][duration] // ratio) * n


def video_fields(prompt, aspect, n, upscale, omni):
    """omni: None (Veo, istek başına 1 kredi) ya da {"duration": 4-10, "resolution": "720p"}."""
    fields = [("prompt", prompt), ("aspect_ratio", VIDEO_AR[aspect]), ("number_of_videos", str(n))]
    if omni:
        fields += [("model", "omni_flash"), ("duration", str(omni["duration"])),
                   ("resolution", omni.get("resolution", "720p"))]
    elif upscale:
        fields.append(("upscale_resolution", upscale))
    return fields


def submit_video(prompt, start, end=None, aspect="16:9", n=1, upscale="", omni=None):
    fields = video_fields(prompt, aspect, n, upscale, omni)
    files = [("start_image", start)] + ([("end_image", end)] if end else [])
    return task_id(request("POST", "/v2/veo/frames-to-video", fields=fields, files=files))


def submit_ingredients(prompt, refs, aspect="16:9", n=1, upscale="", omni=None):
    fields = video_fields(prompt, aspect, n, upscale, omni)
    return task_id(request("POST", "/v2/veo/ingredients-to-video", fields=fields,
                           files=[("reference_images", r) for r in refs[:3]]))


def dance_options(reference_seconds=0):
    """Video referansı verilirse fiyata referansın süresi de eklenir."""
    return request("GET", "/v2/dance/options",
                   params={"reference_seconds": reference_seconds or None})["options"]


def dance_price(options, model, resolution, duration=0):
    """(kredi, prompt sınırı); yoksa ya da stokta değilse çıkar."""
    o = next((o for o in options if (o["model"], o["resolution"], o["duration"] or 0)
              == (model, resolution, duration)), None)
    if not o or not o["in_stock"]:
        sys.exit(f"{model} {resolution} {duration} sn yok ya da stokta değil (dance-options'a bakın)")
    return o["price"] / UNIT, o["prompt_max"]


def guard(price, cap):
    if price > cap + 1e-9:
        sys.exit(f"fiyat {price:.2f} kredi, onaylanan üst sınır {cap:.2f}: gönderilmedi")


def video_seconds(paths):
    """Video referanslarının toplam süresi (yukarı yuvarlanmış)."""
    total = 0.0
    for p in paths:
        if (mimetypes.guess_type(str(p))[0] or "").startswith("video/"):
            total += float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                           "default=nw=1:nk=1", str(p)], check=True, capture_output=True,
                                          text=True).stdout)
    return math.ceil(total)


def dance_upload(paths):
    """Dosyaları imzalı adreslere yükler, API'nin beklediği anahtarları döndürür (kredisiz)."""
    if not paths:
        return []
    meta = [{"content_type": mimetypes.guess_type(str(p))[0] or "application/octet-stream",
             "size": Path(p).stat().st_size} for p in paths]
    ups = request("POST", "/v2/dance/uploads", json_body={"files": meta})["uploads"]
    if len(ups) != len(paths):
        sys.exit("dance: yükleme adresi sayısı dosya sayısıyla uyuşmuyor")
    for p, u in zip(paths, ups):
        req = urllib.request.Request(u["url"], data=Path(p).read_bytes(), method="PUT",
                                     headers={"Content-Type": u["content_type"]})
        urllib.request.urlopen(req, timeout=300).close()
    return [u["key"] for u in ups]


def submit_dance(prompt, model, resolution, duration, aspect, refs=(), start=None, end=None):
    frames = [f for f in (start, end) if f]
    keys = dance_upload([*frames, *refs])
    body = {"model": model, "resolution": resolution, "duration": duration,
            "aspect_ratio": aspect, "prompt": prompt}
    if start:
        body["start_image"] = keys[0]
    if end:
        body["end_image"] = keys[1]
    for ref, key in zip(refs, keys[len(frames):]):
        kind = (mimetypes.guess_type(str(ref))[0] or "image/").split("/")[0]
        body.setdefault(f"reference_{kind}s", []).append(key)
    return task_id(request("POST", "/v2/dance/videos", json_body=body, retry=False))


def log_task(task, out):
    """Tamamlanan görevi indirmeden önce kaydeder; indirme düşerse `fetch` ile kurtarılır."""
    log = Path(out).parent / "genaipro_tasks.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"task_id": task.get("id"), "out": str(out),
                            "file_urls": task.get("file_urls") or []}, ensure_ascii=False) + "\n")
    print(f"  görev {task.get('id')} → {log}", file=sys.stderr)


def save_outputs(task, out):
    """Görev çıktılarını indirir: tek dosya → out, birden çok → out_v1, out_v2…"""
    out = Path(out)
    urls = task.get("file_urls") or []
    log_task(task, out)
    paths = []
    for i, url in enumerate(urls, 1):
        dest = out if len(urls) == 1 else out.with_name(f"{out.stem}_v{i}{out.suffix}")
        paths.append(str(download(url, dest)))
    return paths


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


# ─── Tekil komutlar ─────────────────────────────────────────────────────────

def cmd_fetch(a):
    """Tamamlanmış bir görevin çıktılarını yeniden indirir (kredi harcamaz)."""
    kind = "gt-mage" if a.gpt else "dance" if a.dance else "veo"
    t = request("GET", f"/v2/{kind}/tasks/{a.task_id}")
    if t.get("status") != "completed":
        sys.exit(f"görev durumu: {t.get('status')} {t.get('error', '')}")
    emit({"task_id": a.task_id, "file_urls": t.get("file_urls", []), "files": save_outputs(t, a.out)})


def cmd_credits(a):
    veo = request("GET", "/v2/veo/credits")
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    live = [c for c in veo if c["expires_at"] > now]
    emit({"gorsel_video_kredisi": {"kalan": sum(c["quota"] - c["used"] for c in live) / UNIT,
                                   "paketler": [{"kalan": (c["quota"] - c["used"]) / UNIT, "bitis": c["expires_at"]}
                                                for c in live if c["quota"] > c["used"]]},
          "user": request("GET", "/v2/me"),
          "voice_credits": request("GET", "/v1/labs/credits")})


def cmd_image(a):
    tid, kind = submit_image(a.prompt, a.ref, a.aspect, a.n, a.model, a.engine, a.upscale)
    t = wait_tasks([tid], kind, interval=5)[tid]
    emit({"task_id": tid, "status": t["status"], "error": t.get("error"),
          "file_urls": t.get("file_urls", []),
          "files": save_outputs(t, a.out) if t["status"] == "completed" else []})


def cli_omni(a):
    if not a.omni:
        return None
    print(f"  Omni: {a.omni_duration} sn {a.omni_resolution}, tahmini "
          f"{omni_cost(a.omni_duration, a.omni_resolution, a.n)} kredi", file=sys.stderr)
    return {"duration": a.omni_duration, "resolution": a.omni_resolution}


def cmd_video(a):
    tid = submit_video(a.prompt, a.start, a.end, a.aspect, a.n, a.upscale, cli_omni(a))
    t = wait_tasks([tid])[tid]
    emit({"task_id": tid, "status": t["status"], "error": t.get("error"),
          "file_urls": t.get("file_urls", []),
          "files": save_outputs(t, a.out) if t["status"] == "completed" else []})


def cmd_dance_options(a):
    rows = {}
    for o in dance_options():
        if o["duration"]:
            rows.setdefault((o["model"], o["resolution"]), []).append(o)
    emit([{"model": m, "resolution": r, "durations": [min(o["duration"] for o in v), max(o["duration"] for o in v)],
           "credits_per_s": round(v[-1]["price"] / v[-1]["duration"] / UNIT, 3),
           "in_stock": any(o["in_stock"] for o in v)} for (m, r), v in rows.items()])


def cmd_dance(a):
    prompt = Path(a.prompt_file).read_text(encoding="utf-8").strip() if a.prompt_file else a.prompt
    price, limit = dance_price(dance_options(video_seconds(a.ref)), a.model, a.resolution, a.duration)
    if len(prompt) > limit:
        sys.exit(f"prompt {len(prompt)} karakter; sınır {limit}")
    guard(price, a.max_credits)
    print(f"  {a.model} {a.resolution} {a.duration} sn: {price:.2f} kredi", file=sys.stderr)
    tid = submit_dance(prompt, a.model, a.resolution, a.duration, a.aspect, a.ref, a.start, a.end)
    finish_dance(tid, price, a.out, a.timeout)


def cmd_dance_image(a):
    price, _ = dance_price(dance_options(), a.model, a.resolution)
    guard(price, a.max_credits)
    print(f"  {a.model} {a.resolution}: {price:.2f} kredi", file=sys.stderr)
    tid = task_id(request("POST", "/v2/dance/images", retry=False, json_body={
        "model": a.model, "resolution": a.resolution, "aspect_ratio": a.aspect, "prompt": a.prompt,
        "reference_images": dance_upload(a.ref)}))
    finish_dance(tid, price, a.out, 900, interval=6)


def finish_dance(tid, price, out, timeout, interval=15):
    print(f"  görev {tid} başladı", file=sys.stderr)
    t = wait_tasks([tid], "dance", interval=interval, timeout=timeout)[tid]
    emit({"task_id": tid, "status": t["status"], "error": t.get("error"), "credits": price,
          "file_urls": t.get("file_urls", []),
          "files": save_outputs(t, out) if t["status"] == "completed" else []})


def cmd_ingredients(a):
    tid = submit_ingredients(a.prompt, a.ref, a.aspect, a.n, a.upscale, cli_omni(a))
    t = wait_tasks([tid])[tid]
    emit({"task_id": tid, "status": t["status"], "error": t.get("error"),
          "file_urls": t.get("file_urls", []),
          "files": save_outputs(t, a.out) if t["status"] == "completed" else []})


def cmd_voices(a):
    voices = request("GET", "/v1/labs/voices", params={
        "search": a.search, "language": a.language, "gender": a.gender, "age": a.age,
        "accent": a.accent, "use_cases": a.use_case, "page_size": a.limit})
    emit([{k: v.get(k) for k in ("voice_id", "name", "gender", "age", "accent", "language",
                                 "descriptive", "use_case", "preview_url")} for v in voices])


def cmd_voice_design(a):
    body = {"instructions": a.instructions}
    if a.seed:
        body["seed"] = a.seed
    d = request("POST", "/v1/tts/sirius/voice-designs", json_body=body)
    did = d.get("id")
    while d.get("status") not in ("done", "failed"):
        time.sleep(5)
        d = request("GET", f"/v1/tts/sirius/voice-designs/{did}")
    if a.out and d.get("preview_url"):
        d["file"] = str(download(d["preview_url"], a.out))
    emit(d)


def cmd_voice_design_save(a):
    emit(request("POST", f"/v1/tts/sirius/voice-designs/{a.id}/save",
                  json_body={"title": a.name}))


def cmd_tts(a):
    if a.engine == "labs":
        body = {"input": a.text, "voice_id": a.voice_id, "model_id": a.model,
                "speed": a.speed, "stability": a.stability}
        tid = request("POST", "/v1/labs/task", json_body=body)["task_id"]
        path = f"/v1/labs/task/{tid}"
    else:
        body = {"content": a.text}
        if a.voice_design_id:
            body["voice_design_id"] = a.voice_design_id
        else:
            body["voice"] = a.voice
            if a.style:
                body["style"] = a.style
        tid = request("POST", "/v1/tts/sirius", json_body=body)["id"]
        path = f"/v1/tts/sirius/{tid}"
    while True:
        t = request("GET", path)
        if t.get("status") in ("completed", "failed"):
            break
        time.sleep(3)
    res = {"task_id": tid, "status": t["status"], "error": t.get("error"), "result": t.get("result")}
    if t["status"] == "completed" and t.get("result"):
        res["file"] = str(download(t["result"], a.out))
    emit(res)


# ─── Çekim listesi üzerinde toplu işler ─────────────────────────────────────

def load_shotlist(project):
    p = Path(project) / "03_cekim_listesi.json"
    return p, json.loads(p.read_text(encoding="utf-8"))


def save_shotlist(p, data):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(p)


def select(shots, ids, statuses):
    if ids:
        want = set(ids.split(","))
        return [s for s in shots if s["id"] in want]
    return [s for s in shots if s.get("status") in statuses]


def batch(project, shots, submit, kind, out_dir, ext, url_field, file_field, ok_status, fail_status):
    """Görevleri 25'lik dalgalarla gönderir (dakikada 30 istek sınırı), bekler, indirir."""
    p, data = project
    proj = p.parent
    by_id = {s["id"]: s for s in data["shots"]}
    report = []
    for i in range(0, len(shots), 25):
        wave = shots[i:i + 25]
        jobs = {}
        for s in wave:
            tid = submit(s)
            jobs[tid] = s["id"]
            s["task_id"] = tid
            save_shotlist(p, data)  # bağlantı koparsa ücretli iş `fetch` ile bulunabilsin
            print(f"{s['id']}: görev {tid}", file=sys.stderr)
        results = wait_tasks(list(jobs), kind, interval=15 if ext == "mp4" else 8)
        for tid, t in results.items():
            s = by_id[jobs[tid]]
            if t["status"] == "completed" and t.get("file_urls"):
                files = save_outputs(t, proj / out_dir / f"{s['id']}.{ext}")
                rel = [str(Path(f).relative_to(proj)) for f in files]
                s[file_field] = rel[0]
                s[url_field] = t["file_urls"][0]
                if len(rel) > 1:
                    s[f"{file_field}_variants"] = rel
                s["status"] = ok_status
            else:
                s["status"] = fail_status
                s["notes"] = (s.get("notes", "") + f" [{fail_status}: {t.get('error', '')}]").strip()
            report.append({"id": s["id"], "status": s["status"], "files": s.get(f"{file_field}_variants")
                           or [s.get(file_field)], "error": t.get("error")})
        save_shotlist(p, data)
    emit(report)


def cmd_keyframes(a):
    p, data = load_shotlist(a.project)
    proj = p.parent
    ar = data.get("aspect_ratio", "16:9")
    shots = [s for s in select(data["shots"], a.ids, {"planned", "keyframe_failed"}) if not cekim.is_happywan(s)]

    def submit(s):
        refs = [proj / r for r in s.get("refs", [])]
        missing = [str(r) for r in refs if not r.exists()]
        if missing:
            sys.exit(f"{s['id']}: referans dosyası yok: {missing}")
        tid, _ = submit_image(s["image_prompt"], refs, ar, a.variants, a.model)
        return tid

    batch((p, data), shots, submit, "veo", "keyframes", "png",
          "keyframe_url", "keyframe_file", "keyframe_done", "keyframe_failed")


def cmd_clips(a):
    p, data = load_shotlist(a.project)
    proj = p.parent
    ar = data.get("aspect_ratio", "16:9")
    if ar not in VIDEO_AR:
        sys.exit(f"Veo yalnızca 16:9 ve 9:16 destekler (liste: {ar})")
    shots = [s for s in select(data["shots"], a.ids, {"keyframe_approved", "clip_failed"}) if not cekim.is_happywan(s)]
    upscale = "1080p" if data.get("resolution") == "1080p" else ""

    res = data.get("resolution", "720p") if data.get("resolution") in OMNI_RESOLUTIONS else "720p"

    def shot_omni(s):
        # --omni hepsini, çekimdeki "video_model": "omni" yalnız o çekimi Omni ile üretir
        if not (a.omni or s.get("video_model") == "omni"):
            return None
        d = s.get("omni_duration") or omni_duration(float(s.get("duration_s", 8)))
        return {"duration": int(d), "resolution": res}

    total = sum(omni_cost(o["duration"], o["resolution"], a.variants) if (o := shot_omni(s)) else 1
                for s in shots)
    print(f"{len(shots)} çekim, tahmini {total} Veo kredisi", file=sys.stderr)

    def submit(s):
        start = proj / s["keyframe_file"]
        end = proj / s["end_keyframe_file"] if s.get("end_keyframe_file") else None
        return submit_video(s["video_prompt"], start, end, ar, a.variants, upscale, shot_omni(s))

    batch((p, data), shots, submit, "veo", "clips", "mp4",
          "clip_url", "clip_file", "clip_done", "clip_failed")


def tail_clip(src, seconds):
    """Uzatma referansı: önceki klibin son saniyeleri (video referansı süreyle ücretlendirilir)."""
    out = src.with_name(f"_tail_{src.stem}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", f"-{seconds}", "-i", str(src), "-c:v", "libx264",
                    "-crf", "16", "-c:a", "aac", str(out)], check=True)
    return out


def cmd_happywan(a):
    p, data = load_shotlist(a.project)
    proj, by_id = p.parent, {s["id"]: s for s in data["shots"]}
    shots = [s for s in select(data["shots"], a.ids, {"planned", "clip_failed"}) if cekim.is_happywan(s)]
    ready = []
    for s in shots:
        parent = by_id.get(s.get("extends") or "")
        if s.get("extends") and not (parent and parent.get("clip_file") and (proj / parent["clip_file"]).exists()):
            print(f"  {s['id']} atlandı: önce {s['extends']} üretilmeli, sonra komutu yeniden çalıştırın", file=sys.stderr)
        else:
            ready.append(s)
    if not ready:
        sys.exit("üretilecek klip yok")
    if cekim.report(data, ready, proj):
        sys.exit("planda hata var: gönderilmedi")
    refs, total, options = {}, 0.0, {}
    for s in ready:
        files = [proj / data["assets"][k]["file"] for k in s.get("assets", []) if data["assets"][k].get("file")]
        if missing := [str(f) for f in files if not f.exists()]:
            sys.exit(f"{s['id']}: referans dosyası yok: {missing}")
        if s.get("extends"):
            files.append(tail_clip(proj / by_id[s["extends"]]["clip_file"], cekim.EXTEND_TAIL_S))
        sec = video_seconds(files)
        options.setdefault(sec, None)
        options[sec] = options[sec] or dance_options(sec)
        total += dance_price(options[sec], "happywanx", a.resolution, s["duration_s"])[0]
        refs[s["id"]] = files
        s["video_prompt"] = cekim.build_prompt(data, s)
    print(f"{len(ready)} klip, {a.resolution}: {total:.2f} kredi", file=sys.stderr)
    guard(total, a.max_credits)

    def submit(s):
        s["clip_resolution"] = a.resolution
        return submit_dance(s["video_prompt"], "happywanx", a.resolution, s["duration_s"],
                            data.get("aspect_ratio", "16:9"), refs[s["id"]])

    batch((p, data), ready, submit, "dance", "clips", "mp4", "clip_url", "clip_file", "clip_done", "clip_failed")


# ─── CLI ────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("credits").set_defaults(fn=cmd_credits)

    s = sub.add_parser("fetch", help="tamamlanmış görevi yeniden indir (kredi harcamaz)")
    s.add_argument("task_id")
    s.add_argument("--out", required=True)
    s.add_argument("--gpt", action="store_true", help="gt-mage (ChatGPT Image) görevi")
    s.add_argument("--dance", action="store_true", help="Seedance (dance) görevi")
    s.set_defaults(fn=cmd_fetch)

    s = sub.add_parser("image")
    s.add_argument("--prompt", required=True)
    s.add_argument("--ref", nargs="*", default=[])
    s.add_argument("--aspect", default="16:9", choices=list(IMAGE_AR))
    s.add_argument("--n", type=int, default=1)
    s.add_argument("--model", default="nano_banana_pro", choices=["nano_banana_pro", "nano_banana_2", "imagen_4"])
    s.add_argument("--engine", default="veo", choices=["veo", "gpt"])
    s.add_argument("--upscale", default="", choices=["", "2k", "4k"])
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_image)

    s = sub.add_parser("video")
    s.add_argument("--prompt", required=True)
    s.add_argument("--start", required=True)
    s.add_argument("--end")
    s.add_argument("--aspect", default="16:9", choices=list(VIDEO_AR))
    s.add_argument("--n", type=int, default=1)
    s.add_argument("--upscale", default="", choices=["", "1080p"])
    s.add_argument("--omni", action="store_true", help="Omni 1.1 (omni_flash): süre seçilebilir, video başına ücretli")
    s.add_argument("--omni-duration", type=int, default=8, choices=OMNI_DURATIONS)
    s.add_argument("--omni-resolution", default="720p", choices=OMNI_RESOLUTIONS)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_video)

    s = sub.add_parser("ingredients")
    s.add_argument("--prompt", required=True)
    s.add_argument("--ref", nargs="+", required=True)
    s.add_argument("--aspect", default="16:9", choices=list(VIDEO_AR))
    s.add_argument("--n", type=int, default=1)
    s.add_argument("--upscale", default="", choices=["", "1080p"])
    s.add_argument("--omni", action="store_true", help="Omni 1.1 (omni_flash): süre seçilebilir, video başına ücretli")
    s.add_argument("--omni-duration", type=int, default=8, choices=OMNI_DURATIONS)
    s.add_argument("--omni-resolution", default="720p", choices=OMNI_RESOLUTIONS)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_ingredients)

    sub.add_parser("dance-options").set_defaults(fn=cmd_dance_options)

    s = sub.add_parser("dance", help="Seedance video (saniye başına ücretli)")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--prompt")
    g.add_argument("--prompt-file")
    s.add_argument("--model", default="happywanx")
    s.add_argument("--resolution", default="480p")
    s.add_argument("--duration", type=int, required=True)
    s.add_argument("--aspect", default="16:9", choices=["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"])
    s.add_argument("--ref", nargs="*", default=[], help="görsel/video/ses referansları")
    s.add_argument("--start")
    s.add_argument("--end")
    s.add_argument("--max-credits", type=float, required=True, help="onaylanan üst sınır (site kredisi); aşarsa gönderilmez")
    s.add_argument("--timeout", type=int, default=1800)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_dance)

    s = sub.add_parser("dance-image", help="Seedream görsel")
    s.add_argument("--prompt", required=True)
    s.add_argument("--model", default="dance_image_5_5", choices=["dance_image_5_5", "dance_image_5_0_pro", "dance_image_5_0"])
    s.add_argument("--resolution", default="2k", choices=["1k", "2k"])
    s.add_argument("--aspect", default="16:9", choices=["auto", "16:9", "3:2", "4:3", "1:1", "3:4", "2:3", "9:16"])
    s.add_argument("--ref", nargs="*", default=[])
    s.add_argument("--max-credits", type=float, required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_dance_image)

    s = sub.add_parser("happywan", help="çekim planındaki HappyWan kliplerini üretir")
    s.add_argument("project")
    s.add_argument("--ids", help="virgülle ayrılmış klip ID'leri")
    s.add_argument("--resolution", default="480p", choices=["480p", "720p", "1080p"])
    s.add_argument("--max-credits", type=float, required=True, help="bu çalıştırmanın onaylanan toplam üst sınırı")
    s.set_defaults(fn=cmd_happywan)

    s = sub.add_parser("voices")
    for f in ("search", "language", "gender", "age", "accent", "use-case"):
        s.add_argument(f"--{f}")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(fn=cmd_voices)

    s = sub.add_parser("voice-design")
    s.add_argument("--instructions", required=True)
    s.add_argument("--seed", type=int)
    s.add_argument("--out")
    s.set_defaults(fn=cmd_voice_design)

    s = sub.add_parser("voice-design-save")
    s.add_argument("id")
    s.add_argument("--name", required=True)
    s.set_defaults(fn=cmd_voice_design_save)

    s = sub.add_parser("tts")
    s.add_argument("--engine", default="labs", choices=["labs", "sirius"])
    s.add_argument("--text", required=True)
    s.add_argument("--voice-id", help="labs: /v1/labs/voices voice_id")
    s.add_argument("--model", default="eleven_multilingual_v2",
                   choices=["eleven_multilingual_v2", "eleven_turbo_v2_5", "eleven_flash_v2_5", "eleven_v3"])
    s.add_argument("--speed", type=float, default=1.0)
    s.add_argument("--stability", type=float, default=0.6)
    s.add_argument("--voice", help="sirius hazır ses")
    s.add_argument("--voice-design-id", help="sirius kayıtlı ses tasarımı")
    s.add_argument("--style", help="sirius: konuşma talimatı (yalnızca hazır seslerde)")
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_tts)

    for name, fn in (("keyframes", cmd_keyframes), ("clips", cmd_clips)):
        s = sub.add_parser(name)
        s.add_argument("project")
        s.add_argument("--ids", help="virgülle ayrılmış çekim ID'leri")
        s.add_argument("--variants", type=int, default=1, choices=[1, 2, 3, 4],
                       help="çekim başına varyant (istek başına 1 kredi, varyant sayısından bağımsız)")
        if name == "clips":
            s.add_argument("--omni", action="store_true",
                           help="tüm çekimleri Omni ile üret (yoksa yalnızca video_model=omni olanlar)")
        if name == "keyframes":
            s.add_argument("--model", default="nano_banana_pro", choices=["nano_banana_pro", "nano_banana_2", "imagen_4"])
        s.set_defaults(fn=fn)

    a = ap.parse_args()
    if a.cmd == "dance" and a.end and not a.start:
        ap.error("--end için --start gerekli")
    if a.cmd == "tts":
        if a.engine == "labs" and not a.voice_id:
            ap.error("--engine labs için --voice-id gerekli")
        if a.engine == "sirius" and not (a.voice or a.voice_design_id):
            ap.error("--engine sirius için --voice veya --voice-design-id gerekli")
    a.fn(a)


if __name__ == "__main__":
    main()
