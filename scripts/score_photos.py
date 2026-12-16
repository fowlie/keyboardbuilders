#!/usr/bin/env python3
"""Score each photo candidate: the image model's chance it is a finished build.

CLIP turns an image into numbers; a small classifier trained on the owner's own photo
rulings (`train_photo_filter.py`, data/photo-filter.json) turns those into one score.
`intake_ask.py` leaves out images at or below its HIDE_AT. Measured 2026-12-16 on 360
rulings, repos held out: it tells a build from a render, bare PCB or diagram, but not
which board a build is, so it is only ever used to remove.

Writes data/photo-scores.json: {"filter": <id of the filter file>, "scores": {url: p}}.
Only images not scored yet are fetched; a retrained filter scores all again. An image
that fails to download stays unscored, which intake_ask shows.

Needs torch and open_clip, which the nightly's system python lacks: run it with the
interpreter that has them (KB_CLIP_PYTHON in intake_nightly.sh).
"""
import hashlib
import io
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
CANDIDATES = REPO / "data/photo-candidates.json"
FILTER = REPO / "data/photo-filter.json"
SCORES = REPO / "data/photo-scores.json"
MAX_BYTES = 25_000_000


def plan(urls, old, filter_id):
    """Scores still valid for these urls, and the urls left to score."""
    prior = old.get("scores", {}) if old.get("filter") == filter_id else {}
    kept = {u: prior[u] for u in urls if u in prior}
    return kept, [u for u in urls if u not in kept]


def probability(weights, bias, embedding):
    z = bias + sum(w * x for w, x in zip(weights, embedding))
    return 1 / (1 + math.exp(-z))


def load_model(arch, pretrained):
    import open_clip
    import torch
    torch.set_num_threads(1)
    model, _, preprocess = open_clip.create_model_and_transforms(arch, pretrained=pretrained)
    model.eval()
    return model, preprocess


def embed(model, preprocess, url):
    """Unit-length CLIP embedding of the image at url, or None if it cannot be read."""
    import requests
    import torch
    from PIL import Image
    try:
        r = requests.get(url, timeout=30, stream=True,
                         headers={"User-Agent": "keyboardbuilders-photo-filter"})
        r.raise_for_status()
        data = r.raw.read(MAX_BYTES + 1, decode_content=True)
        if len(data) > MAX_BYTES:
            return None
        image = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception as e:  # noqa: BLE001 -- any unreadable image is just unscored
        print(f"unscored {url}: {e}", file=sys.stderr)
        return None
    with torch.no_grad():
        v = model.encode_image(preprocess(image).unsqueeze(0))[0]
    return (v / v.norm()).tolist()


def main():
    filt = json.loads(FILTER.read_text())
    filter_id = hashlib.sha1(FILTER.read_bytes()).hexdigest()[:12]
    candidates = json.loads(CANDIDATES.read_text())
    urls = sorted({i["url"] for c in candidates.values() for i in c["images"]})
    old = json.loads(SCORES.read_text()) if SCORES.exists() else {}
    scores, todo = plan(urls, old, filter_id)
    if todo:
        model, preprocess = load_model(filt["model"], filt["pretrained"])
        for url in todo:
            v = embed(model, preprocess, url)
            if v is not None:
                scores[url] = round(probability(filt["weights"], filt["bias"], v), 4)
    SCORES.write_text(json.dumps({"filter": filter_id, "scores": dict(sorted(scores.items()))},
                                 indent=1) + "\n")
    print(f"photo scores: {len(scores)} of {len(urls)} images, {len(todo)} new this run")


if __name__ == "__main__":
    main()
