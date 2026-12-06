
# CYBERQUENCE AI local ML datasets

All ML training happens on your Windows PC. Dataset files and trained models are not uploaded by these scripts.

## 1. Messages

Preferred file: `messages.csv`

Required columns:
- `text`: message/email text
- `label`: 0 = legitimate, 1 = phishing/scam
- `campaign`: campaign/source grouping identifier (recommended and used for grouped holdout)

Dataset resource: **UCI SMS Spam Collection** — https://archive.ics.uci.edu/dataset/228/sms. It contains 5,574 SMS messages labelled ham/spam. It is useful for a first spam-text baseline, but spam is not synonymous with phishing; document this limitation and add a separately verified phishing-message corpus before claiming phishing-specific detection.

If `messages.csv` is absent, `train.py` falls back to `synthetic_messages.csv`. That bundled file is generated from templates and is for a pipeline smoke test only. Its metrics are not real-world accuracy.

## 2. URLs

Create `urls.csv` with columns:
- `url`
- `label` (0 = legitimate, 1 = phishing)
- `domain_group` (recommended: registrable domain or campaign group)

Example schema (not training data):
`url,label,domain_group`

Recommended starting sources (download and inspect the current terms before use):

- **PhishTank**: https://phishtank.org/developer_info.php — source for reported phishing URLs. Use entries whose verification/status fields meet your research label policy; retain the feed date and source metadata.
- **Tranco**: https://tranco-list.eu/ — ranked popular-domain list that can provide candidate benign domains. A domain's popularity is not proof that every URL or page on it is safe; manually define the URL-generation/label policy and avoid labelling every possible path as benign.
- **UCI Phishing Websites**: https://archive.ics.uci.edu/dataset/327/phishing+websites — 11,055 rows with 30 precomputed website features. This is useful for a separate feature-based experiment, but it is **not** a raw-URL dataset and cannot be placed directly into this character-level `url` column.

Check the licence, data format, collection date and label meaning before combining sources. Keep source provenance in your research notes and do not assume one source alone represents all phishing campaigns.

Do not visit or resolve URLs for this project. The training code reads URL strings only.

## 3. Screenshot OCR dataset

Put image files in this structure:
```
screenshot_images/
  legitimate/
    bank-a/
      page-01.png
  phishing/
    campaign-b/
      page-01.png
```
The first directory below `legitimate` / `phishing` is the `site_group`. Use the same group for screenshots from the same underlying site/campaign so grouped test splitting can keep them together.

Install `requirements-ocr.txt`, then run `python -m ml.prepare_screenshots`. It creates `screenshots.csv` containing OCR text, label, site_group, source filename and OCR confidence.

This screenshot classifier learns from OCR text only. It is not a full computer-vision model.

## Dataset quality and evaluation

- Keep original source, date collected, licence and label rationale in your research notes.
- Remove exact duplicates and review near-duplicates.
- Do not put screenshots from one website/campaign in both train and test sets.
- Aim for hundreds or thousands of varied examples per class for research; the trainer's 10-row minimum is only a smoke-test guard.
- The output metrics are a held-out estimate for the supplied dataset, not a claim about all real-world phishing.
- Check precision, recall, F1, ROC-AUC, false positives and false negatives.
