import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BookOpen,
  Calendar,
  ClipboardList,
  Coins,
  LayoutDashboard,
  MessageSquare,
  Mic,
  Package,
  Plus,
  QrCode,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  Volume2,
} from "lucide-react";
import { DashboardShell, NavTab } from "../../components/common/DashboardShell";
import { EvidenceBadge, PromiseConfidenceBadge } from "../../components/common/Badges";
import { resolveProductImage } from "../../config/craftMedia";
import { useAuth } from "../../context/AuthContext";
import { AppLanguage, SUPPORTED_LANGUAGES } from "../../i18n/translations";
import { apiFetch, uploadFile } from "../../lib/api";
import { AssistantChat } from "../../components/kalai/AssistantChat";
import { CraftStoryStudio, RescuePanel, TrustPassportPanel } from "../../components/kalai/ArtisanPanels";
import { KalaiMap } from "../../components/kalai/KalaiMap";
import { AckList, CollabWorkspaceList } from "../../components/kalai/CollabWorkspace";
import { FairPricePanel, WhatIfPanel } from "../../components/kalai/PricingTools";
import { BadgeCheck, Bot, Calculator, LifeBuoy, Map as MapIcon, Mic2 } from "lucide-react";

export const ArtisanStudio: React.FC = () => {
  const { user, lang, setLang, tk } = useAuth();
  const [tab, setTab] = useState("overview");

  const [products, setProducts] = useState<any[]>([]);
  const [enquiries, setEnquiries] = useState<any[]>([]);
  const [demandGroups, setDemandGroups] = useState<any[]>([]);
  const [allocations, setAllocations] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [capacity, setCapacity] = useState<any>({ weekly_baseline_units: 50, entries: [] });
  const [commitments, setCommitments] = useState<any[]>([]);
  const [ledger, setLedger] = useState<any>({ totals_by_status: {}, entries: [] });
  const [heritageRecords, setHeritageRecords] = useState<any[]>([]);
  const [verifications, setVerifications] = useState<any[]>([]);
  const [schemesInfo, setSchemesInfo] = useState<any>({ schemes: [], workshops: [] });
  const [toast, setToast] = useState("");

  // Contextual Voice-to-Business inside My Products
  const [showVoiceCreator, setShowVoiceCreator] = useState(false);
  const [voiceTranscript, setVoiceTranscript] = useState(
    "நான் காஞ்சிபுரத்தில் இயற்கை சாய பருத்தி நூலில் 5 மணி நேரத்தில் இந்த பூத்தையல் பையை நெய்து தைத்தேன்."
  );
  const [matCost, setMatCost] = useState(0); // no placeholder costs: artisan must enter real figures
  const [labCost, setLabCost] = useState(0);
  const [othCost, setOthCost] = useState(0);
  const [estHours, setEstHours] = useState(5);
  const [uploadedImgUrl, setUploadedImgUrl] = useState("");
  const [voiceDraft, setVoiceDraft] = useState<any | null>(null);
  const [finalPrice, setFinalPrice] = useState(1200);
  const [listening, setListening] = useState(false);

  // Profit Guardian inside Earnings
  const [pgOffer, setPgOffer] = useState(700);
  const [pgQty, setPgQty] = useState(40);
  const [pgResult, setPgResult] = useState<any | null>(null);

  // Voice-Bound Commitment inside Orders
  const [vbcQty, setVbcQty] = useState(250);
  const [vbcPrice, setVbcPrice] = useState(1100);
  const [vbcDeadline, setVbcDeadline] = useState(() => new Date(Date.now() + 28 * 86400000).toISOString().slice(0, 10));
  const [vbcTranscript, setVbcTranscript] = useState("250 பருத்திப் பைகள் ஒரு பை ₹1,100 விலையில் 28 நாளில் வழங்குவேன்.");
  const [activeVbc, setActiveVbc] = useState<any | null>(null);
  const [vbcPin, setVbcPin] = useState("4821");

  // Capacity Voice inside Collaboration
  const [voiceCapText, setVoiceCapText] = useState("I am unavailable from December 10 to 14 due to village festival.");
  const [voiceCapParsed, setVoiceCapParsed] = useState<any | null>(null);

  // Growth Coach inside Overview
  const [coachQ, setCoachQ] = useState("How many enquiries and capacity units do I have right now?");
  const [coachAns, setCoachAns] = useState<any | null>(null);

  // Heritage interview inside My Craft Story
  const [interview, setInterview] = useState<any | null>(null);
  const [ivAnswer, setIvAnswer] = useState("");

  // Verification inside Settings
  const [verifType, setVerifType] = useState("loom_photo");
  const [verifUrl, setVerifUrl] = useState("/uploads/demo/weaver_loom.jpg");
  const [verifNotes, setVerifNotes] = useState("");

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 4500);
  };

  const loadAll = async () => {
    try {
      const [prods, enqs, dgs, allocs, ords, cap, comms, led, her, vers, sch] = await Promise.all([
        apiFetch<any[]>("/api/artisan/products"),
        apiFetch<any[]>("/api/enquiries"),
        apiFetch<any[]>("/api/demand-groups"),
        apiFetch<any[]>("/api/artisan/allocations"),
        apiFetch<any[]>("/api/orders"),
        apiFetch<any>("/api/capacity/my"),
        apiFetch<any[]>("/api/commitments"),
        apiFetch<any>("/api/earnings/ledger"),
        apiFetch<any[]>("/api/heritage/records"),
        apiFetch<any[]>("/api/artisan/verification"),
        apiFetch<any>("/api/insights/schemes-and-workshops"),
      ]);
      setProducts(prods);
      setEnquiries(enqs);
      setDemandGroups(dgs);
      setAllocations(allocs);
      setOrders(ords);
      setCapacity(cap);
      setCommitments(comms);
      setLedger(led);
      setHeritageRecords(her);
      setVerifications(vers);
      setSchemesInfo(sch);
    } catch {
      // ignore per-endpoint failures
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const speechLocale = SUPPORTED_LANGUAGES.find((l) => l.code === lang)?.speechLocale || "en-IN";

  const startWebSpeech = (onResult: (text: string) => void) => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) {
      notify("Speech recognition is unavailable in this browser — please type or edit the transcript directly.");
      return;
    }
    const rec = new SR();
    rec.lang = speechLocale;
    rec.interimResults = false;
    setListening(true);
    rec.onresult = (ev: any) => {
      const txt = ev.results?.[0]?.[0]?.transcript || "";
      if (txt) onResult(txt);
      setListening(false);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  };

  const speakText = (text: string, ta = false) => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = ta ? "ta-IN" : speechLocale;
    window.speechSynthesis.speak(u);
  };

  const handleGenerateVoiceDraft = async () => {
    if (!(Number(matCost) > 0) || !(Number(labCost) > 0) || !(Number(estHours) > 0)) {
      notify("Enter your real material cost, labour cost and hours first — KALAI never prices with placeholder numbers.");
      return;
    }
    try {
      const res = await apiFetch("/api/ai/voice-to-product", {
        method: "POST",
        body: JSON.stringify({
          transcript: voiceTranscript,
          language: lang === "ta" ? "ta" : "en",
          material_cost: Number(matCost),
          labour_cost: Number(labCost),
          other_cost: Number(othCost),
          estimated_hours: Number(estHours),
          image_url: uploadedImgUrl || null,
        }),
      });
      setVoiceDraft(res);
      // The agent workflow returns its price band as `profit_guardian` (deterministic pricing agent).
      const band = res.profit_guardian || {};
      if (Number(band.suggested_min_price) > 0) setFinalPrice(Math.round(band.suggested_min_price));
      notify("Draft ready! Review Declared vs Observed details and approve to publish.");
    } catch (e: any) {
      notify(e.message);
    }
  };

  const handleApproveAndCreateProduct = async () => {
    if (!voiceDraft) return;
    if (!(Number(matCost) > 0) || !(Number(labCost) > 0) || !(Number(finalPrice) > 0)) {
      notify("Material cost, labour cost and your final price are required before publishing.");
      return;
    }
    const d = voiceDraft.draft;
    try {
      await apiFetch("/api/products", {
        method: "POST",
        body: JSON.stringify({
          title_en: d.title_en,
          title_ta: d.title_ta,
          description_en: d.description_en,
          description_ta: d.description_ta,
          category: d.category,
          craft_technique: d.craft_technique,
          materials_declared: d.materials_declared || [],
          specifications: d.specifications || {},
          tags: d.tags || [],
          keywords: d.keywords || [],
          material_cost: Number(matCost),
          labour_cost: Number(labCost),
          other_cost: Number(othCost),
          estimated_hours: Number(estHours),
          selling_price: Number(finalPrice),
          voice_transcript: voiceTranscript,
          ai_observed_notes: d.ai_observed_notes || [],
          image_urls: uploadedImgUrl ? [uploadedImgUrl] : [],
          artisan_approved: true,
        }),
      });
      setVoiceDraft(null);
      setShowVoiceCreator(false);
      await loadAll();
      notify("Product published with a verifiable Craft Passport QR code!");
    } catch (e: any) {
      notify(e.message);
    }
  };

  const runProfitCheck = async () => {
    if (!(Number(matCost) > 0) || !(Number(labCost) > 0)) {
      notify("Enter your real material and labour costs to run the profit check.");
      return;
    }
    const res = await apiFetch("/api/profit-guardian/calculate", {
      method: "POST",
      body: JSON.stringify({
        material_cost: Number(matCost),
        labour_cost: Number(labCost),
        other_cost: Number(othCost),
        offered_price: Number(pgOffer),
        quantity: Number(pgQty),
        estimated_hours: Number(estHours),
      }),
    });
    setPgResult(res);
  };

  const respondEnquiry = async (id: number, action: "accept" | "counter" | "decline") => {
    await apiFetch(`/api/enquiries/${id}/respond`, {
      method: "POST",
      body: JSON.stringify({
        action,
        reply_message:
          action === "counter"
            ? "Thank you! Below ₹850 does not cover material and handwork cost. Can offer ₹1,150/unit."
            : action === "accept"
            ? "Accepted — proceeding to capacity reservation."
            : "Declined due to cost or capacity.",
        counter_price: action === "counter" ? 1150 : undefined,
      }),
    });
    loadAll();
    notify(`Enquiry #${id} updated (${action}).`);
  };

  const decideAllocation = async (allocId: number, decision: "accepted" | "negotiating" | "declined", qty?: number) => {
    try {
      await apiFetch(`/api/allocations/${allocId}/decide`, {
        method: "POST",
        body: JSON.stringify({
          decision,
          accepted_quantity: qty,
          notes: decision === "accepted" ? "Confirmed via Artisan Studio" : "Requested adjustment",
        }),
      });
      loadAll();
      notify(`Allocation ${decision} and capacity updated.`);
    } catch (e: any) {
      notify(e.message);
    }
  };

  // Clean 8-section Artisan Navigation
  const tabs: NavTab[] = [
    { id: "overview", label: tk("studio.overview"), icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: "products", label: tk("studio.products"), icon: <Package className="w-4 h-4" /> },
    { id: "enquiries", label: tk("studio.enquiries"), icon: <MessageSquare className="w-4 h-4" /> },
    { id: "orders", label: tk("studio.orders"), icon: <ClipboardList className="w-4 h-4" /> },
    { id: "collaboration", label: tk("studio.collaboration"), icon: <Users className="w-4 h-4" /> },
    { id: "earnings", label: tk("studio.earnings"), icon: <Coins className="w-4 h-4" /> },
    { id: "story", label: tk("studio.story"), icon: <BookOpen className="w-4 h-4" /> },
    { id: "assistant", label: "AI Assistant", icon: <Bot className="w-4 h-4" /> },
    { id: "pricing", label: "Fair Price & What-If", icon: <Calculator className="w-4 h-4" /> },
    { id: "passport", label: "Trust Passport", icon: <BadgeCheck className="w-4 h-4" /> },
    { id: "craftstories", label: "Craft Stories", icon: <Mic2 className="w-4 h-4" /> },
    { id: "map", label: "Buyer Map", icon: <MapIcon className="w-4 h-4" /> },
    { id: "rescue", label: "Order Rescue", icon: <LifeBuoy className="w-4 h-4" /> },
    { id: "settings", label: tk("studio.settings"), icon: <Settings className="w-4 h-4" /> },
  ];

  const availableCap = (capacity.entries || []).reduce((acc: number, e: any) => acc + (e.open_units || 0), 0);
  const pendingAlloc = allocations.filter((a) => a.artisan_decision === "proposed").length;

  return (
    <DashboardShell
      roleTitle="Artisan Studio"
      welcomeHeading={tk("artisan.welcome")}
      welcomeSubtext={tk("artisan.sub")}
      tabs={tabs}
      activeTab={tab}
      onTabChange={setTab}
    >
      {toast && (
        <div className="p-4 rounded-2xl bg-espresso text-gold border border-gold/50 text-sm font-medium shadow-lg">
          {toast}
        </div>
      )}

      {/* 1. OVERVIEW */}
      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
            {[
              { label: "Products", val: products.length },
              { label: "Open Enquiries", val: enquiries.filter((e) => e.status === "pending").length },
              { label: "Active Orders", val: orders.length },
              { label: "Open Capacity", val: `${availableCap} u` },
              { label: "Pending Splits", val: pendingAlloc },
              { label: "Net Received", val: `₹${(ledger.totals_by_status?.received || 0).toLocaleString()}` },
            ].map((k) => (
              <div key={k.label} className="bg-white rounded-2xl border border-sand p-4 shadow-sm">
                <div className="text-xs text-walnut font-medium">{k.label}</div>
                <div className="font-serif text-2xl font-bold text-espresso mt-1">{k.val}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-terracotta" />
                <h2 className="font-serif text-xl font-bold text-espresso">AI Studio Assistant</h2>
              </div>
              <div className="flex gap-2">
                <input
                  value={coachQ}
                  onChange={(e) => setCoachQ(e.target.value)}
                  className="flex-1 px-4 py-2 rounded-full border border-sand bg-ivory text-sm"
                />
                <button
                  onClick={async () => {
                    const res = await apiFetch("/api/growth-coach/ask", {
                      method: "POST",
                      body: JSON.stringify({ question: coachQ }),
                    });
                    setCoachAns(res);
                  }}
                  className="px-5 py-2 rounded-full bg-terracotta text-white text-sm font-semibold"
                >
                  Ask
                </button>
              </div>
              {coachAns && (
                <div className="p-4 rounded-2xl bg-ivory border border-sand text-sm space-y-2">
                  <p className="font-medium text-espresso">{coachAns.coach_response?.answer_en}</p>
                  <p className="font-tamil text-walnut text-xs">{coachAns.coach_response?.answer_ta}</p>
                  <ul className="list-disc pl-5 text-xs text-walnut">
                    {(coachAns.coach_response?.recommended_next_steps || []).map((s: string, i: number) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="bg-cream rounded-3xl border border-sand p-6 space-y-3">
              <h2 className="font-serif text-xl font-bold text-espresso">Recommended Actions</h2>
              <p className="text-xs text-walnut">
                You stay in control: every product, buyer price, and collective allocation waits for your confirmation.
              </p>
              <div className="space-y-2">
                <button onClick={() => setTab("collaboration")} className="w-full p-3 rounded-2xl bg-white border border-sand text-left text-sm flex justify-between items-center hover:border-terracotta">
                  <span>Review {pendingAlloc} pending collective allocation(s)</span>
                  <span className="text-terracotta font-bold">Open →</span>
                </button>
                <button onClick={() => setTab("enquiries")} className="w-full p-3 rounded-2xl bg-white border border-sand text-left text-sm flex justify-between items-center hover:border-terracotta">
                  <span>Check Profit Guardian offer evaluations</span>
                  <span className="text-terracotta font-bold">Open →</span>
                </button>
                <button
                  onClick={() => {
                    setTab("products");
                    setShowVoiceCreator(true);
                  }}
                  className="w-full p-3 rounded-2xl bg-white border border-sand text-left text-sm flex justify-between items-center hover:border-terracotta"
                >
                  <span>Create a product listing by voice</span>
                  <span className="text-terracotta font-bold">Create →</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 2. MY PRODUCTS (includes Contextual Voice-to-Business + Craft Passports) */}
      {tab === "products" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-serif text-2xl font-bold text-espresso">My Products &amp; Craft Passports</h2>
              <p className="text-xs text-walnut">Create listings by voice or text, verify costs, and share QR Craft Passports.</p>
            </div>
            <button
              onClick={() => setShowVoiceCreator(!showVoiceCreator)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-terracotta text-white text-sm font-semibold hover:bg-walnut transition-colors shadow-loom"
            >
              <Plus className="w-4 h-4" /> {showVoiceCreator ? "Close Voice Studio" : "Add Product via Voice-to-Business"}
            </button>
          </div>

          {showVoiceCreator && (
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-5 shadow-heritage">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-bold uppercase text-walnut">Describe Your Craft (Voice or Text)</label>
                    <button
                      type="button"
                      onClick={() => startWebSpeech((txt) => setVoiceTranscript(txt))}
                      className={`px-3.5 py-1.5 rounded-full text-xs font-semibold inline-flex items-center gap-1.5 ${
                        listening ? "bg-red-600 text-white" : "bg-terracotta text-white"
                      }`}
                    >
                      <Mic className="w-3.5 h-3.5" /> {listening ? "Listening..." : "Record Voice"}
                    </button>
                  </div>
                  <textarea
                    rows={4}
                    value={voiceTranscript}
                    onChange={(e) => setVoiceTranscript(e.target.value)}
                    className="w-full p-4 rounded-2xl border border-sand bg-ivory text-sm"
                  />

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div><label className="text-xs font-semibold text-walnut">Material (₹)</label><input type="number" value={matCost} onChange={(e) => setMatCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
                    <div><label className="text-xs font-semibold text-walnut">Labour (₹)</label><input type="number" value={labCost} onChange={(e) => setLabCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
                    <div><label className="text-xs font-semibold text-walnut">Other (₹)</label><input type="number" value={othCost} onChange={(e) => setOthCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
                    <div><label className="text-xs font-semibold text-walnut">Hours</label><input type="number" value={estHours} onChange={(e) => setEstHours(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-walnut mb-1">Upload Craft Photo</label>
                    <input
                      type="file"
                      accept="image/*"
                      onChange={async (e) => {
                        const f = e.target.files?.[0];
                        if (!f) return;
                        const up = await uploadFile(f, "products", true);
                        setUploadedImgUrl(up.url);
                        notify("Photo uploaded.");
                      }}
                      className="text-xs"
                    />
                  </div>

                  <button onClick={handleGenerateVoiceDraft} className="w-full py-3 rounded-full bg-espresso text-ivory font-semibold text-sm hover:bg-terracotta transition-colors">
                    Generate Bilingual Draft &amp; Fair Price Range
                  </button>
                </div>

                <div className="bg-ivory rounded-3xl border border-sand p-5 space-y-4">
                  {!voiceDraft ? (
                    <div className="py-12 text-center text-sm text-walnut">
                      Your bilingual listing draft, Declared vs Observed comparison, and suggested fair price range will appear here.
                    </div>
                  ) : (
                    <>
                      <div className="font-serif text-xl font-bold text-espresso">{voiceDraft.draft.title_en}</div>
                      <div className="font-tamil text-sm text-terracotta">{voiceDraft.draft.title_ta}</div>
                      <p className="text-xs text-walnut">{voiceDraft.draft.description_en}</p>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                        <div className="p-3 rounded-2xl bg-white border border-sand">
                          <div className="font-bold text-espresso mb-1">Declared by Artisan</div>
                          <div>{(voiceDraft.declared_vs_observed?.declared_by_artisan?.materials || []).join(", ")}</div>
                        </div>
                        <div className="p-3 rounded-2xl bg-amber-50 border border-gold/60">
                          <div className="font-bold text-walnut mb-1">AI Observed (Unverified)</div>
                          <div>{(voiceDraft.declared_vs_observed?.ai_observed?.notes || []).join(" ")}</div>
                        </div>
                      </div>

                      <div className="p-3 rounded-2xl bg-white border border-sand space-y-2 text-xs">
                        <div className="font-bold text-espresso">
                          Suggested Fair Price: ₹{voiceDraft.profit_guardian?.suggested_min_price ?? "—"} – ₹{voiceDraft.profit_guardian?.suggested_max_price ?? "—"}
                        </div>
                        <div className="flex items-center gap-3">
                          <label className="font-semibold text-walnut">Your Final Price (₹):</label>
                          <input type="number" value={finalPrice} onChange={(e) => setFinalPrice(Number(e.target.value))} className="w-28 px-3 py-1.5 rounded-xl border border-sand bg-ivory font-bold" />
                        </div>
                      </div>

                      <button onClick={handleApproveAndCreateProduct} className="w-full py-3 rounded-full bg-terracotta text-white font-semibold hover:bg-walnut transition-colors">
                        Approve &amp; Publish with Craft Passport
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {products.map((p) => (
              <div key={p.id} className="bg-white rounded-3xl border border-sand overflow-hidden shadow-sm flex flex-col sm:flex-row">
                <div className="sm:w-40 aspect-[4/3] sm:aspect-auto bg-cream shrink-0">
                  <img src={resolveProductImage(p)} alt={p.title_en} className="w-full h-full object-cover" />
                </div>
                <div className="p-5 flex-1 flex flex-col justify-between space-y-3">
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-bold text-terracotta uppercase">{p.category}</span>
                      <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${p.status === "published" ? "bg-sage text-espresso" : "bg-amber-100 text-walnut"}`}>
                        {p.status}
                      </span>
                    </div>
                    <h3 className="font-serif text-lg font-bold text-espresso mt-1">{p.title_en}</h3>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {(p.evidence_items || []).slice(0, 2).map((ev: any) => (
                        <EvidenceBadge key={ev.id} status={ev.evidence_status} />
                      ))}
                    </div>
                  </div>
                  <div className="flex items-center justify-between pt-2 border-t border-sand">
                    <span className="font-bold text-lg text-espresso">₹{p.selling_price?.toLocaleString()}</span>
                    <div className="flex gap-2">
                      {p.passport_code && (
                        <Link to={`/passport/${p.passport_code}`} className="px-3 py-1.5 rounded-full bg-ivory border border-sand text-xs font-semibold inline-flex items-center gap-1">
                          <QrCode className="w-3.5 h-3.5 text-terracotta" /> {p.passport_code}
                        </Link>
                      )}
                      {p.status !== "published" && (
                        <button
                          onClick={async () => {
                            await apiFetch(`/api/products/${p.id}/approve-publish`, { method: "POST" });
                            loadAll();
                          }}
                          className="px-3 py-1.5 rounded-full bg-terracotta text-white text-xs font-semibold"
                        >
                          Approve &amp; Publish
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 3. ENQUIRIES (includes Profit Guardian Alert + Demand Pool) */}
      {tab === "enquiries" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Buyer Enquiries &amp; Offer Protection</h2>
            {enquiries.map((e) => (
              <div key={e.id} className="p-4 rounded-2xl bg-ivory border border-sand space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="font-bold text-espresso">{e.product_title}</div>
                    <div className="text-xs text-walnut">
                      Buyer: <strong>{e.buyer_name}</strong> ({e.buyer_trust?.label}) · Qty: {e.requested_quantity} · Offered: <strong>₹{e.offered_unit_price}</strong>
                    </div>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-white border border-sand text-xs font-bold uppercase">{e.status}</span>
                </div>
                {e.profit_assessment && (
                  <div className={`p-3 rounded-xl border text-xs ${e.profit_assessment.warning_flag ? "bg-red-50 border-terracotta text-red-900" : "bg-sage/40 border-olive text-espresso"}`}>
                    <strong>Profit Guardian:</strong> {e.profit_assessment.explanation_en}
                  </div>
                )}
                {e.status === "pending" && (
                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => respondEnquiry(e.id, "accept")} className="px-4 py-1.5 rounded-full bg-olive text-white text-xs font-semibold">Accept Offer</button>
                    <button onClick={() => respondEnquiry(e.id, "counter")} className="px-4 py-1.5 rounded-full bg-terracotta text-white text-xs font-semibold">Send Counter (₹1,150)</button>
                    <button onClick={() => respondEnquiry(e.id, "decline")} className="px-4 py-1.5 rounded-full border border-sand bg-white text-xs font-semibold">Decline</button>
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="bg-cream rounded-3xl border border-sand p-6 space-y-3">
            <h3 className="font-serif text-xl font-bold text-espresso">Sample Demand Pools (Potential Interest)</h3>
            {demandGroups.map((dg) => (
              <div key={dg.id} className="p-4 rounded-2xl bg-white border border-sand flex flex-wrap justify-between items-center gap-3">
                <div>
                  <div className="font-bold text-espresso">{dg.title}</div>
                  <div className="text-xs text-walnut">{dg.ai_summary}</div>
                </div>
                <div className="text-right text-xs">
                  <div className="font-bold text-terracotta text-base">{dg.total_requested_qty} units interest</div>
                  <div>{dg.interested_buyers_count} buyers · Avg ₹{dg.average_target_price}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. ORDERS (Production Milestones + Delay Warnings + Voice-Bound Commitment) */}
      {tab === "orders" && (
        <div className="space-y-6">
          {orders.map((o) => (
            <div key={o.id} className="bg-white rounded-3xl border border-sand p-6 space-y-4">
              <div className="flex flex-wrap justify-between items-center gap-2">
                <div>
                  <span className="text-xs font-bold text-terracotta">{o.order_code} · v{o.current_version}</span>
                  <h3 className="font-serif text-2xl font-bold text-espresso">{o.title}</h3>
                  <div className="text-xs text-walnut">Qty: {o.quantity} · Total: ₹{o.total_amount.toLocaleString()} · Due: {o.delivery_deadline}</div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold text-olive">{o.progress_pct}% Complete</div>
                  <div className="text-xs uppercase font-semibold text-walnut">{o.status}</div>
                </div>
              </div>

              {(o.delay_warnings || []).map((w: any, idx: number) => (
                <div key={idx} className="p-4 rounded-2xl bg-red-50 border border-terracotta text-xs space-y-1">
                  <div className="font-bold text-red-900 flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4" /> Schedule Alert ({w.severity}): {w.reason}
                  </div>
                  <div className="text-red-800">Recovery Options: {w.recovery_options.join(" · ")}</div>
                </div>
              ))}

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {(o.milestones || []).map((m: any) => (
                  <div key={m.id} className="p-3 rounded-2xl bg-ivory border border-sand text-xs space-y-2">
                    <div className="font-bold text-espresso">{m.stage_order}. {m.stage_label}</div>
                    <div className="text-walnut">Due: {m.expected_date}</div>
                    <div className="flex items-center justify-between">
                      <span className={`font-bold uppercase ${m.status === "completed" ? "text-olive" : "text-terracotta"}`}>{m.status}</span>
                      {m.status !== "completed" && (
                        <button
                          onClick={async () => {
                            await apiFetch(`/api/milestones/${m.id}/update`, {
                              method: "POST",
                              body: JSON.stringify({ status: "completed", notes: "Marked complete by artisan" }),
                            });
                            loadAll();
                          }}
                          className="px-2.5 py-1 rounded-full bg-espresso text-ivory text-[11px] font-semibold"
                        >
                          Mark Done
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}

          {/* Voice-Bound Commitment Card inside Orders */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-terracotta" />
                <h2 className="font-serif text-xl font-bold text-espresso">Voice-Bound Production Commitment</h2>
              </div>
              <p className="text-xs text-walnut">
                Confirm order quantity, price, and deadline aloud with readback verification and PIN authentication.
              </p>
              <textarea rows={2} value={vbcTranscript} onChange={(e) => setVbcTranscript(e.target.value)} className="w-full p-3 rounded-2xl border border-sand bg-ivory text-sm font-tamil" />
              <div className="grid grid-cols-3 gap-3">
                <div><label className="text-xs font-semibold text-walnut">Qty</label><input type="number" value={vbcQty} onChange={(e) => setVbcQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" /></div>
                <div><label className="text-xs font-semibold text-walnut">Unit ₹</label><input type="number" value={vbcPrice} onChange={(e) => setVbcPrice(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" /></div>
                <div><label className="text-xs font-semibold text-walnut">Deadline</label><input type="date" value={vbcDeadline} onChange={(e) => setVbcDeadline(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" /></div>
              </div>
              <button
                onClick={async () => {
                  const res = await apiFetch("/api/commitments/initiate", {
                    method: "POST",
                    body: JSON.stringify({ language: "ta", spoken_transcript: vbcTranscript, quantity: vbcQty, unit_price: vbcPrice, deadline: vbcDeadline }),
                  });
                  setActiveVbc(res);
                  speakText(res.readback_text_ta, true);
                }}
                className="w-full py-2.5 rounded-full bg-terracotta text-white font-semibold text-sm"
              >
                1. Extract Terms &amp; Read Aloud
              </button>
              {activeVbc && !activeVbc.confirmed && (
                <div className="p-4 rounded-2xl bg-cream border border-gold space-y-3">
                  <div className="flex justify-between items-center text-xs">
                    <span className="font-bold">{activeVbc.commitment_code}</span>
                    <button onClick={() => speakText(activeVbc.readback_text_ta, true)} className="text-terracotta font-semibold inline-flex items-center gap-1">
                      <Volume2 className="w-3.5 h-3.5" /> Replay Audio
                    </button>
                  </div>
                  <p className="text-xs font-tamil">{activeVbc.readback_text_ta}</p>
                  <div className="flex gap-2">
                    <input value={vbcPin} onChange={(e) => setVbcPin(e.target.value)} className="flex-1 px-3 py-2 rounded-xl border border-sand bg-white text-sm" placeholder="PIN" />
                    <button
                      onClick={async () => {
                        const conf = await apiFetch(`/api/commitments/${activeVbc.id}/confirm`, {
                          method: "POST",
                          body: JSON.stringify({ confirmation_pin: vbcPin, confirmation_method: "otp_pin" }),
                        });
                        setActiveVbc({ ...activeVbc, ...conf });
                        loadAll();
                        notify("Bilingual Commitment Record signed!");
                      }}
                      className="px-4 py-2 rounded-xl bg-espresso text-gold text-xs font-bold"
                    >
                      2. Confirm PIN
                    </button>
                  </div>
                </div>
              )}
              {activeVbc?.pdf_url && (
                <a href={activeVbc.pdf_url} target="_blank" rel="noreferrer" className="block text-center py-2.5 rounded-full bg-sage text-espresso font-bold text-xs">
                  Download Commitment Certificate PDF →
                </a>
              )}
            </div>

            <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
              <h3 className="font-serif text-xl font-bold text-espresso">Signed Commitment Records</h3>
              {commitments.map((c) => (
                <div key={c.id} className="p-3.5 rounded-2xl bg-ivory border border-sand text-xs space-y-1">
                  <div className="flex justify-between font-bold text-espresso">
                    <span>{c.commitment_code} (v{c.terms_version})</span>
                    <span className={c.confirmed ? "text-olive" : "text-terracotta"}>{c.confirmed ? "CONFIRMED" : "PENDING"}</span>
                  </div>
                  <div className="font-tamil text-walnut">{c.readback_text_ta}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 5. COLLABORATION (Collective Splits + Integrated Capacity Calendar) */}
      {tab === "collaboration" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Collective Order Allocations</h2>
            {allocations.length === 0 ? (
              <p className="text-sm text-walnut">No collective allocations assigned yet.</p>
            ) : (
              allocations.map((a) => (
                <div key={a.id} className="p-5 rounded-2xl bg-ivory border border-sand space-y-3">
                  <div className="flex flex-wrap justify-between items-start gap-2">
                    <div>
                      <div className="font-serif text-lg font-bold text-espresso">{a.requirement_title}</div>
                      {a.translated_summary_ta && <pre className="mt-1 text-xs font-tamil text-walnut whitespace-pre-wrap">{a.translated_summary_ta}</pre>}
                      <div className="text-sm mt-2">
                        Share: <strong>{a.proposed_quantity} units</strong> · Payout: <strong>₹{a.unit_payout}/unit</strong> · Due: <strong>{a.assigned_deadline}</strong>
                      </div>
                    </div>
                    <span className="px-3 py-1 rounded-full bg-white border border-sand text-xs font-bold uppercase">{a.artisan_decision}</span>
                  </div>
                  <PromiseConfidenceBadge level={a.promise_confidence_level} explanation={a.promise_confidence_reason} />
                  {a.artisan_decision === "proposed" && (
                    <div className="flex flex-wrap gap-2 pt-2">
                      <button onClick={() => decideAllocation(a.id, "accepted", a.proposed_quantity)} className="px-5 py-2 rounded-full bg-terracotta text-white text-xs font-semibold">
                        Accept {a.proposed_quantity} Units &amp; Reserve Capacity
                      </button>
                      <button onClick={() => decideAllocation(a.id, "negotiating", Math.max(50, Math.floor(a.proposed_quantity * 0.75)))} className="px-4 py-2 rounded-full bg-white border border-sand text-xs font-semibold">
                        Negotiate Quantity
                      </button>
                      <button onClick={() => decideAllocation(a.id, "declined", 0)} className="px-4 py-2 rounded-full bg-white border border-sand text-xs font-semibold text-red-700">
                        Decline
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <div className="flex items-center gap-2">
              <Calendar className="w-5 h-5 text-terracotta" />
              <h2 className="font-serif text-xl font-bold text-espresso">My Capacity Calendar (Voice-Assisted)</h2>
            </div>
            <div className="flex flex-col sm:flex-row gap-3">
              <input value={voiceCapText} onChange={(e) => setVoiceCapText(e.target.value)} className="flex-1 px-4 py-2.5 rounded-full border border-sand bg-ivory text-sm" />
              <button
                onClick={async () => {
                  const res = await apiFetch("/api/capacity/voice-parse", { method: "POST", body: JSON.stringify({ utterance: voiceCapText }) });
                  setVoiceCapParsed(res.parsed);
                }}
                className="px-5 py-2.5 rounded-full bg-terracotta text-white text-sm font-semibold"
              >
                Update by Voice
              </button>
            </div>
            {voiceCapParsed && (
              <div className="p-4 rounded-2xl bg-cream border border-gold space-y-2 text-sm">
                <div><strong>Confirm:</strong> {voiceCapParsed.readback_en}</div>
                <button
                  onClick={async () => {
                    await apiFetch("/api/capacity/update", {
                      method: "POST",
                      body: JSON.stringify({
                        week_start_date: voiceCapParsed.start_date,
                        craft_category: user?.artisan_profile?.primary_craft || "Handloom & Embroidered Textiles",
                        total_capacity_units: voiceCapParsed.weekly_units || 0,
                        is_blocked: voiceCapParsed.action === "block_dates",
                        block_reason: voiceCapParsed.reason,
                        updated_via: "voice",
                      }),
                    });
                    setVoiceCapParsed(null);
                    loadAll();
                    notify("Capacity calendar updated!");
                  }}
                  className="px-4 py-1.5 rounded-full bg-espresso text-ivory text-xs font-semibold"
                >
                  Confirm &amp; Save
                </button>
              </div>
            )}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {(capacity.entries || []).map((c: any) => (
                <div key={c.id} className={`rounded-2xl border p-4 ${c.is_blocked ? "bg-red-50 border-terracotta" : "bg-ivory border-sand"}`}>
                  <div className="text-xs font-bold text-terracotta">Week of {c.week_start_date}</div>
                  <div className="text-sm font-semibold text-espresso mt-1">{c.craft_category}</div>
                  {c.is_blocked ? (
                    <div className="text-xs text-red-800 mt-2">BLOCKED: {c.block_reason}</div>
                  ) : (
                    <div className="mt-2 text-xs space-y-1 text-walnut">
                      <div>Total: <strong>{c.total_capacity_units}</strong> · Reserved: <strong>{c.reserved_units}</strong></div>
                      <div className="text-olive font-bold">Open: {c.open_units} units</div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 6. EARNINGS (Transparent Ledger + Interactive Profit Guardian Simulator) */}
      {tab === "earnings" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-5">
            <h2 className="font-serif text-2xl font-bold text-espresso">Transparent Earnings Ledger</h2>
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              {["quoted", "confirmed", "pending", "received", "refunded"].map((st) => (
                <div key={st} className="p-4 rounded-2xl bg-ivory border border-sand">
                  <div className="text-[11px] uppercase font-bold text-walnut">{st}</div>
                  <div className="font-serif text-xl font-bold text-espresso mt-1">
                    ₹{(ledger.totals_by_status?.[st] || 0).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
            <div className="space-y-3">
              {(ledger.entries || []).map((en: any) => (
                <div key={en.id} className="p-4 rounded-2xl bg-ivory border border-sand flex flex-wrap justify-between items-center gap-3 text-xs">
                  <div>
                    <div className="font-bold text-sm text-espresso">{en.description}</div>
                    <div className="text-walnut mt-1">
                      Gross ₹{en.gross_order_value.toLocaleString()} − Platform Fee ₹{en.platform_fee.toLocaleString()} (Material ₹{en.material_expense.toLocaleString()}, Labour ₹{en.labour_value.toLocaleString()})
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-bold text-base text-olive">Net ₹{en.net_earnings.toLocaleString()}</div>
                    <span className="uppercase font-bold text-[11px] text-terracotta">{en.payment_status}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h3 className="font-serif text-xl font-bold text-espresso">Profit Guardian — Offer &amp; Cost Simulator</h3>
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <div><label className="text-xs font-semibold text-walnut">Material (₹)</label><input type="number" value={matCost} onChange={(e) => setMatCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
              <div><label className="text-xs font-semibold text-walnut">Labour (₹)</label><input type="number" value={labCost} onChange={(e) => setLabCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
              <div><label className="text-xs font-semibold text-walnut">Other (₹)</label><input type="number" value={othCost} onChange={(e) => setOthCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
              <div><label className="text-xs font-semibold text-walnut">Buyer Offer (₹)</label><input type="number" value={pgOffer} onChange={(e) => setPgOffer(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory font-bold" /></div>
              <div><label className="text-xs font-semibold text-walnut">Quantity</label><input type="number" value={pgQty} onChange={(e) => setPgQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
            </div>
            <button onClick={runProfitCheck} className="px-6 py-2.5 rounded-full bg-terracotta text-white font-semibold text-sm">
              Check Offer Margin
            </button>
            {pgResult && (
              <div className={`p-5 rounded-2xl border space-y-2 ${pgResult.warning_flag ? "bg-red-50 border-terracotta" : "bg-sage/40 border-olive"}`}>
                <div className="font-bold text-base text-espresso">{pgResult.status} — {pgResult.explanation_en}</div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 text-xs">
                  <div>Unit Cost: <strong>₹{pgResult.unit_production_cost}</strong></div>
                  <div>Break-even: <strong>₹{pgResult.break_even_selling_price}</strong></div>
                  <div>Hourly Earning: <strong>₹{pgResult.effective_hourly_earning}/hr</strong></div>
                  <div>Fair Range: <strong>₹{pgResult.suggested_min_price}–₹{pgResult.suggested_max_price}</strong></div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 7. MY CRAFT STORY (Living Heritage Archive) */}
      {tab === "story" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Record Your Craft Story &amp; Lineage</h2>
            {!interview ? (
              <button
                onClick={async () => {
                  const res = await apiFetch("/api/heritage/interviews/start", {
                    method: "POST",
                    body: JSON.stringify({ craft_name: user?.artisan_profile?.primary_craft || "Kanchipuram Handloom", language: lang === "ta" ? "ta" : "en" }),
                  });
                  setInterview(res);
                }}
                className="px-6 py-3 rounded-full bg-terracotta text-white font-semibold text-sm"
              >
                Start Guided Heritage Interview
              </button>
            ) : interview.completed ? (
              <div className="p-4 rounded-2xl bg-sage/50 border border-olive text-sm">
                Interview saved as a private draft below. Choose your consent visibility and publish your magazine when ready.
              </div>
            ) : (
              <div className="p-5 rounded-2xl bg-ivory border border-sand space-y-3">
                <div className="text-xs font-bold text-terracotta">Question {interview.step + 1} of {interview.total_steps}</div>
                <div className="font-serif text-lg font-bold text-espresso">{interview.next_question?.en}</div>
                <div className="font-tamil text-sm text-walnut">{interview.next_question?.ta}</div>
                <textarea rows={3} value={ivAnswer} onChange={(e) => setIvAnswer(e.target.value)} placeholder="Speak or type your story..." className="w-full p-3 rounded-xl border border-sand bg-white text-sm" />
                <button
                  onClick={async () => {
                    const res = await apiFetch(`/api/heritage/interviews/${interview.interview_id}/answer`, {
                      method: "POST",
                      body: JSON.stringify({ answer_text: ivAnswer }),
                    });
                    setIvAnswer("");
                    setInterview(res);
                    if (res.completed) loadAll();
                  }}
                  className="px-5 py-2 rounded-full bg-espresso text-ivory text-xs font-semibold"
                >
                  Save &amp; Next Question →
                </button>
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {heritageRecords.map((r) => (
              <div key={r.id} className="bg-white rounded-3xl border border-sand p-6 space-y-3">
                <div className="font-serif text-xl font-bold text-espresso">{r.title_en}</div>
                <div className="text-xs text-walnut">Consent: <strong>{r.visibility}</strong> · Approved: <strong>{String(r.artisan_approved)}</strong></div>
                <p className="text-xs text-walnut">{r.personal_journey}</p>
                <div className="flex flex-wrap gap-2 pt-2">
                  <button
                    onClick={async () => {
                      await apiFetch(`/api/heritage/records/${r.id}/consent`, {
                        method: "POST",
                        body: JSON.stringify({ visibility: "public", public_sections: ["personal_journey", "family_lineage", "traditional_techniques", "advice_for_youth"], artisan_approved: true }),
                      });
                      loadAll();
                      notify("Heritage record approved & published.");
                    }}
                    className="px-3.5 py-1.5 rounded-full bg-ivory border border-sand text-xs font-semibold"
                  >
                    Approve &amp; Share Publicly
                  </button>
                  <button
                    onClick={async () => {
                      const pub = await apiFetch(`/api/heritage/records/${r.id}/publish-magazine`, { method: "POST" });
                      loadAll();
                      notify(`Magazine PDF created: ${pub.publication_code}`);
                    }}
                    className="px-3.5 py-1.5 rounded-full bg-terracotta text-white text-xs font-semibold"
                  >
                    Generate Magazine PDF
                  </button>
                  {r.publication?.pdf_url && (
                    <a href={r.publication.pdf_url} target="_blank" rel="noreferrer" className="px-3.5 py-1.5 rounded-full bg-espresso text-gold text-xs font-semibold">
                      Download PDF
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 8. SETTINGS (Language, Verification Evidence, Support Schemes) */}
      {tab === "collaboration" && <CollabWorkspaceList role="artisan" />}
      {(tab === "enquiries" || tab === "orders") && <AckList />}
      {tab === "assistant" && <AssistantChat kind="artisan" defaultLanguage={lang} />}
      {tab === "pricing" && (
        <div className="space-y-6">
          <FairPricePanel language={lang} />
          <WhatIfPanel language={lang} />
        </div>
      )}
      {tab === "passport" && <TrustPassportPanel />}
      {tab === "craftstories" && <CraftStoryStudio products={products} />}
      {tab === "map" && <KalaiMap mode="artisan" />}
      {tab === "rescue" && <RescuePanel orders={orders} />}

      {tab === "settings" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Profile, Language &amp; Verification</h2>
            <div>
              <label className="block text-xs font-bold uppercase text-walnut mb-1">Preferred Interface Language</label>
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
            <div className="pt-3 border-t border-sand space-y-3">
              <div className="font-serif font-bold text-lg text-espresso">Seller Verification Evidence</div>
              <p className="text-xs text-walnut">Verification documents are reviewed only by authorized officers and never shown publicly.</p>
              <select value={verifType} onChange={(e) => setVerifType(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm">
                <option value="loom_photo">Workshop / Loom Photo</option>
                <option value="workshop_video">Workshop Video</option>
                <option value="artisan_card">Artisan ID Card</option>
                <option value="coop_endorsement">Cooperative Endorsement</option>
              </select>
              <input type="file" onChange={async (e) => { const f = e.target.files?.[0]; if (f) { const up = await uploadFile(f, "verification", false); setVerifUrl(up.url); } }} className="text-xs" />
              <textarea rows={2} value={verifNotes} onChange={(e) => setVerifNotes(e.target.value)} placeholder="Notes for verification officer..." className="w-full p-3 rounded-xl border border-sand bg-ivory text-sm" />
              <button
                onClick={async () => {
                  await apiFetch("/api/artisan/verification", {
                    method: "POST",
                    body: JSON.stringify({ document_type: verifType, document_url: verifUrl, notes: verifNotes }),
                  });
                  loadAll();
                  notify("Verification evidence submitted.");
                }}
                className="px-5 py-2.5 rounded-full bg-terracotta text-white text-sm font-semibold"
              >
                Submit Verification
              </button>
              <div className="space-y-2 pt-2">
                {verifications.map((v) => (
                  <div key={v.id} className="p-3 rounded-xl bg-ivory border border-sand text-xs flex justify-between">
                    <span>{v.document_type}</span>
                    <span className="font-bold uppercase text-terracotta">{v.status}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="bg-cream rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Artisan Welfare Schemes &amp; Workshops</h2>
            <p className="text-[11px] text-walnut">{schemesInfo.disclaimer}</p>
            <div className="space-y-3">
              {(schemesInfo.schemes || []).map((s: any, idx: number) => (
                <div key={idx} className="p-4 rounded-2xl bg-white border border-sand text-xs space-y-1">
                  <div className="font-bold text-espresso text-sm">{s.name}</div>
                  <div className="text-terracotta font-semibold">{s.scope}</div>
                  <div className="text-walnut">{s.benefit}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </DashboardShell>
  );
};
