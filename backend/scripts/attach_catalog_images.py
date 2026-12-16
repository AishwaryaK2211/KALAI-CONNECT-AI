"""Attach visually verified photos from the supplied ZIPs to the existing catalogue products.

Usage (from the backend folder):  python -m scripts.attach_catalog_images "../LUCKY BLOGS WEBSITE.zip" "../kalai saree.zip"

Every mapping below was checked by looking at the photo and the product. Additive and idempotent: an image is added
once (keyed on its URL), becomes the product's primary image, and any earlier images are kept as secondary images
(never deleted). Products without a matching photo are left untouched.
"""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageOps

# (zip file name, member inside the zip) -> product title it depicts, caption
MAPPING = [
    ("LUCKY BLOGS WEBSITE.zip", "LUCKY BLOGS WEBSITE/handmade bag 1.jpg", "Kanchipuram Hand-Embroidered Organic Cotton Tote Bag",
     "Cream cotton tote with hand-embroidered florals"),
    ("LUCKY BLOGS WEBSITE.zip", "LUCKY BLOGS WEBSITE/handmade bag 3.jpg", "Madurai Sungudi & Chain-Stitch Cotton Market Bag",
     "Chain-stitch floral embroidery on cotton market bag"),
    ("LUCKY BLOGS WEBSITE.zip", "LUCKY BLOGS WEBSITE/handmade bag 4.jpg", "Handcrafted Embroidered Cotton Bag",
     "Hand-embroidered cotton bag with tassel trim"),
    ("kalai saree.zip", "kalai saree/4ef7f6cfb008bba08f85f7d48daf5169.jpg", "Kanchipuram Heritage Korvai Cotton-Silk Saree",
     "Korvai saree: contrasting woven border and pallu"),
    ("LUCKY BLOGS WEBSITE.zip", "LUCKY BLOGS WEBSITE/5.jpg", "Handcrafted Natural Dye Cotton Embroidered Bag from Kanchipuram",
     "Cream woven tote with hand-embroidered floral lattice panel"),
]
MAX_SIDE = 1600


def main(zip_paths: list[str]) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.core.config import get_settings
    from app.db.session import SessionLocal
    import app.db.base  # noqa: F401
    from app.models.models import Product, ProductImage

    zips = {Path(z).name: Path(z).resolve() for z in zip_paths}
    out_dir = get_settings().upload_path / "catalog"
    out_dir.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        for zname, member, title, caption in MAPPING:
            product = db.query(Product).filter(Product.title_en == title).first()
            if not product:
                print(f"skip: no product titled {title!r}")
                continue
            if zname not in zips:
                print(f"skip: {zname} not supplied")
                continue
            fname = f"product-{product.id}-" + Path(member).stem.replace(" ", "-")[:40] + ".webp"
            url = f"/uploads/catalog/{fname}"
            with zipfile.ZipFile(zips[zname]) as zf:
                im = ImageOps.exif_transpose(Image.open(io.BytesIO(zf.read(member)))).convert("RGB")
            if not (out_dir / fname).exists():
                im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
                im.save(out_dir / fname, "WEBP", quality=84, method=6)
            if db.query(ProductImage).filter(ProductImage.product_id == product.id, ProductImage.image_url == url).first():
                print(f"already attached: product {product.id} <- {member}")
                continue
            db.query(ProductImage).filter(ProductImage.product_id == product.id).update({ProductImage.is_primary: False})
            db.add(ProductImage(product_id=product.id, image_url=url, caption=caption, is_primary=True))
            print(f"attached: product {product.id} ({title}) <- {member} as {url}")
        db.commit()
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
