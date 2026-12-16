"""Artisan Assistant and Buyer Assistant: conversational, history-aware, and grounded ONLY in
role-permitted database records gathered deterministically before the LLM is called."""

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import check_rate_limit, require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanCapacity, ArtisanProfile, BulkRequirement, BuyerEnquiry, BuyerProfile, EarningsLedger, Order, OrderAllocation,
    Product, User,
)
from app.models.upgrade_models import (
    AssistantConversation, AssistantMessage, CancelledOrderRescue, PricingCalculation, TrustPassport,
)
from app.services.ai_run_log import log_ai_run
from app.services.gemini_service import gemini_adapter

router = APIRouter(prefix="/api/assistant", tags=["Conversational Assistants"])

LANG_NAMES = {"en": "English", "ta": "Tamil", "hi": "Hindi", "te": "Telugu", "kn": "Kannada", "ml": "Malayalam",
              "bn": "Bengali", "mr": "Marathi", "gu": "Gujarati", "pa": "Punjabi", "or": "Odia", "as": "Assamese"}


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[int] = None
    language: str = "en"


class _Reply(BaseModel):
    reply: str
    suggested_actions: list[str] = Field(default_factory=list)


def _words(text: str) -> list[str]:
    return [w.strip(".,?!").lower() for w in text.split() if len(w.strip(".,?!")) > 3][:8]


def _money(v) -> float:
    try:
        return round(float(v or 0), 2)
    except (TypeError, ValueError):
        return 0.0


def _inr(v) -> str:
    """Indian-grouped rupee string, e.g. 119700 -> '₹1,19,700' (pre-formatted so the model never re-formats money)."""
    n = round(float(v or 0))
    sign, s = ("-" if n < 0 else ""), str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        s = ",".join(([head] if head else []) + groups) + "," + tail
    return f"{sign}₹{s}"


def _product_economics(p: Product) -> dict:
    """Deterministic per-unit economics from the artisan's own declared costs (never estimated)."""
    cost = sum(_money(x) for x in (p.material_cost, p.labour_cost, p.other_cost,
                                   getattr(p, "packaging_cost", 0), getattr(p, "shipping_cost", 0)))
    price = _money(p.selling_price)
    if not price or not cost:
        return {"cost_per_unit": cost or None, "profit_per_unit": None, "margin_pct": None,
                "note": "costs or price missing — use the Fair Price calculator"}
    profit = round(price - cost, 2)
    return {"cost_per_unit": round(cost, 2), "profit_per_unit": profit, "margin_pct": round(profit / price * 100, 1)}


def artisan_context(db: Session, user: User, message: str) -> dict:
    art = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
    if not art:
        return {"error": "no artisan profile"}
    tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == art.id).first()
    products = db.query(Product).filter(Product.artisan_id == art.id).all()
    prod_by_id = {p.id: p for p in products}
    econ = {p.id: _product_economics(p) for p in products}

    all_enqs = db.query(BuyerEnquiry).filter(BuyerEnquiry.artisan_id == art.id).order_by(BuyerEnquiry.created_at.desc()).all()
    buyers = {b.id: b for b in db.query(BuyerProfile).filter(BuyerProfile.id.in_({e.buyer_id for e in all_enqs if e.buyer_id})).all()}
    enq_counts: dict[str, int] = {}
    for e in all_enqs:
        enq_counts[e.status] = enq_counts.get(e.status, 0) + 1

    def enquiry_row(e: BuyerEnquiry) -> dict:
        p = prod_by_id.get(e.product_id)
        cost = econ.get(e.product_id, {}).get("cost_per_unit") if p else None
        offered = _money(e.offered_unit_price)
        b = buyers.get(e.buyer_id)
        return {
            "id": e.id, "status": e.status, "product": p.title_en if p else None, "quantity": e.requested_quantity,
            "offered_unit_price": offered or None, "your_listed_price": _money(p.selling_price) if p else None,
            "your_cost_per_unit": cost,
            "offer_vs_cost": (None if not (cost and offered) else
                              (f"BELOW your cost of ₹{cost:,.0f} (loss ₹{cost - offered:,.0f}/unit)" if offered < cost
                               else f"profit ₹{offered - cost:,.0f}/unit ({(offered - cost) / offered * 100:.0f}% margin)")),
            "order_value": round(offered * (e.requested_quantity or 0), 2) if offered else None,
            "order_value_display": _inr(offered * (e.requested_quantity or 0)) if offered else None,
            "deadline": e.target_deadline.isoformat() if e.target_deadline else None,
            "buyer": (b.organization_name if b else None), "buyer_type": (b.buyer_type if b else None),
            "buyer_message": (e.message_en or e.message_ta or "")[:300] or None,
            "your_reply": (e.artisan_reply or "")[:200] or None,
        }

    allocs = db.query(OrderAllocation).filter(OrderAllocation.artisan_id == art.id).order_by(OrderAllocation.created_at.desc()).limit(15).all()
    orders = {o.id: o for o in db.query(Order).filter(Order.id.in_([a.order_id for a in allocs if a.order_id])).all()}
    bulk_titles = {b.id: b.title for b in db.query(BulkRequirement).filter(
        BulkRequirement.id.in_([a.bulk_requirement_id for a in allocs if a.bulk_requirement_id])).all()}
    today = date.today()

    def alloc_row(a: OrderAllocation) -> dict:
        o = orders.get(a.order_id)
        qty = a.accepted_quantity or a.proposed_quantity
        dl = a.assigned_deadline
        return {"order": o.order_code if o else None,
                "title": o.title if o else bulk_titles.get(a.bulk_requirement_id),
                "kind": "order" if o else "bulk collaboration (no order yet)",
                "order_status": o.status if o else None,
                "your_decision": a.artisan_decision, "quantity": qty, "unit_payout": a.unit_payout,
                "your_value": round(_money(a.unit_payout) * (qty or 0), 2) if a.unit_payout else None,
                "deadline": dl.isoformat() if dl else None,
                "days_left": (dl.date() if hasattr(dl, "date") else dl).__sub__(today).days if dl else None}

    caps = db.query(ArtisanCapacity).filter(ArtisanCapacity.artisan_id == art.id,
                                            ArtisanCapacity.week_start_date >= today - timedelta(days=7)) \
        .order_by(ArtisanCapacity.week_start_date).limit(6).all()
    ledger = db.query(EarningsLedger).filter(EarningsLedger.artisan_id == art.id).all()
    earnings: dict[str, float] = {}
    for row in ledger:
        earnings[row.payment_status] = round(earnings.get(row.payment_status, 0) + _money(row.net_earnings), 2)

    craft = (art.primary_craft or "").split()[0] if art.primary_craft else ""
    open_bulk = db.query(BulkRequirement).filter(BulkRequirement.status == "open",
                                                 BulkRequirement.craft_category.ilike(f"%{craft}%")).limit(5).all() if craft else []
    last_calc = db.query(PricingCalculation).filter(PricingCalculation.user_id == user.id).order_by(PricingCalculation.created_at.desc()).first()
    rescues = db.query(CancelledOrderRescue).filter(CancelledOrderRescue.artisan_user_id == user.id).limit(3).all()
    priced = [p for p in products if econ[p.id].get("margin_pct") is not None]
    return {
        "profile": {"name": art.display_name, "craft": art.primary_craft, "skills": art.craft_skills, "years_experience": art.years_experience,
                    "weekly_capacity_units": art.weekly_capacity_units, "declared_min_hourly_wage": art.declared_min_hourly_wage,
                    "district": art.district},
        "verification_status": art.verification_status,
        "trust_passport": {"kalai_artisan_id": tp.kalai_artisan_id, "status": tp.status} if tp else None,
        "products": [{"id": p.id, "title": p.title_en, "status": p.status, "selling_price": p.selling_price,
                      "lead_time_days": p.lead_time_days, "estimated_hours": p.estimated_hours, **econ[p.id]} for p in products],
        "product_margin_ranking_low_to_high": [{"title": p.title_en, "margin_pct": econ[p.id]["margin_pct"]}
                                               for p in sorted(priced, key=lambda p: econ[p.id]["margin_pct"])],
        "enquiry_counts_by_status": enq_counts,
        "pending_enquiries": [enquiry_row(e) for e in all_enqs if e.status == "pending"][:10],
        "recent_other_enquiries": [enquiry_row(e) for e in all_enqs if e.status != "pending"][:5],
        "orders_and_allocations": [alloc_row(a) for a in allocs],
        "capacity_by_week": [{"week_start": c.week_start_date.isoformat(), "total_units": c.total_capacity_units,
                              "reserved_units": c.reserved_units,
                              "free_units": max(0, (c.total_capacity_units or 0) - (c.reserved_units or 0)),
                              "blocked": c.is_blocked, "block_reason": c.block_reason, "materials_ready": c.materials_ready} for c in caps],
        "earnings_net_by_payment_status": {k: _inr(v) for k, v in earnings.items()},
        "open_bulk_requirements_in_your_craft": [{"id": b.id, "title": b.title, "quantity": b.quantity,
                                                  "budget_per_unit": b.budget_per_unit, "deadline": b.target_deadline.isoformat()} for b in open_bulk],
        "latest_pricing_calculation": (last_calc.result or {}).get("production_cost_per_unit") and {
            "production_cost_per_unit": last_calc.result.get("production_cost_per_unit"),
            "minimum_sustainable_price": last_calc.result.get("minimum_sustainable_price"),
            "suggested_range": last_calc.result.get("suggested_range")} if last_calc else None,
        "cancelled_order_rescues": [{"id": r.id, "status": r.status, "exposure": r.exposure} for r in rescues],
        "tools_available_in_app": ["Fair Price calculator", "What-If Simulator", "Cancelled Order Rescue", "Trust Passport submission",
                                   "Craft Story recorder", "Artisan Map", "Enquiries tab (accept / counter / decline)"],
    }


def buyer_context(db: Session, user: User, message: str) -> dict:
    buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
    words = _words(message)
    q = db.query(Product).filter(Product.status == "published")
    if words:
        q = q.filter(or_(*[Product.title_en.ilike(f"%{w}%") | Product.category.ilike(f"%{w}%") | Product.craft_technique.ilike(f"%{w}%") for w in words]))
    products = q.limit(8).all() or db.query(Product).filter(Product.status == "published").limit(5).all()
    arts = {a.id: a for a in db.query(ArtisanProfile).filter(ArtisanProfile.id.in_([p.artisan_id for p in products])).all()}
    passports = {t.artisan_id: t for t in db.query(TrustPassport).filter(TrustPassport.artisan_id.in_(list(arts))).all()}
    enqs = db.query(BuyerEnquiry).filter(BuyerEnquiry.buyer_id == buyer.id).order_by(BuyerEnquiry.created_at.desc()).limit(10).all() if buyer else []
    orders = db.query(Order).filter(Order.buyer_id == buyer.id).order_by(Order.created_at.desc()).limit(10).all() if buyer else []
    return {
        "buyer": {"organization": buyer.organization_name, "type": buyer.buyer_type, "city": buyer.city} if buyer else None,
        # Buyers never see artisan cost breakdowns — only public fields.
        "matching_published_products": [{
            "id": p.id, "title": p.title_en, "category": p.category, "technique": p.craft_technique, "price": p.selling_price,
            "min_order_qty": p.min_order_qty, "lead_time_days": p.lead_time_days,
            "artisan": arts[p.artisan_id].display_name if p.artisan_id in arts else None,
            "artisan_district": arts[p.artisan_id].district if p.artisan_id in arts else None,
            "artisan_verification": arts[p.artisan_id].verification_status if p.artisan_id in arts else None,
            "kalai_artisan_id": passports[p.artisan_id].kalai_artisan_id if p.artisan_id in passports and passports[p.artisan_id].status == "active" else None,
        } for p in products],
        "your_enquiries": [{"id": e.id, "status": e.status, "quantity": e.requested_quantity, "offered_unit_price": e.offered_unit_price} for e in enqs],
        "your_orders": [{"code": o.order_code, "title": o.title, "status": o.status, "quantity": o.quantity,
                         "deadline": o.delivery_deadline.isoformat()} for o in orders],
        "trust_passport_explainer": "A KALAI Trust Passport is issued by the platform after admins manually review an artisan's "
                                    "submitted documents (e.g. a PAHCHAN artisan card). It is not a government ID.",
        "tools_available_in_app": ["Marketplace search", "Bulk order request", "Enquiry with custom requirements", "Buyer Map", "Order tracking"],
    }


_INTENTS = {
    "enquiry": ("enquir", "inquir", "request", "விசாரணை", "என்க்வயரி", "கோரிக்கை"),
    "margin": ("margin", "profit", "price", "pricing", "cost", "லாப", "விலை", "செலவு"),
    "order": ("order", "deliver", "deadline", "due", "ஆர்டர்", "டெலிவரி", "கெடு"),
    "capacity": ("capacity", "free", "week", "busy", "time", "திறன்", "வாரம்", "நேரம்"),
    "earnings": ("earn", "income", "payment", "paid", "money", "வருமான", "பணம்", "சம்பாத"),
    "passport": ("passport", "verif", "trust", "kalai id", "சரிபார்", "பாஸ்போர்ட்"),
}


def _intents(message: str) -> list[str]:
    m = message.lower()
    return [k for k, words in _INTENTS.items() if any(w in m for w in words)]


def _artisan_fallback(ctx: dict, message: str, ta: bool) -> str:
    name = (ctx.get("profile") or {}).get("name") or ""
    found = _intents(message) or ["enquiry", "order", "margin"]
    parts: list[str] = []
    for intent in found[:3]:
        if intent == "enquiry":
            # Largest orders first, so "my biggest enquiry" and loss-making offers are never cut off.
            pend = sorted(ctx.get("pending_enquiries", []), key=lambda e: -(e.get("order_value") or 0))
            if not pend:
                parts.append("நிலுவையில் உள்ள விசாரணைகள் இல்லை." if ta else "You have no pending enquiries.")
            else:
                def note(e: dict) -> str:
                    cost, offer = e.get("your_cost_per_unit"), e.get("offered_unit_price")
                    if not (cost and offer):
                        return ""
                    if not ta:
                        return f" ({e['offer_vs_cost']})"
                    if offer < cost:
                        return f" (உங்கள் செலவு ₹{cost:,.0f}-ஐ விட குறைவு — ஒரு யூனிட்டுக்கு ₹{cost - offer:,.0f} நஷ்டம்)"
                    return f" (ஒரு யூனிட்டுக்கு ₹{offer - cost:,.0f} லாபம், {(offer - cost) / offer * 100:.0f}% லாப விகிதம்)"

                items = "; ".join(f"#{e['id']} {e['product'] or ''} ×{e['quantity']} @ ₹{e['offered_unit_price'] or '-'}{note(e)}"
                                  for e in pend[:3])
                parts.append((f"நிலுவையில் {len(pend)} விசாரணைகள்: {items}." if ta else f"{len(pend)} pending enquiries: {items}."))
        elif intent == "margin":
            rank = ctx.get("product_margin_ranking_low_to_high", [])
            if rank:
                lo, hi = rank[0], rank[-1]
                parts.append(f"குறைந்த லாப விகிதம்: {lo['title']} ({lo['margin_pct']}%); அதிகம்: {hi['title']} ({hi['margin_pct']}%)." if ta else
                             f"Lowest margin: {lo['title']} ({lo['margin_pct']}%); highest: {hi['title']} ({hi['margin_pct']}%).")
            else:
                parts.append("உங்கள் பொருட்களுக்கு செலவு விவரம் இல்லை — Fair Price கணிப்பானைப் பயன்படுத்துங்கள்." if ta else
                             "Your products don't have costs recorded yet — use the Fair Price calculator.")
        elif intent == "order":
            od = [o for o in ctx.get("orders_and_allocations", []) if o.get("order_status") not in ("cancelled", "delivered", "completed")]
            if od:
                items = "; ".join(f"{o['order'] or o['title'] or ('மொத்த ஒத்துழைப்பு' if ta else 'bulk collaboration')} ×{o['quantity']} — {o['deadline'] or '-'}"
                                  f"{' (' + str(o['days_left']) + (' நாட்கள்' if ta else ' days') + ')' if o.get('days_left') is not None else ''}"
                                  for o in od[:3])
                parts.append((f"செயலில் உள்ள ஆர்டர்கள்: {items}." if ta else f"Active orders: {items}."))
            else:
                parts.append("செயலில் உள்ள ஆர்டர்கள் இல்லை." if ta else "You have no active orders.")
        elif intent == "capacity":
            caps = ctx.get("capacity_by_week", [])
            if caps:
                items = "; ".join(f"{c['week_start']}: {c['free_units']}/{c['total_units']}" for c in caps[:3])
                parts.append((f"வாராந்திர காலி திறன் (காலி/மொத்தம்): {items}." if ta else f"Free capacity by week (free/total): {items}."))
            else:
                wk = (ctx.get("profile") or {}).get("weekly_capacity_units")
                parts.append((f"வாரத் திறன் {wk} அலகுகள்; வாராந்திர காலண்டர் பதிவு இல்லை." if ta else
                              f"Your declared weekly capacity is {wk} units; no weekly calendar entries yet.") if wk else
                             ("திறன் விவரம் இல்லை." if ta else "No capacity recorded yet."))
        elif intent == "earnings":
            e = ctx.get("earnings_net_by_payment_status") or {}
            parts.append(("நிகர வருமானம்: " if ta else "Net earnings: ") + (", ".join(f"{k} {v}" for k, v in e.items()) or ("இல்லை" if ta else "none recorded yet")) + ".")
        elif intent == "passport":
            tp = ctx.get("trust_passport")
            parts.append((f"சரிபார்ப்பு நிலை: {ctx.get('verification_status')}; KALAI ID: {tp['kalai_artisan_id'] if tp else '—'}." if ta else
                          f"Verification: {ctx.get('verification_status')}; KALAI ID: {tp['kalai_artisan_id'] if tp else 'not issued yet'}."))
    head = (f"வணக்கம் {name}! (AI தற்போது கிடைக்கவில்லை — உங்கள் நேரடி தரவு:) " if ta else
            f"Hello {name}! (The AI is briefly unavailable — here is your live data:) ")
    return head + " ".join(parts)


def _fallback_reply(kind: str, ctx: dict, message: str = "", language: str = "en") -> str:
    """Deterministic answer used when Gemini is unavailable — real data only, clearly labelled."""
    if kind == "artisan":
        return _artisan_fallback(ctx, message, language == "ta")
    prods = ctx.get("matching_published_products", [])
    lines = "; ".join(f"{p['title']} by {p['artisan']} at ₹{p['price']:g}" for p in prods[:4])
    return (f"(AI is temporarily unavailable — here is live marketplace data.) Matching products: {lines or 'none found'}. "
            f"Your orders: {len(ctx.get('your_orders', []))}.")


@router.post("/{kind}/chat")
def chat(kind: str, body: ChatIn, current_user: User = Depends(require_roles("artisan", "buyer", "cooperative", "admin")),
         db: Session = Depends(get_db)):
    if kind not in ("artisan", "buyer"):
        raise HTTPException(status_code=404, detail="Unknown assistant.")
    if (kind == "artisan" and current_user.role not in ("artisan", "cooperative")) or (kind == "buyer" and current_user.role != "buyer"):
        raise HTTPException(status_code=403, detail=f"The {kind} assistant is only available to {kind}s.")
    check_rate_limit(f"assistant:{current_user.id}", max_requests=20, window_seconds=60)

    if body.conversation_id:
        conv = db.query(AssistantConversation).filter(AssistantConversation.id == body.conversation_id,
                                                      AssistantConversation.user_id == current_user.id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        conv = AssistantConversation(user_id=current_user.id, assistant=kind, title=body.message[:80], language=body.language)
        db.add(conv)
        db.flush()

    history = db.query(AssistantMessage).filter(AssistantMessage.conversation_id == conv.id).order_by(AssistantMessage.id.desc()).limit(10).all()
    history_txt = "\n".join(f"{m.role.upper()}: {m.content[:600]}" for m in reversed(history))
    ctx = artisan_context(db, current_user, body.message) if kind == "artisan" else buyer_context(db, current_user, body.message)
    lang = LANG_NAMES.get(body.language, "English")

    focus = (
        "pricing and profit, production time and capacity, materials, improving sales, managing orders, recovering cancelled orders, "
        "collaboration, and Trust Passport status" if kind == "artisan" else
        "product discovery, verifying artisans, purchase guidance, bulk orders, customisation, order tracking, and Trust Passports"
    )
    validated, tel = gemini_adapter.generate_validated(
        schema=_Reply,
        system_instruction=(
            f"You are the friendly KALAI {kind.title()} Assistant, speaking TO the {kind} described in DATA (address them as 'you'; "
            f"you are not them). You help with {focus}. Reply in {lang}, warmly and concisely "
            "(max ~180 words). Use ONLY facts in DATA; if something is not in DATA say you don't have that information and point to "
            "the right in-app tool. NEVER invent prices, availability, orders, buyers, buyer interest, market rates or achievements. "
            + ("All money figures (cost_per_unit, profit_per_unit, margin_pct, offer_vs_cost, order values, days_left, free_units) are "
               "already calculated by KALAI from the artisan's own records: quote them exactly and do not calculate new ones. "
               "Copy pre-formatted amounts (strings like '₹1,19,700') character-for-character, in every language. "
               "Answer the actual question specifically — name the enquiry/product/order and its numbers. For business guidance "
               "(e.g. how to reply to an enquiry, whether an offer is worth accepting), give practical advice grounded in those numbers; "
               "for a new price or scenario point to the Fair Price calculator or What-If Simulator. "
               if kind == "artisan" else
               "Do not compute new financial figures yourself. ")
            + "Return JSON: reply (string), suggested_actions (up to 3 short strings)."
        ),
        user_prompt=f"DATA: {ctx}\n\nCONVERSATION SO FAR:\n{history_txt}\n\nUSER: {body.message}",
    )
    if validated:
        reply, actions, provider = validated.reply, validated.suggested_actions[:3], "google_gemini"
    else:
        reply, actions, provider = _fallback_reply(kind, ctx, body.message, body.language), [], "deterministic_fallback"

    log_ai_run(db, current_user, f"{kind}_chatbot", tel, input_summary={"conversation_id": conv.id, "language": body.language},
               output_summary={"provider": provider, "data_keys": list(ctx.keys())})
    db.add(AssistantMessage(conversation_id=conv.id, role="user", content=body.message))
    db.add(AssistantMessage(conversation_id=conv.id, role="assistant", content=reply, provider=provider,
                            data_used={"keys": list(ctx.keys())}))
    db.commit()
    return {"conversation_id": conv.id, "reply": reply, "suggested_actions": actions, "provider": provider,
            "ai_unavailable_reason": None if validated else tel.get("failure_reason") or tel.get("reason") or tel.get("error")}


@router.get("/{kind}/conversations")
def conversations(kind: str, current_user: User = Depends(require_roles("artisan", "buyer", "cooperative", "admin")), db: Session = Depends(get_db)):
    rows = db.query(AssistantConversation).filter(AssistantConversation.user_id == current_user.id,
                                                  AssistantConversation.assistant == kind).order_by(AssistantConversation.updated_at.desc()).limit(30).all()
    return [{"id": c.id, "title": c.title, "updated_at": c.updated_at.isoformat()} for c in rows]


@router.get("/conversations/{conv_id}/messages")
def messages(conv_id: int, current_user: User = Depends(require_roles("artisan", "buyer", "cooperative", "admin")), db: Session = Depends(get_db)):
    conv = db.query(AssistantConversation).filter(AssistantConversation.id == conv_id, AssistantConversation.user_id == current_user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = db.query(AssistantMessage).filter(AssistantMessage.conversation_id == conv.id).order_by(AssistantMessage.id).all()
    return [{"role": m.role, "content": m.content, "provider": m.provider, "created_at": m.created_at.isoformat()} for m in msgs]
