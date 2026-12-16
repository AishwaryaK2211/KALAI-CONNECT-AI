import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Link } from "react-router-dom";
import { BookOpen, Download, Lock, Search } from "lucide-react";
import { Footer } from "../components/common/Footer";
import { HERITAGE_PAINTINGS_GALLERY, resolveArtisanPortrait } from "../config/craftMedia";
import { apiFetch } from "../lib/api";

export const HeritageLibraryPage: React.FC = () => {
  const [records, setRecords] = useState<any[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  // Opened from a heritage-publication QR code: /heritage/HMAG-...
  const { publicationCode } = useParams<{ publicationCode?: string }>();
  const scanned = publicationCode ? records.find((r) => r.publication?.publication_code === publicationCode) : null;
  useEffect(() => {
    if (scanned) document.getElementById(`heritage-${scanned.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [scanned?.id]);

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
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20 space-y-10">
        <div className="text-xs font-semibold text-walnut">
          <Link to="/" className="hover:text-terracotta">Home</Link> / Living Heritage Archive
        </div>

        {publicationCode && !loading && (
          <div role="status" className={`rounded-2xl border p-4 text-sm ${scanned ? "bg-green-50 border-green-300 text-green-900" : "bg-amber-50 border-amber-300 text-amber-900"}`}>
            {scanned
              ? <>Verified KALAI heritage publication <strong>{publicationCode}</strong>: “{scanned.title_en}” by {scanned.artisan_name}.</>
              : <>Publication <strong>{publicationCode}</strong> is not publicly available (it may be private to the artisan, or the code is incorrect).</>}
          </div>
        )}

        <div className="bg-espresso text-ivory rounded-3xl p-8 grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
          <div className="md:col-span-8 space-y-3">
            <span className="text-xs font-bold tracking-[0.2em] uppercase text-gold">
              Living Heritage Archive · Digital Craft Memory
            </span>
            <h1 className="font-serif text-3xl sm:text-4xl font-bold">
              “Preserving the Hands, Voices and Knowledge Behind Every Craft.”
            </h1>
            <p className="text-sm text-ivory/80 max-w-2xl">
              Every record is artisan-reviewed and shared strictly under Granular Heritage Consent. Oral histories are
              clearly distinguished from independently verified records.
            </p>
            <Link to="/craft-library" className="inline-block text-sm font-semibold text-gold underline underline-offset-4">
              Browse the Craft Library — craft photos &amp; folk-painting references →
            </Link>
          </div>
          <div className="md:col-span-4 grid grid-cols-3 gap-2">
            {HERITAGE_PAINTINGS_GALLERY.slice(0, 3).map((g) => (
              <img key={g.title} src={g.image} alt={g.title} className="w-full h-24 object-cover rounded-xl border border-gold/40" />
            ))}
          </div>
        </div>

        <div className="flex gap-3 max-w-xl">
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
              <article key={r.id} id={`heritage-${r.id}`} className={`bg-white rounded-3xl border p-7 shadow-sm space-y-4 scroll-mt-28 ${scanned?.id === r.id ? "border-gold ring-2 ring-gold" : "border-sand"}`}>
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

                <div className="flex items-center gap-4">
                  <img
                    src={resolveArtisanPortrait({ display_name: r.artisan_name })}
                    alt={r.artisan_name}
                    className="w-14 h-14 rounded-full object-cover object-top border border-gold shrink-0"
                  />
                  <div>
                    <h2 className="font-serif text-2xl font-bold text-espresso">{r.title_en}</h2>
                    {r.title_ta && <div className="text-sm font-tamil text-terracotta mt-0.5">{r.title_ta}</div>}
                    <div className="text-xs text-walnut mt-0.5">
                      Narrated by <strong>{r.artisan_name}</strong> ({r.village})
                    </div>
                  </div>
                </div>

                <div className="space-y-3 text-sm text-espresso/90 leading-relaxed">
                  {r.personal_journey && <p><strong className="text-walnut">Journey:</strong> {r.personal_journey}</p>}
                  {r.family_lineage && <p><strong className="text-walnut">Lineage:</strong> {r.family_lineage}</p>}
                  {r.traditional_techniques && <p><strong className="text-walnut">Craft Technique:</strong> {r.traditional_techniques}</p>}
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
