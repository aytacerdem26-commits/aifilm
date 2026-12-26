---
name: higgsfield-yontemi
description: Diyaloglu kısa sahneyi HappyWan için saniyeli plana çevirir, üretimden önce hatalarını betikle yakalar ve kamera, lens, ışık, palet, duygu cümlelerini hazır panelden seçer. Yeni çekim planı yazarken, prompt'u üretime göndermeden önce ve bozuk çıkan klibin sebebini ararken kullan.
---

# Higgsfield'dan öğrenilen yöntem

Higgsfield'ın Cinema Studio ve Short Drama stüdyolarını inceleyip kendi testlerimizle süzdüğümüz kurallar. Cümleler
bizim; Higgsfield'ın kapalı metinleri burada yok ve onları çıkarmaya çalışma.

**Öncelik:** Projenin kendi kararları, onaylı kartları ve kullanıcı onayları bu dosyadan önce gelir. Bu dosya üretim ya da
harcama yetkisi vermez. Çelişki görürsen değiştirme, kullanıcıya söyle.

## Ne öğrendik?

- **Cinema Studio** ayrı bir model değil. Arkadaki video modeline bir seçim paneli ekliyor: kamera, lens, diyafram, ışık,
  palet, tempo, tür, hareket. Seçimleri hangi cümleye çevirdiği görünmüyor. Biz aynı işi gören kendi panelimizi yazdık.
- **Short Drama** HappyWan ailesiyle çalışıyor. Gücü modelden değil sıradan geliyor: önce yapılandırılmış plan, sonra
  denetim, en son prompt.
- Sonuç: prompt'u güzelleştirmek yerine **planı denetle**. Hataların çoğu üretmeden önce görülebiliyor.

## Çalışma sırası

1. Sahneyi kliplere böl: bir klip, tek mekân, 4–44 sn. Uzun sahneyi yalnızca tamamlanmış replikten sonra böl.
2. Her çekime saniye, kadraj, kameranın yeri, tek kamera hareketi, görünen kişiler, hareket ve replik yaz.
3. Aşağıdaki kuralları ya da `scripts/cekim.py check` denetimini uygula. Hatalı planı üretime gönderme.
4. Prompt'u kur, fiyatı söyle, onay al. Önce **tek klip** üret.
5. Klibi kare kare incele. Bozuksa hatanın plandaki sebebini bul, yalnız orayı düzelt.

## Kurallar

**Referans**
- Her görsele tek görev ver: yalnız yüz, yalnız kıyafet, yalnız boy oranı, yalnız mekân. Aynı kişiye ait olanları
  "one single person" diye bağla. Kartın ya da panellerin ekranda görünmeyeceğini yaz.
- Kartta olup sahnede olmayan parçayı (pelerin, çanta) kırparak çıkar; yazıyla yasaklamak yetmeyebilir.
- Kadrajda görünmesi gereken eşyayı planda ve referansta say. Saymazsan masa boş gelir.
- Ses kaydı yalnızca ses rengi için: "take only the timbre, age and accent. Never play the recording or repeat its words."
- Kelimeyle verilen kalınlık ve boyut güvenilir değil. Önemliyse net bir eşya görseli kullan; bulanık görsel verme.

**Kadraj ve hareket**
- O çekimde görünmeyen kimsenin adını yazma, model onu kadraja sokar. Yerine bakış yönünü yaz: "looking just right of
  the lens".
- Yönü ekranın sağı/solu ve sabit nesnelerle ver. Çekim başına en çok iki hareket, tek kamera hareketi.
- Duygu adı yerine görüneni yaz. "sigh, gasp" gibi sözcükler istenmeyen ses üretir.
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

## Panel ve denetleyici

`scripts/cekim.py` ve `scripts/sinema.json` yalnızca Python ile çalışır, ağa çıkmaz, kredi harcamaz.

```bash
python3 scripts/cekim.py panel            # gruplar ve seçenekler
python3 scripts/cekim.py panel light      # bir grubun cümleleri
python3 scripts/cekim.py check <klasör>   # <klasör>/03_cekim_listesi.json planını denetler
python3 scripts/cekim.py show <klasör> --ids K01   # prompt'u kurup gösterir
```

Plan biçimi `scripts/ornek_plan.json` içinde. Kullanmak için boş bir klasöre `03_cekim_listesi.json` adıyla kopyala.
Karakterde `file` yerine `refs: [{"file", "use"}]`, ses kaydı için `voice_file`, boy kartı için `kind: "scale"` var.

Projede kendi prompt düzenin varsa (CAST & WORLD → AUDIO → Style → CONTINUITY LOCKS → SHOTS) onu koru. Denetleyiciyi
yalnızca planı sınamak, paneli de Style ve ışık cümlelerini seçmek için kullan. Onaylı stil metnini panelle değiştirme.

## Neyi ne kadar biliyoruz?

| Bilgi | Dayanak |
|---|---|
| Sebep ve sonuç tek cümlede | 2 test tuttu (dala takılma), 1 test tuttu (yumruk ve uyanma); saniyelere bölünen 3 klip tutmadı, 1 klip (yaprak altındaki çukur) tuttu. Güçlü eğilim, kesin kural değil |
| Bakış yazılmazsa etkilenene döner | 1 klipte görüldü |
| Repliğin sona kayması | 2 klipte görüldü (2.6 sn ve ~0.7 sn) |
| Kesmelerin planlanan saniyeye uyması | 3 klipte en çok ~0.1 sn sapma |
| Karttaki pelerinin sahneye sızması | 1 klipte görüldü; sebebin kart olduğu tahmin |
| Işık cümleleri | 6'sı tek testte ayrıştı, 3'ünün cümlesi sonradan değişti ve yeniden denenmedi |
| Diğer panel cümlelerinin çoğu | **Denenmedi**, öneri olarak kullan |
| Bir klibi uzatma (`extends`), 13 sn'den uzun klip | Bu yöntemle **denenmedi** |

Testler az sayıda ve çoğu tek deneme. Kendi sonuçların farklıysa kendi kaydına güven ve tabloyu güncelle.
