# Leakage-Controlled Split, Pseudo-Scan Groups and LCS Scorer for the CT-KIDNEY Dataset

This repository provides the evaluation resources used in the paper:

> **A Leakage-Aware Multi-Task Learning Framework for Kidney Imaging Analytics**
> Submitted to *Healthcare Analytics* (manuscript HEALTH-D-26-00568).

It contains the reconstructed pseudo-scan assignments, the dataset partition and the Leakage Contamination Score (LCS) scorer, so that other studies can evaluate models on the same partition and audit their own splits. The model and training code are not included.

## Dataset

The images are **not** included in this repository. Download the CT-KIDNEY dataset from its original source:

- Dataset: [CT KIDNEY DATASET: Normal-Cyst-Tumor and Stone (Kaggle)](https://www.kaggle.com/datasets/nazmul0087/ct-kidney-dataset-normal-cyst-tumor-and-stone)
- Original publication: Islam, M. N. et al. Vision transformer and explainable transfer learning models for auto detection of kidney cyst, stone and tumor from CT-radiography. *Scientific Reports* 12, 11440 (2022). https://doi.org/10.1038/s41598-022-15634-4

The release contains 12,446 two-dimensional CT images in four classes: Normal (5,077), Cyst (3,709), Tumor (2,283) and Stone (1,377). It provides no patient, study or series identifiers.

## Files

| File | Content |
|---|---|
| `split.csv` | One row for each of the 12,446 images: label, pseudo-scan group and partition. |
| `scan_groups.json` | Pseudo-scan group of each of the 11,929 deduplicated images, with the construction settings. |
| `lcs_scorer.py` | Computes the Leakage Contamination Score for any train/test split. Python standard library only. |

### `split.csv` columns

| Column | Description |
|---|---|
| `image_id` | Image path relative to the class folders of the CT-KIDNEY release, e.g. `Cyst/Cyst- (1).jpg`. |
| `label` | Diagnostic class: `Cyst`, `Normal`, `Stone` or `Tumor`. |
| `pseudo_scan_group` | Reconstructed pseudo-scan group ID (integer). |
| `split` | `train`, `val`, `test` or `excluded_exact_duplicate`. |
| `retained` | `1` if the image was used; `0` if it was removed as a byte-identical duplicate. |
| `duplicate_of` | For removed duplicates, the retained image with the same SHA-256 hash; empty otherwise. |

### Partition summary

| Split | Cyst | Normal | Stone | Tumor | Total |
|---|---:|---:|---:|---:|---:|
| train | 2,416 | 3,379 | 1,019 | 1,649 | 8,463 |
| val | 469 | 1,014 | 158 | 242 | 1,883 |
| test | 399 | 609 | 183 | 392 | 1,583 |
| excluded (exact duplicates) | | | | | 517 |

The 11,929 retained images form 1,433 pseudo-scan groups. No group appears in more than one partition.

## How the pseudo-scan groups were built

The dataset has no patient or scan identifiers, so acquisition identity was approximated from image content:

1. **Exact duplicates:** SHA-256 hashing removed 517 byte-identical images, leaving 11,929 unique images.
2. **Perceptual hashing:** a 64-bit perceptual hash (pHash) was computed for each image.
3. **Linking:** images were sorted by pHash, and each image was compared with the next 40 entries. Same-class pairs with Hamming distance of 4 or less were linked.
4. **Grouping:** linked images were merged with union-find. Each connected component is one pseudo-scan.
5. **Partitioning:** pseudo-scans were divided into training, validation and test sets with `StratifiedGroupKFold` (seed 42), so that no pseudo-scan crosses a partition boundary.

## Leakage Contamination Score (LCS)

LCS is the fraction of test images whose pseudo-scan group also occurs in the training set:

```
LCS = |{ test images whose group appears in train }| / |test images|
```

Run the scorer on the provided split:

```bash
python lcs_scorer.py split.csv scan_groups.json
```

Expected output:

```
train=8463 test=1583 LCS=0.00%
```

To audit your own split, call `compute_lcs(train_ids, test_ids, id_to_group)` from `lcs_scorer.py` with lists of `image_id` values and the mapping returned by `load_groups("scan_groups.json")`. In the paper, a random image-level split of the same data gives an LCS of 97.68%.

## Limitations

- Pseudo-scans are reconstructed from pixel content and approximate acquisition identity. They are not verified patient or scan identifiers.
- LCS = 0 confirms that the reconstructed groups are separated. It does not establish patient-level independence.
- The groups are class-aware. A label-independent grouping of the same split gives an LCS of 3.41% (see the paper).

## Citation

If you use these resources, please cite the paper above (full reference to be added on publication) and the original dataset publication by Islam et al. (2022).

## License

See `LICENSE`.
