import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Filter, QrCode, Search, Send, Sparkles } from "lucide-react";
import { DemoBadge, EvidenceBadge } from "../components/common/Badges";
import { Footer } from "../components/common/Footer";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export const MarketplacePage: React.FC = () => {
  const [params] = useSearchParams();
  const { user, lang } = useAuth();
  const [products, setProducts] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [category, setCategory] = useState(params.get("category") || "All");
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [demandOnly, setDemandOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const [enquiryProduct, setEnquiryProduct] = useState<any | null>(null);
  const [enqQty, setEnqQty] = useState(20);
  const [enqPrice, setEnqPrice] = useState(1100);
  const [enqMsg, setEnqMsg] = useState("");
  const [enqStatus, setEnqStatus] = useState("");

  const load = () => {
    setLoading(true);
    const sp = new URLSearchParams();
    if (q) sp.set("q", q);
    if (category && category !== "All") sp.set("category", category);
    if (verifiedOnly) sp.set("verified_only", "true");
    if (demandOnly) sp.set("demand_samples_only", "true");
    apiFetch<any[]>(`/api/marketplace/products?${sp.toString()}`)
      .then(setProducts)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [category, verifiedOnly, demandOnly]);

  const submitEnquiry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!enquiryProduct) return;
    setEnqStatus("Sending...");
    try {
      const res = await apiFetch("/api/enquiries", {
        method: "POST",
        body: JSON.stringify({
          product_id: enquiryProduct.id,
          requested_quantity: Number(enqQty),
          offered_unit_price: Number(enqPrice),
          message_en: enqMsg || `Interested in ${enqQty} units of ${enquiryProduct.title_en}`,
        }),
      });
      setEnqStatus(
        `Enquiry #${res.id} sent! Profit Guardian status evaluated for the artisan: ${res.profit_assessment?.status}.`
      );
      setTimeout(() => {
        setEnquiryProduct(null);
        setEnqStatus("");
      }, 2200);
    } catch (err: any) {
      setEnqStatus(err.message);
    }
  };

  const categories = ["All", "Embroidered Bags", "Handloom Sarees", "Terracotta Pottery", "Wood Carving", "Handcrafted Heritage"];

  return (
    <div className="min-h-screen bg-ivory pt-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        <div className="mb-8">
          <span className="text-xs font-bold uppercase tracking-widest text-terracotta">Direct From Craft Clusters</span>
          <h1 className="font-serif text-4xl font-bold text-espresso mt-1">Explore Authentic Indian Crafts</h1>
          <p className="text-walnut mt-2 max-w-2xl">
            Every listing separates Artisan Declared claims from AI Visual Observations and links to a tamper-evident Craft Passport.
          </p>
        </div>

        {/* Search & Filters */}
        <div className="bg-white rounded-3xl border border-sand p-5 mb-8 shadow-sm space-y-4">
          <div className="flex flex-col md:flex-row gap-3">
            <div className="flex-1 relative">
              <Search className="w-4 h-4 text-walnut absolute left-4 top-3.5" />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && load()}
                placeholder="Search Kanchipuram saree, embroidered cotton bag, terracotta..."
                className="w-full pl-11 pr-4 py-2.5 rounded-full border border-sand bg-ivory/60 focus:outline-none focus:border-terracotta"
              />
            </div>
            <button
              onClick={load}
              className="px-6 py-2.5 rounded-full bg-terracotta text-white font-semibold hover:bg-walnut transition-colors"
            >
              Search Crafts
            </button>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-sand/60">
            <div className="flex flex-wrap gap-2">
              {categories.map((c) => (
                <button
                  key={c}
                  onClick={() => setCategory(c)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-semibold border transition-colors ${
                    category === c
                      ? "bg-espresso text-ivory border-espresso"
                      : "bg-ivory text-walnut border-sand hover:border-terracotta"
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-4 text-xs font-semibold text-walnut">
              <label className="inline-flex items-center gap-1.5 cursor-pointer">
                <input type="checkbox" checked={verifiedOnly} onChange={(e) => setVerifiedOnly(e.target.checked)} />
                Verified Artisans Only
              </label>
              <label className="inline-flex items-center gap-1.5 cursor-pointer">
                <input type="checkbox" checked={demandOnly} onChange={(e) => setDemandOnly(e.target.checked)} />
                <Sparkles className="w-3.5 h-3.5 text-terracotta" /> Demand-First Samples
              </label>
            </div>
          </div>
        </div>

        {/* Grid */}
        {loading ? (
          <div className="py-16 text-center text-walnut">Loading handcrafted catalog...</div>
        ) : products.length === 0 ? (
          <div className="py-16 text-center bg-white rounded-3xl border border-sand text-walnut">
            No crafts matched your filter. Try clearing filters or searching another craft.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-7">
            {products.map((p) => (
              <div key={p.id} className="bg-white rounded-3xl border border-sand overflow-hidden shadow-sm hover:shadow-heritage transition-all flex flex-col">
                <div className="h-56 bg-cream relative overflow-hidden">
                  {p.images?.[0]?.image_url ? (
                    <img src={p.images[0].image_url} alt={p.title_en} className="w-full h-full object-cover" />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-walnut text-sm">Handcrafted Preview</div>
                  )}
                  <div className="absolute top-3 left-3 flex gap-1.5">
                    <span className="px-2.5 py-1 rounded-full bg-espresso/85 text-ivory text-[11px] font-semibold">
                      {p.category}
                    </span>
                    {p.is_sample_for_demand && (
                      <span className="px-2.5 py-1 rounded-full bg-gold text-espresso text-[11px] font-bold">
                        Sample / Demand Pool
                      </span>
                    )}
                  </div>
                  {p.is_demo && (
                    <div className="absolute top-3 right-3"><DemoBadge /></div>
                  )}
                </div>

                <div className="p-6 flex-1 flex flex-col justify-between space-y-4">
                  <div>
                    <div className="text-xs font-semibold text-terracotta">
                      {p.artisan?.display_name} · {p.artisan?.village}, {p.artisan?.district}
                    </div>
                    <h2 className="font-serif text-xl font-bold text-espresso mt-1">
                      {lang === "ta" && p.title_ta ? p.title_ta : p.title_en}
                    </h2>
                    <p className="text-sm text-walnut mt-2 line-clamp-2">
                      {lang === "ta" && p.description_ta ? p.description_ta : p.description_en}
                    </p>

                    <div className="mt-3 p-3 rounded-2xl bg-ivory border border-sand/70 text-xs space-y-1">
                      <div>
                        <span className="font-bold text-espresso">Declared:</span>{" "}
                        <span className="text-walnut">{(p.materials_declared || []).join(", ")}</span>
                      </div>
                      <div>
                        <span className="font-bold text-terracotta">AI Observed:</span>{" "}
                        <span className="text-walnut">{p.ai_observed_summary?.notes?.[0] || "Pending visual note"}</span>
                      </div>
                    </div>

                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {(p.evidence_items || []).slice(0, 2).map((ev: any) => (
                        <EvidenceBadge key={ev.id} status={ev.evidence_status} />
                      ))}
                    </div>
                  </div>

                  <div className="pt-4 border-t border-sand flex items-center justify-between gap-2">
                    <div>
                      <div className="text-xs text-walnut">Artisan Price</div>
                      <div className="font-bold text-xl text-espresso">₹{p.selling_price?.toLocaleString()}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      {p.passport_code && (
                        <Link
                          to={`/passport/${p.passport_code}`}
                          className="px-3 py-2 rounded-full border border-sand bg-ivory text-xs font-semibold text-espresso hover:border-terracotta inline-flex items-center gap-1"
                        >
                          <QrCode className="w-3.5 h-3.5 text-terracotta" /> Passport
                        </Link>
                      )}
                      {user?.role === "buyer" ? (
                        <button
                          onClick={() => {
                            setEnquiryProduct(p);
                            setEnqPrice(p.selling_price);
                          }}
                          className="px-4 py-2 rounded-full bg-terracotta text-white text-xs font-semibold hover:bg-walnut inline-flex items-center gap-1"
                        >
                          <Send className="w-3.5 h-3.5" /> Enquire
                        </button>
                      ) : (
                        <Link
                          to="/auth?role=buyer"
                          className="px-4 py-2 rounded-full bg-espresso text-ivory text-xs font-semibold hover:bg-terracotta"
                        >
                          Buyer Enquire
                        </Link>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Buyer Enquiry Modal */}
      {enquiryProduct && (
        <div className="fixed inset-0 z-50 bg-espresso/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl border border-sand max-w-md w-full p-6 shadow-2xl space-y-4">
            <h3 className="font-serif text-2xl font-bold text-espresso">Send Product Enquiry</h3>
            <p className="text-xs text-walnut">
              To <strong>{enquiryProduct.artisan?.display_name}</strong> for <strong>{enquiryProduct.title_en}</strong>.
              Profit Guardian will automatically evaluate your offered price against real production cost.
            </p>
            <form onSubmit={submitEnquiry} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-walnut mb-1">Quantity</label>
                  <input
                    type="number"
                    min={1}
                    value={enqQty}
                    onChange={(e) => setEnqQty(Number(e.target.value))}
                    className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-walnut mb-1">Offered Unit Price (₹)</label>
                  <input
                    type="number"
                    min={1}
                    value={enqPrice}
                    onChange={(e) => setEnqPrice(Number(e.target.value))}
                    className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-walnut mb-1">Message / Custom Note</label>
                <textarea
                  rows={3}
                  value={enqMsg}
                  onChange={(e) => setEnqMsg(e.target.value)}
                  placeholder="Share colour, deadline, or packaging details..."
                  className="w-full px-3 py-2 rounded-xl border border-sand bg-ivory text-sm"
                />
              </div>
              {enqStatus && <div className="p-2.5 rounded-xl bg-cream text-xs text-espresso font-medium">{enqStatus}</div>}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setEnquiryProduct(null)}
                  className="px-4 py-2 rounded-full border border-sand text-sm"
                >
                  Cancel
                </button>
                <button type="submit" className="px-5 py-2 rounded-full bg-terracotta text-white text-sm font-semibold">
                  Send Enquiry
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <Footer />
    </div>
  );
};
