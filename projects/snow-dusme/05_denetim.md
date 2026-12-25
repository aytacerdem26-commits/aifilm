# Snow: dala takılıp düşme (6 sn, 480p, 1.29 kredi, tek deneme)
Görev `abb8984c-a928-4653-a8b0-b6c0bdda7150` · yeniden indirme (kredisiz):
`python3 scripts/genaipro.py fetch abb8984c-a928-4653-a8b0-b6c0bdda7150 --dance --out projects/snow-dusme/clips/K01.mp4`

| Ölçüt | Sonuç |
|---|---|
| Tam boy, iki ayak ve dal kadrajda | tuttu |
| Tek kesintisiz çekim | tuttu |
| Dal ince | tuttu (çatallı, gerçek dal gibi) |
| Takılma düşüşe bağlanıyor | tuttu: ayak ~2.95'te dala basıyor, ~3.3'te gövde devriliyor, ayak dalın yanında kalıyor |
| Ayak ucu dalın **altına** takılıyor | tutmadı: üstüne basıyor, orada kalıyor |
| Bavul uzak elde, bacaklar açık | tuttu |
| Kıyafet referansla aynı | **kısmen:** ~4.3'ten sonra boyunda inci kolye beliriyor |
| Yüz | yandan görünüyor, benziyor; yakın planla sınanmadı |
| Ses | dinlenmedi |

## Codex'in önceki denemeleriyle fark
22–25 Aralık'taki altı klipte dal ile düşüş ayrı olaylardı. Değişenler: sebep ve sonuç tek cümlede, engel ince ve
yerinden oynar, bitiş konumu yazılı, bavul uzak elde. Tek deneme olduğu için hangisinin belirleyici olduğu bilinmiyor.

## Referans
`refs/snow.png` asıl referans değil, eski kliplerden birleştirildi: yüz `0551b91e` 10.9 sn, boy `5012652c` 0.6 sn (alttaki
kütük kesildi). Asıl görseller kullanıcının bilgisayarında; gelince değiştirilecek.
Yeniden üretilirse: "boynunda takı yok" ve ayağın dalın altına girdiği açıkça yazılacak.
