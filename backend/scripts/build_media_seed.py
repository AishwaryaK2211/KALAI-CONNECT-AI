"""Build backend/media_seed/ — the tracked, deployable copy of imported media — from the local database.

Usage (from the backend folder, after the import scripts have run):
    python -m scripts.build_media_seed "../archive (1).zip"

Writes:
    media_seed/folk_art/<style>/<name>.webp   re-encoded from the ORIGINAL ZIP images (max 1024 px, WebP q76)
    media_seed/folk_art_manifest.json         one entry per folk_art_images row (metadata, licence, source note)
    media_seed/catalog/<file>.webp            verified product photos (copied from uploads/catalog)
    media_seed/catalog_manifest.json          product title -> photo + caption

Thumbnails are not stored; the server generates them. On startup app.services.media_seed copies anything missing
into uploads/ and inserts missing rows, so a fresh deployment gets every image without the ZIPs or this machine.
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageOps

SEED_SIDE, SEED_QUALITY = 1024, 76


def main(argv: list[str]) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.core.config import get_settings
    from app.db.session import SessionLocal
    import app.db.base  # noqa: F401
    from app.models.models import Product, ProductImage
    from app.models.upgrade_models import FolkArtImage
    from app.services.media_seed import SEED_DIR
    from scripts.import_folk_art_dataset import STYLES

    zip_path = Path(argv[0]).resolve()
    folder_for = {key: folder for folder, (key, _, _) in STYLES.items()}
    uploads = get_settings().upload_path
    db = SessionLocal()
    try:
        rows = db.query(FolkArtImage).order_by(FolkArtImage.id).all()
        folk = []
        with zipfile.ZipFile(zip_path) as zf:
            for r in rows:
                rel = r.image_url.replace("/uploads/", "", 1)  # dataset/folk-art/<style>/<stem>.webp
                out = SEED_DIR / "folk_art" / r.style_key / Path(rel).name
                out.parent.mkdir(parents=True, exist_ok=True)
                im = Image.open(io.BytesIO(zf.read(f"{folder_for[r.style_key]}/{r.source_filename}")))
                im.load()
                im = ImageOps.exif_transpose(im)
                if getattr(im, "n_frames", 1) > 1:
                    im.seek(0)
                if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                    bg = Image.new("RGB", im.size, (252, 249, 242))
                    rgba = im.convert("RGBA")
                    bg.paste(rgba, mask=rgba.split()[-1])
                    im = bg
                else:
                    im = im.convert("RGB")
                im.thumbnail((SEED_SIDE, SEED_SIDE), Image.LANCZOS)
                im.save(out, "WEBP", quality=SEED_QUALITY, method=6)
                folk.append({
                    "dataset_name": r.dataset_name, "source_filename": r.source_filename, "style_key": r.style_key,
                    "style_name": r.style_name, "region": r.region, "image_url": r.image_url, "thumb_url": r.thumb_url,
                    "seed_file": out.relative_to(SEED_DIR).as_posix(), "width": im.width, "height": im.height,
                    "original_width": r.original_width, "original_height": r.original_height,
                    "original_format": r.original_format, "in_manifest": r.in_manifest, "perceptual_hash": r.perceptual_hash,
                    "dataset_license": r.dataset_license, "source_note": r.source_note,
                })
        (SEED_DIR / "folk_art_manifest.json").write_text(json.dumps(folk, indent=1, ensure_ascii=False), encoding="utf-8")

        catalog = []
        (SEED_DIR / "catalog").mkdir(parents=True, exist_ok=True)
        for img in db.query(ProductImage).filter(ProductImage.image_url.like("/uploads/catalog/%")).order_by(ProductImage.id).all():
            product = db.get(Product, img.product_id)
            src = uploads / img.image_url.replace("/uploads/", "", 1)
            (SEED_DIR / "catalog" / src.name).write_bytes(src.read_bytes())
            catalog.append({"product_title": product.title_en, "image_url": img.image_url,
                            "seed_file": f"catalog/{src.name}", "caption": img.caption})
        (SEED_DIR / "catalog_manifest.json").write_text(json.dumps(catalog, indent=1, ensure_ascii=False), encoding="utf-8")
    finally:
        db.close()
    size = sum(p.stat().st_size for p in SEED_DIR.rglob("*") if p.is_file())
    print(f"media_seed: {len(folk)} folk-art images, {len(catalog)} catalogue photos, {size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
