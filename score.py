"""results/raw.jsonl dosyasını puanlar.

Kural (koşmadan önce sabit): cevap 'Cevap:' veya 'Answer:' satırından sonra gelen,
8 yönden tam olarak biri olmalı (Türkçe veya İngilizce adı kabul). Bulunamayan,
birden fazla yön içeren veya boş cevap GEÇERSİZ sayılır ve YANLIŞ puanlanır.
Cevaplar elle düzeltilmez.

Kullanım: python score.py
"""
import csv
import json
import re
from collections import defaultdict

TR2EN = {"kuzey": "north", "kuzeydoğu": "northeast", "doğu": "east",
         "güneydoğu": "southeast", "güney": "south", "güneybatı": "southwest",
         "batı": "west", "kuzeybatı": "northwest"}
EN = set(TR2EN.values())


def norm(s):
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return s.strip(" .*'\"`\n\t")


def parse(resp):
    m = re.search(r"(?:cevap|answer)\s*:\s*(.+)", resp, re.I)
    if not m:
        return None
    ans = norm(m.group(1).split("\n")[0])
    ans = ans.replace("-", "").replace(" ", "")
    if ans in TR2EN:
        return TR2EN[ans]
    if ans in EN:
        return ans
    return None


def main():
    scenes = {s["id"]: s for s in json.load(open("data/scenes.json", encoding="utf-8"))}
    stats = defaultdict(lambda: {"total": 0, "correct": 0, "invalid": 0})
    rows = []
    last = {}
    for line in open("results/raw.jsonl", encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            last[(r["id"], r["condition"])] = r  # aynı sahne+koşul için sonuncu kayıt
    for r in last.values():
        pred = parse(r["response"])
        gold = scenes[r["id"]]["answer_en"]
        st = stats[(r["model"], r["condition"])]
        st["total"] += 1
        if pred is None:
            st["invalid"] += 1
        elif pred == gold:
            st["correct"] += 1
        rows.append([r["id"], r["condition"], gold, pred, pred == gold])

    with open("results/scored.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "condition", "gold", "pred", "correct"])
        w.writerows(rows)

    print(f"{'model':28} {'koşul':10} {'doğru/toplam':>13} {'doğruluk':>9} {'geçersiz':>9}")
    for (model, cond), st in sorted(stats.items()):
        acc = st["correct"] / st["total"] if st["total"] else 0
        print(f"{model:28} {cond:10} {st['correct']:>6}/{st['total']:<6} {acc:>8.1%} {st['invalid']:>9}")


if __name__ == "__main__":
    main()