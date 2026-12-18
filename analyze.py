"""Hata analizi. Önce score.py çalışmış olmalı (results/scored.csv gerekir).

Kullanım: python analyze.py
Çıktı: ekrana özet + results/analysis.txt + results/accuracy.png (grafik)
"""
import csv
import json
from math import comb
from collections import Counter, defaultdict

VEC = {"north": (0, 1), "northeast": (1, 1), "east": (1, 0), "southeast": (1, -1),
       "south": (0, -1), "southwest": (-1, -1), "west": (-1, 0), "northwest": (-1, 1)}
COND = ["tr_text", "en_text", "image", "image_tr"]


def sign_test_p(b, c):
    """Tam (exact) iki yönlü işaret testi: yalnızca bir koşulda doğru olan sahne sayıları b ve c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def is_cardinal(d):
    return 0 in VEC[d]


def error_type(gold, pred):
    if pred in (None, "", "None"):
        return "geçersiz cevap"
    g, p = VEC[gold], VEC[pred]
    if p == (-g[0], -g[1]):
        return "ters yön"
    if is_cardinal(gold) and not is_cardinal(pred) and (
            (g[0] != 0 and p[0] == g[0]) or (g[1] != 0 and p[1] == g[1])):
        return "fazladan bileşen (düz yön yerine çapraz)"
    if not is_cardinal(gold) and is_cardinal(pred) and (
            p[0] == g[0] or p[1] == g[1]):
        return "eksik bileşen (çapraz yön yerine düz)"
    return "diğer"


def main():
    scenes = {s["id"]: s for s in json.load(open("data/scenes.json", encoding="utf-8"))}
    rows = list(csv.DictReader(open("results/scored.csv", encoding="utf-8")))
    out = []

    def say(*a):
        line = " ".join(str(x) for x in a)
        print(line)
        out.append(line)

    # 1) Genel doğruluk
    acc = {}
    say("== 1) Koşula göre doğruluk ==")
    for c in COND:
        r = [x for x in rows if x["condition"] == c]
        k = sum(x["correct"] == "True" for x in r)
        acc[c] = (k, len(r))
        say("%-8s %d/%d  %.1f%%" % (c, k, len(r), 100.0 * k / max(1, len(r))))

    # 2) Doğru cevap düz yön mü, çapraz mı?
    say("\n== 2) Doğru cevabın türüne göre doğruluk ==")
    say("(düz yön = kuzey/güney/doğu/batı; çapraz yön = kuzeydoğu, kuzeybatı, güneydoğu, güneybatı)")
    for c in COND:
        stat = defaultdict(lambda: [0, 0])
        for x in rows:
            if x["condition"] != c:
                continue
            t = "düz yön" if is_cardinal(x["gold"]) else "çapraz yön"
            stat[t][1] += 1
            stat[t][0] += x["correct"] == "True"
        say(c, "|", " | ".join("%s: %d/%d" % (t, a, b) for t, (a, b) in sorted(stat.items())))

    # 3) Hata türleri
    say("\n== 3) Hata türleri ==")
    for c in COND:
        cnt = Counter(error_type(x["gold"], x["pred"])
                      for x in rows if x["condition"] == c and x["correct"] != "True")
        say(c, "->", dict(cnt) if cnt else "hata yok")

    # 4) Aynı sahne, farklı koşul (eşleşmiş karşılaştırma)
    say("\n== 4) Aynı sahnede koşulların karşılaştırması ==")
    by = defaultdict(dict)
    for x in rows:
        by[x["id"]][x["condition"]] = x["correct"] == "True"
    pairs = [("tr_text", "en_text", "Türkçe metin / İngilizce metin (dil etkisi, metin)"),
             ("image_tr", "image", "Resim+Türkçe soru / Resim+İngilizce soru (dil etkisi, resim)"),
             ("tr_text", "image_tr", "Türkçe metin / Resim+Türkçe soru (sunum biçimi, Türkçe)"),
             ("en_text", "image", "İngilizce metin / Resim+İngilizce soru (sunum biçimi, İngilizce)")]
    for a, b, title in pairs:
        ids = [i for i, d in by.items() if a in d and b in d]
        only_a = sum(1 for i in ids if by[i][a] and not by[i][b])
        only_b = sum(1 for i in ids if by[i][b] and not by[i][a])
        both = sum(1 for i in ids if by[i][a] and by[i][b])
        neither = sum(1 for i in ids if not by[i][a] and not by[i][b])
        say("%s:\n   ikisi de doğru=%d, ikisi de yanlış=%d, sadece %s doğru=%d, sadece %s doğru=%d"
            % (title, both, neither, a, only_a, b, only_b))
        say("   tam işaret testi p = %.2g (küçük p: fark şansa bağlı olmayabilir)"
            % sign_test_p(only_a, only_b))
    all_wrong = [i for i, d in by.items() if d and all(v is False for v in d.values())]
    say("Her koşulda yanlış olan sahneler:", len(all_wrong), all_wrong)

    # 5) Tüm hatalar listesi
    say("\n== 5) Yanlış cevaplar (sahne, koşul, doğru, modelin cevabı) ==")
    for x in rows:
        if x["correct"] != "True":
            say(x["id"], x["condition"], x["gold"], "->", x["pred"],
                "|", error_type(x["gold"], x["pred"]))

    with open("results/analysis.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    # Grafik
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        names = {"tr_text": "Türkçe metin", "en_text": "İngilizce metin",
                 "image": "Resim + EN soru", "image_tr": "Resim + TR soru"}
        vals = [100.0 * acc[c][0] / max(1, acc[c][1]) for c in COND]
        fig, ax = plt.subplots(figsize=(6.5, 3.8), dpi=150)
        bars = ax.bar([names[c] for c in COND], vals, color=["#d95f02", "#1b9e77", "#7570b3", "#e7298a"])
        for b, c in zip(bars, COND):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1,
                    "%d/%d" % acc[c], ha="center", fontsize=9)
        ax.tick_params(axis="x", labelsize=8)
        ax.set_ylim(0, 110)
        ax.set_ylabel("Doğruluk (%)")
        ax.set_title("Koşula göre doğruluk")
        fig.tight_layout()
        fig.savefig("results/accuracy.png")
        print("\nGrafik: results/accuracy.png")
    except Exception as e:
        print("Grafik çizilemedi:", e)
    print("Özet: results/analysis.txt")


if __name__ == "__main__":
    main()