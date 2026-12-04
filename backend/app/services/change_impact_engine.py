"""Rules-based Order Change Impact Analyzer (post-confirmation).

Computes exact extra material cost, already-committed labour, reusable components,
timeline delta, affected artisans, and revised quotation.
"""

from datetime import date, timedelta
from app.models.models import Order, OrderAllocation


def analyze_order_change(
    *,
    order: Order,
    allocations: list[OrderAllocation],
    new_quantity: int,
    new_color_spec: str | None = None,
    new_customization_notes: str | None = None,
    requested_deadline: date | None = None,
    avg_progress_pct: float = 0.25,
) -> dict:
    qty_delta = int(new_quantity) - int(order.quantity)
    color_changed = bool(new_color_spec and new_color_spec.strip().lower() != (order.color_spec or "").strip().lower())
    custom_changed = bool(
        new_customization_notes
        and new_customization_notes.strip().lower() != (order.customization_notes or "").strip().lower()
    )

    base_unit = float(order.unit_price)
    material_share = round(base_unit * 0.38, 2)
    labour_share = round(base_unit * 0.45, 2)

    extra_material_cost = 0.0
    if qty_delta > 0:
        extra_material_cost += round(qty_delta * material_share, 2)
    if color_changed:
        # Dyeing / yarn changeover cost on unstarted + rework on already dyed batch
        rework_units = int(order.quantity * avg_progress_pct)
        extra_material_cost += round(rework_units * material_share * 0.65, 2)

    committed_labour_sunk = 0.0
    if color_changed or custom_changed:
        committed_labour_sunk = round(order.quantity * avg_progress_pct * labour_share * 0.5, 2)

    extra_labour_cost = round(max(0, qty_delta) * labour_share, 2) + committed_labour_sunk
    if custom_changed:
        extra_labour_cost += round(new_quantity * labour_share * 0.12, 2)

    reusable_credit = round(order.quantity * avg_progress_pct * material_share * 0.2, 2) if color_changed else 0.0

    # Timeline impact in days
    timeline_delta_days = 0
    if qty_delta > 0:
        timeline_delta_days += max(2, int(-(-qty_delta // 45)))
    if color_changed:
        timeline_delta_days += 3
    if custom_changed:
        timeline_delta_days += 2

    suggested_deadline = order.delivery_deadline + timedelta(days=timeline_delta_days)
    if requested_deadline and requested_deadline > suggested_deadline:
        suggested_deadline = requested_deadline

    net_cost_delta = round(extra_material_cost + extra_labour_cost - reusable_credit, 2)
    revised_total = round(order.total_amount + net_cost_delta, 2)
    revised_unit_price = round(revised_total / max(1, new_quantity), 2)

    affected_artisans = [
        {
            "allocation_id": a.id,
            "artisan_id": a.artisan_id,
            "current_qty": a.accepted_quantity or a.proposed_quantity,
            "suggested_extra_qty": max(0, int(qty_delta / max(1, len(allocations)))) if qty_delta > 0 else 0,
            "requires_reconfirmation": True,
        }
        for a in allocations
    ]

    summary_en = (
        f"Change request ({order.quantity} → {new_quantity} units"
        + (f", colour → {new_color_spec}" if color_changed else "")
        + f"): +₹{extra_material_cost:.0f} extra material, +₹{extra_labour_cost:.0f} labour, "
        + f"+{timeline_delta_days} days delay (new date: {suggested_deadline.isoformat()}). "
        + "Requires buyer approval and affected artisan reconfirmation."
    )
    summary_ta = (
        f"ஆர்டர் மாற்றப் பகுப்பாய்வு ({order.quantity} → {new_quantity} யூனிட்கள்): "
        f"கூடுதல் மூலப்பொருள் ₹{extra_material_cost:.0f}, கூடுதல் உழைப்பு ₹{extra_labour_cost:.0f}, "
        f"+{timeline_delta_days} நாட்கள் கால அவகாசம் தேவை ({suggested_deadline.isoformat()})."
    )

    return {
        "order_id": order.id,
        "previous_quantity": order.quantity,
        "new_quantity": new_quantity,
        "quantity_delta": qty_delta,
        "color_changed": color_changed,
        "customization_changed": custom_changed,
        "extra_material_cost": round(extra_material_cost, 2),
        "committed_labour_cost": round(extra_labour_cost, 2),
        "reusable_material_credit": round(reusable_credit, 2),
        "net_cost_delta": net_cost_delta,
        "revised_unit_price": revised_unit_price,
        "revised_total_quotation": revised_total,
        "timeline_delta_days": timeline_delta_days,
        "suggested_delivery_deadline": suggested_deadline.isoformat(),
        "affected_artisans": affected_artisans,
        "summary_en": summary_en,
        "summary_ta": summary_ta,
    }
