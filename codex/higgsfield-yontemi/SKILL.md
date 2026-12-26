---
name: higgsfield-yontemi
description: Yalnızca kullanıcı "Higgsfield denetimi" istediğinde ya da bu uzmanlığı adıyla çağırdığında kullan. Hazır bir çekim planına veya prompt'a ikinci göz olarak bakar ve öneri listesi verir. Prompt yazmaz, dosya değiştirmez, üretim başlatmaz.
---

# Higgsfield denetimi · ikinci göz

Bu uzmanlık bir çalışma yöntemi değil. Projenin kendi yöntemi olduğu gibi sürer; bu dosya yalnızca çağrıldığında, **hazır**
bir plana bakıp öneri verir. Çağrılmadıysa kurallarını kendiliğinden uygulama.

## Sınırlar

- Rol dağılımını, dosya düzenini, prompt düzenini, plan dosyalarını ve onay adımlarını değiştirme.
- Prompt'u yeniden yazma. Bulguları listele; hangisinin uygulanacağına kullanıcı karar verir. Kabul edilen düzeltmeyi
  projenin kendi prompt sorumlusu, kendi düzeninde yapar.
- Projenin sözleşmesine, yönlendirme tablosuna ya da başka bir uzmanlığa bu dosyaya giden satır ekleme.
- Üretim ve harcama yetkisi vermez.

## Çakışırsa hangisi geçerli?

| Konu | Geçerli olan |
|---|---|
| Hikâye, replik, performans, kart ve çekim onayları | Projenin kaydı |
| Prompt düzeni ve referans etiketleri (CAST & WORLD, @Image1 / 图1) | Projenin düzeni |
| Stil metni, ışık ve renk dili | Projenin onaylı metni. Panel ancak kullanıcı isterse |
| Bilerek konmuş sessizlik, bekleme, nefes | Yönetmenlik kararı. "Replik erken başlasın" kuralı bunu bozamaz; sessizliği ayrı çekim olarak öner |
| Model sınırları ve referans kullanımı | Resmî HappyWan rehberi ve sağlayıcı belgesi |
| Projede denenmiş, buradakiyle ters düşen sonuç | Projenin sonucu |

## Nasıl çalışır?

1. İstenen planı ya da prompt'u oku, aşağıdaki kurallarla karşılaştır.
2. Her bulgu için yaz: hangi çekim, sorun ne, önerin, dayanağın (aşağıdaki tablodan: test edildi / tahmin).
3. Projenin kararıyla çakışan öneriyi listeye koyma; en sonda tek satırla "şu kararla çakıştığı için önermedim" de.
4. Bulgu yoksa "sorun görmedim" de. Liste dolsun diye madde uydurma.

## Bakılacak kurallar

Hepsi öneridir. Higgsfield'ı incelememizden ve kendi testlerimizden çıktı; Higgsfield'ın kapalı metinleri burada yok.

**Referans**
- Her görsele tek görev ver: yalnız yüz, yalnız kıyafet, yalnız boy oranı, yalnız mekân. Aynı kişiye ait olanları
  "one single person" diye bağla. Kartın ya da panellerin ekranda görünmeyeceğini yaz.
- Kartta olup sahnede olmayan parça (pelerin, çanta) için kartın kırpılmış bir **kopyasını** öner; onaylı kart değişmez.
- Kadrajda görünmesi gereken eşyayı planda ve referansta say. Saymazsan masa boş gelir.
- Ses kaydı yalnızca ses rengi için: "take only the timbre, age and accent. Never play the recording or repeat its words."
- Kelimeyle verilen kalınlık ve boyut güvenilir değil. Önemliyse net bir eşya görseli kullan; bulanık görsel verme.

**Kadraj ve hareket**
- O çekimde görünmeyen kimsenin adını yazma, model onu kadraja sokar. Yerine bakış yönünü yaz: "looking just right of
  the lens".
- Yönü ekranın sağı/solu ve sabit nesnelerle ver. Çekim başına en çok iki hareket, tek kamera hareketi.
- Duygu adı yerine görüneni yaz. İstenmiyorsa "sigh, gasp" gibi sözcükleri kullanma, ses üretirler.
- Sahnenin tek ışık cümlesi olsun ve o sahnenin bütün kliplerinde kelimesi kelimesine aynı kalsın.

**Düşme, darbe, kaza**
- Hazırlıktan beden durana kadar tek kesintisiz çekim; klibin son saniyesine sıkışmasın.
- **Sebep ile sonucu aynı cümlede yaz.** "1.5–2 sn çarpar, 2–4 sn düşer" diye bölersen kişi
  çoğu kez önce durur, sonra sebepsiz düşer.
- Engel ince ve yerinden oynar olsun. "Thick, immovable" kütüğe dönüşür, kişi üstüne basar ya da aşar.
- Bitiş konumunu söyle ("her feet are still behind the branch"). Eldeki eşya kameradan uzak elde olsun.
- **Hareketi yapanın nereye baktığını yaz.** Yazmazsan etkilenen kişiye döner ve kaza bilerek yapılmış gibi durur.

**Replik (İngilizce)**
- Pencere = kelime / 3 sn, en çok 0.5 sn fazlası. En hızlısı saniyede 3.7 kelime.
- Replik, çekiminin ilk 1 saniyesinde başlasın. Önce hareket gerekiyorsa onu ayrı çekime al; yoksa model sözü sona atar.
- Son sözden sonra en az 1 sn kalsın. Ses kartı kısa ve her klipte aynı olsun.

**Yeniden çekmeden önce**
- Eski kliplerin kesme noktalarını çıkar ve eksik anı orada ara. Uzun bir sahnede çoğu zaman yalnızca birkaç saniye bozuktur.
- Kurguya girecek klibi kurgu çözünürlüğünde üret: 480p'de beğenilen klibin aynısı 720p'de çıkmaz.

## İsteğe bağlı araçlar

`scripts/cekim.py` ve `scripts/sinema.json` yalnızca Python ile çalışır, ağa çıkmaz, kredi harcamaz. Kendi JSON biçimini
okur. Kullanıcı isterse planı proje dışında geçici bir klasöre bu biçimde aktar, denetle, sonra klasörü sil. Bu JSON
hiçbir zaman projenin kaydı olmaz ve betiğin kurduğu prompt üretime gönderilmez.

```bash
python3 scripts/cekim.py panel light            # hazır ışık cümleleri (yalnız istenirse)
python3 scripts/cekim.py check <geçici klasör>  # biçim örneği: scripts/ornek_plan.json
```

## Neyi ne kadar biliyoruz?

| Bilgi | Dayanak |
|---|---|
| Sebep ve sonuç tek cümlede | 2 test tuttu (dala takılma), 1 test tuttu (yumruk ve uyanma); saniyelere bölünen 3 klip tutmadı, 1 klip (yaprak altındaki çukur) tuttu. Güçlü eğilim, kesin kural değil |
| Bakış yazılmazsa etkilenene döner | 1 klipte görüldü |
| Boy farkı: Higgsfield yalnız yazar, boy kartı kullanmaz | Tek testte boy kartı + santimetre (0.77) yalnız yazıdan (0.68) hedefe (0.83) daha yakın. Kart kalsın |
| Ses kaydı referansı | Higgsfield'da yok; HappyWan rehberinden. Sesle ilgili sonuç henüz ölçülmedi |
| Repliğin sona kayması | 2 klipte görüldü (2.6 sn ve ~0.7 sn) |
| Kesmelerin planlanan saniyeye uyması | 3 klipte en çok ~0.1 sn sapma |
| Karttaki pelerinin sahneye sızması | 1 klipte görüldü; sebebin kart olduğu tahmin |
| Işık cümleleri | 6'sı tek testte ayrıştı, 3'ünün cümlesi sonradan değişti ve yeniden denenmedi |
| Diğer panel cümlelerinin çoğu | **Denenmedi**, öneri olarak kullan |
| Bir klibi uzatma (`extends`), 13 sn'den uzun klip | Bu yöntemle **denenmedi** |

Testler az sayıda ve çoğu tek deneme. Kendi sonuçların farklıysa kendi kaydına güven ve tabloyu güncelle.
