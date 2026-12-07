"""Build the label-independent pseudo-scan grouping for CT-KIDNEY and score the released split.

Run on Kaggle (or any machine with the CT-KIDNEY images):

    python build_label_independent_groups.py <dataset_root> split.csv scan_groups.json

<dataset_root> is the folder that contains Cyst/, Normal/, Stone/ and Tumor/.

The script
  1. rebuilds the class-aware groups exactly as in the paper and checks that they
     match scan_groups.json (1,433 groups); it stops if they do not;
  2. rebuilds the groups without the same-class condition (label-independent graph);
  3. writes scan_groups_label_independent.json in the same format as scan_groups.json;
  4. prints the LCS of the released split under both groupings
     (expected: 0.00% class-aware, 3.41% label-independent).

Requires numpy, scipy and pillow.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.fftpack import dct

WINDOW = 40
HAMMING = 4


def phash(path):
    with Image.open(path) as image:
        image = image.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
        pixels = np.asarray(image, dtype=np.float64)
    low = dct(dct(pixels, axis=0), axis=1)[:8, :8]
    bits = (low > np.median(low)).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def build_groups(values, labels, class_aware):
    n = len(values)
    order = np.argsort(np.asarray(values, dtype=np.uint64))
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for pos in range(n):
        i = int(order[pos])
        for jpos in range(pos + 1, min(pos + WINDOW + 1, n)):
            j = int(order[jpos])
            if class_aware and labels[i] != labels[j]:
                continue
            if (values[i] ^ values[j]).bit_count() <= HAMMING:
                a, b = find(i), find(j)
                if a != b:
                    parent[max(a, b)] = min(a, b)
    roots = [find(i) for i in range(n)]
    mapping = {r: k for k, r in enumerate(sorted(set(roots)))}
    return [mapping[r] for r in roots]


def lcs(rows, id_to_group):
    train = {id_to_group[r["image_id"]] for r in rows if r["split"] == "train"}
    test = [id_to_group[r["image_id"]] for r in rows if r["split"] == "test"]
    return sum(g in train for g in test) / len(test)


def main():
    root, split_csv, groups_json = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    with open(split_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    kept = [r for r in rows if r["retained"] == "1"]
    print(f"retained images: {len(kept)} (expected 11929)")

    ids = [r["image_id"] for r in kept]
    labels = [r["label"] for r in kept]
    values = []
    for k, image_id in enumerate(ids):
        values.append(phash(root / image_id))
        if (k + 1) % 2000 == 0:
            print(f"  hashed {k + 1}/{len(ids)}")

    # 1. reproduce the released class-aware groups
    released = json.load(open(groups_json, encoding="utf-8"))["image_id_to_group"]
    aware = build_groups(values, labels, class_aware=True)
    same = all(released[i] == g for i, g in zip(ids, aware))
    print(f"class-aware groups: {len(set(aware))} (expected 1433), identical to scan_groups.json: {same}")
    if not same or len(set(aware)) != 1433:
        sys.exit("Class-aware reconstruction does not match the release; check the image folder. Nothing written.")

    # 2. label-independent groups
    free = build_groups(values, labels, class_aware=False)
    id_to_free = dict(zip(ids, free))

    print(f"LCS class-aware:       {100 * lcs(rows, released):.2f}%")
    print(f"LCS label-independent: {100 * lcs(rows, id_to_free):.2f}% (paper: 3.41%)")

    out = {
        "description": "Image ID (relative path in the CT-KIDNEY release) to label-independent pseudo-scan group, "
                       "for the 11,929 SHA-256-deduplicated images. Same construction as scan_groups.json "
                       "without the same-class condition.",
        "construction": {
            "deduplication": "SHA-256",
            "hash": "64-bit perceptual hash",
            "sorted_window": WINDOW,
            "hamming_threshold": HAMMING,
            "class_aware": False,
            "linking": "union-find",
        },
        "n_images": len(ids),
        "n_groups": len(set(free)),
        "image_id_to_group": id_to_free,
    }
    with open("scan_groups_label_independent.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"wrote scan_groups_label_independent.json ({len(set(free))} groups)")


if __name__ == "__main__":
    main()
