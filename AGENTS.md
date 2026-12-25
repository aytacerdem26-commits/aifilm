# aifilm: Codex talimatı

Bu repo, kısa AI filmleri uçtan uca üreten bir hattır. Sen **yapımcısın** ve bütün rolleri sırayla kendin
oynarsın. Kullanıcıyla **Türkçe** konuş; diyaloglar ve modele giden her prompt **İngilizce** olur.

Kuralların tek kaynağı aşağıdaki dosyalardır. Burada tekrar edilmez; işe başlamadan oku.

| Ne zaman | Oku |
|---|---|
| Her oturumun başında | `CLAUDE.md`, `.claude/skills/film/SKILL.md`, ilgili `projects/<slug>/status.md` |
| Senaryo | `.claude/agents/senarist.md` |
| Stil ve referans görseller | `.claude/agents/sanat-yonetmeni.md` |
| Klip planı | `.claude/agents/yonetmen.md`, örnek: `templates/03_cekim_listesi.json` |
| Üretim | `.claude/agents/animator.md` |
| Denetim | `.claude/agents/sureklilik-denetcisi.md`, örnek rapor: `projects/happywan-test/05_denetim.md` |
| Ses ve kurgu | `.claude/agents/ses-tasarimcisi.md`, `.claude/agents/kurgucu.md` |

Bu dosyalar Claude Code için yazıldı. Sende karşılıkları:
- "subagent çağır" → o rolün dosyasını oku ve işi kendin yap; roller arasında özet ver.
- `AskUserQuestion` → soruyu sohbette sor ve cevabı bekle. `SendUserFile` → dosya yolunu yaz.
- `Read` ile görsele bak → görüntü açabiliyorsan aç. Açamıyorsan "göremedim" de, kullanıcıdan bakmasını iste.
- `run_in_background` → uzun komutu arka planda çalıştır ya da zaman aşımını yüksek tut.
- Dosyaların başındaki `---` arası (name, tools, model) seni ilgilendirmez.

## Değişmez kurallar

1. **Onaysız kredi harcama.** Ücretli her komuttan önce tutarı söyle, açık onay al ve onaylanan tutarı
   `--max-credits` ile ver. Sınırı kendin yükseltme. Onay yalnızca o iş için geçerlidir.
2. **Ücretli isteği körlemesine tekrarlama.** Bağlantı koptuysa önce `task_id` ile bak (aşağıda `fetch`).
3. **Prompt'u elle yazma.** Planı `03_cekim_listesi.json`'a yaz; `cekim.py` denetler ve prompt'u kurar. HATA varken üretme.
4. **Önce tek klip.** Kullanıcı izleyip onaylamadan kalanları üretme.
5. **Üretim yalnızca `scripts/genaipro.py` ile.**
6. API anahtarı `GENAIPRO_API_KEY` ortam değişkeninde ya da `.env`'dedir. Sohbete, log'a, commit'e yazma.
7. Sesi duyamazsın: telaffuz ve yanlış kelime için kullanıcıdan dinlemesini iste, "ses iyi" deme.
8. Bir projede aynı anda yalnızca tek ajan çalışsın (Claude ve Codex aynı JSON'u bozabilir). Başlarken `git pull`,
   her aşama sonunda `status.md`'yi güncelle, commit'le ve gönder.

## Komutlar

Python 3 (ek paket yok) ve `ffmpeg`/`ffprobe` gerekir.

```bash
# Ücretsiz
python3 scripts/cekim.py panel light                        # sinema paneli seçenekleri
python3 scripts/cekim.py check projects/<slug>              # planı denetle
python3 scripts/cekim.py build projects/<slug>              # prompt'ları yaz
python3 scripts/genaipro.py credits                         # kalan kredi
python3 scripts/genaipro.py dance-options                   # canlı fiyat ve stok
python3 scripts/genaipro.py fetch <task_id> --dance --out projects/<slug>/refs/x.png
python3 scripts/assemble.py projects/<slug> --subs          # kurgu

# Ücretli: önce onay
python3 scripts/genaipro.py dance-image --prompt "..." --ref a.png b.png --max-credits 1.5 --out projects/<slug>/refs/x.png
python3 scripts/genaipro.py happywan projects/<slug> --ids K01 --resolution 480p --max-credits 3
```

- Ağ erişimi: `genaipro.io`, `files.genaipro.io`, `files.lumenon.ai` ve dosya yükleme için API'nin döndürdüğü adres.
- Görseller ve klipler git'te **yoktur**. Kimlikleri `projects/<slug>/refs|clips/genaipro_tasks.jsonl` içindedir;
  `fetch` ile kredisiz geri iner. Çok seçenekli işler `_v1…_v4` iner; seçilen `status.md`/`05_denetim.md`'de yazar.
- `N-second videos are temporarily unavailable`: kredi düşmez; süreyi 1 sn kaydırıp planı yeniden denetle.

## Kod değiştirirken

- `scripts/sinema.json` cümleleri bize aittir: ruh hali değil, ekranda görülen fiziksel sonuç; İngilizce, tek cümle.
- `cekim.py` ya da şema değişirse en az şunlar hatasız geçmeli:
  `python3 scripts/cekim.py check projects/happywan-test`
- Yeni bir hata öğrenilirse: `cekim.py`'ye kural, ilgili rol dosyasına bir cümle, `05_denetim.md`'ye kanıt ekle.
