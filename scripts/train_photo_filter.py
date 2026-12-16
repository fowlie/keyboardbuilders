#!/usr/bin/env python3
"""Train the image model's build/not-a-build classifier on the owner's photo rulings.

yes  the image picked for a design (data/photo-decisions.json)
no   the images shown for a design ruled "none", while the decline's fingerprint still
     matches the candidates (the images the owner actually saw), minus any image that
     is another design's pick, which is a sibling's real build
Unpicked images of picked designs are left out: they may be good builds too.

Prints how it does with whole repos held out, then writes data/photo-filter.json for
score_photos.py. Run by hand, with torch, open_clip and scikit-learn:

    train_photo_filter.py --cache <dir for downloaded embeddings>
"""
import argparse
import hashlib
import json
import pathlib
import sys
import tomllib
import warnings

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import score_photos  # noqa: E402

REPO = score_photos.REPO
ARCH, PRETRAINED = "ViT-B-32", "laion2b_s34b_b79k"


def labelled():
    cand = json.loads((REPO / "data/photo-candidates.json").read_text())
    dec = json.loads((REPO / "data/photo-decisions.json").read_text())
    declines = tomllib.loads((REPO / "seed/photo-declines.toml").read_text())["entry"]
    fp = lambda urls: hashlib.sha1("\n".join(urls).encode()).hexdigest()[:12]  # noqa: E731
    picked = {d["url"] for d in dec.values()}
    rows = [(s, d["url"], 1) for s, d in dec.items()]
    for e in declines:
        imgs = cand.get(e["slug"], {}).get("images", [])
        if e["verdict"] == "none" and imgs and fp([i["url"] for i in imgs]) == e["images"]:
            rows += [(e["slug"], i["url"], 0) for i in imgs[:12] if i["url"] not in picked]
    repo = lambda s: cand.get(s, {}).get("repo", s).lower()  # noqa: E731
    return [(repo(s), u, y) for s, u, y in rows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=pathlib.Path, required=True)
    args = ap.parse_args()
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    warnings.filterwarnings("ignore", category=FutureWarning)

    args.cache.mkdir(parents=True, exist_ok=True)
    model = None
    x, y, groups = [], [], []
    for repo, url, label in labelled():
        f = args.cache / (hashlib.sha1(url.encode()).hexdigest() + ".json")
        if not f.exists():
            if model is None:
                model = score_photos.load_model(ARCH, PRETRAINED)
            f.write_text(json.dumps(score_photos.embed(*model, url)))
        v = json.loads(f.read_text())
        if v is not None:
            x.append(v); y.append(label); groups.append(repo)
    x, y = np.array(x), np.array(y)
    fit = lambda a, b: LogisticRegression(C=2.0, max_iter=2000, class_weight="balanced").fit(a, b)  # noqa: E731

    p = np.zeros(len(y))
    for tr, te in GroupKFold(n_splits=10).split(x, y, groups):
        p[te] = fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
    print(f"{int(y.sum())} picked, {int((1 - y).sum())} rejected; repos held out")
    for cut in (0.1, 0.2, 0.3):
        hide = p <= cut
        print(f"  hide <= {cut}: {int((hide & (y == 0)).sum())} rejected hidden, "
              f"{int((hide & (y == 1)).sum())} picked hidden")

    clf = fit(x, y)
    (REPO / "data/photo-filter.json").write_text(json.dumps({
        "model": ARCH, "pretrained": PRETRAINED, "trained_on": len(y),
        "bias": round(float(clf.intercept_[0]), 6),
        "weights": [round(float(w), 6) for w in clf.coef_[0]]}) + "\n")


if __name__ == "__main__":
    main()
