# Seedance testi: dala takılıp düşme

Görev `18fe88a9-ad58-4a0b-98d9-cfc6881b969c` · dance_2_5 · 480p · 10 sn · 16:9 · referanssız · 4,65 kredi (API birimi 465) · tek deneme.
Yeniden indirme (kredisiz): `python3 scripts/genaipro.py fetch 18fe88a9-ad58-4a0b-98d9-cfc6881b969c --dance --out projects/seedance-test/clips/dal-dusme_480p.mp4`

| Ölçüt | Sonuç | Not |
|---|---|---|
| Ayağın dala takılması | geçti | ~5.4 sn: arkadaki botun ucu dalın gerisinde kalıyor; öndeki ayak dalın üstünden geçiyor |
| Düşüş fiziği | geçti | sıra doğru: diz → el → göğüs; bacaklar savrulup iniyor, çanta kayıyor |
| Uzuvlar | geçti | incelenen karelerde fazla/eksik kol, bacak yok |
| Yüz ve kıyafet | geçti, küçük kusur | çanta askısı 1. ve 3. çekimde gri-mavi, 2. çekimde siyah |
| Kesme zamanları | geçti | istenen 3.5 / 7.5 sn, gerçekleşen 3.38 / 7.38 sn |
| 2. çekim kadrajı | kaldı | "tam boy" istendi; düşene kadar belden yukarısı kadraj dışında |
| Başka kişi olmasın | kaldı | 1. çekimde solda arkadaşın omzu görünüyor |
| Son replik | riskli | ~9.3 sn'de başlıyor, ~9.9 sn'de sönüyor; kesilmiş görünmüyor ama sonunda hiç pay yok |
| Türkçe telaffuz | bekliyor | kullanıcı dinleyecek |

## Sonraki prompt'a dersler
- Tam boy için diz hizası kamera isteme; "camera far back, head to boots inside frame with space above the head" yaz.
- "Friend off-screen behind the camera" omuz üstü kadraj doğuruyor; arkadaşı prompt'tan çıkar.
- Son repliği klibin bitişinden en az 2 sn önce başlat ya da süreyi 12 sn yap.
