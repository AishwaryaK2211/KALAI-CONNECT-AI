"""Public, read-only Craft Library: the imported folk-painting reference dataset."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.upgrade_models import FolkArtImage

router = APIRouter(prefix="/api/craft-library", tags=["Craft Library"])


@router.get("/folk-art/styles")
def folk_art_styles(db: Session = Depends(get_db)):
    rows = (db.query(FolkArtImage.style_key, FolkArtImage.style_name, FolkArtImage.region, func.count(FolkArtImage.id),
                     func.min(FolkArtImage.id))
            .group_by(FolkArtImage.style_key, FolkArtImage.style_name, FolkArtImage.region).order_by(FolkArtImage.style_name).all())
    covers = {i.id: i.thumb_url for i in db.query(FolkArtImage).filter(FolkArtImage.id.in_([r[4] for r in rows])).all()}
    meta = db.query(FolkArtImage.dataset_name, FolkArtImage.dataset_license, FolkArtImage.source_note).first()
    return {
        "styles": [{"key": k, "name": n, "region": reg, "count": c, "cover_thumb_url": covers.get(first)} for k, n, reg, c, first in rows],
        "total": sum(r[3] for r in rows),
        "dataset": {"name": meta[0], "license": meta[1], "source_note": meta[2]} if meta else None,
    }


@router.get("/folk-art")
def folk_art_images(style: str | None = None, offset: int = Query(0, ge=0), limit: int = Query(24, ge=1, le=96),
                    db: Session = Depends(get_db)):
    q = db.query(FolkArtImage)
    if style:
        q = q.filter(FolkArtImage.style_key == style)
    total = q.count()
    if style and total == 0:
        raise HTTPException(status_code=404, detail="Unknown style.")
    items = q.order_by(FolkArtImage.style_key, FolkArtImage.id).offset(offset).limit(limit).all()
    return {"total": total, "offset": offset, "items": [
        {"id": i.id, "style_key": i.style_key, "style_name": i.style_name, "region": i.region, "image_url": i.image_url,
         "thumb_url": i.thumb_url, "width": i.width, "height": i.height} for i in items]}
