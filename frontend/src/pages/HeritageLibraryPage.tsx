import React, { useEffect, useState } from "react";
import { BookOpen, Download, Lock, Search, Sparkles } from "lucide-react";
import { Footer } from "../components/common/Footer";
import { HeritageNarratorDoodle } from "../components/illustrations/ArtisanDoodles";
import { apiFetch } from "../lib/api";

export const HeritageLibraryPage: React.FC = () => {
  const [records, setRecords] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    apiFetch<any[]>(`/api/heritage/records${q ? `?q=${encodeURIComponent(q)}` : ""}`)
      .then(setRecords)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="min-h-screen bg-ivory pt-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        <div className="bg-espresso text-ivory rounded-3xl p-8 mb-10 grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
          <div className="md:col-span-8 space-y-3">
            <span className="text-xs font-bold tracking-[0.2em] uppercase text-gold">
              Living Heritage Archive · Digital Craft Memory
            </span>
            <h1 className="font-serif text-3xl sm:text-4xl font-bold">
              “Preserving the Hands, Voices and Knowledge Behind Every Craft.”
            </h1>
            <p className="text-sm text-ivory/80 max-w-2xl">
              Every record below is artisan-reviewed and explicitly shared under Granular Heritage Consent.
              Oral testimonies are clearly separated from independently verified records.
            </p>
          </div>
          <div className="md:col-span-4 flex justify-center">
            <HeritageNarratorDoodle className="w-40 h-32 bg-ivory/95 rounded-2xl p-2" />
          </div>
        </div>

        <div className="flex gap-3 mb-8 max-w-xl">
          <div className="flex-1 relative">
            <Search className="w-4 h-4 text-walnut absolute left-4 top-3.5" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
              placeholder="Search craft lineage, Kanchipuram, korvai, terracotta..."
              className="w-full pl-11 pr-4 py-2.5 rounded-full border border-sand bg-white"
            />
          </div>
          <button onClick={load} className="px-5 py-2.5 rounded-full bg-terracotta text-white font-semibold text-sm">
            Search Archive
          </button>
        </div>

        {loading ? (
          <div className="py-12 text-center text-walnut">Loading heritage records...</div>
        ) : records.length === 0 ? (
          <div className="bg-white rounded-3xl border border-sand p-10 text-center text-walnut">
            No public heritage stories match your search yet.
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {records.map((r) => (
              <article key={r.id} className="bg-white rounded-3xl border border-sand p-7 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="px-3 py-1 rounded-full bg-cream text-terracotta text-xs font-bold">
                    {r.craft_category}
                  </span>
                  <div className="flex items-center gap-2 text-[11px]">
                    <span className="px-2.5 py-0.5 rounded-full bg-ivory border border-sand font-semibold text-walnut">
                      {r.source_classification}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-full bg-sage text-espresso font-semibold inline-flex items-center gap-1">
                      <Lock className="w-3 h-3" /> Consent: {r.visibility}
                    </span>
                  </div>
                </div>

                <div>
                  <h2 className="font-serif text-2xl font-bold text-espresso">{r.title_en}</h2>
                  {r.title_ta && <div className="text-sm font-tamil text-terracotta mt-1">{r.title_ta}</div>}
                  <div className="text-xs text-walnut mt-1">
                    Narrated by <strong>{r.artisan_name}</strong> ({r.village})
                  </div>
                </div>

                <div className="space-y-3 text-sm text-espresso/90 leading-relaxed">
                  {r.personal_journey && (
                    <p><strong className="text-walnut">Journey:</strong> {r.personal_journey}</p>
                  )}
                  {r.family_lineage && (
                    <p><strong className="text-walnut">Lineage:</strong> {r.family_lineage}</p>
                  )}
                  {r.traditional_techniques && (
                    <p><strong className="text-walnut">Craft DNA Technique:</strong> {r.traditional_techniques}</p>
                  )}
                  {r.advice_for_youth && (
                    <blockquote className="p-3 rounded-2xl bg-ivory border-l-4 border-gold italic text-walnut">
                      “{r.advice_for_youth}”
                    </blockquote>
                  )}
                </div>

                {r.publication?.pdf_url && (
                  <div className="pt-4 border-t border-sand flex flex-wrap items-center justify-between gap-3">
                    <div className="inline-flex items-center gap-2 text-xs text-walnut">
                      <BookOpen className="w-4 h-4 text-terracotta" />
                      <span>{r.publication.edition_label}</span>
                    </div>
                    <a
                      href={r.publication.pdf_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-espresso text-ivory text-xs font-semibold hover:bg-terracotta transition-colors"
                    >
                      <Download className="w-3.5 h-3.5" /> Download Bilingual Magazine PDF
                    </a>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </div>
      <Footer />
    </div>
  );
};
