import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Bookmark,
  ClipboardList,
  LayoutDashboard,
  MessageSquare,
  Palette,
  QrCode,
  Search,
  Send,
  Settings,
  Sliders,
  Users,
} from "lucide-react";
import { DashboardShell, NavTab } from "../../components/common/DashboardShell";
import { EvidenceBadge, PromiseConfidenceBadge } from "../../components/common/Badges";
import { resolveArtisanPortrait, resolveProductImage } from "../../config/craftMedia";
import { useAuth } from "../../context/AuthContext";
import { AppLanguage, SUPPORTED_LANGUAGES } from "../../i18n/translations";
import { apiFetch, uploadFile } from "../../lib/api";
import { AssistantChat } from "../../components/kalai/AssistantChat";
import { KalaiMap } from "../../components/kalai/KalaiMap";
import { AckList, BuyerCancelPanel, CollabWorkspaceList } from "../../components/kalai/CollabWorkspace";
import { Bot, Map as MapIcon } from "lucide-react";

export const BuyerStudio: React.FC = () => {
  const { user, lang, setLang, tk } = useAuth();
  const [tab, setTab] = useState("overview");
  const [products, setProducts] = useState<any[]>([]);
  const [artisans, setArtisans] = useState<any[]>([]);
  const [enquiries, setEnquiries] = useState<any[]>([]);
  const [bulkReqs, setBulkReqs] = useState<any[]>([]);
  const [matches, setMatches] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [briefs, setBriefs] = useState<any[]>([]);
  const [searchQ, setSearchQ] = useState("");
  const [toast, setToast] = useState("");
  const [savedIds, setSavedIds] = useState<number[]>(() => {
    try {
      return JSON.parse(localStorage.getItem("kalai_saved_products") || "[]");
    } catch {
      return [];
    }
  });

  // Quick Enquiry Modal
  const [enqProd, setEnqProd] = useState<any | null>(null);
  const [enqQty, setEnqQty] = useState(25);
  const [enqPrice, setEnqPrice] = useState(1150);

  // Bulk Requirement inside My Enquiries
  const [showBulkForm, setShowBulkForm] = useState(false);
  const [bulkTitle, setBulkTitle] = useState("500 Embroidered Heritage Cotton Bags");
  const [bulkPrompt, setBulkPrompt] = useState(
    "Need 500 hand-embroidered organic cotton bags in rustic terracotta trim within 35 days."
  );
  const [bulkQty, setBulkQty] = useState(500);
  const [bulkBudget, setBulkBudget] = useState(1180);
  const [bulkDeadline, setBulkDeadline] = useState(() => new Date(Date.now() + 35 * 86400000).toISOString().slice(0, 10));

  // Custom Design Brief Translator inside My Enquiries
  const [showDesignTool, setShowDesignTool] = useState(false);
  const [moodNotes, setMoodNotes] = useState(
    "Earthy Kanchipuram temple-border cotton tote with subtle gold zari accent and hand-stitched lotus motif."
  );
  const [moodImg, setMoodImg] = useState("");

  // What-If Order Studio inside Orders
  const [wiQty, setWiQty] = useState(1000);
  const [wiDays, setWiDays] = useState(30);
  const [wiCustom, setWiCustom] = useState("standard");
  const [wiMat, setWiMat] = useState("organic_cotton");
  const [wiPkg, setWiPkg] = useState("standard_eco");
  const [wiResult, setWiResult] = useState<any | null>(null);

  // Change Impact inside Orders
  const [ciOrderId, setCiOrderId] = useState<number | null>(null);
  const [ciNewQty, setCiNewQty] = useState(260);
  const [ciNewColor, setCiNewColor] = useState("Deep Terracotta & Antique Gold");
  const [ciResult, setCiResult] = useState<any | null>(null);

  const notify = (m: string) => {
    setToast(m);
    setTimeout(() => setToast(""), 4500);
  };

  const loadAll = async () => {
    try {
      const [prods, arts, enqs, bulks, mts, ords, bfs] = await Promise.all([
        apiFetch<any[]>("/api/marketplace/products"),
        apiFetch<any[]>("/api/marketplace/artisans"),
        apiFetch<any[]>("/api/enquiries"),
        apiFetch<any[]>("/api/bulk-requirements"),
        apiFetch<any[]>("/api/matching/recommendations?craft_category=Embroidered+Bags&quantity=200"),
        apiFetch<any[]>("/api/orders"),
        apiFetch<any[]>("/api/design-studio/briefs"),
      ]);
      setProducts(prods);
      setArtisans(arts);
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

  const toggleSave = (id: number) => {
    const next = savedIds.includes(id) ? savedIds.filter((x) => x !== id) : [...savedIds, id];
    setSavedIds(next);
    localStorage.setItem("kalai_saved_products", JSON.stringify(next));
  };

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
    if (tab === "orders" && !wiResult) runWhatIf();
  }, [tab]);

  // Clean 7-section Buyer Navigation
  const tabs: NavTab[] = [
    { id: "overview", label: tk("studio.overview"), icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: "explore", label: tk("buyer.explore"), icon: <Search className="w-4 h-4" /> },
    { id: "artisans", label: tk("buyer.artisans"), icon: <Users className="w-4 h-4" /> },
    { id: "enquiries", label: tk("buyer.enquiries"), icon: <MessageSquare className="w-4 h-4" /> },
    { id: "orders", label: tk("studio.orders"), icon: <ClipboardList className="w-4 h-4" /> },
    { id: "saved", label: tk("buyer.saved"), icon: <Bookmark className="w-4 h-4" /> },
    { id: "assistant", label: "AI Assistant", icon: <Bot className="w-4 h-4" /> },
    { id: "map", label: "Artisan Map", icon: <MapIcon className="w-4 h-4" /> },
    { id: "settings", label: tk("studio.settings"), icon: <Settings className="w-4 h-4" /> },
  ];

  const filteredProducts = products.filter((p) => {
    if (!searchQ.trim()) return true;
    const hay = `${p.title_en} ${p.category} ${p.artisan?.display_name || ""} ${p.artisan?.village || ""}`.toLowerCase();
    return hay.includes(searchQ.toLowerCase());
  });

  const savedProducts = products.filter((p) => savedIds.includes(p.id));

  return (
    <DashboardShell
      roleTitle="Buyer Studio"
      welcomeHeading={tk("buyer.welcome")}
      welcomeSubtext={tk("buyer.sub")}
      tabs={tabs}
      activeTab={tab}
      onTabChange={setTab}
    >
      {toast && <div className="p-4 rounded-2xl bg-espresso text-gold text-sm font-medium">{toast}</div>}

      {/* 1. OVERVIEW */}
      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Available Crafts</div>
              <div className="font-serif text-2xl font-bold text-espresso">{products.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Active Enquiries &amp; RFQs</div>
              <div className="font-serif text-2xl font-bold text-espresso">{enquiries.length + bulkReqs.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Confirmed Orders</div>
              <div className="font-serif text-2xl font-bold text-espresso">{orders.length}</div>
            </div>
            <div className="bg-white rounded-2xl border border-sand p-4">
              <div className="text-xs text-walnut">Saved Crafts</div>
              <div className="font-serif text-2xl font-bold text-espresso">{savedProducts.length}</div>
            </div>
          </div>

          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-serif text-2xl font-bold text-espresso">Verified Crafts Ready to Source</h2>
              <button onClick={() => setTab("explore")} className="text-sm font-semibold text-terracotta hover:underline">
                Explore All →
              </button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {products.slice(0, 4).map((p) => (
                <div key={p.id} className="p-4 rounded-2xl bg-ivory border border-sand flex gap-4">
                  <img src={resolveProductImage(p)} alt={p.title_en} className="w-24 h-24 rounded-xl object-cover shrink-0" />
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

      {/* 2. EXPLORE CRAFTS */}
      {tab === "explore" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-4 flex gap-3">
            <div className="flex-1 relative">
              <Search className="w-4 h-4 text-walnut absolute left-4 top-3" />
              <input
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Search crafts, villages, or materials..."
                className="w-full pl-11 pr-4 py-2 rounded-full border border-sand bg-ivory text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredProducts.map((p) => {
              const saved = savedIds.includes(p.id);
              return (
                <div key={p.id} className="bg-white rounded-3xl border border-sand overflow-hidden shadow-sm flex flex-col">
                  <div className="aspect-[4/3] bg-cream relative">
                    <img src={resolveProductImage(p)} alt={p.title_en} className="w-full h-full object-cover" />
                    <button
                      onClick={() => toggleSave(p.id)}
                      className={`absolute top-3 right-3 p-2 rounded-full border ${
                        saved ? "bg-terracotta text-white border-terracotta" : "bg-white/90 text-espresso border-sand"
                      }`}
                      aria-label="Save craft"
                    >
                      <Bookmark className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="p-5 flex-1 flex flex-col justify-between space-y-3">
                    <div>
                      <div className="text-xs font-semibold text-terracotta">{p.artisan?.display_name} · {p.artisan?.village}</div>
                      <h3 className="font-serif text-lg font-bold text-espresso mt-0.5">{p.title_en}</h3>
                      <div className="mt-2"><EvidenceBadge status={p.evidence_items?.[0]?.evidence_status || "DECLARED"} /></div>
                    </div>
                    <div className="pt-3 border-t border-sand flex items-center justify-between">
                      <span className="font-bold text-lg text-espresso">₹{p.selling_price?.toLocaleString()}</span>
                      <div className="flex gap-2">
                        {p.passport_code && (
                          <Link to={`/passport/${p.passport_code}`} className="px-3 py-1.5 rounded-full bg-ivory border border-sand text-xs font-semibold">
                            Passport
                          </Link>
                        )}
                        <button
                          onClick={() => {
                            setEnqProd(p);
                            setEnqPrice(p.selling_price);
                          }}
                          className="px-4 py-1.5 rounded-full bg-terracotta text-white text-xs font-semibold inline-flex items-center gap-1"
                        >
                          <Send className="w-3.5 h-3.5" /> Enquire
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 3. DISCOVER ARTISANS (with Smart Matching insights) */}
      {tab === "artisans" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {artisans.map((a) => {
              const match = matches.find((m) => m.artisan_id === a.id);
              return (
                <div key={a.id} className="bg-white rounded-3xl border border-sand overflow-hidden shadow-sm flex flex-col">
                  <div className="aspect-[4/3] bg-cream relative">
                    <img src={resolveArtisanPortrait(a)} alt={a.display_name} className="w-full h-full object-cover object-top" />
                    {match && (
                      <span className="absolute top-3 right-3 px-3 py-1 rounded-full bg-espresso text-gold text-xs font-bold">
                        {match.match_score}% Match
                      </span>
                    )}
                  </div>
                  <div className="p-5 space-y-2 flex-1 flex flex-col justify-between">
                    <div>
                      <h3 className="font-serif text-xl font-bold text-espresso">{a.display_name}</h3>
                      <div className="text-xs text-walnut">{a.village}, {a.district} · {a.primary_craft}</div>
                      <p className="text-xs text-walnut mt-2">{a.bio_en}</p>
                    </div>
                    {match && (
                      <div className="pt-2 border-t border-sand">
                        <PromiseConfidenceBadge level={match.promise_confidence?.level} />
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 4. MY ENQUIRIES (Includes Bulk Requirements, Quotations & Custom Design Tool) */}
      {tab === "enquiries" && (
        <div className="space-y-6">
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => setShowBulkForm(!showBulkForm)}
              className="px-5 py-2.5 rounded-full bg-terracotta text-white text-sm font-semibold"
            >
              {showBulkForm ? "Hide Bulk Requirement Form" : "+ Post Bulk Requirement"}
            </button>
            <button
              onClick={() => setShowDesignTool(!showDesignTool)}
              className="px-5 py-2.5 rounded-full bg-espresso text-ivory text-sm font-semibold inline-flex items-center gap-1.5"
            >
              <Palette className="w-4 h-4 text-gold" /> {showDesignTool ? "Hide Design Brief Translator" : "Custom Design Brief Tool"}
            </button>
          </div>

          {showBulkForm && (
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
              <h2 className="font-serif text-xl font-bold text-espresso">Post Bulk Requirement</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input value={bulkTitle} onChange={(e) => setBulkTitle(e.target.value)} className="px-4 py-2.5 rounded-xl border border-sand bg-ivory text-sm" placeholder="Requirement Title" />
                <div className="grid grid-cols-3 gap-2">
                  <input type="number" value={bulkQty} onChange={(e) => setBulkQty(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
                  <input type="number" value={bulkBudget} onChange={(e) => setBulkBudget(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
                  <input type="date" value={bulkDeadline} onChange={(e) => setBulkDeadline(e.target.value)} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
                </div>
              </div>
              <textarea rows={3} value={bulkPrompt} onChange={(e) => setBulkPrompt(e.target.value)} className="w-full p-3 rounded-2xl border border-sand bg-ivory text-sm" />
              <button
                onClick={async () => {
                  const res = await apiFetch("/api/bulk-requirements", {
                    method: "POST",
                    body: JSON.stringify({ title: bulkTitle, raw_prompt: bulkPrompt, quantity: Number(bulkQty), budget_per_unit: Number(bulkBudget), target_deadline: bulkDeadline }),
                  });
                  setShowBulkForm(false);
                  loadAll();
                  notify(`Bulk Requirement #${res.id} shared with matching artisans.`);
                }}
                className="px-6 py-2.5 rounded-full bg-terracotta text-white font-semibold text-sm"
              >
                Broadcast &amp; Match Artisans
              </button>
            </div>
          )}

          {showDesignTool && (
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
              <h2 className="font-serif text-xl font-bold text-espresso">Custom Design Brief Translator</h2>
              <textarea rows={3} value={moodNotes} onChange={(e) => setMoodNotes(e.target.value)} className="w-full p-3 rounded-2xl border border-sand bg-ivory text-sm" />
              <div className="flex flex-wrap items-center gap-3">
                <input type="file" accept="image/*" onChange={async (e) => { const f = e.target.files?.[0]; if (f) { const up = await uploadFile(f, "moodboards", true); setMoodImg(up.url); } }} className="text-xs" />
                <button
                  onClick={async () => {
                    await apiFetch("/api/design-studio/translate-brief", {
                      method: "POST",
                      body: JSON.stringify({ buyer_mood_notes: moodNotes, reference_image_url: moodImg || null }),
                    });
                    loadAll();
                    notify("AI Draft Craft Brief sent for artisan review.");
                  }}
                  className="px-5 py-2 rounded-full bg-espresso text-ivory text-xs font-semibold"
                >
                  Translate to Craft Brief
                </button>
              </div>
              {briefs.slice(0, 2).map((b) => (
                <div key={b.id} className="p-3 rounded-2xl bg-ivory border border-sand text-xs">
                  <strong>Brief #{b.id} ({b.artisan_review_status}):</strong> {b.ai_draft_brief?.visual_description}
                </div>
              ))}
            </div>
          )}

          {/* Quotations & Bulk Requirements */}
          <div className="space-y-4">
            {bulkReqs.map((b) => (
              <div key={b.id} className="bg-white rounded-3xl border border-sand p-6 space-y-3">
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="font-serif text-xl font-bold text-espresso">{b.title}</h3>
                    <div className="text-xs text-walnut">Qty: {b.quantity} · Budget ₹{b.budget_per_unit}/unit · Due {b.target_deadline}</div>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-cream text-xs font-bold uppercase text-terracotta">{b.status}</span>
                </div>
                {(b.quotations || []).map((qt: any) => (
                  <div key={qt.id} className="p-4 rounded-2xl bg-cream border border-gold flex flex-wrap justify-between items-center gap-3">
                    <div className="text-xs space-y-1">
                      <div className="font-bold text-espresso text-sm">Quotation v{qt.version}: ₹{qt.total_amount.toLocaleString()} ({qt.total_quantity} u @ ₹{qt.unit_price})</div>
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
                        Confirm Order
                      </button>
                    )}
                  </div>
                ))}
              </div>
            ))}
          </div>

          <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
            <h3 className="font-serif text-xl font-bold text-espresso">Product Enquiries</h3>
            {enquiries.map((e) => (
              <div key={e.id} className="p-4 rounded-2xl bg-ivory border border-sand text-sm flex justify-between items-center">
                <div>
                  <div className="font-bold text-espresso">{e.product_title} → {e.artisan_name}</div>
                  <div className="text-xs text-walnut">Qty {e.requested_quantity} @ ₹{e.offered_unit_price} · {e.artisan_reply || "Awaiting artisan response"}</div>
                </div>
                <span className="px-3 py-1 rounded-full bg-white border border-sand text-xs font-bold uppercase">{e.status}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 5. ORDERS (Production Tracking + What-If Simulator + Change Impact Analyzer) */}
      {tab === "orders" && (
        <div className="space-y-6">
          {orders.map((o) => (
            <div key={o.id} className="bg-white rounded-3xl border border-sand p-6 space-y-3">
              <div className="flex justify-between items-center">
                <div>
                  <span className="text-xs font-bold text-terracotta">{o.order_code}</span>
                  <h3 className="font-serif text-xl font-bold text-espresso">{o.title}</h3>
                  <div className="text-xs text-walnut">Qty {o.quantity} · Total ₹{o.total_amount?.toLocaleString()} · Due {o.delivery_deadline}</div>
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

          {/* What-If Pre-Order Simulator */}
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-5">
            <div className="flex items-center gap-2">
              <Sliders className="w-5 h-5 text-terracotta" />
              <h2 className="font-serif text-xl font-bold text-espresso">What-If Order Studio (Preview Before Ordering)</h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-5 gap-4 bg-ivory p-4 rounded-2xl border border-sand">
              <div><label className="text-xs font-bold text-walnut">Quantity ({wiQty})</label><input type="range" min={100} max={2000} step={50} value={wiQty} onChange={(e) => { const v = Number(e.target.value); setWiQty(v); runWhatIf(v, wiDays, wiCustom, wiMat, wiPkg); }} className="w-full accent-terracotta mt-2" /></div>
              <div><label className="text-xs font-bold text-walnut">Deadline ({wiDays} days)</label><input type="range" min={10} max={90} step={2} value={wiDays} onChange={(e) => { const v = Number(e.target.value); setWiDays(v); runWhatIf(wiQty, v, wiCustom, wiMat, wiPkg); }} className="w-full accent-terracotta mt-2" /></div>
              <div>
                <label className="text-xs font-bold text-walnut">Customization</label>
                <select value={wiCustom} onChange={(e) => { setWiCustom(e.target.value); runWhatIf(wiQty, wiDays, e.target.value, wiMat, wiPkg); }} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-white text-xs">
                  <option value="standard">Standard</option><option value="moderate">Moderate Motif</option><option value="bespoke">Bespoke</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-bold text-walnut">Material</label>
                <select value={wiMat} onChange={(e) => { setWiMat(e.target.value); runWhatIf(wiQty, wiDays, wiCustom, e.target.value, wiPkg); }} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-white text-xs">
                  <option value="standard_cotton">Standard Cotton</option><option value="organic_cotton">Organic Cotton</option><option value="silk_blend">Silk Blend</option>
                </select>
              </div>
              <div>
                <label className="text-xs font-bold text-walnut">Packaging</label>
                <select value={wiPkg} onChange={(e) => { setWiPkg(e.target.value); runWhatIf(wiQty, wiDays, wiCustom, wiMat, e.target.value); }} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-white text-xs">
                  <option value="standard_eco">Eco Kraft</option><option value="gift_box">Gift Box</option><option value="export_crate">Export Crate</option>
                </select>
              </div>
            </div>
            {wiResult && (
              <div className="space-y-3">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-cream">Unit Cost: <strong className="text-base">₹{wiResult.revised_unit_cost}</strong></div>
                  <div className="p-3 rounded-xl bg-cream">Total Quote: <strong className="text-base">₹{wiResult.revised_total_quotation?.toLocaleString()}</strong></div>
                  <div className="p-3 rounded-xl bg-cream">Days Needed: <strong className="text-base">{wiResult.production_days_required} days</strong></div>
                  <div className="p-3 rounded-xl bg-cream">Feasibility: <strong className="text-base">{wiResult.feasible ? "Feasible" : "Tight"}</strong></div>
                </div>
                <PromiseConfidenceBadge level={wiResult.promise_confidence?.level} score={wiResult.promise_confidence?.score} explanation={wiResult.promise_confidence?.explanation_en} />
              </div>
            )}
          </div>

          {/* Post-Order Change Impact Analyzer */}
          {orders.length > 0 && (
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
              <h2 className="font-serif text-xl font-bold text-espresso">Post-Order Change Impact Analyzer</h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <select value={ciOrderId || ""} onChange={(e) => setCiOrderId(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm">
                  {orders.map((o) => <option key={o.id} value={o.id}>{o.order_code} ({o.quantity} u)</option>)}
                </select>
                <input type="number" value={ciNewQty} onChange={(e) => setCiNewQty(Number(e.target.value))} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
                <input value={ciNewColor} onChange={(e) => setCiNewColor(e.target.value)} className="px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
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
                Analyze Change Cost &amp; Timeline
              </button>
              {ciResult && (
                <div className="p-4 rounded-2xl bg-cream border border-gold text-xs space-y-1">
                  <div className="font-bold text-espresso">{ciResult.summary_en}</div>
                  <div>Revised Total: <strong>₹{ciResult.revised_total_quotation?.toLocaleString()}</strong> · Suggested Deadline: <strong>{ciResult.suggested_delivery_deadline}</strong></div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* 6. SAVED ITEMS */}
      {tab === "saved" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
          <h2 className="font-serif text-2xl font-bold text-espresso">Saved Crafts</h2>
          {savedProducts.length === 0 ? (
            <div className="py-10 text-center text-sm text-walnut space-y-3">
              <p>You haven’t saved any crafts yet. Bookmark items from Explore Crafts to shortlist them here.</p>
              <button onClick={() => setTab("explore")} className="px-5 py-2 rounded-full bg-terracotta text-white text-xs font-semibold">
                Browse Crafts
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {savedProducts.map((p) => (
                <div key={p.id} className="p-4 rounded-2xl bg-ivory border border-sand flex gap-4 items-center">
                  <img src={resolveProductImage(p)} alt={p.title_en} className="w-20 h-20 rounded-xl object-cover shrink-0" />
                  <div className="flex-1 min-w-0">
                    <div className="font-serif font-bold text-espresso truncate">{p.title_en}</div>
                    <div className="text-xs text-walnut">{p.artisan?.display_name} · ₹{p.selling_price}</div>
                    <div className="flex gap-2 mt-2">
                      <button onClick={() => { setEnqProd(p); setEnqPrice(p.selling_price); }} className="px-3 py-1 rounded-full bg-terracotta text-white text-xs font-semibold">Enquire</button>
                      <button onClick={() => toggleSave(p.id)} className="px-3 py-1 rounded-full border border-sand bg-white text-xs">Remove</button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 7. SETTINGS */}
      {tab === "orders" && (
        <div className="space-y-6">
          <CollabWorkspaceList role="buyer" />
          <BuyerCancelPanel />
          <AckList />
        </div>
      )}
      {tab === "enquiries" && <AckList />}
      {tab === "assistant" && <AssistantChat kind="buyer" defaultLanguage={lang} />}
      {tab === "map" && <KalaiMap mode="buyer" />}

      {tab === "settings" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-4 max-w-xl">
          <h2 className="font-serif text-2xl font-bold text-espresso">Buyer Studio Settings</h2>
          <div className="text-sm text-walnut">
            <div><strong>Account:</strong> {user?.full_name} ({user?.email})</div>
            <div><strong>Organization:</strong> {user?.buyer_profile?.organization_name || "Buyer Account"}</div>
          </div>
          <div>
            <label className="block text-xs font-bold uppercase text-walnut mb-1">Interface Language</label>
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value as AppLanguage)}
              className="w-full px-3 py-2.5 rounded-xl border border-sand bg-ivory text-sm font-semibold"
            >
              {SUPPORTED_LANGUAGES.map((opt) => (
                <option key={opt.code} value={opt.code}>{opt.nativeName} ({opt.englishName})</option>
              ))}
            </select>
          </div>
        </div>
      )}

      {/* Quick Enquiry Modal */}
      {enqProd && (
        <div className="fixed inset-0 z-50 bg-espresso/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl border border-sand max-w-md w-full p-6 shadow-2xl space-y-4">
            <h3 className="font-serif text-xl font-bold text-espresso">Enquire: {enqProd.title_en}</h3>
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs font-semibold text-walnut">Quantity</label><input type="number" value={enqQty} onChange={(e) => setEnqQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
              <div><label className="text-xs font-semibold text-walnut">Offer ₹/unit</label><input type="number" value={enqPrice} onChange={(e) => setEnqPrice(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
            </div>
            <div className="flex justify-end gap-2">
              <button onClick={() => setEnqProd(null)} className="px-4 py-2 rounded-full border border-sand text-xs">Cancel</button>
              <button
                onClick={async () => {
                  await apiFetch("/api/enquiries", {
                    method: "POST",
                    body: JSON.stringify({ product_id: enqProd.id, requested_quantity: enqQty, offered_unit_price: enqPrice, message_en: `Interested in ${enqQty} units.` }),
                  });
                  setEnqProd(null);
                  loadAll();
                  notify("Enquiry sent to artisan!");
                }}
                className="px-5 py-2 rounded-full bg-terracotta text-white text-xs font-semibold"
              >
                Send Enquiry
              </button>
            </div>
          </div>
        </div>
      )}
    </DashboardShell>
  );
};
