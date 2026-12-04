import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Award,
  BookOpen,
  Calendar,
  CheckCircle2,
  ClipboardList,
  Coins,
  FileCheck,
  LayoutDashboard,
  MessageSquare,
  Mic,
  Package,
  QrCode,
  ShieldCheck,
  Sliders,
  Sparkles,
  TrendingUp,
  Users,
  Volume2,
} from "lucide-react";
import { DashboardShell, NavTab } from "../../components/common/DashboardShell";
import { EvidenceBadge, PromiseConfidenceBadge } from "../../components/common/Badges";
import { useAuth } from "../../context/AuthContext";
import { apiFetch, uploadFile } from "../../lib/api";

export const ArtisanStudio: React.FC = () => {
  const { user, lang } = useAuth();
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

  // Voice-to-Business state
  const [voiceTranscript, setVoiceTranscript] = useState(
    "நான் காஞ்சிபுரத்தில் இயற்கை சாய பருத்தி நூலில் 5 மணி நேரத்தில் இந்த பூத்தையல் பையை நெய்து தைத்தேன்."
  );
  const [matCost, setMatCost] = useState(300);
  const [labCost, setLabCost] = useState(500);
  const [othCost, setOthCost] = useState(50);
  const [estHours, setEstHours] = useState(5);
  const [uploadedImgUrl, setUploadedImgUrl] = useState("");
  const [voiceDraft, setVoiceDraft] = useState<any | null>(null);
  const [finalPrice, setFinalPrice] = useState(1200);
  const [listening, setListening] = useState(false);

  // Profit Guardian state
  const [pgOffer, setPgOffer] = useState(700);
  const [pgQty, setPgQty] = useState(40);
  const [pgResult, setPgResult] = useState<any | null>(null);

  // Voice-Bound Commitment state
  const [vbcQty, setVbcQty] = useState(250);
  const [vbcPrice, setVbcPrice] = useState(1100);
  const [vbcDeadline, setVbcDeadline] = useState(() => {
    const d = new Date(Date.now() + 28 * 86400000);
    return d.toISOString().slice(0, 10);
  });
  const [vbcTranscript, setVbcTranscript] = useState("250 பருத்திப் பைகள் ஒரு பை ₹1,100 விலையில் 28 நாளில் வழங்குவேன்.");
  const [activeVbc, setActiveVbc] = useState<any | null>(null);
  const [vbcPin, setVbcPin] = useState("4821");

  // Capacity Voice & Manual state
  const [voiceCapText, setVoiceCapText] = useState("I am unavailable from December 10 to 14 due to village festival.");
  const [voiceCapParsed, setVoiceCapParsed] = useState<any | null>(null);

  // Growth Coach state
  const [coachQ, setCoachQ] = useState("How many enquiries and capacity units do I have right now?");
  const [coachAns, setCoachAns] = useState<any | null>(null);

  // Heritage interview state
  const [interview, setInterview] = useState<any | null>(null);
  const [ivAnswer, setIvAnswer] = useState("");

  // Verification upload state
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
      // handled per endpoint
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const startWebSpeech = (onResult: (text: string) => void) => {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) {
      notify("Browser Web Speech API unavailable here — type or edit the Tamil/English transcript directly.");
      return;
    }
    const rec = new SR();
    rec.lang = lang === "ta" ? "ta-IN" : "en-IN";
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
    u.lang = ta ? "ta-IN" : "en-IN";
    window.speechSynthesis.speak(u);
  };

  const handleGenerateVoiceDraft = async () => {
    try {
      const res = await apiFetch("/api/ai/voice-to-product", {
        method: "POST",
        body: JSON.stringify({
          transcript: voiceTranscript,
          language: lang,
          material_cost: Number(matCost),
          labour_cost: Number(labCost),
          other_cost: Number(othCost),
          estimated_hours: Number(estHours),
          image_url: uploadedImgUrl || null,
        }),
      });
      setVoiceDraft(res);
      setFinalPrice(Math.round(res.pricing_suggestion.suggested_min_price));
      notify("AI draft generated! Review Declared vs Observed and click Approve & Publish.");
    } catch (e: any) {
      notify(e.message);
    }
  };

  const handleApproveAndCreateProduct = async () => {
    if (!voiceDraft) return;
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
          image_urls: uploadedImgUrl ? [uploadedImgUrl] : ["/uploads/demo/collective_embroidery.jpg"],
          artisan_approved: true,
        }),
      });
      setVoiceDraft(null);
      await loadAll();
      setTab("products");
      notify("Product approved & published with a Craft Passport QR code!");
    } catch (e: any) {
      notify(e.message);
    }
  };

  const runProfitCheck = async () => {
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
            ? "Thank you! Below ₹850 does not cover natural yarn and handwork cost. Can offer ₹1,150/unit."
            : action === "accept"
            ? "Accepted — proceeding to capacity reservation."
            : "Declined due to cost/capacity.",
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
      notify(`Allocation ${decision} and capacity updated atomically.`);
    } catch (e: any) {
      notify(e.message);
    }
  };

  const tabs: NavTab[] = [
    { id: "overview", label: "Overview", labelTa: "மேலோட்டம்", icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: "voice", label: "Voice-to-Business", labelTa: "குரல் பட்டியல்", icon: <Mic className="w-4 h-4" /> },
    { id: "products", label: "My Products & Passports", labelTa: "என் தயாரிப்புகள்", icon: <Package className="w-4 h-4" /> },
    { id: "enquiries", label: "Enquiries & Demand", labelTa: "விசாரணைகள்", icon: <MessageSquare className="w-4 h-4" /> },
    { id: "bulk", label: "Bulk & Collective", labelTa: "கூட்டு ஆர்டர்கள்", icon: <Users className="w-4 h-4" /> },
    { id: "capacity", label: "Capacity Calendar", labelTa: "திறன் அட்டவணை", icon: <Calendar className="w-4 h-4" /> },
    { id: "commitments", label: "Voice-Bound Commitment", labelTa: "குரல் உறுதிமொழி", icon: <ShieldCheck className="w-4 h-4" /> },
    { id: "production", label: "Production & Delays", labelTa: "உற்பத்தி நிலை", icon: <ClipboardList className="w-4 h-4" /> },
    { id: "profit", label: "Profit Guardian", labelTa: "லாபக் காவலன்", icon: <TrendingUp className="w-4 h-4" /> },
    { id: "earnings", label: "Earnings Ledger", labelTa: "வருமானப் பதிவேடு", icon: <Coins className="w-4 h-4" /> },
    { id: "heritage", label: "Heritage Archive", labelTa: "பாரம்பரிய ஆவணம்", icon: <BookOpen className="w-4 h-4" /> },
    { id: "verification", label: "Verification & Schemes", labelTa: "சரிபார்ப்பு & திட்டங்கள்", icon: <FileCheck className="w-4 h-4" /> },
  ];

  const availableCap = (capacity.entries || []).reduce((acc: number, e: any) => acc + (e.open_units || 0), 0);
  const pendingAlloc = allocations.filter((a) => a.artisan_decision === "proposed").length;

  return (
    <DashboardShell
      roleTitle="Artisan Studio · கலைஞர் தளம்"
      welcomeHeading={lang === "ta" ? "வணக்கம்! உங்கள் படைப்புக் கூடத்திற்கு நல்வரவு." : "Vanakkam! Welcome to Your Creative Studio."}
      welcomeSubtext={lang === "ta" ? "டிஜிட்டல் உலகில் உங்கள் கைவினைக்கு உரிய இடம் உள்ளது." : "Your craft has a place in the digital world — you remain in control of every listing, price, and commitment."}
      tabs={tabs}
      activeTab={tab}
      onTabChange={setTab}
    >
      {toast && (
        <div className="p-4 rounded-2xl bg-espresso text-gold border border-gold/50 text-sm font-medium shadow-lg">
          {toast}
        </div>
      )}

      {/* OVERVIEW */}
      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
            {[
              { label: "Total Products", val: products.length },
              { label: "Active Enquiries", val: enquiries.filter((e) => e.status === "pending").length },
              { label: "Confirmed Orders", val: orders.length },
              { label: "Open Capacity", val: `${availableCap} u` },
              { label: "Pending Allocations", val: pendingAlloc },
              { label: "Net Received", val: `₹${(ledger.totals_by_status?.received || 0).toLocaleString()}` },
            ].map((k) => (
              <div key={k.label} className="bg-white rounded-2xl border border-sand p-4 shadow-sm">
                <div className="text-xs text-walnut font-medium">{k.label}</div>
                <div className="font-serif text-2xl font-bold text-espresso mt-1">{k.val}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Growth Coach */}
            <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-terracotta" />
                <h2 className="font-serif text-xl font-bold text-espresso">AI Growth Coach (Grounded in Your Data)</h2>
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

            {/* Quick Action Highlights */}
            <div className="bg-cream rounded-3xl border border-sand p-6 space-y-3">
              <h2 className="font-serif text-xl font-bold text-espresso">Priority Actions Waiting for Your Tap</h2>
              <p className="text-xs text-walnut">
                Human Approval Gate: AI never publishes a listing, accepts an offer, or confirms an allocation without your consent.
              </p>
              <div className="space-y-2">
                <button onClick={() => setTab("bulk")} className="w-full p-3 rounded-2xl bg-white border border-sand text-left text-sm flex justify-between items-center hover:border-terracotta">
                  <span>Review {pendingAlloc} pending collective allocation(s)</span>
                  <span className="text-terracotta font-bold">Open →</span>
                </button>
                <button onClick={() => setTab("enquiries")} className="w-full p-3 rounded-2xl bg-white border border-sand text-left text-sm flex justify-between items-center hover:border-terracotta">
                  <span>Check Profit Guardian offer alerts on enquiries</span>
                  <span className="text-terracotta font-bold">Open →</span>
                </button>
                <button onClick={() => setTab("voice")} className="w-full p-3 rounded-2xl bg-white border border-sand text-left text-sm flex justify-between items-center hover:border-terracotta">
                  <span>Create a bilingual product listing by voice</span>
                  <span className="text-terracotta font-bold">Speak →</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* VOICE-TO-BUSINESS */}
      {tab === "voice" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-6">
          <div>
            <h2 className="font-serif text-2xl font-bold text-espresso">Voice-to-Business Listing Studio</h2>
            <p className="text-sm text-walnut">
              Speak in Tamil or English, add honest costs and a photo, review Declared vs AI Observed details, and approve before publishing.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <label className="text-xs font-bold uppercase text-walnut">Spoken Transcript (Tamil / English)</label>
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
                className="w-full p-4 rounded-2xl border border-sand bg-ivory text-sm font-tamil"
              />

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div>
                  <label className="text-xs font-semibold text-walnut">Material (₹)</label>
                  <input type="number" value={matCost} onChange={(e) => setMatCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" />
                </div>
                <div>
                  <label className="text-xs font-semibold text-walnut">Labour (₹)</label>
                  <input type="number" value={labCost} onChange={(e) => setLabCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" />
                </div>
                <div>
                  <label className="text-xs font-semibold text-walnut">Other (₹)</label>
                  <input type="number" value={othCost} onChange={(e) => setOthCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" />
                </div>
                <div>
                  <label className="text-xs font-semibold text-walnut">Hours</label>
                  <input type="number" value={estHours} onChange={(e) => setEstHours(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-walnut mb-1">Upload Craft Photo (Optional)</label>
                <input
                  type="file"
                  accept="image/*"
                  onChange={async (e) => {
                    const f = e.target.files?.[0];
                    if (!f) return;
                    const up = await uploadFile(f, "products", true);
                    setUploadedImgUrl(up.url);
                    notify("Photo uploaded for AI visual observation.");
                  }}
                  className="text-xs"
                />
              </div>

              <button
                onClick={handleGenerateVoiceDraft}
                className="w-full py-3 rounded-full bg-espresso text-ivory font-semibold hover:bg-terracotta transition-colors"
              >
                Generate Bilingual Listing Draft &amp; Fair Price Range
              </button>
            </div>

            {/* AI Draft & Human Approval Gate */}
            <div className="bg-ivory rounded-3xl border border-sand p-5 space-y-4">
              {!voiceDraft ? (
                <div className="py-12 text-center text-sm text-walnut">
                  Click “Generate Bilingual Listing Draft” to preview AI structured extraction, Profit Guardian price range, and Declared vs Observed separation.
                </div>
              ) : (
                <>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase text-terracotta">
                      AI Draft · {voiceDraft.ai_telemetry?.provider}
                    </span>
                    <span className="text-xs px-2.5 py-0.5 rounded-full bg-amber-100 text-walnut font-semibold">
                      Human Approval Required
                    </span>
                  </div>
                  <div>
                    <div className="font-serif text-xl font-bold text-espresso">{voiceDraft.draft.title_en}</div>
                    <div className="font-tamil text-sm text-terracotta">{voiceDraft.draft.title_ta}</div>
                    <p className="text-xs text-walnut mt-2">{voiceDraft.draft.description_en}</p>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-2xl bg-white border border-sand">
                      <div className="font-bold text-espresso mb-1">Declared by Artisan</div>
                      <div>Materials: {(voiceDraft.declared_vs_observed.declared_by_artisan.materials || []).join(", ")}</div>
                    </div>
                    <div className="p-3 rounded-2xl bg-amber-50 border border-gold/60">
                      <div className="font-bold text-walnut mb-1">AI Observed (Unverified)</div>
                      <div>{(voiceDraft.declared_vs_observed.ai_observed.notes || []).join(" ")}</div>
                    </div>
                  </div>

                  <div className="p-3 rounded-2xl bg-white border border-sand space-y-2 text-xs">
                    <div className="font-bold text-espresso">
                      Suggested Fair Price Range: ₹{voiceDraft.pricing_suggestion.suggested_min_price} – ₹{voiceDraft.pricing_suggestion.suggested_max_price}
                    </div>
                    <div className="flex items-center gap-3">
                      <label className="font-semibold text-walnut">Your Final Price (₹):</label>
                      <input
                        type="number"
                        value={finalPrice}
                        onChange={(e) => setFinalPrice(Number(e.target.value))}
                        className="w-28 px-3 py-1.5 rounded-xl border border-sand bg-ivory font-bold"
                      />
                    </div>
                  </div>

                  <button
                    onClick={handleApproveAndCreateProduct}
                    className="w-full py-3 rounded-full bg-terracotta text-white font-semibold hover:bg-walnut transition-colors"
                  >
                    Approve &amp; Publish Listing + Craft Passport QR
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* MY PRODUCTS */}
      {tab === "products" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {products.map((p) => (
            <div key={p.id} className="bg-white rounded-3xl border border-sand p-5 space-y-3 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-xs font-bold text-terracotta uppercase">{p.category}</span>
                  <h3 className="font-serif text-xl font-bold text-espresso">{p.title_en}</h3>
                  {p.title_ta && <div className="text-xs font-tamil text-walnut">{p.title_ta}</div>}
                </div>
                <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${p.status === "published" ? "bg-sage text-espresso" : "bg-amber-100 text-walnut"}`}>
                  {p.status}
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(p.evidence_items || []).map((ev: any) => (
                  <EvidenceBadge key={ev.id} status={ev.evidence_status} />
                ))}
              </div>
              <div className="flex items-center justify-between pt-3 border-t border-sand">
                <div className="font-bold text-lg">₹{p.selling_price}</div>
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
          ))}
        </div>
      )}

      {/* ENQUIRIES & DEMAND STUDIO */}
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
                    <button onClick={() => respondEnquiry(e.id, "counter")} className="px-4 py-1.5 rounded-full bg-terracotta text-white text-xs font-semibold">Send Polite Counter (₹1,150)</button>
                    <button onClick={() => respondEnquiry(e.id, "decline")} className="px-4 py-1.5 rounded-full border border-sand bg-white text-xs font-semibold">Decline</button>
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="bg-cream rounded-3xl border border-sand p-6 space-y-3">
            <h3 className="font-serif text-xl font-bold text-espresso">Demand-First Studio (Potential Sample Demand)</h3>
            <p className="text-xs text-walnut">Potential demand pools are strictly separated from confirmed orders.</p>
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

      {/* BULK & COLLECTIVE */}
      {tab === "bulk" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
          <h2 className="font-serif text-2xl font-bold text-espresso">Collective Bulk Allocations (Artisan Approval Required)</h2>
          {allocations.length === 0 ? (
            <p className="text-sm text-walnut">No collective allocations assigned yet.</p>
          ) : (
            allocations.map((a) => (
              <div key={a.id} className="p-5 rounded-2xl bg-ivory border border-sand space-y-3">
                <div className="flex flex-wrap justify-between items-start gap-2">
                  <div>
                    <div className="font-serif text-lg font-bold text-espresso">{a.requirement_title}</div>
                    {a.translated_summary_ta && (
                      <pre className="mt-1 text-xs font-tamil text-walnut whitespace-pre-wrap">{a.translated_summary_ta}</pre>
                    )}
                    <div className="text-sm mt-2">
                      Proposed Share: <strong>{a.proposed_quantity} units</strong> · Payout: <strong>₹{a.unit_payout}/unit</strong> · Deadline: <strong>{a.assigned_deadline}</strong>
                    </div>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-white border border-sand text-xs font-bold uppercase">{a.artisan_decision}</span>
                </div>

                <PromiseConfidenceBadge level={a.promise_confidence_level} explanation={a.promise_confidence_reason} />

                {a.artisan_decision === "proposed" && (
                  <div className="flex flex-wrap gap-2 pt-2">
                    <button
                      onClick={() => decideAllocation(a.id, "accepted", a.proposed_quantity)}
                      className="px-5 py-2 rounded-full bg-terracotta text-white text-xs font-semibold"
                    >
                      Accept {a.proposed_quantity} Units &amp; Reserve Capacity
                    </button>
                    <button
                      onClick={() => decideAllocation(a.id, "negotiating", Math.max(50, Math.floor(a.proposed_quantity * 0.75)))}
                      className="px-4 py-2 rounded-full bg-white border border-sand text-xs font-semibold"
                    >
                      Negotiate Quantity
                    </button>
                    <button
                      onClick={() => decideAllocation(a.id, "declined", 0)}
                      className="px-4 py-2 rounded-full bg-white border border-sand text-xs font-semibold text-red-700"
                    >
                      Decline
                    </button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {/* CAPACITY CALENDAR */}
      {tab === "capacity" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Voice-Assisted Capacity Calendar</h2>
            <p className="text-xs text-walnut">
              Speak or type availability changes (e.g. “I am unavailable from December 10 to 14”). Allocation engine only assigns open capacity.
            </p>
            <div className="flex flex-col sm:flex-row gap-3">
              <input
                value={voiceCapText}
                onChange={(e) => setVoiceCapText(e.target.value)}
                className="flex-1 px-4 py-2.5 rounded-full border border-sand bg-ivory text-sm"
              />
              <button
                onClick={async () => {
                  const res = await apiFetch("/api/capacity/voice-parse", {
                    method: "POST",
                    body: JSON.stringify({ utterance: voiceCapText }),
                  });
                  setVoiceCapParsed(res.parsed);
                }}
                className="px-5 py-2.5 rounded-full bg-terracotta text-white text-sm font-semibold"
              >
                Parse Voice Update
              </button>
            </div>
            {voiceCapParsed && (
              <div className="p-4 rounded-2xl bg-cream border border-gold space-y-2 text-sm">
                <div><strong>Readback:</strong> {voiceCapParsed.readback_en}</div>
                <div className="font-tamil text-xs text-walnut">{voiceCapParsed.readback_ta}</div>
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
                    notify("Capacity calendar updated and confirmed!");
                  }}
                  className="px-4 py-1.5 rounded-full bg-espresso text-ivory text-xs font-semibold"
                >
                  Confirm &amp; Save to Calendar
                </button>
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {(capacity.entries || []).map((c: any) => (
              <div key={c.id} className={`rounded-2xl border p-4 ${c.is_blocked ? "bg-red-50 border-terracotta" : "bg-white border-sand"}`}>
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
      )}

      {/* VOICE-BOUND COMMITMENT */}
      {tab === "commitments" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Voice-Bound Production Commitment</h2>
            <p className="text-xs text-walnut">
              Reads terms aloud in Tamil, extracts structured quantity/price/deadline, and requires explicit OTP / Voice PIN confirmation. Spoken affirmation alone is never treated as binding.
            </p>
            <textarea
              rows={3}
              value={vbcTranscript}
              onChange={(e) => setVbcTranscript(e.target.value)}
              className="w-full p-3 rounded-2xl border border-sand bg-ivory text-sm font-tamil"
            />
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="text-xs font-semibold text-walnut">Qty</label>
                <input type="number" value={vbcQty} onChange={(e) => setVbcQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-walnut">Unit ₹</label>
                <input type="number" value={vbcPrice} onChange={(e) => setVbcPrice(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
              </div>
              <div>
                <label className="text-xs font-semibold text-walnut">Deadline</label>
                <input type="date" value={vbcDeadline} onChange={(e) => setVbcDeadline(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm" />
              </div>
            </div>
            <button
              onClick={async () => {
                const res = await apiFetch("/api/commitments/initiate", {
                  method: "POST",
                  body: JSON.stringify({
                    language: "ta",
                    spoken_transcript: vbcTranscript,
                    quantity: vbcQty,
                    unit_price: vbcPrice,
                    deadline: vbcDeadline,
                  }),
                });
                setActiveVbc(res);
                speakText(res.readback_text_ta, true);
              }}
              className="w-full py-3 rounded-full bg-terracotta text-white font-semibold"
            >
              1. Extract Terms &amp; Read Aloud in Tamil
            </button>

            {activeVbc && !activeVbc.confirmed && (
              <div className="p-4 rounded-2xl bg-cream border border-gold space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-espresso">Readback Verification ({activeVbc.commitment_code})</span>
                  <button onClick={() => speakText(activeVbc.readback_text_ta, true)} className="text-xs font-semibold text-terracotta inline-flex items-center gap-1">
                    <Volume2 className="w-3.5 h-3.5" /> Replay Tamil Audio
                  </button>
                </div>
                <p className="text-xs font-tamil text-espresso">{activeVbc.readback_text_ta}</p>
                <p className="text-xs text-walnut">{activeVbc.readback_text_en}</p>
                <div className="flex items-center gap-2">
                  <input
                    value={vbcPin}
                    onChange={(e) => setVbcPin(e.target.value)}
                    placeholder="Enter 4-digit OTP / Voice PIN"
                    className="flex-1 px-3 py-2 rounded-xl border border-sand bg-white text-sm"
                  />
                  <button
                    onClick={async () => {
                      const conf = await apiFetch(`/api/commitments/${activeVbc.id}/confirm`, {
                        method: "POST",
                        body: JSON.stringify({ confirmation_pin: vbcPin, confirmation_method: "otp_pin" }),
                      });
                      setActiveVbc({ ...activeVbc, ...conf });
                      loadAll();
                      notify("Bilingual Voice-Bound Commitment signed & PDF generated!");
                    }}
                    className="px-4 py-2 rounded-xl bg-espresso text-gold text-xs font-bold"
                  >
                    2. Confirm with PIN
                  </button>
                </div>
              </div>
            )}
            {activeVbc?.pdf_url && (
              <a href={activeVbc.pdf_url} target="_blank" rel="noreferrer" className="block text-center py-2.5 rounded-full bg-sage text-espresso font-bold text-xs">
                Download Bilingual Commitment PDF ({activeVbc.commitment_code}) →
              </a>
            )}
          </div>

          <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
            <h3 className="font-serif text-xl font-bold text-espresso">Auditable Commitment Ledger</h3>
            {commitments.map((c) => (
              <div key={c.id} className="p-4 rounded-2xl bg-ivory border border-sand text-xs space-y-1">
                <div className="flex justify-between font-bold text-espresso">
                  <span>{c.commitment_code} (v{c.terms_version})</span>
                  <span className={c.confirmed ? "text-olive" : "text-terracotta"}>{c.confirmed ? "CONFIRMED" : "PENDING PIN"}</span>
                </div>
                <div className="font-tamil text-walnut">{c.readback_text_ta}</div>
                <div className="font-mono text-[10px] text-walnut/80 truncate">SHA-256: {c.record_hash}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* PRODUCTION & DELAY WARNINGS */}
      {tab === "production" && (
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
                    <AlertTriangle className="w-4 h-4" /> Delay Early Warning ({w.severity}): {w.reason}
                  </div>
                  <div className="text-red-800">Recovery Options (No auto-penalty): {w.recovery_options.join(" · ")}</div>
                </div>
              ))}

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {(o.milestones || []).map((m: any) => (
                  <div key={m.id} className="p-3 rounded-2xl bg-ivory border border-sand text-xs space-y-2">
                    <div className="font-bold text-espresso">{m.stage_order}. {m.stage_label}</div>
                    <div className="text-walnut">Expected: {m.expected_date}</div>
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
        </div>
      )}

      {/* PROFIT GUARDIAN 2.0 */}
      {tab === "profit" && (
        <div className="bg-white rounded-3xl border border-sand p-6 space-y-5">
          <h2 className="font-serif text-2xl font-bold text-espresso">Profit Guardian 2.0 — Offer &amp; Cost Simulator</h2>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <div><label className="text-xs font-semibold text-walnut">Material (₹)</label><input type="number" value={matCost} onChange={(e) => setMatCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
            <div><label className="text-xs font-semibold text-walnut">Labour (₹)</label><input type="number" value={labCost} onChange={(e) => setLabCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
            <div><label className="text-xs font-semibold text-walnut">Other (₹)</label><input type="number" value={othCost} onChange={(e) => setOthCost(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
            <div><label className="text-xs font-semibold text-walnut">Buyer Offer (₹)</label><input type="number" value={pgOffer} onChange={(e) => setPgOffer(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory font-bold" /></div>
            <div><label className="text-xs font-semibold text-walnut">Quantity</label><input type="number" value={pgQty} onChange={(e) => setPgQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory" /></div>
          </div>
          <button onClick={runProfitCheck} className="px-6 py-2.5 rounded-full bg-terracotta text-white font-semibold text-sm">
            Evaluate Offer Deterministically
          </button>
          {pgResult && (
            <div className={`p-5 rounded-2xl border space-y-2 ${pgResult.warning_flag ? "bg-red-50 border-terracotta" : "bg-sage/40 border-olive"}`}>
              <div className="font-bold text-lg text-espresso">{pgResult.status} — {pgResult.explanation_en}</div>
              <div className="font-tamil text-sm text-walnut">{pgResult.explanation_ta}</div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 text-xs">
                <div>Unit Real Cost: <strong>₹{pgResult.unit_production_cost}</strong></div>
                <div>Break-even Price: <strong>₹{pgResult.break_even_selling_price}</strong></div>
                <div>Hourly Earning: <strong>₹{pgResult.effective_hourly_earning}/hr</strong></div>
                <div>Fair Price Range: <strong>₹{pgResult.suggested_min_price}–₹{pgResult.suggested_max_price}</strong></div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* EARNINGS LEDGER */}
      {tab === "earnings" && (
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
      )}

      {/* HERITAGE ARCHIVE */}
      {tab === "heritage" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Record Living Heritage &amp; Craft DNA</h2>
            {!interview ? (
              <button
                onClick={async () => {
                  const res = await apiFetch("/api/heritage/interviews/start", {
                    method: "POST",
                    body: JSON.stringify({ craft_name: user?.artisan_profile?.primary_craft || "Kanchipuram Handloom", language: lang }),
                  });
                  setInterview(res);
                }}
                className="px-6 py-3 rounded-full bg-terracotta text-white font-semibold text-sm"
              >
                Start Guided 1-Question-at-a-Time Heritage Interview
              </button>
            ) : interview.completed ? (
              <div className="p-4 rounded-2xl bg-sage/50 border border-olive text-sm">
                Interview complete! A private Heritage Record draft has been saved below. Set consent &amp; publish your magazine when ready.
              </div>
            ) : (
              <div className="p-5 rounded-2xl bg-ivory border border-sand space-y-3">
                <div className="text-xs font-bold text-terracotta">
                  Question {interview.step + 1} of {interview.total_steps}
                </div>
                <div className="font-serif text-lg font-bold text-espresso">{interview.next_question?.en}</div>
                <div className="font-tamil text-sm text-walnut">{interview.next_question?.ta}</div>
                <textarea
                  rows={3}
                  value={ivAnswer}
                  onChange={(e) => setIvAnswer(e.target.value)}
                  placeholder="Speak or type your answer..."
                  className="w-full p-3 rounded-xl border border-sand bg-white text-sm"
                />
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
                  Save Answer &amp; Next Question →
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
                      notify("Heritage consent updated to Public & Approved.");
                    }}
                    className="px-3.5 py-1.5 rounded-full bg-ivory border border-sand text-xs font-semibold"
                  >
                    Approve &amp; Make Public
                  </button>
                  <button
                    onClick={async () => {
                      const pub = await apiFetch(`/api/heritage/records/${r.id}/publish-magazine`, { method: "POST" });
                      loadAll();
                      notify(`Digital Magazine PDF ready: ${pub.publication_code}`);
                    }}
                    className="px-3.5 py-1.5 rounded-full bg-terracotta text-white text-xs font-semibold"
                  >
                    Generate Tamil-Unicode Magazine PDF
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

      {/* VERIFICATION & SCHEMES */}
      {tab === "verification" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Seller Verification Evidence</h2>
            <p className="text-xs text-walnut">
              Private documents are reviewed only by authorized Platform Verification Officers and never shown on public Craft Passports.
            </p>
            <select value={verifType} onChange={(e) => setVerifType(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm">
              <option value="loom_photo">Workshop / Loom Photo</option>
              <option value="workshop_video">Workshop Video</option>
              <option value="artisan_card">Artisan ID Card</option>
              <option value="coop_endorsement">Cooperative Endorsement</option>
            </select>
            <input
              type="file"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (!f) return;
                const up = await uploadFile(f, "verification", false);
                setVerifUrl(up.url);
              }}
              className="text-xs"
            />
            <textarea
              rows={2}
              value={verifNotes}
              onChange={(e) => setVerifNotes(e.target.value)}
              placeholder="Notes for verification officer..."
              className="w-full p-3 rounded-xl border border-sand bg-ivory text-sm"
            />
            <button
              onClick={async () => {
                await apiFetch("/api/artisan/verification", {
                  method: "POST",
                  body: JSON.stringify({ document_type: verifType, document_url: verifUrl, notes: verifNotes }),
                });
                loadAll();
                notify("Verification evidence submitted to officer queue.");
              }}
              className="px-5 py-2.5 rounded-full bg-terracotta text-white text-sm font-semibold"
            >
              Submit Verification Evidence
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

          <div className="bg-cream rounded-3xl border border-sand p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold text-espresso">Curated Scheme Advisor &amp; Workshops</h2>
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
