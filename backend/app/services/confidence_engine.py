"""Rule-based Promise Confidence Score engine.

Evaluates delivery feasibility BEFORE commitment using declared capacity,
current confirmed load, raw material readiness, complexity, dependent stages,
and deadline buffer. Never invents historical success rates.
"""

from dataclasses import dataclass, asdict
from datetime import date
from typing import Optional


@dataclass
class PromiseConfidenceResult:
    level: str  # HIGH | MEDIUM | LOW
    score: int  # 0-100 rule score
    utilization_pct: float
    buffer_days: int
    required_days: int
    available_days: int
    explanation_en: str
    explanation_ta: str
    factors: list[dict]

    def to_dict(self) -> dict:
        return asdict(self)


def compute_promise_confidence(
    *,
    requested_quantity: int,
    weekly_capacity: int,
    currently_reserved_units: int,
    target_deadline: date,
    today: Optional[date] = None,
    materials_ready: bool = True,
    customization_level: str = "standard",
    dependent_artisans_count: int = 1,
    on_time_rate: Optional[float] = None,  # Only shown if genuinely recorded from past orders
) -> PromiseConfidenceResult:
    ref_today = today or date.today()
    available_days = max(1, (target_deadline - ref_today).days)
    weekly_cap = max(1, int(weekly_capacity))
    daily_cap = weekly_cap / 7.0

    # Available units in window minus already reserved workload
    gross_window_capacity = max(0, int(daily_cap * available_days) - int(currently_reserved_units))
    complexity_multiplier = {"standard": 1.0, "moderate": 1.15, "bespoke": 1.35}.get(customization_level, 1.0)
    effective_qty = requested_quantity * complexity_multiplier
    required_days = max(1, int(-(-effective_qty // max(0.25, daily_cap))))
    buffer_days = available_days - required_days

    utilization_pct = round(min(200.0, (effective_qty / max(1, gross_window_capacity)) * 100.0), 1)

    score = 100
    factors = []

    if gross_window_capacity < requested_quantity:
        score -= 45
        factors.append({"factor": "capacity_shortfall", "impact": -45, "detail": f"Open capacity {gross_window_capacity} < {requested_quantity} units"})
    elif utilization_pct > 85:
        score -= 22
        factors.append({"factor": "high_utilization", "impact": -22, "detail": f"Uses {utilization_pct:.0f}% of open capacity"})
    elif utilization_pct > 65:
        score -= 10
        factors.append({"factor": "moderate_utilization", "impact": -10, "detail": f"Uses {utilization_pct:.0f}% of open capacity"})

    if buffer_days < 0:
        score -= 35
        factors.append({"factor": "negative_buffer", "impact": -35, "detail": f"Short by {abs(buffer_days)} days against deadline"})
    elif buffer_days <= 4:
        score -= 15
        factors.append({"factor": "tight_buffer", "impact": -15, "detail": f"Only {buffer_days} buffer days"})
    else:
        factors.append({"factor": "healthy_buffer", "impact": 0, "detail": f"{buffer_days} buffer days available"})

    if not materials_ready:
        score -= 18
        factors.append({"factor": "materials_not_ready", "impact": -18, "detail": "Raw materials require procurement lead time"})

    if dependent_artisans_count > 3:
        score -= 8
        factors.append({"factor": "multi_artisan_coordination", "impact": -8, "detail": f"{dependent_artisans_count} independent artisans coordinated"})

    if on_time_rate is not None:
        if on_time_rate >= 0.90:
            score += 5
        elif on_time_rate < 0.70:
            score -= 12
        factors.append({"factor": "recorded_on_time", "impact": 0, "detail": f"{int(on_time_rate * 100)}% recorded past on-time rate"})

    score = max(5, min(98, score))

    if score >= 75 and buffer_days >= 3 and gross_window_capacity >= requested_quantity:
        level = "HIGH"
    elif score >= 45 and buffer_days >= 0:
        level = "MEDIUM"
    else:
        level = "LOW"

    mat_note = "materials ready" if materials_ready else "materials pending procurement"
    hist_prefix = f"{int(on_time_rate * 100)}% recorded on-time history; " if on_time_rate is not None else "No fabricated history used; "

    explanation_en = (
        f"{level} confidence ({score}/100): {hist_prefix}this order uses {utilization_pct:.0f}% of open capacity "
        f"({gross_window_capacity} open vs {requested_quantity} requested), {mat_note}, "
        f"leaving {buffer_days} buffer days."
    )
    explanation_ta = (
        f"நம்பிக்கை நிலை: {level} ({score}/100) — திறந்த திறனில் {utilization_pct:.0f}% பயன்படுத்தப்படும் "
        f"({gross_window_capacity} கிடைக்கும் / {requested_quantity} தேவை), {buffer_days} நாட்கள் கூடுதல் அவகாசம் உள்ளது."
    )

    return PromiseConfidenceResult(
        level=level,
        score=score,
        utilization_pct=utilization_pct,
        buffer_days=buffer_days,
        required_days=required_days,
        available_days=available_days,
        explanation_en=explanation_en,
        explanation_ta=explanation_ta,
        factors=factors,
    )
