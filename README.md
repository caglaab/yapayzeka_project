# Aynı Uzamsal Problem, Farklı Sunumlar: Türkçe Metin, İngilizce Metin ve Diyagram

**Ders:** SEC 401.2 Yapay Zekâ, Dönem Projesi 2026 (Proje 3: Metin ve diyagram ile akıl yürütme, VLM)
**Üyeler:** <!-- TODO: Ad Soyad (öğrenci no), Ad Soyad (öğrenci no) -->
**Video:** <!-- TODO: video linkini buraya yapıştırın (video GitHub'a yüklenmedi) -->
**Proje planı:** [plan.md](plan.md)

## Özet

Bir görsel-dil modeli (VLM), aynı çok adımlı yön problemini Türkçe metin, İngilizce metin veya diyagram olarak gördüğünde farklı mı cevap veriyor? Bunu test etmek için 56 temel vaka ürettik. Her vakada 4 kişi, 3 ilişkiyle zincirleme tanımlanıyor ve ilk kişinin son kişiye göre yönü soruluyor. Her vaka dört koşulda sunuldu: Türkçe metin, İngilizce metin, diyagram + İngilizce soru, diyagram + Türkçe soru. Tüm koşullarda aynı model (`gemini-3.5-flash-lite`) kullanıldı. Doğruluk: İngilizce metin 52/56 (%92,9), diyagram + İngilizce soru 50/56 (%89,3), diyagram + Türkçe soru 46/56 (%82,1), **Türkçe metin 18/56 (%32,1)**. Türkçe soru diyagramla birlikte verildiğinde doğruluk yüksek kalıyor; düşüş yalnızca sahnenin Türkçe metinle anlatıldığı koşulda görülüyor. Bu çalışma tek model ve tek çalıştırma ile yapıldığı için sonuçlar bu modelle sınırlıdır.

## İlgili çalışmalar

Çalışmamızın cevap üretme yöntemi StepGame (Shi, Zhang ve Lipani, AAAI 2022) yaklaşımını izler: yapısal bir sahneden, adım adım yön ilişkileriyle çok adımlı uzamsal sorular üretmek ve cevabı sabit kurallı bir programla hesaplamak.

<!-- TODO: Ders sayfasındaki başlangıç kaynaklarından (DecompSR, COMFORT, SpaRC/SpaRP, SpatialPrompt) en az 2-3 tanesini okuyun ve her biri için 1-2 cümleyi kendi sözlerinizle yazın: ne yapıyor, bizim çalışmadan farkı ne? Okumadığınız bir kaynağı özetlemeyin. -->

## Yöntem

**Araştırma sorusu.** Aynı uzamsal problem Türkçe metin, İngilizce metin veya diyagram olarak verildiğinde bir VLM'in doğruluğu değişir mi? Fark soru dilinden mi, sahnenin sunum biçiminden mi kaynaklanır?

**Temel vaka.** Her vaka bir kez yapısal ilişkiler olarak üretilir (`generate_scenes.py`, `seed=42`). Dört kişi (10 isimlik havuzdan) bir zincirle bağlanır: "A, B'nin güneybatısında. B, C'nin güneyinde. C, D'nin güneydoğusunda." Her ifade ızgarada bir adımlık harekettir (8 yön, çapraz adım dahil). Soru: "A, D'ye göre hangi yönde?" Cevap sekiz yönden biridir.

**Cevap programı.** Cevabı yapay zekâ değil, `generate_scenes.py` içindeki sabit kurallı `solve()` programı hesaplar. Program Türkçe okumaz, yalnızca yapısal ilişkileri işler. Ders sayfasındaki kurallar uygulanır: adımlar birleştirildikten sonra sorulan iki kişi aynı satırda, aynı sütunda veya tam çaprazda olmalıdır; kişilerin üst üste bindiği ve yatay-dikey farkın eşit olmadığı vakalar elenir. Cevap etiketleri dengelidir: 8 yönün her birinden 7 vaka (toplam 56).

**Eşdeğerlik ve test.** `verify_scenes.py`: 7 el ile hesaplanmış birim testi çalıştırır, her Türkçe ve İngilizce metni geri ayrıştırıp aynı ilişkilere dönüştüğünü kontrol eder, cevabı yeniden hesaplar, etiket dengesini ve resim dosyalarını doğrular. Türkçe ek uyumu (-in/-ın, -e/-a) için isim ekleri elle tanımlıdır.

**Koşullar.** Aynı vakadan dört koşul:

| Koşul | Sahne nasıl verilir | Soru dili |
|---|---|---|
| `tr_text` | Türkçe cümleler | Türkçe |
| `en_text` | İngilizce cümleler | İngilizce |
| `image` | Izgara diyagramı (PNG, kuzey yukarıda, kuzey oku görünür) | İngilizce |
| `image_tr` | Aynı diyagram | Türkçe |

`image` ve `image_tr` yalnızca soru dili bakımından, `tr_text` ve `image_tr` yalnızca sahnenin sunum biçimi bakımından farklıdır. Diyagramlar gerçek görsellerdir (matplotlib), ASCII değildir.

**Model ve ayarlar.** Tek model: `gemini-3.5-flash-lite`, Gemini API (REST) üzerinden, `temperature = 0`. Çalıştırma tarihi: 18 Aralık 2026. Model "açıklama yazma, yalnızca `Cevap: <yön>` yaz" şeklinde yönlendirildi. Tam istem metinleri `run_model.py` içinde ve her kayıtta `results/raw.jsonl` dosyasında bulunur.

**Puanlama (çalıştırmadan önce sabitlendi).** Cevap, "Cevap:" veya "Answer:" sonrasındaki metindir; sekiz yönden tam olarak biri olmalıdır (Türkçe veya İngilizce ad kabul edilir). Bulunamayan, boş veya birden fazla yön içeren cevap geçersizdir ve yanlış sayılır. Cevaplar elle düzeltilmemiştir (`score.py`).

**Pilot ve değişiklikler.**
- İlk tasarımda yatay-dikey farkı eşit olmayan vakalara izin verilmişti ve cevap etiketleri dengesizdi. Ders sayfasındaki yöntem kurallarıyla karşılaştırınca bunun kurala aykırı olduğunu fark ettik. Tasarımı değiştirdik ve o tasarımın sonuçlarını kullanmadık.
- İlk pilotlarda iki uygulama sorunu bulundu ve giderildi: bir kodlama hatasıyla bazı cevaplar kesiliyordu; İngilizce koşulunda model adım adım açıklama yazıp diğer koşullarda yazmıyordu. Bu yüzden tüm istemlere "açıklama yazma" eklendi.
- Tam çalıştırmada bazı sorgularda model boş cevap döndürdü veya teknik hata oluştu. Bu sorgular, tüm koşullara aynı kuralla, en fazla 3 denemeyle yeniden soruldu. Hatalı ve boş denemelerin hiçbiri silinmedi, `results/failed_attempts.jsonl` dosyasında duruyor. <!-- 23: score.py ve run_model sonrası şu komutla sayıyı öğrenin ve buraya yazın: python -c "print(sum(1 for _ in open('results/failed_attempts.jsonl', encoding='utf-8')))" -> "Toplam N hatalı/boş deneme kaydedildi." --> Yeniden denemeler sonunda hiçbir sorgu geçersiz kalmadı (0 geçersiz).

## Sonuçlar

56 temel vaka × 4 koşul = 224 sorgu.

| Koşul | Doğru / Toplam | Doğruluk | Geçersiz |
|---|---|---|---|
| İngilizce metin | 52 / 56 | %92,9 | 0 |
| Diyagram + İngilizce soru | 50 / 56 | %89,3 | 0 |
| Diyagram + Türkçe soru | 46 / 56 | %82,1 | 0 |
| Türkçe metin | 18 / 56 | %32,1 | 0 |

![Koşula göre doğruluk](results/accuracy.png)

**Aynı vakalarda koşul karşılaştırması** (yalnızca bir koşulda doğru olan vaka sayıları; tam işaret testi):

| Karşılaştırma | Sadece ilki doğru | Sadece ikincisi doğru | p |
|---|---|---|---|
| İngilizce metin / Türkçe metin | 34 | 0 | ≈ 1×10⁻¹⁰ |
| Diyagram + Türkçe soru / Türkçe metin | 29 | 1 | ≈ 6×10⁻⁸ |
| Diyagram + İngilizce soru / Diyagram + Türkçe soru | 4 | 0 | 0,125 |
| İngilizce metin / Diyagram + İngilizce soru | 6 | 4 | 0,75 |

Okuma: (1) Türkçe metin diğer üç koşuldan çok daha zayıftır. (2) Aynı Türkçe soru diyagramla verildiğinde doğruluk %32'den %82'ye çıkar; yani sorun soru dilinden çok, sahnenin Türkçe metinle anlatılmasıyla ilgilidir. (3) Diyagram + Türkçe soru, diyagram + İngilizce sorudan biraz düşük görünse de 4'e 0'lık fark istatistiksel olarak yeterli değildir (p = 0,125). (4) İngilizce metin ile diyagram arasında fark görmedik.

## Hata analizi

Ayrıntılı çıktı: `results/analysis.txt` (`analyze.py`).

**Doğru cevabın türüne göre doğruluk** (her grupta 28 vaka):

| Koşul | Doğru cevap düz yön (K/G/D/B) | Doğru cevap çapraz yön |
|---|---|---|
| Türkçe metin | 4 / 28 | 14 / 28 |
| İngilizce metin | 26 / 28 | 26 / 28 |
| Diyagram + İngilizce soru | 22 / 28 | 28 / 28 |
| Diyagram + Türkçe soru | 21 / 28 | 25 / 28 |

**Hata türleri.**
- *Türkçe metin (38 hata):* 16 hatada doğru cevap düz yönken model çapraz yön verdi (fazladan bir bileşen ekledi, ör. kuzey yerine kuzeybatı), 6 hatada çapraz yön yerine düz yön verdi, 16 hata başka türdendi.
- *Diyagram koşullarının hataları* (image: 6, image_tr: 10) büyük çoğunlukla aynı türdendir: doğru cevap düz yönken çapraz yön verme (image'ta 6'sı, image_tr'de 6'sı). Hatalı vakalar koşullar arasında örtüşüyor: s003, s044 ve s055 hem diyagramda hem Türkçe metinde yanlış.
- *İngilizce metin (4 hata):* az sayıda ve türleri dağınık.

**Yorum (tahmin, kanıtlanmış değil).** Üç gözlem birlikte şunu düşündürüyor: (a) zincirdeki adımların bir eksende birbirini götürdüğü vakalar (cevabın düz yön olduğu vakalar) tüm koşullarda daha zor; (b) Türkçe metinde bu zorluk çok daha büyük; (c) aynı soruyu Türkçe yazsak bile sahne diyagramla verilince fark kapanıyor. Bu, modelin Türkçe yön ifadelerini ("güneybatısında" gibi birleşik sözcükler) zincir halinde işlemekte zorlandığını düşündürür. Ancak bunu doğrudan test etmedik. Alternatif açıklamalar: modele açıklama yazma izni vermediğimiz için Türkçede örtük akıl yürütmenin daha az işe yaraması; tokenizasyon farkları; yalnızca bu modele özgü bir davranış.

## İsteğe bağlı çalışma

Yapılmadı.

## Sonuç

Aynı model, aynı vakalar ve aynı çıktı biçimiyle, sahne Türkçe metinle anlatıldığında doğruluk %32'ye düştü; İngilizce metinde %93, diyagramda %89 çıktı. Aynı Türkçe soru diyagramla birlikte verildiğinde doğruluk %82 oldu. Bu, bu model ve bu görev için zorluğun Türkçe sorudan çok Türkçe sahne anlatımından kaynaklandığını gösteriyor. Diyagram ve İngilizce metin birbirine yakın performans verdi.

## Sınırlılıklar

- Tek model ve tek çalıştırma (`temperature = 0`); varyans ve farklı model/sürüm etkisi ölçülmedi.
- Modele açıklama yazmama talimatı verildi. Bu, özellikle metin koşullarını etkilemiş olabilir; etkiyi ayrı bir deneyle test etmedik.
- Vakalar tek bir şablona sahip (4 kişi, 3 ilişki, birim adımlar). Sonuçlar daha uzun zincirlere veya başka ilişki türlerine genellenemez.
- Türkçe cümleler tek bir kalıpla üretildi; farklı anlatım biçimleri denenmedi.
- Her koşul 56 vaka ile ölçüldü; küçük farklar (ör. diyagram + İngilizce soru ile diyagram + Türkçe soru arasında 4 vaka) kesin sayılmamalı.
- Bazı sorgular boş cevap veya teknik hata nedeniyle 3 denemeye kadar yeniden soruldu; bu sorgularda nihai kayıt son denemedir.
- Ek uyumu için kullanılan isim havuzu küçüktür (10 isim).

## Kaynaklar

- Shi, Z., Zhang, Q. ve Lipani, A. (2022). StepGame: A New Benchmark for Robust Multi-Hop Spatial Reasoning in Texts. AAAI 2022. https://doi.org/10.1609/aaai.v36i10.21383
<!-- TODO: Okuyup kullandığınız diğer kaynakları ekleyin (ders sayfasında önerilenler: DecompSR https://arxiv.org/abs/2511.02627, COMFORT https://arxiv.org/abs/2410.17385, SpaRC ve SpaRP https://aclanthology.org/2024.acl-long.261/). Yazar ve başlık bilgilerini kaynağın kendi sayfasından kontrol edin. -->

## Yapay zekâ kullanım beyanı

<!-- TODO: Kendi gerçek kullanımınıza göre düzenleyin. Ders sayfasında yapay zekâ kullanım kuralları ayrıca belirtilmiş olabilir, kontrol edin. -->
Bu projede kod (sahne üreteci, doğrulama, model çağırma, puanlama ve analiz scriptleri), proje planının ve bu README'nin ilk taslağı için Claude (Anthropic) kullanıldı. Deney tasarımı kararları, çalıştırma, sonuçların kontrolü ve yorumlanması ekip üyelerince yapıldı. Deneyde sorgulanan model: `gemini-3.5-flash-lite`.

## Depo yapısı ve yeniden üretme

```
generate_scenes.py   sahne üreteci ve cevap programı (solve): TR/EN metin, PNG, doğru cevap
verify_scenes.py     birim testleri, TR-EN eşdeğerlik ve dağılım kontrolü
run_model.py         vakaları modele sorar; ham cevapları kaydeder
score.py             puanlar (results/scored.csv)
analyze.py           hata analizi, işaret testi, grafik (results/analysis.txt, accuracy.png)
plan.md              proje planı
data/scenes.json     vakalar (yapısal ilişkiler), doğru cevaplar, TR ve EN metinler
data/images/         diyagramlar (PNG)
results/raw.jsonl    modelin düzenlenmemiş son cevapları ve istemler
results/failed_attempts.jsonl   boş veya hatalı denemeler (silinmedi)
results/scored.csv   puanlanmış sonuçlar
```

Yeniden üretmek için (Python 3.8+):

```
pip install matplotlib
python generate_scenes.py            # varsayılan: --n 56 --steps 3 --seed 42
python verify_scenes.py
# PowerShell: $env:GEMINI_API_KEY="anahtarınız"
python run_model.py --model gemini-3.5-flash-lite
python score.py
python analyze.py
```

API anahtarını depoya eklemeyin.