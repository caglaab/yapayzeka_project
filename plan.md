# Proje Planı

> Not: Bu belge, hocanın plan şablonundaki başlıklara göre hazırlanmıştır. Tam test setini çalıştırmadan önce plan onayı alınmalıdır.

## Grup üyeleri
<!-- TODO: Ad Soyad (öğrenci no), Ad Soyad (öğrenci no) -->

## Seçilen proje ve çalışma başlığı
Proje 3: Metin ve diyagram ile akıl yürütme (VLM)
Çalışma başlığı: *Aynı Uzamsal Problem, Üç Farklı Sunum: Türkçe Metin, İngilizce Metin ve Diyagram*

## Araştırma sorusu
Aynı çok adımlı yön problemi Türkçe metin, İngilizce metin veya diyagram olarak verildiğinde bir VLM'in doğruluğu değişir mi? Ayrıca, Türkçe soru ile İngilizce soru arasındaki fark, problemin metin mi yoksa görsel mi olmasına göre değişir mi?

## Temel problem (bir örnek)
Yapısal biçim: `names = [Kaan, Ceren, Ada, Deniz]`, `dirs = [southwest, south, southeast]`
(Anlamı: Kaan, Ceren'in güneybatısında; Ceren, Ada'nın güneyinde; Ada, Deniz'in güneydoğusunda.)
Soru: Kaan, Deniz'e göre hangi yönde?
Doğru cevap: güney (south). Konumlar (Deniz = (0,0)): Ada (1,-1), Ceren (1,-2), Kaan (0,-3).

## Karşılaştırılan koşullar

| Koşul | Ne değişir? | Ne aynı kalır? |
|---|---|---|
| 1. `tr_text`: Türkçe metin | Sahne Türkçe cümlelerle verilir, soru Türkçe | Aynı sahne, aynı model, aynı cevap kümesi, aynı çıktı biçimi |
| 2. `en_text`: İngilizce metin | Sahne İngilizce cümlelerle verilir, soru İngilizce | Aynı |
| 3. `image`: Resim + İngilizce soru (isteğe bağlı) | Sahne ızgara diyagramı (PNG, kuzey yukarıda, kuzey oku), soru İngilizce | Aynı |
| 4. `image_tr`: Resim + Türkçe soru (isteğe bağlı) | Sahne diyagram, soru Türkçe | Aynı |

Koşul 3 ve 4, dil etkisini sunum biçiminden ayırmak için eklendi (3 ile 4 sadece soru dili farklıdır; 1 ile 4 sadece sahnenin sunumu farklıdır).

## Modeller
| Model | Tür | Erişim |
|---|---|---|
| `gemini-3.5-flash-lite` | Çok dilli VLM (resim girişi destekler) | Gemini API (REST), `temperature = 0`; erişim tarihi: 2026-12-18 |

## Test seti ve puanlama
- **Temel vaka sayısı:** 56 (en az 50; 8'in katı seçildi ki her cevap yönünden tam 7 vaka olsun). **Koşul sayısı:** 4. Toplam 224 sorgu.
- **Cevap nasıl hesaplanır:** `generate_scenes.py` içindeki `solve()` sabit kurallı bir programdır, yapay zekâ değildir. Her ifade bir hücrelik adımdır (8 yön). Adımlar birleştirilince sorulan iki kişi aynı satırda, aynı sütunda veya tam çaprazda olmalıdır. Üst üste binen kişiler ve eşit olmayan yatay/dikey farklar elenir (method.html kuralı). Program Türkçe okumaz.
- **Türkçe ve İngilizce eşdeğerliği:** Her sahne aynı yapısal veriden üretilir. `verify_scenes.py` her Türkçe ve İngilizce metni geri ayrıştırır, aynı ilişkilere dönüştüğünü ve cevabın yeniden hesaplandığında aynı çıktığını kontrol eder. Türkçe ek uyumu (-in/-ın, -e/-a) için isim ekleri elle tanımlıdır.
- **Cevap normalleştirme ve otomatik puanlama:** `score.py`. Cevap "Cevap:" veya "Answer:" sonrasındaki metindir; Türkçe veya İngilizce yön adı kabul edilir, tam olarak sekiz yönden biri olmalıdır. Bulunamayan, boş veya birden fazla yön içeren cevap geçersiz ve yanlış sayılır. Cevaplar elle düzeltilmez.
- **Etiket dağılımı:** 8 yönün her birinden 7 vaka (dengeli). `verify_scenes.py` bunu kontrol eder.
- **Kod testleri:** `verify_scenes.py` içinde el ile hesaplanmış 7 örnek üzerinde birim testleri vardır.
- **Pilot:** 8–10 vaka ile cevap programı, istemler, model erişimi ve puanlama denenir; sorunlar giderilir; sonra vakalar, koşullar, istemler ve model ayarları sabitlenir.

## Planlanan sonuç tablosu

| Koşul | Doğru / Toplam | Doğruluk | Geçersiz / eksik |
|---|---|---|---|
| Türkçe metin | _ / 56 | _ % | _ |
| İngilizce metin | _ / 56 | _ % | _ |
| Resim + İngilizce soru | _ / 56 | _ % | _ |
| Resim + Türkçe soru | _ / 56 | _ % | _ |

## Tam bir örnek

**Türkçe sürüm:**
> Kaan, Ceren'in güneybatısında. Ceren, Ada'nın güneyinde. Ada, Deniz'in güneydoğusunda. Her ifade, iki kişinin ızgarada tam bir adım uzaklıkta olduğu anlamına gelir (çapraz adım da bir adımdır). Kaan, Deniz'e göre hangi yönde?

**İngilizce sürüm:**
> Kaan is to the southwest of Ceren. Ceren is to the south of Ada. Ada is to the southeast of Deniz. Each statement means the two people are exactly one step apart on a grid (a diagonal move counts as one step). In which direction is Kaan from Deniz?

**Ek deneysel sürüm (resim):** `data/images/s001.png` (kuzey yukarıda, kuzey oku görünür; Deniz, Ada, Ceren, Kaan ızgara üzerinde) + "In which direction is Kaan from Deniz?" (veya Türkçe soru).

**Doğru cevap:** güney (south)
