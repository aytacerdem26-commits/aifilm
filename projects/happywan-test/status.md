# HappyWan testi: dala takılıp düşme (İngilizce)

| Adım | Durum | Kredi |
|---|---|---|
| Referanslar (yüz, kıyafet, sayfa, yol) | tamam | 1.97 |
| Işık tablosu, 11 sn 480p | tamam, 6/6 ışık ayrışıyor | 2.36 |
| K01, 13 sn 480p | tamam; son replik geç | 2.79 |

**Harcanan:** 7.12 (onaylanan 7.13). Ayrıntı: `05_denetim.md`.
**Sıradaki:** kullanıcı İngilizce sesi dinleyip onaylar; sonra gerçek filme geçilir.

**Seçilen referanslar** (4 seçenekten): yüz `_v4`, kıyafet `_v2`, yol `_v3` → `refs/path.png`, sayfa `_v1` → `refs/ryan.png`.
Yeniden indirme (kredisiz), kimlikler `refs/genaipro_tasks.jsonl` içinde:
- sayfa: `python3 scripts/genaipro.py fetch b343f25f-c517-445f-a25b-1ec3ac7ac531 --dance --out projects/happywan-test/refs/_ryan_sheet.png`
- yol: `python3 scripts/genaipro.py fetch 318873b8-6047-4ee6-8039-12ee3cec672b --dance --out projects/happywan-test/refs/_path.png`
