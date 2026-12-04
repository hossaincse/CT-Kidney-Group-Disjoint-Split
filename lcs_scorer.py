"""Leakage Contamination Score (LCS).

LCS(split) = fraction of test images whose reconstructed pseudo-scan group
also appears in the training set. LCS = 0 means no test image shares a
reconstructed group with training images; it does not verify patient-level
independence.

Usage:
    python lcs_scorer.py split.csv scan_groups.json
"""
import csv
import json
import sys


def load_groups(scan_groups_json):
    with open(scan_groups_json, encoding="utf-8") as f:
        return json.load(f)["image_id_to_group"]


def compute_lcs(train_ids, test_ids, id_to_group):
    train_groups = {id_to_group[i] for i in train_ids if i in id_to_group}
    test_g = [id_to_group[i] for i in test_ids if i in id_to_group]
    if not test_g:
        return float("nan")
    return sum(g in train_groups for g in test_g) / len(test_g)


if __name__ == "__main__":
    split_csv, groups_json = sys.argv[1], sys.argv[2]
    id_to_group = load_groups(groups_json)
    train_ids, test_ids = [], []
    with open(split_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["split"] == "train":
                train_ids.append(row["image_id"])
            elif row["split"] == "test":
                test_ids.append(row["image_id"])
    lcs = compute_lcs(train_ids, test_ids, id_to_group)
    print(f"train={len(train_ids)} test={len(test_ids)} LCS={100 * lcs:.2f}%")
