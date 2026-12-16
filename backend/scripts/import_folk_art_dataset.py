"""Import the Indian folk-painting dataset ZIP into the folk_art_images table.

Usage (from the backend folder):
    python -m scripts.import_folk_art_dataset "../archive (1).zip"            # import
    python -m scripts.import_folk_art_dataset "../archive (1).zip" --dry-run  # validate only, write nothing

Safe to run repeatedly: rows are keyed on (dataset_name, source_filename) and existing rows are never modified
or deleted. Images are read straight from the ZIP, validated, cleaned and written as optimised WebP under
uploads/dataset/folk-art/<style>/. A JSON report is written next to the images.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

DATASET_NAME = "Indian Folk Paintings (Anjali Goel, 2024)"
DATASET_LICENSE = "MIT License (dataset compilation) — Copyright (c) 2024 Anjali Goel"
SOURCE_NOTE = ("Images were collected by the dataset author through web image search (see the dataset's pageInfo.txt). "
               "The MIT license covers the dataset compilation; copyright in each artwork/photo remains with its owner. "
               "Shown on KALAI as a style reference only — not a KALAI artisan's product.")

# Folder in the ZIP -> (style_key used in classes.csv, display name, region of origin)
STYLES = {
    "gond painting": ("gond", "Gond Painting", "Madhya Pradesh"),
    "kalighat painting": ("kalighat", "Kalighat Painting", "Kolkata, West Bengal"),
    "kangra painting": ("kangra", "Kangra Miniature Painting", "Himachal Pradesh"),
    "kerala mural": ("kerala", "Kerala Mural", "Kerala"),
    "madhubani painting": ("madhubani", "Madhubani Painting", "Mithila, Bihar"),
    "mandana art drawing": ("mandana", "Mandana Art", "Rajasthan & Madhya Pradesh"),
    "pichwai painting": ("pichwai", "Pichwai Painting", "Nathdwara, Rajasthan"),
    "warli painting": ("warli", "Warli Painting", "Maharashtra"),
}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".ppm", ".jpg_large"}
MAX_SIDE, THUMB_SIDE, MIN_SIDE = 1280, 420, 120
DUP_DISTANCE = 3  # max differing bits (of 64) in the difference-hash to treat two images as the same picture


def _dhash(im: Image.Image) -> int:
    g = im.convert("L").resize((9, 8), Image.LANCZOS)
    px = list(g.getdata())
    return sum(1 << i for i in range(64) if px[(i // 8) * 9 + i % 8] > px[(i // 8) * 9 + i % 8 + 1])


def _process(args: tuple) -> dict:
    """Validate + optimise one image (runs in a worker process)."""
    zip_path, member, style_folder, out_root, dry_run = args
    name = member.split("/")[-1]
    try:
        with zipfile.ZipFile(zip_path) as zf:
            raw = zf.read(member)
        im = Image.open(io.BytesIO(raw))
        im.load()
        fmt = (im.format or "").lower()
        im = ImageOps.exif_transpose(im)
        if getattr(im, "n_frames", 1) > 1:
            im.seek(0)
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            bg = Image.new("RGB", im.size, (252, 249, 242))  # KALAI ivory instead of black for transparent areas
            rgba = im.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
    except Exception as e:  # corrupt / unreadable
        return {"member": member, "name": name, "error": f"unreadable: {type(e).__name__}: {e}"}

    ow, oh = im.size
    res = {"member": member, "name": name, "style_folder": style_folder, "orig_w": ow, "orig_h": oh, "format": fmt,
           "hash": _dhash(im), "aspect": ow / oh}
    if min(ow, oh) < MIN_SIDE:
        res["error"] = f"too small to be useful ({ow}x{oh})"
        return res
    stem = Path(name).stem.replace(" ", "_")
    rel_dir = Path("dataset") / "folk-art" / STYLES[style_folder][0]
    full = im.copy()
    full.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    thumb = im.copy()
    thumb.thumbnail((THUMB_SIDE, THUMB_SIDE), Image.LANCZOS)
    res.update(w=full.width, h=full.height,
               image_rel=(rel_dir / f"{stem}.webp").as_posix(), thumb_rel=(rel_dir / "thumbs" / f"{stem}.webp").as_posix())
    if not dry_run:
        out = Path(out_root)
        (out / rel_dir / "thumbs").mkdir(parents=True, exist_ok=True)
        full.save(out / res["image_rel"], "WEBP", quality=80, method=6)
        thumb.save(out / res["thumb_rel"], "WEBP", quality=72, method=6)
        res["bytes"] = (out / res["image_rel"]).stat().st_size + (out / res["thumb_rel"]).stat().st_size
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("zip_path")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    zip_path = str(Path(a.zip_path).resolve())

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.core.config import get_settings
    from app.db.session import SessionLocal
    import app.db.base  # noqa: F401
    from app.models.upgrade_models import FolkArtImage

    settings = get_settings()
    upload_root = settings.upload_path

    with zipfile.ZipFile(zip_path) as zf:
        names = [i.filename for i in zf.infolist() if not i.is_dir()]
        manifest = {r["image"]: r for r in csv.DictReader(io.StringIO(zf.read("classes.csv").decode("utf-8")))}

    report: dict = {"dataset": DATASET_NAME, "zip": Path(zip_path).name, "manifest_rows": len(manifest),
                    "unknown_folders": [], "missing_files_for_manifest_rows": [], "not_in_manifest": [],
                    "class_mismatch": [], "dimension_mismatch": [], "rejected": [], "duplicates": [],
                    "already_imported": 0, "imported": 0, "bytes_written": 0, "per_style": {}}
    jobs = []
    present = set()
    for m in names:
        parts = m.split("/")
        if len(parts) != 2 or Path(m).suffix.lower() not in IMAGE_EXT:
            continue
        folder, fname = parts
        if folder not in STYLES:
            report["unknown_folders"].append(m)
            continue
        present.add(fname)
        jobs.append((zip_path, m, folder, str(upload_root), a.dry_run))
    report["missing_files_for_manifest_rows"] = sorted(set(manifest) - present)

    db = SessionLocal()
    try:
        done = {r[0] for r in db.query(FolkArtImage.source_filename).filter(FolkArtImage.dataset_name == DATASET_NAME).all()}
        seen_hashes: list[tuple[int, float, str]] = [
            (int(h, 16), 0.0, f) for f, h in db.query(FolkArtImage.source_filename, FolkArtImage.perceptual_hash)
            .filter(FolkArtImage.dataset_name == DATASET_NAME).all() if h]
        todo = [j for j in jobs if j[1].split("/")[-1] not in done]
        report["already_imported"] = len(jobs) - len(todo)

        with ProcessPoolExecutor() as pool:
            results = list(pool.map(_process, sorted(todo, key=lambda j: j[1]), chunksize=8))

        for r in results:
            name = r["name"]
            if r.get("error"):
                report["rejected"].append({"file": r["member"], "reason": r["error"]})
                continue
            style_key, style_name, region = STYLES[r["style_folder"]]
            row = manifest.get(name)
            if row is None:
                report["not_in_manifest"].append(r["member"])
            else:
                if row["class"] != style_key:
                    report["class_mismatch"].append({"file": name, "csv_class": row["class"], "folder": style_key})
                if (int(row["width"]), int(row["height"])) != (r["orig_w"], r["orig_h"]):
                    report["dimension_mismatch"].append({"file": name, "csv": [int(row["width"]), int(row["height"])],
                                                         "actual": [r["orig_w"], r["orig_h"]]})
            dup = next((f for h, asp, f in seen_hashes if bin(h ^ r["hash"]).count("1") <= DUP_DISTANCE
                        and (asp == 0.0 or abs(asp - r["aspect"]) / r["aspect"] < 0.03)), None)
            if dup:
                report["duplicates"].append({"file": r["member"], "same_picture_as": dup})
                if not a.dry_run:  # remove the files written for the skipped duplicate
                    for k in ("image_rel", "thumb_rel"):
                        (upload_root / r[k]).unlink(missing_ok=True)
                continue
            seen_hashes.append((r["hash"], r["aspect"], name))
            report["per_style"][style_key] = report["per_style"].get(style_key, 0) + 1
            if a.dry_run:
                continue
            db.add(FolkArtImage(
                dataset_name=DATASET_NAME, source_filename=name, style_key=style_key, style_name=style_name, region=region,
                image_url=f"/uploads/{r['image_rel']}", thumb_url=f"/uploads/{r['thumb_rel']}", width=r["w"], height=r["h"],
                original_width=r["orig_w"], original_height=r["orig_h"], original_format=r["format"],
                in_manifest=row is not None, perceptual_hash=f"{r['hash']:016x}", dataset_license=DATASET_LICENSE,
                source_note=SOURCE_NOTE))
            report["imported"] += 1
            report["bytes_written"] += r.get("bytes", 0)
        if not a.dry_run:
            db.commit()
    finally:
        db.close()

    report["dry_run"] = a.dry_run
    if not a.dry_run:
        out = upload_root / "dataset" / "folk-art" / "import_report.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {k: (len(v) if isinstance(v, list) else v) for k, v in report.items()}
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
