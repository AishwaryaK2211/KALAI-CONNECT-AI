"""Restore tracked media (backend/media_seed/) into the uploads folder and database on startup.

backend/uploads/ is not in git, so imported images would otherwise exist only on the machine that imported them.
This makes every deployment self-sufficient and is idempotent:
  * copies a file only when it is missing from uploads/ (never overwrites);
  * generates folk-art thumbnails when missing;
  * inserts folk_art_images rows only when (dataset_name, source_filename) is not present (never updates/deletes);
  * attaches a catalogue photo to a product only when that photo is not attached yet AND the product has no image of
    its own (only seeded /uploads/demo/ placeholders) — an artisan's own uploads are never displaced.
"""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

from PIL import Image

SEED_DIR = Path(__file__).resolve().parents[2] / "media_seed"
THUMB_SIDE, THUMB_QUALITY = 420, 72
THUMB_METHOD = 4  # WebP effort: 4 is several times faster than 6 with near-identical size for thumbnails
log = logging.getLogger("kalai.media_seed")


def _copy_if_missing(src: Path, dest: Path) -> bool:
    if dest.exists() or not src.exists():
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return True


def sync_media_seed(db, uploads: Path | None = None) -> dict:
    from app.core.config import get_settings
    from app.models.models import Product, ProductImage
    from app.models.upgrade_models import FolkArtImage

    uploads = uploads or get_settings().upload_path
    stats = {"files_copied": 0, "thumbs_made": 0, "folk_rows_added": 0, "catalog_attached": 0}
    if not SEED_DIR.exists():
        return {"skipped": "no media_seed folder", **stats}

    # Seeded demo artwork (/uploads/demo/*.jpg) referenced by demo listings and passports.
    for src in sorted((SEED_DIR / "demo").glob("*.jpg")):
        stats["files_copied"] += _copy_if_missing(src, uploads / "demo" / src.name)

    folk_manifest = SEED_DIR / "folk_art_manifest.json"
    if folk_manifest.exists():
        entries = json.loads(folk_manifest.read_text(encoding="utf-8"))
        have = {(d, f) for d, f in db.query(FolkArtImage.dataset_name, FolkArtImage.source_filename).all()}
        for e in entries:
            img = uploads / e["image_url"].replace("/uploads/", "", 1)
            stats["files_copied"] += _copy_if_missing(SEED_DIR / e["seed_file"], img)
            thumb = uploads / e["thumb_url"].replace("/uploads/", "", 1)
            if not thumb.exists() and img.exists():
                try:
                    with Image.open(img) as im:
                        im = im.convert("RGB")
                        im.thumbnail((THUMB_SIDE, THUMB_SIDE), Image.LANCZOS)
                        thumb.parent.mkdir(parents=True, exist_ok=True)
                        im.save(thumb, "WEBP", quality=THUMB_QUALITY, method=THUMB_METHOD)
                    stats["thumbs_made"] += 1
                except Exception:  # one unreadable file must not stop the rest of the restore
                    log.warning("media_seed: could not make thumbnail for %s", img)
            if (e["dataset_name"], e["source_filename"]) not in have:
                db.add(FolkArtImage(**{k: e[k] for k in (
                    "dataset_name", "source_filename", "style_key", "style_name", "region", "image_url", "thumb_url",
                    "width", "height", "original_width", "original_height", "original_format", "in_manifest",
                    "perceptual_hash", "dataset_license", "source_note")}))
                stats["folk_rows_added"] += 1

    catalog_manifest = SEED_DIR / "catalog_manifest.json"
    if catalog_manifest.exists():
        for e in json.loads(catalog_manifest.read_text(encoding="utf-8")):
            stats["files_copied"] += _copy_if_missing(SEED_DIR / e["seed_file"], uploads / e["image_url"].replace("/uploads/", "", 1))
            product = db.query(Product).filter(Product.title_en == e["product_title"]).first()
            if not product:
                continue
            images = db.query(ProductImage).filter(ProductImage.product_id == product.id).all()
            if any(i.image_url == e["image_url"] for i in images):
                continue
            if any(not i.image_url.startswith("/uploads/demo/") for i in images):
                continue  # the artisan has their own photo: leave it alone
            for i in images:
                i.is_primary = False
            db.add(ProductImage(product_id=product.id, image_url=e["image_url"], caption=e.get("caption"), is_primary=True))
            stats["catalog_attached"] += 1

    db.commit()
    if any(stats.values()):
        log.info("media_seed restored: %s", stats)
    return stats


def restore_media_in_background() -> "threading.Thread":
    """Run sync_media_seed in a daemon thread so a first deployment never blocks the server from starting.
    Rows are inserted only after their files are in place, so pages never show missing images."""
    import threading

    def _run():
        from app.db.session import SessionLocal

        db = SessionLocal()
        try:
            sync_media_seed(db)
        except Exception:
            db.rollback()
            log.exception("media_seed restore failed")
        finally:
            db.close()

    t = threading.Thread(target=_run, name="kalai-media-seed", daemon=True)
    t.start()
    return t
