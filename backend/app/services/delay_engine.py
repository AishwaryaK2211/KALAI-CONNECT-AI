"""Milestone-based Production Commitment Tracker & Delay Early Warning engine.

Uses deterministic milestone variance and standard craft production templates.
Never auto-penalizes artisans; proposes practical recovery options.
"""

from datetime import date, timedelta
from typing import List
from sqlalchemy.orm import Session

from app.models.models import ArtisanProfile, Order, OrderAllocation, ProductionMilestone

STANDARD_MILESTONES = [
    ("order_confirmed", "Order Confirmed", 0.05),
    ("materials_prepared", "Materials Prepared", 0.20),
    ("production_started", "Production Started", 0.30),
    ("production_progress", "Mid-Production Check", 0.60),
    ("quality_check", "Quality Check", 0.78),
    ("ready_for_dispatch", "Ready for Dispatch", 0.88),
    ("dispatched", "Dispatched", 0.94),
    ("delivered", "Delivered", 1.00),
]


def create_milestones_for_order(
    db: Session,
    order: Order,
    allocation: OrderAllocation | None = None,
) -> list[ProductionMilestone]:
    start = date.today()
    total_days = max(7, (order.delivery_deadline - start).days)
    created = []
    for idx, (code, label, ratio) in enumerate(STANDARD_MILESTONES, start=1):
        expected = start + timedelta(days=max(1, int(total_days * ratio)))
        status = "completed" if idx == 1 else "pending"
        m = ProductionMilestone(
            order_id=order.id,
            allocation_id=allocation.id if allocation else None,
            artisan_id=allocation.artisan_id if allocation else None,
            stage_order=idx,
            stage_code=code,
            stage_label=label,
            expected_date=expected,
            status=status,
        )
        db.add(m)
        created.append(m)
    db.flush()
    return created


def evaluate_delay_warnings(
    db: Session,
    order: Order,
    today: date | None = None,
) -> list[dict]:
    ref_today = today or date.today()
    milestones: List[ProductionMilestone] = (
        db.query(ProductionMilestone)
        .filter(ProductionMilestone.order_id == order.id)
        .order_by(ProductionMilestone.stage_order.asc())
        .all()
    )
    warnings = []

    # Candidate alternative artisans for partial reallocation
    alt_artisans = (
        db.query(ArtisanProfile)
        .filter(ArtisanProfile.verification_status == "verified")
        .limit(5)
        .all()
    )

    for m in milestones:
        if m.status == "completed":
            continue
        overdue_days = (ref_today - m.expected_date).days
        if overdue_days > 0 or m.status == "delayed":
            days_late = max(1, overdue_days)
            artisan = (
                db.query(ArtisanProfile).filter(ArtisanProfile.id == m.artisan_id).first()
                if m.artisan_id
                else None
            )
            alt_candidate = next((a for a in alt_artisans if not artisan or a.id != artisan.id), None)
            suggestion = (
                f"Reallocate 100 units to {alt_candidate.display_name} ({alt_candidate.village}, {alt_candidate.weekly_capacity_units}/wk)"
                if alt_candidate
                else "Extend delivery window by 4 days with buyer confirmation"
            )
            warnings.append({
                "milestone_id": m.id,
                "order_id": order.id,
                "order_code": order.order_code,
                "stage_label": m.stage_label,
                "expected_date": m.expected_date.isoformat(),
                "days_overdue": days_late,
                "artisan_id": m.artisan_id,
                "artisan_name": artisan.display_name if artisan else "Collective Pool",
                "severity": "HIGH" if days_late >= 3 else "MEDIUM",
                "reason": f"Milestone '{m.stage_label}' is {days_late} day(s) past expected date ({m.expected_date.isoformat()}).",
                "recovery_options": [
                    suggestion,
                    "Request cooperative cluster material/loom support without penalty",
                    "Propose revised timeline to buyer via Change Impact Analyzer",
                ],
                "auto_penalty_applied": False,
            })

    return warnings
