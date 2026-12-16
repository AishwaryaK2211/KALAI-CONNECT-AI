import { SpeakerButton } from "../components/kalai/shared";
import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Award, CheckCircle2, MapPin, Package } from "lucide-react";
import { Footer } from "../components/common/Footer";
import { resolveArtisanPortrait } from "../config/craftMedia";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../lib/api";

export const ArtisansPage: React.FC = () => {
  const { tk } = useAuth();
  const [artisans, setArtisans] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch<any[]>("/api/marketplace/artisans")
      .then(setArtisans)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-ivory pt-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        <div className="mb-10">
          <div className="text-xs font-semibold text-walnut mb-1">
            <Link to="/" className="hover:text-terracotta">{tk("nav.home")}</Link> / {tk("nav.artisans")}
          </div>
          <span className="text-xs font-bold uppercase tracking-widest text-terracotta">Living Makers Directory</span>
          <h1 className="font-serif text-4xl font-bold text-espresso mt-1">Meet the Artisans Behind Every Piece</h1>
          <p className="text-walnut mt-2 max-w-2xl">
            Every artisan declares their craft lineage, weekly production capacity, and fair minimum wage — staying in full control of every commitment.
          </p>
        </div>

        {loading ? (
          <div className="py-16 text-center text-walnut">{tk("common.loading")}</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-7">
            {artisans.map((a) => (
              <div key={a.id} className="bg-white rounded-3xl border border-sand overflow-hidden shadow-sm hover:shadow-heritage transition-all flex flex-col">
                <div className="aspect-[4/3] bg-cream relative overflow-hidden">
                  <img
                    src={resolveArtisanPortrait(a)}
                    alt={`${a.display_name} — ${a.primary_craft}`}
                    loading="lazy"
                    className="w-full h-full object-cover object-top"
                  />
                  {a.verification_status === "verified" && (
                    <span className="absolute top-3 left-3 inline-flex items-center gap-1 px-3 py-1 rounded-full bg-sage/95 text-espresso text-xs font-bold border border-olive">
                      <CheckCircle2 className="w-3.5 h-3.5 text-olive" /> Verified Maker
                    </span>
                  )}
                </div>

                <div className="p-6 flex-1 flex flex-col justify-between space-y-4">
                  <div>
                    <div className="flex items-baseline justify-between">
                      <h2 className="font-serif text-2xl font-bold text-espresso flex items-center gap-2">{a.display_name}
                        <SpeakerButton label={`Listen to ${a.display_name}'s introduction`} fetchText={async () => (await apiFetch<any>(`/api/profiles/artisan/${a.id}/intro`)).text} />
                      </h2>
                      {a.display_name_ta && <span className="text-sm font-tamil text-terracotta">{a.display_name_ta}</span>}
                    </div>
                    <div className="flex items-center gap-1.5 text-xs text-walnut mt-1">
                      <MapPin className="w-3.5 h-3.5 text-terracotta" />
                      {a.village}, {a.district}, {a.state}
                    </div>
                    <div className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-espresso bg-cream px-3 py-1 rounded-full">
                      <Award className="w-3.5 h-3.5 text-gold" /> {a.primary_craft} · {a.years_experience} yrs
                    </div>
                    <p className="text-sm text-walnut mt-3 leading-relaxed">{a.bio_en}</p>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {(a.craft_skills || []).map((sk: string) => (
                        <span key={sk} className="px-2.5 py-0.5 rounded-full bg-ivory border border-sand text-[11px] text-walnut">
                          {sk}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="pt-4 border-t border-sand flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-1 text-walnut font-semibold">
                      <Package className="w-3.5 h-3.5 text-terracotta" /> {a.weekly_capacity_units} units/wk capacity
                    </span>
                    <Link to="/marketplace" className="font-bold text-terracotta hover:underline">
                      View Crafts ({a.published_products_count}) →
                    </Link>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
      <Footer />
    </div>
  );
};
