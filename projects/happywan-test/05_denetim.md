# HappyWan testleri

## Işık tablosu (panel `light`, 11 sn, 480p, 2.36 kredi, tek deneme)
Görev `f79c4795-ca0e-4169-a60a-fcd16c38f6eb` · yeniden indirme: `genaipro.py fetch <görev> --dance --out …`

Altı seçenek birbirinden açıkça ayrılıyor. Kesmeler plandan en çok 0.1 sn sapıyor (1.88 / 3.75 / 5.58 / 7.38 / 9.25).
Kişi, kazak ve masa 2.–6. çekimde aynı.

| Anahtar | Sonuç | Not |
|---|---|---|
| silhouette | tuttu | pencereyi kişinin arkasına taşıdı, lambayı kaldırdı: mekân düzeni değişebilir |
| practicals | tuttu | yüz fazla karanlık → cümleye "yüzün bir yanı net aydınlanır" eklendi |
| window | tuttu | en doğal sonuç |
| overhead_fall | kısmen | tepe ışığı zayıf, yüz fazla karanlık ve mavi → cümle güçlendirildi |
| contre_jour | tuttu | kenar ışığı çok iyi, yüz siluete yakın → "yüz okunur kalsın" eklendi |
| soft_cross | tuttu | yarı aydınlık/yarı gölge, geçiş yumuşak |

Değiştirilen üç cümle henüz yeniden denenmedi.

## K01: dala takılıp düşme (13 sn, 480p, 2.79 kredi, tek deneme)
Görev `ee05bc36-03b0-43fa-a7ab-2d0da881c7ca` · karakter sayfası + mekân referansı + `cekim.py` planı

| Ölçüt | Sonuç | Seedance testinde |
|---|---|---|
| Yandan çekim tam boy | tuttu | belden yukarısı kadraj dışıydı |
| Kadrajda fazladan kişi yok | tuttu | arkadaşın omzu vardı |
| Çanta askısı tutarlı | tuttu (yakın planda hafif maviye çalıyor) | siyah/gri değişiyordu |
| Yüz ve kıyafet referansla aynı | tuttu | referans yoktu |
| Takılma ve düşüş | tuttu: ayak ucu dala takılıyor (~6.0 sn), diz → el → göğüs | tutmuştu |
| Kesmeler | 3.67 / 8.04 (plan 3.6 / 8.0) | benzer |
| Birinci replik | ~0.6–3.1 sn (plan 0.5–3.3) | - |
| **Son replik** | **~11.8–12.5 sn; plan 9.2–10.4** → 2.6 sn geç, sonda ~0.5 sn pay | sona sıkışmıştı |
| Dal | "bilek kalınlığı" yerine ince kütük | aynı |
| 3. çekim açısı | önden istendi, yandan geldi | - |
| Söylenen kelimeler, aksan | kullanıcı dinleyecek | - |

**Sebep:** aynı çekimde önce yavaş hareket, sonra söz istendi; model hareketi bitirip sözü sona attı.
`cekim.py` artık repliği çekim başından 1 sn'den geç başlayan planı uyarıyor.
**Dal için:** eşya resmi (referans) kullan; kelimeyle kalınlık tutmuyor.
