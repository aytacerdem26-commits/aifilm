#!/usr/bin/env python3
"""HappyWan çekim planı: denetler, prompt'u kurar, maliyeti tahmin eder. Kredi harcamaz, ağa çıkmaz.

Kullanım:
    python3 scripts/cekim.py check projects/<slug> [--ids K01,K02]   hata/uyarı listesi (hata varsa çıkış 1)
    python3 scripts/cekim.py build projects/<slug> [--ids K01,K02]   check + video_prompt alanlarını yazar
    python3 scripts/cekim.py show  projects/<slug> --ids K01         kurulan prompt'u basar
    python3 scripts/cekim.py panel [light|lens|move|...]             sinema panelindeki seçenekler
    python3 scripts/cekim.py board light [--ids a,b]                 seçenekleri yan yana sınayan test prompt'u

Panel (scripts/sinema.json): look.camera/lens_type/aperture/era/genre/tempo, scenes.N.light_preset/palette,
cuts[].move/emotion. Ekip anahtarı seçer, cümleyi bu betik yazar.

Yönetmen prompt yazmaz; 03_cekim_listesi.json'a yapılandırılmış plan yazar (şema: templates/).
Her "shots" kaydı bir KLİPTİR (4-44 sn, tek mekân, içinde birden çok "cuts" çekimi).
"""
import argparse
import json
import re
import sys
from pathlib import Path

MIN_S, MAX_S = 4, 44          # yöntem sınırı (modelin kendi sınırı 2-45)
MAX_PROMPT = 20000            # genaipro happywanx prompt_max
MAX_REFS, MAX_AUDIO = 50, 10
WPS_MAX, WPS = 3.7, 3.0       # İngilizce: en hızlı ve planlama hızı (kelime/sn)
LINE_SLACK = 0.5              # replik penceresinde izin verilen fazla süre
LINE_DELAY = 1.0              # replik, çekiminin başından en geç bu kadar sonra başlar
TAIL_S, FINAL_TAIL_S = 1.0, 3.0
CUT_MIN, IMPACT_MIN = 1.2, 1.5
EXTEND_TAIL_S = 5             # uzatmada önceki klipten referans verilen son saniyeler
SIZES = {"full": "full shot, head to feet inside the frame with space above the head",
         "medium_wide": "medium wide shot, framed from mid-thigh up",
         "medium": "medium shot, framed from the waist up",
         "medium_close": "medium close-up, framed from the chest up",
         "close": "close-up, the whole face in frame",
         "insert": "insert shot of the detail",
         "wide": "wide shot of the place"}
# saniye başına kredi (genaipro, 2026-12); kesin fiyatı üretimden önce genaipro.py söyler
PANEL = json.loads((Path(__file__).parent / "sinema.json").read_text(encoding="utf-8"))
LOOK_KEYS = {"camera": "camera", "lens_type": "lens", "aperture": "aperture", "era": "era", "genre": "genre", "tempo": "tempo"}
RATE = {"480p": 0.322, "720p": 0.643, "1080p": 1.769}  # 2026-12-26; bir gün önce 0.215 / 0.429 / 1.179 idi

FEELINGS = ("sad angry happy embarrassed scared nervous furious terrified anxious jealous proud ashamed "
            "desperate confused relieved worried joyful heartbroken").split()
BREATH = "sigh sighs gasp gasps breath breathes breathing inhales exhales sob sobs pants panting".split()
IMPACT = "fall falls trips stumbles crashes punches slaps hits collides tumbles collapses throws lands".split()
OFFSCREEN = ("off-screen", "offscreen", "off screen", "out of frame", "behind the camera", "beside the lens")


def words(text):
    return re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", text)


def load(project):
    p = Path(project) / "03_cekim_listesi.json"
    return p, json.loads(p.read_text(encoding="utf-8"))


def is_happywan(s):
    return s.get("video_model") == "happywan"


def clips_of(data, ids=None):
    want = set(ids.split(",")) if ids else None
    out = [s for s in data["shots"] if is_happywan(s) and s.get("status") != "cut"
           and (want is None or s["id"] in want)]
    if want and (missing := want - {s["id"] for s in out}):
        sys.exit(f"HappyWan klibi değil ya da yok: {', '.join(sorted(missing))}")
    return out


def image_refs(a):
    """[(dosya, görev)] — tek görsel `file` ile, birden çok görsel `refs: [{file, use}]` ile verilir."""
    if a.get("refs"):
        return [(x.get("file"), x.get("use")) for x in a["refs"]]
    return [(a["file"], None)] if a.get("file") else []


def audio_refs(data, s):
    """Bu klipte konuşan ve ses dosyası olan karakterler, ilk konuşma sırasıyla."""
    who = dict.fromkeys(ln.get("who") for ln in s.get("lines") or [])
    return [(k, data["assets"][k]["voice_file"]) for k in who if data.get("assets", {}).get(k, {}).get("voice_file")]


def ref_files(data, s):
    """Yükleme sırasıyla bütün referans dosyaları: önce görseller (@Image1…), sonra sesler (@Audio1…)."""
    return [f for k in s.get("assets", []) for f, _ in image_refs(data["assets"][k])] + [f for _, f in audio_refs(data, s)]


def panel(group, key):
    return PANEL[group][key]


def panel_errors(data, s):
    """Panel anahtarlarının geçerliliği ve planla uyumu."""
    err, warn = [], []
    look, scene = data.get("look", {}), data.get("scenes", {}).get(str(s.get("scene")), {})
    used = [(f"look.{k}", g, look.get(k)) for k, g in LOOK_KEYS.items()]
    used[-1] = ("tempo", "tempo", s.get("tempo") or look.get("tempo"))
    used += [("light_preset", "light", scene.get("light_preset")), ("palette", "palette", scene.get("palette"))]
    for i, c in enumerate(s.get("cuts") or [], 1):
        used.append((f"çekim {i} move", "move", c.get("move")))
        used += [(f"çekim {i} emotion", "emotion", v) for v in (c.get("emotion") or {}).values()]
        if ghost := set(c.get("emotion") or {}) - set(c.get("visible", [])):
            err.append(f"çekim {i}: emotion verilen {sorted(ghost)} görünmüyor")
    for where, group, key in used:
        if key and key not in PANEL[group]:
            err.append(f"{where}: '{key}' panelde yok ({', '.join(PANEL[group])})")
    cuts, tempo = s.get("cuts") or [], s.get("tempo") or look.get("tempo")
    if cuts and isinstance(s.get("duration_s"), int):
        avg = s["duration_s"] / len(cuts)
        if tempo == "single" and len(cuts) != 1:
            err.append(f"tempo 'single' tek çekim ister, {len(cuts)} çekim yazılmış")
        if tempo == "calm" and avg < 2.5:
            warn.append(f"tempo 'calm' ama çekim ortalaması {avg:.1f} sn")
        if tempo == "chaotic" and avg > 2.5:
            warn.append(f"tempo 'chaotic' ama çekim ortalaması {avg:.1f} sn")
    return err, warn


def names_in(text, assets):
    """Metinde adı geçen karakterlerin kimlikleri."""
    return {k for k, a in assets.items() if a.get("kind") == "character"
            and re.search(rf"\b{re.escape(a['name'])}\b", text, re.I)}


def check_clip(data, s, last_id, proj=None):
    """(hatalar, uyarılar) döndürür."""
    err, warn = [], []
    assets, scenes = data.get("assets", {}), data.get("scenes", {})
    dur, cuts, lines = s.get("duration_s"), s.get("cuts") or [], s.get("lines") or []
    if not isinstance(dur, int) or not MIN_S <= dur <= MAX_S:
        return [f"duration_s tam sayı ve {MIN_S}-{MAX_S} arası olmalı (şu an {dur})"], warn
    if not cuts:
        return ["cuts boş: klibin çekimleri yazılmamış"], warn
    e, w = panel_errors(data, s)
    err += e
    warn += w
    scene = scenes.get(str(s.get("scene")), {})
    if not scene.get("light"):
        err.append(f"scenes[\"{s.get('scene')}\"].light yok: sahnenin tek ışık cümlesi gerekli")
    unknown = [a for a in s.get("assets", []) if a not in assets]
    if unknown:
        return err + [f"assets'te tanımsız: {unknown}"], warn
    for a in s.get("assets", []):
        imgs = image_refs(assets[a])
        if not imgs and not assets[a].get("look"):
            err.append(f"{a}: ne file/refs (referans) ne look (sözle tarif) var")
        if assets[a].get("refs") and not all(f and use for f, use in imgs):
            err.append(f"{a}: refs içindeki her görselin file ve use (tek görevi) alanı dolu olmalı")
    if proj:
        warn += [f"{f} henüz yok (üretimden önce gerekli)" for f in ref_files(data, s) if f and not (proj / f).exists()]
    if sum(len(image_refs(assets[a])) for a in s.get("assets", [])) > MAX_REFS:
        err.append(f"{MAX_REFS}'den fazla görsel referans")
    if len(audio_refs(data, s)) > MAX_AUDIO:
        err.append(f"{MAX_AUDIO}'dan fazla ses referansı")

    # çekimler
    t = 0.0
    for i, c in enumerate(cuts, 1):
        a, b, act = float(c["from"]), float(c["to"]), c.get("action", "")
        if abs(a - t) > 0.05:
            err.append(f"çekim {i}: {t:g}. saniyede başlamalı, {a:g} yazılmış (boşluk/çakışma)")
        t = b
        if b - a < CUT_MIN - 1e-6:
            err.append(f"çekim {i}: {b - a:.1f} sn; en az {CUT_MIN} sn")
        if c.get("size") not in SIZES:
            err.append(f"çekim {i}: size '{c.get('size')}' geçersiz ({', '.join(SIZES)})")
        if not c.get("camera") or not act:
            err.append(f"çekim {i}: camera ve action zorunlu")
        vis = c.get("visible", [])
        if bad := [v for v in vis if v not in s.get("assets", [])]:
            err.append(f"çekim {i}: visible içinde klibin assets'inde olmayan: {bad}")
        seen = {assets[v]["name"] for v in vis if v in assets}  # aynı kişinin başka kostümü "hayalet" sayılmaz
        if ghosts := {g for g in names_in(act + " " + c.get("camera", ""), assets) - set(vis) if assets[g]["name"] not in seen}:
            err.append(f"çekim {i}: {sorted(ghosts)} görünmüyor ama adı geçiyor; model onu kadraja sokar. "
                       "Adı çıkar, yerine bakış yönünü yaz (ör. 'looking just right of the lens')")
        low = act.lower()
        if any(o in low for o in OFFSCREEN):
            warn.append(f"çekim {i}: kadraj dışı birini/şeyi anlatma; bakış yönü ve arka planı yaz")
        toks = {w.lower() for w in words(act)}
        if f := toks & set(FEELINGS):
            warn.append(f"çekim {i}: duygu adı ({', '.join(sorted(f))}); görünen hareketi yaz")
        if f := toks & set(BREATH):
            warn.append(f"çekim {i}: nefes/iç çekme sözcüğü ({', '.join(sorted(f))}) istenmeyen ses üretir")
        if toks & set(IMPACT) and not c.get("impact"):
            warn.append(f"çekim {i}: düşme/darbe var gibi; öyleyse \"impact\": true yaz ve tek çekimde bitir")
        if c.get("impact"):
            if b - a < IMPACT_MIN:
                err.append(f"çekim {i}: darbe/düşme en az {IMPACT_MIN} sn ve kesintisiz olmalı")
            if b > dur - 1:
                warn.append(f"çekim {i}: darbe klibin son saniyesine sıkışmış; öne al")
        if len(words(act)) > 90:
            warn.append(f"çekim {i}: action {len(words(act))} kelime; en çok iki hareket, ~90 kelime")
    if abs(t - dur) > 0.05:
        err.append(f"çekimler {t:g}. saniyede bitiyor, klip {dur} sn")
    limit = 15 if dur <= 30 else 22
    if len(cuts) > limit:
        warn.append(f"{len(cuts)} çekim; {dur} sn için en çok {limit}")
    for i in range(2, len(cuts)):
        if cuts[i].get("size") == cuts[i - 1].get("size") == cuts[i - 2].get("size"):
            warn.append(f"çekim {i - 1}-{i + 1}: üst üste üç kez '{cuts[i]['size']}'")

    # replikler
    prev_end, last_end = 0.0, None
    for j, ln in enumerate(lines, 1):
        a, b, n = float(ln["from"]), float(ln["to"]), len(words(ln["text"]))
        who = ln.get("who")
        if who not in assets or not (assets[who].get("voice") or assets[who].get("voice_file")):
            err.append(f"replik {j}: '{who}' için assets içinde voice (ses kartı) ya da voice_file (ses kaydı) yok")
        if '"' in ln["text"]:
            err.append(f"replik {j}: metinde çift tırnak olamaz")
        if not 1 <= int(ln.get("cut", 0)) <= len(cuts):
            err.append(f"replik {j}: cut numarası geçersiz")
        else:
            c = cuts[int(ln["cut"]) - 1]
            if not float(c["from"]) - 0.05 <= a < float(c["to"]):
                err.append(f"replik {j}: {a:g}. saniyede başlıyor ama çekim {ln['cut']} {c['from']}-{c['to']}")
            if a - float(c["from"]) > LINE_DELAY + 0.01:
                warn.append(f"replik {j}: çekim {ln['cut']} başladıktan {a - float(c['from']):.1f} sn sonra; model önce "
                            "hareketi bitirip sözü sona atıyor. Hareketi ayrı çekime al, söz çekimin başında başlasın")
            if ln.get("mode", "on_screen") == "on_screen" and who not in c.get("visible", []):
                err.append(f"replik {j}: {who} çekim {ln['cut']} içinde görünmüyor (mode: off_screen/thought/narration?)")
        if a < prev_end - 0.01:
            err.append(f"replik {j}: önceki replikle çakışıyor")
        if b <= a or n / max(b - a, 0.01) > WPS_MAX:
            err.append(f"replik {j}: {n} kelime {b - a:.1f} sn'ye sığmaz; en az {n / WPS_MAX:.1f}, ideal {n / WPS:.1f} sn")
        elif b - a > n / WPS + LINE_SLACK + 0.05:
            warn.append(f"replik {j}: pencere {b - a:.1f} sn, {n} kelime için uzun; model boşluğu uydurma sözle doldurur")
        if a - prev_end > 6:
            warn.append(f"replik {j} öncesi {a - prev_end:.0f} sn sözsüz; o aralığı dolduran hareket yazılı mı?")
        prev_end = last_end = b
    if last_end is not None:
        if last_end > dur - TAIL_S + 0.01:
            err.append(f"son replik {last_end:g}. saniyede bitiyor; klip sonuna en az {TAIL_S:g} sn kalmalı")
        elif s["id"] == last_id and last_end > dur - FINAL_TAIL_S + 0.01:
            warn.append(f"filmin son klibi: son sözden sonra {FINAL_TAIL_S:g}-4 sn yüz/imge bırak")

    # uzatma
    if s.get("extends"):
        parent = next((x for x in data["shots"] if x["id"] == s["extends"]), None)
        if not parent:
            err.append(f"extends: {s['extends']} yok")
        else:
            if parent.get("extends"):
                err.append("zincir en çok iki klip: uzatılan klip kendisi de uzatma olamaz")
            if (parent.get("scene"), parent.get("location")) != (s.get("scene"), s.get("location")):
                err.append("uzatma yalnızca aynı sahne ve mekânda olur")
    n = len(build_prompt(data, s)) if not err else 0
    if n > MAX_PROMPT:
        err.append(f"prompt {n} karakter; sınır {MAX_PROMPT}")
    return err, warn


def spoken(ln, assets, first, tag=None):
    a = assets[ln["who"]]
    name, mode = a["name"], ln.get("mode", "on_screen")
    to = f" to {assets[ln['to_whom']]['name']}" if ln.get("to_whom") in assets else ""
    head = {"on_screen": f"{name} says{to}", "off_screen": f"The voice of {name}, not seen in this shot, says{to}",
            "thought": f"The inner voice of {name} is heard while the lips stay still",
            "narration": f"A narrator voice-over by {name} is heard, nobody on screen speaks it"}[mode]
    card = ", ".join(x for x in (f"the voice of {tag}" if tag else None, a.get("voice")) if x)
    voice = f", in {card}" if first or mode != "on_screen" else ""
    how = f", {ln['delivery']}" if ln.get("delivery") else ""
    return f"{head}{voice}{how} ({float(ln['from']):.1f}s to {float(ln['to']):.1f}s): \"{ln['text'].strip()}\""


def build_prompt(data, s):
    """Yapılandırılmış plandan tek ve tutarlı İngilizce prompt. Ses kartı ve ışık cümlesi hep aynı kalır."""
    assets, look = data.get("assets", {}), data.get("look", {})
    scene = data.get("scenes", {}).get(str(s.get("scene")), {})
    lines, lang = s.get("lines") or [], data.get("language", "English")
    if s.get("music"):  # müziği model sahneyle birlikte üretir; nerede girip nerede sustuğu yazılır
        out = ["SOUND: the natural sounds of this place" + (", the voices quoted below" if lines else "; nobody speaks in this clip")
               + f", and an original instrumental film score: {s['music'].rstrip('.')}. The voices always stay clearly above the score."]
    else:
        out = ["SOUND: no music of any kind. Only the natural sounds of this place"
               + (" and the voices quoted below." if lines else "; nobody speaks in this clip.")]
    out.append(f"LOOK: {look.get('style', 'live-action footage, natural skin with visible pores').rstrip('.')}.")
    out += [f"{panel(g, look[k])}." for k, g in LOOK_KEYS.items() if look.get(k) and k != "tempo"]
    if look.get("lens"):
        out.append(f"LENS AND FILM: {look['lens'].rstrip('.')}.")
    preset = f" {panel('light', scene['light_preset'])}." if scene.get("light_preset") else ""
    out.append(f"LIGHT, the same in every shot: {scene['light'].rstrip('.')}.{preset}")
    if scene.get("palette"):
        out.append(f"{panel('palette', scene['palette'])}.")
    if tempo := s.get("tempo") or look.get("tempo"):
        out.append(f"{panel('tempo', tempo)}.")
    out.append("REFERENCES:")
    n, states = 0, s.get("states", {})
    for key in s.get("assets", []):
        a = assets[key]
        extra = f" In this clip also: {states[key].rstrip('.')}." if states.get(key) else ""
        if a.get("refs"):
            tags = []
            for _, use in image_refs(a):
                n += 1
                tags.append(f"@Image{n}")
                out.append(f"@Image{n} is {a['name']} ({a['kind']}): use it only for {use.rstrip('.')}.")
            one = "one single person, never duplicated" if a["kind"] == "character" else "one and the same " + a["kind"]
            out.append(f"{' and '.join(tags)} show {one}; a panel or reference sheet never appears on screen.{extra}")
        elif a.get("file"):
            n += 1
            keep = {"character": "Keep the face, hair, build and clothes exactly as shown; one single person, never duplicated.",
                    "location": "Keep its layout, materials and landmarks exactly as shown.",
                    "prop": "Keep its shape, material and size exactly as shown.",
                    "scale": "Use it only for the relative heights and builds of these people, not for clothes, shoes, "
                             "faces or placement; they are not extra people."}[a["kind"]]
            out.append(f"@Image{n} is {a['name']} ({a['kind']}). {keep}{extra}")
        else:
            out.append(f"{a['name'][0].upper() + a['name'][1:]} ({a['kind']}, no picture): {a['look'].rstrip('.')}.{extra}")
    if s.get("extends"):
        out.append("@Video1 is the moment just before this clip. Continue from its last frame with the same people, "
                   "places, postures and light; do not replay anything from it.")
    tags = {}
    for i, (k, _) in enumerate(audio_refs(data, s), 1):
        tags[k] = f"@Audio{i}"
        out.append(f"@Audio{i} is a voice reference for {assets[k]['name']}: take only the timbre, age and accent of the voice. "
                   "Never play the recording or repeat its words, mood or room sound.")
    if lines:
        out.append(f"SPEECH: all speech is in {lang}. Only the words inside double quotation marks are spoken aloud, "
                   "once each, at their own seconds; every other word here is silent direction.")
    if scene.get("crowd"):
        out.append(f"BACKGROUND PEOPLE: {scene['crowd'].rstrip('.')}; they stay in their places and never look like a referenced person.")
    heard = set()
    for i, c in enumerate(s["cuts"], 1):
        move = f"; {panel('move', c['move'])}" if c.get("move") else ""
        row = (f"SHOT {i} ({float(c['from']):.1f}s to {float(c['to']):.1f}s){': ' if i == 1 else ', cut to: '}"
               f"{SIZES[c['size']]}, {c['camera'].rstrip('.')}{move}. {c['action'].rstrip('.')}.")
        for who, feel in (c.get("emotion") or {}).items():
            row += f" On {assets[who]['name']}: {panel('emotion', feel)}."
        if c.get("impact"):
            row += " This whole movement plays in one uncut take at real speed, with real weight, until the body is at rest."
        for ln in lines:
            if int(ln["cut"]) == i:
                row += " " + spoken(ln, assets, ln["who"] not in heard, tags.get(ln["who"]))
                heard.add(ln["who"])
        out.append(row)
    score = "no singing and no score beyond what is described above" if s.get("music") else "no score, no added whooshes or booms"
    out.append(f"LIMITS: {score}, no on-screen text, subtitles or logos. "
               "Each person has two arms and two legs at all times. Nobody speaks or mouths words outside the quoted lines.")
    return "\n".join(out)


def board(group, ids=None, seconds=None):
    """Aynı kişi ve kadraj, eşit sürelerle birer seçenek (varsayılan 2 sn): panel cümlelerinin gerçekten fark yaratıp yaratmadığını gösterir."""
    keys = ids.split(",") if ids else list(PANEL[group])
    if bad := [k for k in keys if k not in PANEL[group]]:
        sys.exit(f"panelde yok: {bad}")
    total = seconds or len(keys) * 2
    each = total / len(keys)
    if not 2 <= total <= 44 or each < CUT_MIN:
        sys.exit(f"{len(keys)} seçenek {total} sn'ye sığmaz (seçenek başına en az {CUT_MIN} sn, toplam en çok 44)")
    out = [f"SOUND: no music, quiet room tone; nobody speaks. A camera test in {len(keys)} shots of equal length, "
           "with hard cuts. The person, clothes, pose, room and framing are identical in every shot; only the one thing "
           "named in each shot changes.",
           "PERSON: a 40-year-old woman with short dark hair, plain grey wool sweater, seated at a wooden table, "
           "hands resting on it, looking just right of the lens.",
           "PLACE: a small room with one window on screen left, a desk lamp and a candle on the table, a door in the back wall.",
           "FRAMING in every shot: medium close-up from the chest up, eye level, locked-off camera."]
    for i, k in enumerate(keys):
        out.append(f"SHOT {i + 1} ({each * i:.1f}s to {each * (i + 1):.1f}s){': ' if i == 0 else ', cut to: '}{PANEL[group][k]}.")
    out.append("LIMITS: no on-screen text, labels, subtitles or logos.")
    return "\n".join(out), total


def report(data, clips, proj):
    live = [s["id"] for s in data["shots"] if s.get("status") != "cut"]
    bad = 0
    for s in clips:
        err, warn = check_clip(data, s, live[-1] if live else None, proj)
        bad += bool(err)
        print(f"{s['id']} {s.get('duration_s')} sn, {len(s.get('cuts') or [])} çekim, "
              f"{len(s.get('lines') or [])} replik: {'HATA' if err else 'uyarılı' if warn else 'OK'}")
        for m in err:
            print(f"   HATA  {m}")
        for m in warn:
            print(f"   uyarı {m}")
    sec = sum(s["duration_s"] for s in clips if isinstance(s.get("duration_s"), int))
    ref = sum(EXTEND_TAIL_S for s in clips if s.get("extends"))
    print(f"Toplam {len(clips)} klip, {sec} sn. Tahmini kredi (tek deneme): "
          + ", ".join(f"{r} {(sec + ref) * v:.1f}" for r, v in RATE.items()))
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "build", "show", "panel", "board"])
    ap.add_argument("project", nargs="?", help="proje yolu; panel/board için grup adı")
    ap.add_argument("--ids")
    ap.add_argument("--seconds", type=int, help="board: toplam süre (bazı süreler geçici kapalı olabilir)")
    a = ap.parse_args()
    groups = [g for g in PANEL if not g.startswith("_")]
    if a.cmd in ("panel", "board") and (a.cmd == "board" or a.project) and a.project not in groups:
        ap.error(f"grup: {', '.join(groups)}")
    if a.cmd == "panel":
        for g in [a.project] if a.project else groups:
            print(f"{g}: " + ("".join(f"\n  {k:20}{v}" for k, v in PANEL[g].items()) if a.project else ", ".join(PANEL[g])))
        return
    if a.cmd == "board":
        text, sec = board(a.project, a.ids, a.seconds)
        print(text)
        print(f"{sec} sn, 480p tahmini {sec * RATE['480p']:.2f} kredi", file=sys.stderr)
        return
    if not a.project:
        ap.error("proje yolu gerekli")
    p, data = load(a.project)
    clips = clips_of(data, a.ids)
    if not clips:
        sys.exit("HappyWan klibi yok (shots[].video_model = \"happywan\")")
    if report(data, clips, p.parent):
        sys.exit(1)
    if a.cmd == "show":
        for s in clips:
            print(f"\n===== {s['id']}\n{build_prompt(data, s)}")
    if a.cmd == "build":
        for s in clips:
            s["video_prompt"] = build_prompt(data, s)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(p)
        print(f"{len(clips)} klibin video_prompt alanı yazıldı")


if __name__ == "__main__":
    main()
