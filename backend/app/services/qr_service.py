"""QR code generation (SVG via ReportLab) and SHA-256 tamper-evident digest."""

import hashlib
import json
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing

from app.core.config import get_settings

settings = get_settings()


def compute_tamper_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def generate_qr_svg(target_url: str, filename: str) -> str:
    """Generate a crisp heritage-toned QR code SVG and return its relative URL path."""
    qr_dir = settings.upload_path / "qr"
    qr_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(ch for ch in filename if ch.isalnum() or ch in ("-", "_")) + ".svg"
    out_path = qr_dir / safe_name

    widget = qr.QrCodeWidget(target_url)
    bounds = widget.getBounds()
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    size = 180
    drawing = Drawing(size, size, transform=[size / width, 0, 0, size / height, 0, 0])
    drawing.add(widget)
    svg_str = renderSVG.drawToString(drawing)
    # Tint QR modules in Deep Espresso (#35241D) for visual harmony
    svg_str = svg_str.replace("#000000", "#35241D").replace('fill="black"', 'fill="#35241D"')
    out_path.write_text(svg_str, encoding="utf-8")
    return f"/uploads/qr/{safe_name}"


def public_url(path: str) -> str:
    """Absolute public URL for a page path, from PUBLIC_BASE_URL (never hardcoded)."""
    return f"{settings.PUBLIC_BASE_URL.rstrip('/')}/{path.lstrip('/')}"


def _qr_file_stem(qr_svg_path: str | None, fallback: str) -> str:
    if qr_svg_path:
        return Path(qr_svg_path).stem  # keep the existing file path so stored references stay valid
    return fallback


def sync_qr_codes(db, force: bool = False) -> dict:
    """Re-render every stored QR code so it encodes the CURRENT PUBLIC_BASE_URL.

    QR images used to be drawn once with the base URL baked in, so codes created while PUBLIC_BASE_URL was
    localhost kept pointing at localhost forever. This rewrites each SVG at its existing path (no DB path changes,
    page URLs /passport/{code}, /trust/{id}, /heritage/{code} unchanged), so printed codes keep the same route and
    simply resolve on whatever domain is configured. Skipped when the base URL has not changed since the last sync.
    """
    from app.models.models import CraftPassport, HeritagePublication
    from app.models.upgrade_models import TrustPassport

    base = settings.PUBLIC_BASE_URL.rstrip("/")
    marker = settings.upload_path / "qr" / ".qr_base_url"
    if not force and marker.exists() and marker.read_text(encoding="utf-8").strip() == base:
        return {"skipped": True, "base_url": base}

    counts = {"craft_passports": 0, "trust_passports": 0, "heritage_publications": 0}
    for cp in db.query(CraftPassport).all():
        cp.qr_svg_path = generate_qr_svg(public_url(f"/passport/{cp.passport_code}"), _qr_file_stem(cp.qr_svg_path, cp.passport_code))
        counts["craft_passports"] += 1
    for tp in db.query(TrustPassport).all():
        url = public_url(f"/trust/{tp.kalai_artisan_id}")
        tp.qr_svg_path = generate_qr_svg(url, _qr_file_stem(tp.qr_svg_path, f"trust-{tp.kalai_artisan_id}"))
        tp.public_url = url
        counts["trust_passports"] += 1
    for hp in db.query(HeritagePublication).all():
        hp.qr_svg_path = generate_qr_svg(public_url(f"/heritage/{hp.publication_code}"), _qr_file_stem(hp.qr_svg_path, hp.publication_code))
        counts["heritage_publications"] += 1
    db.commit()
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(base, encoding="utf-8")
    return {"skipped": False, "base_url": base, **counts}
