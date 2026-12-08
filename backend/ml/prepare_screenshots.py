"""OCR local screenshot folders and build ml/data/screenshots.csv.

Expected structure:
ml/data/screenshots/
  legitimate/<site_group>/*.png
  phishing/<site_group_or_campaign>/*.png

Install requirements-ocr.txt first. Files are processed locally and are not uploaded.
"""

from pathlib import Path

import pandas as pd

from app.modules.multiscan.extract.images import decode_image, read_qr, run_ocr

BASE = Path(__file__).parent / "data" / "screenshot_images"
OUT = Path(__file__).parent / "data" / "screenshots.csv"
LABELS = {"legitimate": 0, "phishing": 1}
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def main():
    records = []
    failures = []
    for class_name, label in LABELS.items():
        class_dir = BASE / class_name
        if not class_dir.is_dir():
            raise FileNotFoundError(
                f"Missing {class_dir}. Create legitimate/ and phishing/ screenshot folders."
            )
        candidates = [
            p
            for p in class_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in EXTENSIONS
        ]
        if not candidates:
            raise ValueError(f"No screenshot files found under {class_dir}")

        for image_path in candidates:
            try:
                arr = decode_image(image_path.read_bytes())
                text, confidence, _engine = run_ocr(arr)
                qr_values = read_qr(arr)
                combined = text.strip()
                if qr_values:
                    combined += "\nQR_CODE_TEXT: " + " ".join(qr_values)
                if not combined.strip():
                    failures.append((str(image_path), "OCR extracted no text"))
                    continue

                relative = image_path.relative_to(class_dir)
                site_group = (
                    relative.parts[0] if len(relative.parts) > 1 else image_path.stem
                )
                records.append(
                    {
                        "text": combined,
                        "label": label,
                        "site_group": site_group,
                        "source_file": str(relative).replace("\\", "/"),
                        "ocr_confidence": confidence,
                    }
                )
                print("Processed:", image_path.name)
            except Exception as exc:
                failures.append((str(image_path), str(exc)))
                print("Skipped:", image_path.name, "-", exc)

    if not records:
        raise RuntimeError("No usable screenshot OCR records were created.")

    df = pd.DataFrame(records).drop_duplicates(subset=["text", "label"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, encoding="utf-8")
    print(f"\nWrote {len(df)} unique OCR records to {OUT}")
    print("Class counts:", df["label"].value_counts().to_dict())
    if failures:
        print(f"Skipped {len(failures)} files; see output above.")
    print("Review labels and site_group values before training.")


if __name__ == "__main__":
    main()
