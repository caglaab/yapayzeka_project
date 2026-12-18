"""Sahne doğrulama ve cevap programı testleri. Modele sormadan önce çalıştırın.

Kullanım: python verify_scenes.py
Kontroller:
  1) solve() el ile hesaplanmış örneklerde doğru mu? (birim testler)
  2) Her sahnede Türkçe ve İngilizce metin geri ayrıştırılıp aynı ilişkilere dönüşüyor mu?
     (Türkçe-İngilizce eşdeğerlik kontrolü)
  3) Ayrıştırılan ilişkilerden cevap yeniden hesaplanınca kayıtlı cevapla aynı mı?
  4) Cevap etiketleri dengeli mi? Resim dosyaları var mı? Sahne kimlikleri benzersiz mi?
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from generate_scenes import solve, TR_LOC

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


# 1) Birim testleri (elle hesaplandı)
# A, B'nin kuzeyinde; B, C'nin doğusunda  => A, C'nin kuzeydoğusunda
check(solve(["north", "east"]) and solve(["north", "east"])[0] == "northeast", "test1")
# A, B'nin kuzeyinde; B, C'nin güneyinde => A ve C aynı hücre => geçersiz
check(solve(["north", "south"]) is None, "test2 (üst üste binme elenmeli)")
# (1,2) farkı: eşit olmayan yatay/dikey => geçersiz
check(solve(["north", "north", "east"]) is None, "test3 (eşit olmayan fark elenmeli)")
# iki güneybatı adımı => güneybatı
check(solve(["southwest", "southwest"])[0] == "southwest", "test4")
# üç doğu adımı => doğu
check(solve(["east", "east", "east"])[0] == "east", "test5")
# A, B'nin batısında; B, C'nin kuzeyinde; C, D'nin güneydoğusunda
# C=(0,0)->D? D=(0,0), C=(1,-1), B=(1,0), A=(0,0) => A=D hücresi => geçersiz
check(solve(["west", "north", "southeast"]) is None, "test6 (A ile D üst üste)")
# kuzeybatı: A, B'nin kuzeybatısında; B, C'nin kuzeybatısında
check(solve(["northwest", "northwest"])[0] == "northwest", "test7")

# 2-4) Sahne kontrolleri
TR_INV = {v: k for k, v in TR_LOC.items()}
scenes = json.load(open("data/scenes.json", encoding="utf-8"))
ids = [s["id"] for s in scenes]
check(len(ids) == len(set(ids)), "sahne kimlikleri benzersiz değil")

for s in scenes:
    tr = re.findall(r"(\w+), (\w+)'\w+ (\w+)\.", s["text_tr"])
    en = re.findall(r"(\w+) is to the (\w+) of (\w+)\.", s["text_en"])
    tr_rel = [(a, TR_INV.get(loc), b) for a, b, loc in tr]
    en_rel = [(a, d, b) for a, d, b in en]
    check(tr_rel == en_rel, "%s: Türkçe ve İngilizce ilişkiler farklı" % s["id"])
    expected = [(s["names"][i], d, s["names"][i + 1]) for i, d in enumerate(s["dirs"])]
    check(en_rel == expected, "%s: metin kayıtlı ilişkilerle uyuşmuyor" % s["id"])
    res = solve([d for _, d, _ in en_rel])
    check(res is not None and res[0] == s["answer_en"], "%s: cevap yeniden hesapta farklı" % s["id"])
    check(Path(s["image"]).exists(), "%s: resim yok" % s["id"])

dist = Counter(s["answer_en"] for s in scenes)
print("Sahne sayısı:", len(scenes))
print("Cevap dağılımı:", dict(dist))
check(max(dist.values()) - min(dist.values()) <= 1 and len(dist) == 8,
      "cevap etiketleri dengeli değil")

if fails:
    print("\nBAŞARISIZ:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("\nTÜM KONTROLLER GEÇTİ (7 birim testi + %d sahne)" % len(scenes))
