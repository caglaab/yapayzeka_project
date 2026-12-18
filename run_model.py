"""Sahneleri Gemini'ye sorar, ham cevapları results/raw.jsonl dosyasına yazar.

Ek paket gerekmez (sadece Python'un kendi kütüphaneleri). Python 3.8 ile çalışır.
Anahtar:   PowerShell'de:  $env:GEMINI_API_KEY="anahtarınız"
Kullanım:  python run_model.py --limit 5      # pilot (ilk 5 sahne)
           python run_model.py                # tüm sahneler
Model adı: --model ile değiştirilebilir; AI Studio'dan güncel adı kontrol et.
Kaldığı yerden devam eder (aynı sahne+koşul tekrar sorulmaz).
"""
import argparse
import base64
import json
import os
import time
import sys
import urllib.error
import urllib.request
from pathlib import Path

DIRS_EN = "north, northeast, east, southeast, south, southwest, west, northwest"
DIRS_TR = "kuzey, kuzeydoğu, doğu, güneydoğu, güney, güneybatı, batı, kuzeybatı"

PROMPTS = {
    "tr_text": ("Aşağıdaki uzamsal problemi çöz. Harita kuzey yukarıda olacak şekildedir.\n"
                "{q}\nCevabı yalnızca şu biçimde ver: 'Cevap: <yön>'. "
                "Yön şunlardan biri olmalı: " + DIRS_TR + ". "
                "Açıklama yazma, yalnızca bu tek satırı yaz."),
    "en_text": ("Solve the following spatial problem. North is up.\n"
                "{q}\nAnswer only in this format: 'Answer: <direction>'. "
                "The direction must be one of: " + DIRS_EN + ". "
                "Do not explain; write only that single line."),
    "image_tr": ("Görsel, kuzeyi yukarıda olan bir haritayı gösteriyor. "
                 "{q}\nCevabı yalnızca şu biçimde ver: 'Cevap: <yön>'. "
                 "Yön şunlardan biri olmalı: " + DIRS_TR + ". "
                 "Açıklama yazma, yalnızca bu tek satırı yaz."),
    "image": ("The image shows a map with north at the top. "
              "{q}\nAnswer only in this format: 'Answer: <direction>'. "
              "The direction must be one of: " + DIRS_EN + ". "
              "Do not explain; write only that single line."),
}
CONDITIONS = ["tr_text", "en_text", "image", "image_tr"]


def build(cond, scene):
    if cond == "tr_text":
        return PROMPTS[cond].format(q=scene["text_tr"]), None
    if cond == "en_text":
        return PROMPTS[cond].format(q=scene["text_en"]), None
    if cond == "image_tr":
        return PROMPTS[cond].format(q=scene["question_image_tr"]), scene["image"]
    return PROMPTS[cond].format(q=scene["question_image"]), scene["image"]


def ask(model, key, prompt, img_path):
    parts = []
    if img_path:
        data = base64.b64encode(Path(img_path).read_bytes()).decode("ascii")
        parts.append({"inline_data": {"mime_type": "image/png", "data": data}})
    parts.append({"text": prompt})
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"temperature": 0}}
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           + model + ":generateContent")
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=120) as r:
        resp = json.loads(r.read().decode("utf-8"))
    cands = resp.get("candidates") or []
    if not cands:
        fb = json.dumps(resp.get("promptFeedback", {}), ensure_ascii=False)[:200]
        return "", "NO_CANDIDATES " + fb, resp.get("usageMetadata")
    c = cands[0]
    parts_out = (c.get("content") or {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts_out if not p.get("thought"))
    return text, c.get("finishReason"), resp.get("usageMetadata")


MAX_TRIES = 3  # boş cevap veya teknik hata durumunda en fazla 3 deneme (tüm koşullar için aynı kural)


def is_good(r):
    return (not r.get("error")) and bool((r.get("response") or "").strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes", default="data/scenes.json")
    ap.add_argument("--out", default="results/raw.jsonl")
    ap.add_argument("--model", default=os.environ.get("MODEL", "gemini-2.5-flash"))
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--sleep", type=float, default=2.0, help="çağrılar arası bekleme (sn)")
    args = ap.parse_args()

    key = os.environ["GEMINI_API_KEY"]
    scenes = json.load(open(args.scenes, encoding="utf-8"))[: args.limit]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    failed_path = out.parent / "failed_attempts.jsonl"

    # Başlangıç: iyi kayıtları tut (her anahtar için sonuncusu), kötüleri
    # silmeden failed_attempts.jsonl dosyasına taşı. Hiçbir ham cevap kaybolmaz.
    good = {}
    if out.exists():
        bad = []
        for line in open(out, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if is_good(r):
                good[(r["id"], r["condition"])] = r
            else:
                bad.append(r)
        if bad:
            with open(failed_path, "a", encoding="utf-8") as fb:
                for r in bad:
                    fb.write(json.dumps(r, ensure_ascii=False) + "\n")
            print("%d hatalı/boş eski kayıt %s dosyasına taşındı, yeniden denenecek." % (len(bad), failed_path))
        with open(out, "w", encoding="utf-8") as f:
            for r in good.values():
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    done = set(good)

    with open(out, "a", encoding="utf-8") as f, open(failed_path, "a", encoding="utf-8") as ff:
        for s in scenes:
            for cond in CONDITIONS:
                if (s["id"], cond) in done:
                    continue
                prompt, img = build(cond, s)
                for attempt in range(1, MAX_TRIES + 1):
                    try:
                        text, finish, usage = ask(args.model, key, prompt, img)
                        err = None
                    except urllib.error.HTTPError as e:
                        body = e.read().decode("utf-8", "replace")
                        if e.code in (400, 401, 403, 404):
                            print("\nDURDU: HTTP", e.code)
                            print("Google'ın mesajı:", body[:800])
                            sys.exit(1)
                        text, finish, usage = "", None, None
                        err = "HTTP %s %s" % (e.code, body[:300])
                        time.sleep(10 * attempt)
                    except Exception as e:
                        text, finish, usage = "", None, None
                        err = str(e)
                        time.sleep(5 * attempt)
                    rec = {"id": s["id"], "condition": cond, "model": args.model,
                           "prompt": prompt, "response": text, "error": err,
                           "finish_reason": finish, "usage": usage, "attempt": attempt}
                    if is_good(rec) or attempt == MAX_TRIES:
                        break
                    ff.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    ff.flush()
                    time.sleep(args.sleep)
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                print(s["id"], cond, "->", text.strip()[:40] or
                      "BOŞ/HATA (finish=%s, hata=%s)" % (finish, err))
                time.sleep(args.sleep)


if __name__ == "__main__":
    main()