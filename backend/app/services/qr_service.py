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
