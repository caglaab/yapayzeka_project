"""Sahne üreteci ve cevap programı (StepGame tarzı, hocanın method.html kurallarına uygun).

Kurallar (method.html):
  - Her ifade bir hücrelik adımdır (8 yön: düz ve çapraz).
  - Adımlar birleştirilince sorulan iki kişi aynı satırda, aynı sütunda veya tam
    çaprazda olmalı. Üst üste binen kişiler ve eşit olmayan yatay/dikey farklar ELENİR.
  - Cevabı yapay zekâ değil, sabit kurallı küçük bir program (solve) üretir.
  - Her sahne bir kez yapısal veri olarak saklanır; Türkçe metin, İngilizce metin
    ve PNG aynı veriden üretilir.
  - Cevap etiketleri dengeli dağıtılır (n/8 vaka her yönden).

Sahne: names[i], names[i+1]'in dirs[i] yönünde (zincir). Soru: names[0], names[-1]'e göre hangi yönde?

Kullanım:  python generate_scenes.py [--n 56] [--seed 42]
"""
import argparse
import json
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ad -> (tamlayan "-in/-ın", yönelme "-e/-a")  Türkçe ek uyumu için elle yazıldı
NAMES = {
    "Ada": ("Ada'nın", "Ada'ya"),
    "Bora": ("Bora'nın", "Bora'ya"),
    "Ceren": ("Ceren'in", "Ceren'e"),
    "Deniz": ("Deniz'in", "Deniz'e"),
    "Emre": ("Emre'nin", "Emre'ye"),
    "Elif": ("Elif'in", "Elif'e"),
    "Mert": ("Mert'in", "Mert'e"),
    "Selin": ("Selin'in", "Selin'e"),
    "Kaan": ("Kaan'ın", "Kaan'a"),
    "Zeynep": ("Zeynep'in", "Zeynep'e"),
}

# yön -> (dx, dy)   x: doğu(+), y: kuzey(+)
VEC = {"north": (0, 1), "northeast": (1, 1), "east": (1, 0), "southeast": (1, -1),
       "south": (0, -1), "southwest": (-1, -1), "west": (-1, 0), "northwest": (-1, 1)}
LABEL = {v: k for k, v in VEC.items()}
TR_ANS = {"north": "kuzey", "northeast": "kuzeydoğu", "east": "doğu", "southeast": "güneydoğu",
          "south": "güney", "southwest": "güneybatı", "west": "batı", "northwest": "kuzeybatı"}
TR_LOC = {"north": "kuzeyinde", "northeast": "kuzeydoğusunda", "east": "doğusunda",
          "southeast": "güneydoğusunda", "south": "güneyinde", "southwest": "güneybatısında",
          "west": "batısında", "northwest": "kuzeybatısında"}

RULE_TR = ("Her ifade, iki kişinin ızgarada tam bir adım uzaklıkta olduğu anlamına gelir "
           "(çapraz adım da bir adımdır).")
RULE_EN = ("Each statement means the two people are exactly one step apart on a grid "
           "(a diagonal move counts as one step).")


def sign(x):
    return (x > 0) - (x < 0)


def solve(dirs):
    """CEVAP PROGRAMI. dirs[i]: kişi i, kişi i+1'in dirs[i] yönünde.

    Dönüş: (cevap_etiketi, konumlar) ya da geçersizse None.
    Konumlar listesi: kişi 0..k, son kişi (0,0) noktasında.
    Geçersiz: iki kişi aynı hücrede (üst üste binme) veya sorulan iki kişi
    aynı satırda/sütunda/tam çaprazda değil (eşit olmayan yatay-dikey fark).
    """
    k = len(dirs)
    pos = [None] * (k + 1)
    pos[k] = (0, 0)
    for i in range(k - 1, -1, -1):
        v = VEC[dirs[i]]
        pos[i] = (pos[i + 1][0] + v[0], pos[i + 1][1] + v[1])
    if len(set(pos)) < len(pos):
        return None
    dx, dy = pos[0][0] - pos[k][0], pos[0][1] - pos[k][1]
    if not (dx == 0 or dy == 0 or abs(dx) == abs(dy)):
        return None
    return LABEL[(sign(dx), sign(dy))], pos


def text_tr(names, dirs):
    parts = ["%s, %s %s." % (names[i], NAMES[names[i + 1]][0], TR_LOC[d])
             for i, d in enumerate(dirs)]
    q = "%s, %s göre hangi yönde?" % (names[0], NAMES[names[-1]][1])
    return " ".join(parts) + " " + RULE_TR + " " + q


def text_en(names, dirs):
    parts = ["%s is to the %s of %s." % (names[i], d, names[i + 1])
             for i, d in enumerate(dirs)]
    q = "In which direction is %s from %s?" % (names[0], names[-1])
    return " ".join(parts) + " " + RULE_EN + " " + q


def draw(names, pos, path):
    xs = [p[0] for p in pos]
    ys = [p[1] for p in pos]
    fig, ax = plt.subplots(figsize=(4.5, 4.5), dpi=150)
    for name, (x, y) in zip(names, pos):
        ax.scatter([x], [y], s=900, color="#cfe3ff", edgecolor="#1f4e9c", zorder=3)
        ax.text(x, y, name, ha="center", va="center", fontsize=8, zorder=4)
    ax.set_xlim(min(xs) - 1, max(xs) + 1)
    ax.set_ylim(min(ys) - 1, max(ys) + 1)
    ax.set_aspect("equal")
    ax.set_xticks(range(min(xs) - 1, max(xs) + 2))
    ax.set_yticks(range(min(ys) - 1, max(ys) + 2))
    ax.tick_params(labelbottom=False, labelleft=False, length=0)
    ax.grid(True, color="#d9d9d9")
    # kuzey oku grafiğin dışında (sağ üst)
    ax.annotate("", xy=(1.08, 0.97), xytext=(1.08, 0.80), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", lw=2, color="black"), annotation_clip=False)
    ax.text(1.08, 0.99, "N", transform=ax.transAxes, ha="center", va="bottom",
            fontsize=12, fontweight="bold")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=56, help="vaka sayısı (8'in katı olursa etiketler tam dengeli olur)")
    p.add_argument("--steps", type=int, default=3, help="zincirdeki ifade sayısı")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="data")
    args = p.parse_args()

    rng = random.Random(args.seed)
    out = Path(args.out)
    (out / "images").mkdir(parents=True, exist_ok=True)

    quota = -(-args.n // 8)  # her yönden en fazla bu kadar
    count = {k: 0 for k in VEC}
    cases = []
    while len(cases) < args.n:
        dirs = [rng.choice(list(VEC)) for _ in range(args.steps)]
        res = solve(dirs)
        if res is None:
            continue
        label, pos = res
        if count[label] >= quota:
            continue
        count[label] += 1
        cases.append((dirs, label, pos))
    rng.shuffle(cases)

    scenes = []
    for i, (dirs, label, pos) in enumerate(cases, start=1):
        names = rng.sample(list(NAMES), args.steps + 1)
        sid = "s%03d" % i
        img = out / "images" / (sid + ".png")
        draw(names, pos, img)
        scenes.append({
            "id": sid, "names": names, "dirs": dirs,
            "pos": {n: list(p_) for n, p_ in zip(names, pos)},
            "a": names[0], "c": names[-1],
            "answer_en": label, "answer_tr": TR_ANS[label],
            "text_tr": text_tr(names, dirs), "text_en": text_en(names, dirs),
            "question_image": "In which direction is %s from %s?" % (names[0], names[-1]),
            "question_image_tr": "%s, %s göre hangi yönde?" % (names[0], NAMES[names[-1]][1]),
            "image": str(img),
        })

    with open(out / "scenes.json", "w", encoding="utf-8") as f:
        json.dump(scenes, f, ensure_ascii=False, indent=2)
    print("%d sahne -> %s/scenes.json" % (len(scenes), out))
    print("cevap dağılımı:", {k: v for k, v in count.items()})


if __name__ == "__main__":
    main()