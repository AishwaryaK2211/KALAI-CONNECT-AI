import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2, Lock, MapPin, QrCode, ShieldCheck } from "lucide-react";
import { EvidenceBadge } from "../components/common/Badges";
import { Footer } from "../components/common/Footer";
import { resolveArtisanPortrait, resolveProductImage } from "../config/craftMedia";
import { apiFetch } from "../lib/api";

export const CraftPassportPage: React.FC = () => {
  const { passportCode } = useParams();
  const [data, setData] = useState<any | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!passportCode) return;
    apiFetch(`/api/passports/public/${passportCode}`)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [passportCode]);

  if (error) {
    return (
      <div className="min-h-screen bg-ivory pt-28 px-4 text-center">
        <div className="max-w-lg mx-auto bg-white rounded-3xl border border-sand p-8">
          <h1 className="font-serif text-2xl font-bold text-espresso">Craft Passport Unavailable</h1>
          <p className="text-sm text-walnut mt-2">{error}</p>
        </div>
      </div>
    );
  }

  if (!data) {
    return <div className="min-h-screen bg-ivory pt-28 text-center text-walnut">Loading Craft Passport...</div>;
  }

  return (
    <div className="min-h-screen bg-ivory pt-24">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 pb-20 space-y-8">
        <div className="text-xs font-semibold text-walnut">
          <Link to="/marketplace" className="hover:text-terracotta">Marketplace</Link> / Craft Passport / {data.passport_code}
        </div>

        {/* Header Card */}
        <div className="bg-espresso text-ivory rounded-3xl p-8 border-2 border-gold/50 shadow-2xl grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
          <div className="md:col-span-8 space-y-3">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-gold/20 border border-gold/40 text-gold text-xs font-bold tracking-wider uppercase">
              <QrCode className="w-3.5 h-3.5" /> Craft Passport · {data.passport_code}
            </div>
            <h1 className="font-serif text-3xl sm:text-4xl font-bold">{data.product?.title_en}</h1>
            {data.product?.title_ta && <div className="text-gold font-tamil text-lg">{data.product.title_ta}</div>}
            <div className="flex flex-wrap items-center gap-4 text-sm text-ivory/85 pt-2">
              {data.artisan && (
                <img
                  src={resolveArtisanPortrait(data.artisan)}
                  alt={data.artisan.display_name}
                  className="w-10 h-10 rounded-full object-cover object-top border border-gold"
                />
              )}
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-gold" /> Maker: <strong>{data.artisan?.display_name}</strong>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="w-4 h-4 text-gold" /> {data.artisan?.declared_location}
              </span>
            </div>
            <div className="text-[11px] text-ivory/65 font-mono break-all pt-1">
              Tamper-Evident SHA-256 Digest: {data.tamper_hash}
            </div>
          </div>

          <div className="md:col-span-4 flex flex-col items-center bg-ivory text-espresso rounded-2xl p-4">
            {data.qr_svg_path ? (
              <img src={data.qr_svg_path} alt={`QR for ${data.passport_code}`} className="w-36 h-36" />
            ) : null}
            <div className="text-[11px] font-bold tracking-wider uppercase text-walnut mt-1">
              Scan to Verify Provenance
            </div>
          </div>
        </div>

        {/* Product Photo + Declared vs Observed */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-3xl border border-sand overflow-hidden">
            <img
              src={resolveProductImage(data.product)}
              alt={data.product?.title_en}
              className="w-full h-full min-h-[220px] object-cover"
            />
          </div>
          <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
            <h2 className="font-serif text-xl font-bold text-espresso">Declared by Artisan</h2>
            <p className="text-xs text-walnut">
              Information directly spoken or entered by the maker, kept distinct from AI visual observations.
            </p>
            <div className="p-4 rounded-2xl bg-ivory border border-sand text-sm space-y-2">
              <div><strong>Craft Technique:</strong> {data.product?.craft_technique}</div>
              <div><strong>Materials Declared:</strong> {(data.product?.materials_declared || []).join(", ")}</div>
              <div><strong>Story:</strong> {data.public_story_en}</div>
              {data.public_story_ta && <div className="font-tamil text-walnut text-xs">{data.public_story_ta}</div>}
            </div>
            <div className="flex flex-wrap gap-2 pt-1">
              {data.identity_links?.trust_passport ? (
                <Link to={data.identity_links.trust_passport.public_path} className="text-xs px-3 py-1.5 rounded-full bg-green-50 border border-green-200 text-green-900 font-semibold">
                  ✓ Artisan Trust Passport {data.identity_links.trust_passport.kalai_artisan_id}
                </Link>
              ) : (
                <span className="text-xs px-3 py-1.5 rounded-full bg-ivory border border-sand text-walnut">Artisan Trust Passport not yet issued</span>
              )}
              {(data.identity_links?.craft_stories || []).map((st: any) => (
                <Link key={st.id} to={st.public_path} className="text-xs px-3 py-1.5 rounded-full bg-gold/10 border border-gold/40 text-espresso">
                  {st.about_this_product ? "Story of this piece: " : "Craft story: "}{st.title}
                </Link>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-3xl border border-sand p-6 space-y-3">
            <h2 className="font-serif text-xl font-bold text-espresso">AI Visual Observation</h2>
            <p className="text-xs text-walnut">
              Observations noted from uploaded photographs — never presented as physical certification.
            </p>
            <div className="p-4 rounded-2xl bg-amber-50/70 border border-gold/50 text-sm space-y-2">
              {(data.product?.ai_observed_summary?.notes || ["No visual observation attached."]).map((n: string, i: number) => (
                <p key={i} className="text-walnut">• {n}</p>
              ))}
            </div>
            <div className="flex items-center gap-2 text-xs text-walnut pt-1">
              <Lock className="w-3.5 h-3.5 text-terracotta shrink-0" />
              Private identity documents are never exposed publicly.
            </div>
          </div>
        </div>

        {/* Claim-Level Evidence Graph */}
        <div className="bg-white rounded-3xl border border-sand p-7 space-y-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-olive" />
            <h2 className="font-serif text-2xl font-bold text-espresso">Claim-Level Evidence Graph</h2>
          </div>
          <div className="divide-y divide-sand">
            {(data.evidence_graph || []).map((ev: any, idx: number) => (
              <div key={idx} className="py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <div className="font-semibold text-espresso text-sm">{ev.claim_statement}</div>
                  <div className="text-xs text-walnut mt-0.5">
                    Source: <span className="font-medium">{ev.source_role}</span> · {ev.confidence_note}
                  </div>
                </div>
                <EvidenceBadge status={ev.evidence_status} />
              </div>
            ))}
          </div>
        </div>

        {/* Process Timeline */}
        <div className="bg-cream rounded-3xl border border-sand p-7">
          <h2 className="font-serif text-2xl font-bold text-espresso mb-4">Crafting Process Timeline</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {(data.process_timeline || []).map((st: any) => (
              <div key={st.step} className="bg-white rounded-2xl border border-sand p-4">
                <div className="text-xs font-bold text-terracotta uppercase">Step 0{st.step}</div>
                <div className="font-serif text-lg font-bold text-espresso mt-1">{st.stage}</div>
                <p className="text-xs text-walnut mt-1">{st.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
      <Footer />
    </div>
  );
};
