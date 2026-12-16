import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Images, Palette, X } from "lucide-react";
import { apiFetch } from "../lib/api";
import { CRAFT_LIBRARY_CATEGORIES, CRAFT_LIBRARY_PHOTOS, CraftPhoto } from "../config/craftLibraryMedia";
import { EMBROIDERY_GALLERY } from "../config/craftMedia";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

type Style = { key: string; name: string; region: string; count: number; cover_thumb_url: string | null };
type Art = { id: number; style_name: string; region: string; image_url: string; thumb_url: string; width: number; height: number };

// The four "handmade bag" photos were already part of the site's verified embroidery set.
const EXISTING_BAGS: CraftPhoto[] = [
  { category: "bags", caption: "Cream cotton tote with hand-embroidered florals", image: EMBROIDERY_GALLERY[0] },
  { category: "bags", caption: "Chain-stitch floral embroidery on a cotton bag", image: EMBROIDERY_GALLERY[1] },
  { category: "bags", caption: "Embroidered cotton pouches", image: EMBROIDERY_GALLERY[2] },
  { category: "bags", caption: "Hand-embroidered cotton bag with tassel trim", image: EMBROIDERY_GALLERY[3] },
];

const Lightbox: React.FC<{ src: string; caption: string; onClose: () => void }> = ({ src, caption, onClose }) => (
  <div role="dialog" aria-label={caption} className="fixed inset-0 z-[9998] bg-black/80 flex items-center justify-center p-4" onClick={onClose}>
    <button aria-label="Close" className="absolute top-5 right-5 text-white"><X className="w-7 h-7" /></button>
    <figure className="max-w-5xl max-h-full" onClick={(e) => e.stopPropagation()}>
      <img src={src} alt={caption} className="max-h-[82vh] w-auto mx-auto rounded-2xl" />
      <figcaption className="text-center text-ivory text-sm mt-3">{caption}</figcaption>
    </figure>
  </div>
);

export const CraftLibraryPage: React.FC = () => {
  const [tab, setTab] = useState<"crafts" | "folk">("crafts");
  const [styles, setStyles] = useState<Style[]>([]);
  const [dataset, setDataset] = useState<{ name: string; license: string; source_note: string } | null>(null);
  const [style, setStyle] = useState<string>("");
  const [items, setItems] = useState<Art[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState<{ src: string; caption: string } | null>(null);

  useEffect(() => {
    apiFetch<{ styles: Style[]; dataset: any }>("/api/craft-library/folk-art/styles")
      .then((r) => { setStyles(r.styles); setDataset(r.dataset); if (r.styles[0]) setStyle(r.styles[0].key); })
      .catch((e) => setErr(e.message));
  }, []);

  const loadPage = async (styleKey: string, offset: number) => {
    setLoading(true);
    setErr(null);
    try {
      const r = await apiFetch<{ total: number; items: Art[] }>(`/api/craft-library/folk-art?style=${encodeURIComponent(styleKey)}&offset=${offset}&limit=24`);
      setTotal(r.total);
      setItems((prev) => (offset === 0 ? r.items : [...prev, ...r.items]));
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => { if (style) loadPage(style, 0); }, [style]);

  const current = styles.find((s) => s.key === style);
  const photos = [...EXISTING_BAGS, ...CRAFT_LIBRARY_PHOTOS];

  return (
    <div className="min-h-screen bg-ivory pt-24">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20 space-y-8">
        <div className="text-xs font-semibold text-walnut">
          <Link to="/" className="hover:text-terracotta">Home</Link> / <Link to="/heritage" className="hover:text-terracotta">Living Heritage</Link> / Craft Library
        </div>
        <header className="bg-espresso text-ivory rounded-3xl p-8 space-y-2">
          <h1 className="font-serif text-3xl sm:text-4xl font-bold text-gold">KALAI Craft Library</h1>
          <p className="text-sm text-sand max-w-3xl">
            A visual reference of Indian craft traditions — handloom, embroidery, wood and printing-block carving, basketry,
            pottery and folk painting. These are reference images, not listings: to buy, visit the{" "}
            <Link to="/marketplace" className="underline text-gold">marketplace</Link>.
          </p>
        </header>

        <div role="tablist" className="flex gap-2">
          {([["crafts", "Craft Photos", Images], ["folk", "Folk Painting Styles", Palette]] as const).map(([k, label, Icon]) => (
            <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
              className={`px-5 py-2.5 rounded-full text-sm font-semibold inline-flex items-center gap-2 ${tab === k ? "bg-terracotta text-white" : "bg-white border border-sand text-espresso"}`}>
              <Icon className="w-4 h-4" /> {label}
            </button>
          ))}
        </div>

        {tab === "crafts" && CRAFT_LIBRARY_CATEGORIES.map((c) => {
          const list = photos.filter((p) => p.category === c.key);
          if (!list.length) return null;
          return (
            <section key={c.key} className="space-y-3" aria-labelledby={`cat-${c.key}`}>
              <h2 id={`cat-${c.key}`} className="font-serif text-2xl font-bold text-espresso">{c.title}</h2>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
                {list.map((p) => (
                  <button key={p.image} onClick={() => setOpen({ src: p.image, caption: p.caption })} className="text-left group">
                    <div className="aspect-[4/5] rounded-2xl overflow-hidden bg-sand/40 border border-sand">
                      <img src={p.image} alt={p.caption} loading="lazy" decoding="async"
                        className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
                    </div>
                    <p className="text-xs text-walnut mt-1.5">{p.caption}</p>
                  </button>
                ))}
              </div>
            </section>
          );
        })}

        {tab === "folk" && (
          <section className="space-y-5">
            <div className="flex flex-wrap gap-2">
              {styles.map((s) => (
                <button key={s.key} onClick={() => setStyle(s.key)} aria-pressed={style === s.key}
                  className={`px-4 py-2 rounded-full text-xs font-semibold border ${style === s.key ? "bg-espresso text-gold border-espresso" : "bg-white text-espresso border-sand"}`}>
                  {s.name} <span className="opacity-70">({s.count})</span>
                </button>
              ))}
            </div>
            {current && (
              <p className="text-sm text-walnut"><strong className="text-espresso">{current.name}</strong> · {current.region} · {total} reference images</p>
            )}
            {err && <p role="alert" className="text-sm text-red-700">{err}</p>}
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3">
              {items.map((a) => (
                <button key={a.id} onClick={() => setOpen({ src: `${API_BASE}${a.image_url}`, caption: `${a.style_name} · ${a.region}` })}
                  className="aspect-square rounded-xl overflow-hidden bg-sand/40 border border-sand">
                  <img src={`${API_BASE}${a.thumb_url}`} alt={`${a.style_name} reference`} loading="lazy" decoding="async" className="w-full h-full object-cover" />
                </button>
              ))}
            </div>
            {items.length < total && (
              <button disabled={loading} onClick={() => loadPage(style, items.length)}
                className="px-6 py-2.5 rounded-full bg-espresso text-ivory text-sm font-semibold disabled:opacity-60">
                {loading ? "Loading…" : `Show more (${total - items.length} left)`}
              </button>
            )}
            {dataset && (
              <aside className="text-xs text-walnut bg-white border border-sand rounded-2xl p-4 space-y-1">
                <p><strong>Source:</strong> {dataset.name}. <strong>License:</strong> {dataset.license}.</p>
                <p>{dataset.source_note}</p>
              </aside>
            )}
          </section>
        )}
      </div>
      {open && <Lightbox src={open.src} caption={open.caption} onClose={() => setOpen(null)} />}
    </div>
  );
};

export default CraftLibraryPage;
