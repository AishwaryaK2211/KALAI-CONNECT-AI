import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ClipboardList,
  Layers,
  MessageSquare,
  Palette,
  QrCode,
  Search,
  Sliders,
  Sparkles,
  Users,
} from "lucide-react";
import { DashboardShell, NavTab } from "../../components/common/DashboardShell";
import { EvidenceBadge, PromiseConfidenceBadge } from "../../components/common/Badges";
import { useAuth } from "../../context/AuthContext";
import { apiFetch, uploadFile } from "../../lib/api";

export const BuyerStudio: React.FC = () => {
  const { lang } = useAuth();
  const [tab, setTab] = useState("overview");
  const [products, setProducts] = useState<any[]>([]);
  const [enquiries, setEnquiries] = useState<any[]>([]);
  const [bulkReqs, setBulkReqs] = useState<any[]>([]);
  const [matches, setMatches] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [briefs, setBriefs] = useState<any[]>([]);
  const [toast, setToast] = useState("");

  // Post Bulk Requirement state
  const [bulkTitle, setBulkTitle] = useState("500 Embroidered Heritage Cotton Bags");
  const [bulkPrompt, setBulkPrompt] = useState(
    "Need 500 hand-embroidered organic cotton bags in rustic terracotta trim within 35 days."
  );
  const [bulkQty, setBulkQty] = useState(500);
  const [bulkBudget, setBulkBudget] = useState(1180);
  const [bulkDeadline, setBulkDeadline] = useState(() => new Date(Date.now() + 35 * 86400000).toISOString().slice(0, 10));

  // What-If Order Studio state
  const [wiQty, setWiQty] = useState(1000);
  const [wiDays, setWiDays] = useState(30);
  const [wiCustom, setWiCustom] = useState("standard");
  const [wiMat, setWiMat] = useState("organic_cotton");
  const [wiPkg, setWiPkg] = useState("standard_eco");
  const [wiResult, setWiResult] = useState<any | null>(null);

  // Change Impact state
  const [ciOrderId, setCiOrderId] = useState<number | null>(null);
  const [ciNewQty, setCiNewQty] = useState(260);
  const [ciNewColor, setCiNewColor] = useState("Deep Terracotta & Antique Gold");
  const [ciResult, setCiResult] = useState<any | null>(null);

  // Custom Design Studio state
  const [moodNotes, setMoodNotes] = useState("Earthy Kanchipuram temple-border cotton tote with subtle gold zari accent and hand-stitched lotus motif.");
  const [moodImg, setMoodImg] = useState("");

  const notify = (m: string) => {
    setToast(m);
    setTimeout(() => setToast(""), 4500);
  };

  const loadAll = async () => {
    try {
      const [prods, enqs, bulks, mts, ords, bfs] = await Promise.all([
        apiFetch<any[]>("/api/marketplace/products"),
        apiFetch<any[]>("/api/enquiries"),
        apiFetch<any[]>("/api/bulk-requirements"),
        apiFetch<any[]>("/api/matching/recommendations?craft_category=Embroidered+Bags&quantity=200"),
        apiFetch<any[]>("/api/orders"),
        apiFetch<any[]>("/api/design-studio/briefs"),
      ]);
      setProducts(prods);
      setEnquiries(enqs);
      setBulkReqs(bulks);
      setMatches(mts);
      setOrders(ords);
      setBriefs(bfs);
      if (ords[0] && !ciOrderId) setCiOrderId(ords[0].id);
    } catch {
      // handled
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const runWhatIf = async (qty = wiQty, days = wiDays, custom = wiCustom, mat = wiMat, pkg = wiPkg) => {
    const target = new Date(Date.now() + days * 86400000).toISOString().slice(0, 10);
    const res = await apiFetch("/api/simulations/what-if", {
      method: "POST",
      body: JSON.stringify({
        craft_category: "Embroidered Bags",
        quantity: qty,
        target_deadline: target,
        customization_level: custom,
        material_tier: mat,
        packaging_type: pkg,
      }),
    });
    setWiResult(res);
  };

  useEffect(() => {
    if (tab === "whatif") runWhatIf();
  }, [tab]);

  const tabs: NavTab[] = [
    { id: "overview", label: "Overview", icon: <Search className="w-4 h-4" /> },
    { id: "bulk", label: "Post Bulk & Quotations", icon: <Layers className="w-4 h-4" /> },
    { id: "whatif", label: "What-If Order Studio", icon: <Sliders className="w-4 h-4" /> },
    { id: "matching", label: "Smart Artisan Matching", icon: <Users className="w-4 h-4" /> },
    { id: "design", label: "Craft Brief Translator", icon: <Palette className="w-4 h-4" /> },
    { id: "orders", label: "Orders & Change Impact", icon: <ClipboardList className="w-4 h-4" /> },
    { id: "enquiries", label: "My Enquiries", icon: <MessageSquare className="w-4 h-4" /> },
  ];

  return (
    <DashboardShell
      roleTitle="Buyer Discovery Studio"
      welcomeHeading={lang === "ta" ? "ஒவ்வொரு படைப்பின் பின்னணிக் கதையையும் கண்டறியுங்கள்." : "Discover the Stories Behind Every Creation."}
      welcomeSubtext="Source authentic handcrafted goods with explainable Promise Confidence scores, What-If pre-order simulation, and full Craft Passports."
      tabs={tabs}
      activeTab={tab}
      onTabChange={setTab}
    >
      {toast && <div className="p-4 rounded-2xl bg-espresso text-gold text-sm font-medium">{toast}</div>}

      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Live Craft Listings</div>
              <div className="font-serif text-2xl font-bold text-espresso">{products.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Bulk Requirements</div>
              <div className="font-serif text-2xl font-bold text-espresso">{bulkReqs.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Confirmed Orders</div>
              <div className="font-serif text-2xl font-bold text-espresso">{orders.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Active Enquiries</div>
              <div className="font-serif text-2xl font-bold text-espresso">{enquiries.length}</div>
            </div>
          </div>

          <div className="bg-white rounded-3xl border border-sand p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-serif text-2xl font-bold text-espresso">Curated Marketplace Highlights</h2>
              <Link to="/marketplace" className="text-sm font-semibold text-terracotta hover:underline">Open Full Marketplace →</Link>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {products.slice(0, 4).map((p) => (
                <div key={p.id} className="p-4 rounded-2xl bg-ivory border border-sand flex gap-4">
                  {p.images?.[0]?.image_url && (
                    <img src={p.images[0].image_url} alt={p.title_en} className="w-20 h-20 rounded-xl object-cover shrink-0" />
                  )}
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="font-serif font-bold text-espresso truncate">{p.title_en}</div>
                    <div className="text-xs text-walnut">{p.artisan?.display_name} · {p.artisan?.village} · ₹{p.selling_price}</div>
                    <div className="flex flex-wrap gap-2 pt-1">
                      <EvidenceBadge status={p.evidence_items?.[0]?.evidence_status || "DECLARED"} />
                      {p.passport_code && (
                        <Link to={`/passport/${p.passport_code}`} className="text-xs font-semibold text-terracotta inline-flex items-center gap-1">
                          <QrCode className="w-3.5 h-3.5" /> Passport
                        </Link>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* POST BULK & QUOTATIONS */}
      {tab === "bulk" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Post Bulk Requirement (with Tamil Translation &amp; Collective Split)</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input value={bulkTitle} onChange={(e) => setBulkTitle(e.target.value)} className="px-4 py-2.5 rounded-xl border border-sand bg-ivory text-sm" placeholder="Requirement Title" />
              <div className="grid grid-cols-3 gap-2">
                <input type="number" value={bulkQty} onChange={(e) => setBulkQty(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" title="Quantity" />
                <input type="number" value={bulkBudget} onChange={(e) => setBulkBudget(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" title="Budget/unit ₹" />
                <input type="date" value={bulkDeadline} onChange={(e) => setBulkDeadline(e.target.value)} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
              </div>
            </div>
            <textarea rows={3} value={bulkPrompt} onChange={(e) => setBulkPrompt(e.target.value)} className="w-full p-3 rounded-2xl border border-sand bg-ivory text-sm" />
            <button
              onClick={async () => {
                const res = await apiFetch("/api/bulk-requirements", {
                  method: "POST",
                  body: JSON.stringify({
                    title: bulkTitle,
                    raw_prompt: bulkPrompt,
                    quantity: Number(bulkQty),
                    budget_per_unit: Number(bulkBudget),
                    target_deadline: bulkDeadline,
                  }),
                });
                loadAll();
                notify(`Bulk Requirement #${res.id} broadcasted to capacity-matched artisans!`);
              }}
              className="px-6 py-3 rounded-full bg-terracotta text-white font-semibold text-sm"
            >
              Broadcast Requirement &amp; Generate Collective Split
            </button>
          </div>

          <div className="space-y-4">
            {bulkReqs.map((b) => (
              <div key={b.id} className="bg-white rounded-3xl border border-sand p-6 space-y-4">
                <div className="flex flex-wrap justify-between items-start gap-2">
                  <div>
                    <h3 className="font-serif text-xl font-bold text-espresso">{b.title}</h3>
                    <div className="text-xs text-walnut">Qty: {b.quantity} · Budget ₹{b.budget_per_unit}/unit · Due {b.target_deadline}</div>
                    {b.translated_summary_ta && <pre className="mt-2 text-xs font-tamil bg-ivory p-3 rounded-xl border border-sand whitespace-pre-wrap">{b.translated_summary_ta}</pre>}
                  </div>
                  <span className="px-3 py-1 rounded-full bg-cream text-xs font-bold uppercase text-terracotta">{b.status}</span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {(b.allocations || []).map((a: any) => (
                    <div key={a.id} className="p-3 rounded-2xl bg-ivory border border-sand text-xs space-y-1">
                      <div className="font-bold text-espresso">{a.artisan_name} ({a.village})</div>
                      <div>Share: <strong>{a.proposed_quantity} units</strong> · Decision: <strong className="uppercase text-terracotta">{a.artisan_decision}</strong></div>
                      <PromiseConfidenceBadge level={a.promise_confidence_level} />
                    </div>
                  ))}
                </div>

                {(b.quotations || []).map((qt: any) => (
                  <div key={qt.id} className="p-4 rounded-2xl bg-cream border border-gold flex flex-wrap justify-between items-center gap-3">
                    <div className="text-xs space-y-1">
                      <div className="font-bold text-espresso text-sm">Consolidated Quote v{qt.version}: ₹{qt.total_amount.toLocaleString()} ({qt.total_quantity} units @ ₹{qt.unit_price})</div>
                      <PromiseConfidenceBadge level={qt.promise_confidence_level} explanation={qt.promise_confidence_explanation} />
                    </div>
                    {qt.status !== "accepted" && (
                      <button
                        onClick={async () => {
                          const ord = await apiFetch(`/api/quotations/${qt.id}/confirm-order`, { method: "POST" });
                          loadAll();
                          notify(`Order ${ord.order_code} confirmed!`);
                        }}
                        className="px-5 py-2 rounded-full bg-espresso text-gold text-xs font-bold"
                      >
                        Confirm Collective Order
                      </button>
                    )}
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* WHAT-IF ORDER STUDIO */}
      {tab === "whatif" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-6">
          <div>
            <span className="text-xs font-bold uppercase text-terracotta">Pre-Commitment Simulation (Does Not Alter Orders)</span>
            <h2 className="font-serif text-2xl font-bold text-espresso mt-1">What-If Order Studio</h2>
            <p className="text-sm text-walnut">
              Adjust quantity (e.g. 1,000 → 1,200), delivery window, customization, or material tier to preview real production consequences before committing.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-4 bg-ivory p-5 rounded-2xl border border-sand">
            <div>
              <label className="text-xs font-bold text-walnut">Quantity ({wiQty})</label>
              <input type="range" min={100} max={2000} step={50} value={wiQty} onChange={(e) => { const v = Number(e.target.value); setWiQty(v); runWhatIf(v, wiDays, wiCustom, wiMat, wiPkg); }} className="w-full accent-terracotta mt-2" />
            </div>
            <div>
              <label className="text-xs font-bold text-walnut">Deadline ({wiDays} days)</label>
              <input type="range" min={10} max={90} step={2} value={wiDays} onChange={(e) => { const v = Number(e.target.value); setWiDays(v); runWhatIf(wiQty, v, wiCustom, wiMat, wiPkg); }} className="w-full accent-terracotta mt-2" />
            </div>
            <div>
              <label className="text-xs font-bold text-walnut">Customization</label>
              <select value={wiCustom} onChange={(e) => { setWiCustom(e.target.value); runWhatIf(wiQty, wiDays, e.target.value, wiMat, wiPkg); }} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-white text-xs">
                <option value="standard">Standard</option>
                <option value="moderate">Moderate Motif</option>
                <option value="bespoke">Bespoke Initials</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-bold text-walnut">Material Tier</label>
              <select value={wiMat} onChange={(e) => { setWiMat(e.target.value); runWhatIf(wiQty, wiDays, wiCustom, e.target.value, wiPkg); }} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-white text-xs">
                <option value="standard_cotton">Standard Cotton</option>
                <option value="organic_cotton">Organic Cotton</option>
                <option value="silk_blend">Silk Blend</option>
              </select>
            </div>
            <div>
              <label className="text-xs font-bold text-walnut">Packaging</label>
              <select value={wiPkg} onChange={(e) => { setWiPkg(e.target.value); runWhatIf(wiQty, wiDays, wiCustom, wiMat, e.target.value); }} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-white text-xs">
                <option value="standard_eco">Eco Kraft</option>
                <option value="gift_box">Heritage Gift Box</option>
                <option value="export_crate">Export Crate</option>
              </select>
            </div>
          </div>

          {wiResult && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-4 rounded-2xl bg-cream border border-sand">
                  <div className="text-xs text-walnut">Revised Unit Cost</div>
                  <div className="font-serif text-2xl font-bold text-espresso">₹{wiResult.revised_unit_cost}</div>
                </div>
                <div className="p-4 rounded-2xl bg-cream border border-sand">
                  <div className="text-xs text-walnut">Total Quotation</div>
                  <div className="font-serif text-2xl font-bold text-espresso">₹{wiResult.revised_total_quotation?.toLocaleString()}</div>
                </div>
                <div className="p-4 rounded-2xl bg-cream border border-sand">
                  <div className="text-xs text-walnut">Production Days Needed</div>
                  <div className="font-serif text-2xl font-bold text-espresso">{wiResult.production_days_required} days</div>
                </div>
                <div className="p-4 rounded-2xl bg-cream border border-sand">
                  <div className="text-xs text-walnut">Feasibility</div>
                  <div className={`font-serif text-2xl font-bold ${wiResult.feasible ? "text-olive" : "text-terracotta"}`}>
                    {wiResult.feasible ? "Feasible" : "Tight / Bottleneck"}
                  </div>
                </div>
              </div>

              <PromiseConfidenceBadge
                level={wiResult.promise_confidence?.level}
                score={wiResult.promise_confidence?.score}
                explanation={wiResult.promise_confidence?.explanation_en}
              />

              {(wiResult.bottlenecks || []).length > 0 && (
                <div className="p-4 rounded-2xl bg-red-50 border border-terracotta text-xs text-red-900">
                  <strong>Bottlenecks Detected:</strong> {wiResult.bottlenecks.join(" · ")}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {(wiResult.artisan_allocation_preview || []).map((a: any) => (
                  <div key={a.artisan_id} className="p-3 rounded-2xl bg-ivory border border-sand text-xs">
                    <div className="font-bold text-espresso">{a.artisan_name} ({a.village})</div>
                    <div>Simulated Share: <strong>{a.simulated_qty} units</strong> ({a.utilization_pct}% load)</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* SMART ARTISAN MATCHING */}
      {tab === "matching" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
          <h2 className="font-serif text-2xl font-bold text-espresso">Buyer Intent Matching (Explainable Scores)</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {matches.map((m) => (
              <div key={m.artisan_id} className="p-5 rounded-2xl bg-ivory border border-sand space-y-2">
                <div className="flex justify-between items-center">
                  <div className="font-serif text-xl font-bold text-espresso">{m.display_name} ({m.village})</div>
                  <span className="px-3 py-1 rounded-full bg-espresso text-gold text-xs font-bold">{m.match_score}% Fit</span>
                </div>
                <div className="text-xs text-walnut">{m.primary_craft} · {m.weekly_capacity_units} u/wk</div>
                <ul className="text-xs text-walnut list-disc pl-4">
                  {(m.reasons || []).map((r: string, i: number) => <li key={i}>{r}</li>)}
                </ul>
                <PromiseConfidenceBadge level={m.promise_confidence?.level} explanation={m.promise_confidence?.explanation_en} />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* CRAFT BRIEF TRANSLATOR */}
      {tab === "design" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-5">
          <h2 className="font-serif text-2xl font-bold text-espresso">Custom Design Studio · Craft Brief Translator</h2>
          <p className="text-xs text-walnut">
            Upload a moodboard or reference photo and describe your vision. Gemini translates it into a structured AI draft production brief + Tamil summary for artisan feasibility review.
          </p>
          <textarea rows={3} value={moodNotes} onChange={(e) => setMoodNotes(e.target.value)} className="w-full p-3 rounded-2xl border border-sand bg-ivory text-sm" />
          <div className="flex flex-wrap items-center gap-3">
            <input
              type="file"
              accept="image/*"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (!f) return;
                const up = await uploadFile(f, "moodboards", true);
                setMoodImg(up.url);
              }}
              className="text-xs"
            />
            <button
              onClick={async () => {
                await apiFetch("/api/design-studio/translate-brief", {
                  method: "POST",
                  body: JSON.stringify({ buyer_mood_notes: moodNotes, reference_image_url: moodImg || null }),
                });
                loadAll();
                notify("AI Draft Craft Brief created! Awaiting artisan feasibility review.");
              }}
              className="px-5 py-2.5 rounded-full bg-terracotta text-white text-xs font-semibold"
            >
              Translate Moodboard to Production Brief
            </button>
          </div>
          <div className="space-y-4">
            {briefs.map((b) => (
              <div key={b.id} className="p-4 rounded-2xl bg-ivory border border-sand text-xs space-y-2">
                <div className="flex justify-between font-bold text-espresso">
                  <span>Brief #{b.id} · Status: {b.artisan_review_status}</span>
                  <span className="text-terracotta">{b.ai_draft_brief?.estimated_cost_band_inr}</span>
                </div>
                <p>{b.ai_draft_brief?.visual_description}</p>
                <div className="font-tamil text-walnut">{b.tamil_summary}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ORDERS & CHANGE IMPACT ANALYZER */}
      {tab === "orders" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Order Change Impact Analyzer (Post-Confirmation)</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <select value={ciOrderId || ""} onChange={(e) => setCiOrderId(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm">
                {orders.map((o) => <option key={o.id} value={o.id}>{o.order_code} ({o.quantity} u)</option>)}
              </select>
              <input type="number" value={ciNewQty} onChange={(e) => setCiNewQty(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" placeholder="New Quantity" />
              <input value={ciNewColor} onChange={(e) => setCiNewColor(e.target.value)} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" placeholder="New Colour" />
            </div>
            <button
              onClick={async () => {
                if (!ciOrderId) return;
                const res = await apiFetch(`/api/orders/${ciOrderId}/change-impact`, {
                  method: "POST",
                  body: JSON.stringify({ new_quantity: ciNewQty, new_color_spec: ciNewColor, apply_as_pending_version: false }),
                });
                setCiResult(res);
              }}
              className="px-5 py-2.5 rounded-full bg-espresso text-ivory text-xs font-semibold"
            >
              Simulate Post-Order Change Cost &amp; Delay
            </button>
            {ciResult && (
              <div className="p-4 rounded-2xl bg-cream border border-gold text-xs space-y-1">
                <div className="font-bold text-espresso">{ciResult.summary_en}</div>
                <div className="font-tamil text-walnut">{ciResult.summary_ta}</div>
                <div className="pt-1">Revised Total: <strong>₹{ciResult.revised_total_quotation?.toLocaleString()}</strong> · New Delivery: <strong>{ciResult.suggested_delivery_deadline}</strong></div>
              </div>
            )}
          </div>

          {orders.map((o) => (
            <div key={o.id} className="bg-white rounded-3xl border border-sand p-6 space-y-3">
              <div className="flex justify-between items-center">
                <div>
                  <span className="text-xs font-bold text-terracotta">{o.order_code}</span>
                  <h3 className="font-serif text-xl font-bold text-espresso">{o.title}</h3>
                </div>
                <span className="font-bold text-olive">{o.progress_pct}% Complete</span>
              </div>
              {(o.delay_warnings || []).map((w: any, i: number) => (
                <div key={i} className="p-3 rounded-xl bg-red-50 border border-terracotta text-xs text-red-900 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 shrink-0" />
                  <span>{w.reason} — Suggested recovery: {w.recovery_options[0]}</span>
                </div>
              ))}
            </div>
          ))}
        </div>
      )}

      {/* MY ENQUIRIES */}
      {tab === "enquiries" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
          <h2 className="font-serif text-2xl font-bold text-espresso">My Product Enquiries</h2>
          {enquiries.map((e) => (
            <div key={e.id} className="p-4 rounded-2xl bg-ivory border border-sand text-sm flex justify-between items-center">
              <div>
                <div className="font-bold text-espresso">{e.product_title} → {e.artisan_name}</div>
                <div className="text-xs text-walnut">Qty {e.requested_quantity} @ ₹{e.offered_unit_price} · Reply: {e.artisan_reply || "Awaiting artisan review"}</div>
              </div>
              <span className="px-3 py-1 rounded-full bg-white border border-sand text-xs font-bold uppercase">{e.status}</span>
            </div>
          ))}
        </div>
      )}
    </DashboardShell>
  );
};
