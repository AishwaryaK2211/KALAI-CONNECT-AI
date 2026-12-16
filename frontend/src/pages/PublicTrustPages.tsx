import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { BadgeCheck, FileCheck2, ShieldAlert, ShoppingBag } from "lucide-react";
import { apiFetch } from "../lib/api";
import { SpeakerButton, inr } from "../components/kalai/shared";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

const Shell: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <main className="min-h-screen bg-ivory pt-24 pb-16 px-4"><div className="max-w-5xl mx-auto">{children}</div></main>
);

const useLoad = <T,>(path: string) => {
  const [data, setData] = useState<T | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { apiFetch<T>(path).then(setData).catch((e) => setErr(e.message)); }, [path]);
  return { data, err };
};

export const TrustPassportPublicPage: React.FC = () => {
  const { kalaiId = "" } = useParams();
  const { data, err } = useLoad<any>(`/api/trust/public/${encodeURIComponent(kalaiId)}`);
  if (err) return <Shell><p className="p-6 rounded-3xl bg-white border border-sand">Trust Passport not found.</p></Shell>;
  if (!data) return <Shell><p className="text-walnut">Loading passport…</p></Shell>;
  const a = data.artisan;
  return (
    <Shell>
      <section className="rounded-[2rem] overflow-hidden shadow-xl border border-gold/40">
        <div className="bg-gradient-to-br from-espresso via-walnut to-terracotta text-ivory p-8 sm:p-10">
          <p className="text-xs uppercase tracking-[0.3em] text-gold">KALAI Trust Passport</p>
          <div className="mt-4 flex flex-col sm:flex-row gap-6 items-start justify-between">
            <div className="flex gap-5 items-center">
              {a.avatar_url ? <img src={a.avatar_url.startsWith("/") ? `${API_BASE}${a.avatar_url}` : a.avatar_url} alt={a.display_name} className="w-24 h-24 rounded-2xl object-cover border-2 border-gold" />
                : <div className="w-24 h-24 rounded-2xl bg-gold/20 border-2 border-gold flex items-center justify-center text-3xl font-bold">{a.display_name[0]}</div>}
              <div>
                <h1 className="font-display text-3xl font-bold flex items-center gap-3">{a.display_name}
                  <SpeakerButton text={data.voice_intro_text} label="Listen to artisan introduction" /></h1>
                {a.display_name_ta && <p className="text-gold">{a.display_name_ta}</p>}
                <p className="text-ivory/80">{a.primary_craft} · {a.district}, {a.state} · {a.years_experience} years</p>
              </div>
            </div>
            {data.passport.qr_svg_url && <img src={`${API_BASE}${data.passport.qr_svg_url}`} alt="Passport QR code" className="w-32 h-32 bg-white rounded-2xl p-2" />}
          </div>
          <div className="mt-6 flex flex-wrap gap-3 text-sm">
            <span className="px-3 py-1.5 rounded-full bg-gold text-espresso font-bold">ID {data.passport.kalai_artisan_id}</span>
            <span className={`px-3 py-1.5 rounded-full inline-flex items-center gap-1 ${data.passport.status === "active" ? "bg-green-100 text-green-900" : "bg-red-100 text-red-900"}`}>
              <BadgeCheck className="w-4 h-4" /> {data.passport.status === "active" ? "Documents verified by KALAI review" : `Passport ${data.passport.status}`}</span>
            <span className="px-3 py-1.5 rounded-full bg-white/10">Issued {new Date(data.passport.issued_at).toLocaleDateString()}</span>
          </div>
        </div>
        <div className="bg-white p-8 grid md:grid-cols-3 gap-8">
          <div className="md:col-span-2 space-y-4">
            <h2 className="font-display text-xl font-bold text-espresso">Craft & story</h2>
            <p className="text-walnut leading-relaxed">{a.bio_en || "This artisan has not added a biography yet."}</p>
            {a.craft_skills?.length > 0 && <div className="flex flex-wrap gap-2">{a.craft_skills.map((s: string) => <span key={s} className="px-3 py-1 rounded-full bg-ivory border border-sand text-xs">{s}</span>)}</div>}
            {data.achievements.length > 0 && <><h3 className="font-bold text-espresso">Achievements</h3><ul className="list-disc pl-5 text-sm">{data.achievements.map((x: any, i: number) => <li key={i}>{x.title}</li>)}</ul></>}
            {data.stories.length > 0 && <><h3 className="font-bold text-espresso">Craft stories</h3>
              <ul>{data.stories.map((s: any) => <li key={s.id}><Link className="text-terracotta underline" to={`/stories/${s.id}`}>{s.title}</Link></li>)}</ul></>}
          </div>
          <div>
            <h3 className="font-bold text-espresso mb-2">Products</h3>
            {data.products.length === 0 && <p className="text-sm text-walnut">No published products yet.</p>}
            <ul className="space-y-2">{data.products.map((p: any) => (
              <li key={p.id} className="p-3 rounded-2xl border border-sand text-sm flex justify-between"><span>{p.title_en}</span><b>{inr(p.selling_price)}</b></li>
            ))}</ul>
            <Link to="/marketplace" className="mt-4 inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl bg-terracotta text-white text-sm font-semibold"><ShoppingBag className="w-4 h-4" /> Shop on marketplace</Link>
          </div>
        </div>
        <p className="bg-ivory px-8 py-4 text-xs text-walnut flex gap-2"><ShieldAlert className="w-4 h-4 shrink-0" /> {data.disclaimer}</p>
      </section>
    </Shell>
  );
};

export const CraftStoryPage: React.FC = () => {
  const { storyId = "" } = useParams();
  const { data, err } = useLoad<any>(`/api/stories/public/${encodeURIComponent(storyId)}`);
  if (err) return <Shell><p className="p-6 rounded-3xl bg-white border border-sand">Story not found or not yet approved by the artisan.</p></Shell>;
  if (!data) return <Shell><p className="text-walnut">Loading story…</p></Shell>;
  const S = data.sections || {};
  const hero = (data.media || []).find((m: any) => m.kind === "image");
  const block = (title: string, body?: string) => body ? (
    <section className="space-y-2"><h2 className="font-display text-2xl font-bold text-espresso">{title}</h2><p className="text-walnut leading-relaxed whitespace-pre-line">{body}</p></section>
  ) : null;
  return (
    <Shell>
      <article className="rounded-[2rem] bg-white border border-sand overflow-hidden shadow-xl">
        <header className="relative">
          {hero ? <img src={`${API_BASE}${hero.url}`} alt={hero.caption || data.title} className="w-full h-72 sm:h-96 object-cover" /> : <div className="h-40 bg-gradient-to-r from-espresso to-terracotta" />}
          <div className="absolute inset-0 bg-gradient-to-t from-espresso/90 to-transparent flex items-end p-8">
            <div><p className="text-gold text-xs uppercase tracking-[0.3em]">Digital Craft Story</p>
              <h1 className="font-display text-3xl sm:text-4xl font-bold text-ivory">{data.title}</h1>
              <p className="text-ivory/80 text-sm mt-1">{data.artisan.name} · {data.artisan.craft} · {data.artisan.district}</p></div>
          </div>
        </header>
        <div className="p-8 grid lg:grid-cols-3 gap-10">
          <div className="lg:col-span-2 space-y-8">
            {data.narration_audio_url && <div><p className="text-xs font-semibold text-walnut mb-1">Hear it in the artisan's own voice</p><audio controls src={`${API_BASE}${data.narration_audio_url}`} className="w-full" /></div>}
            {block("Meet the artisan", S.introduction)}
            {block("The journey", S.journey)}
            {block("How it is made", S.making_process)}
            {block("Cultural heritage", S.cultural_heritage)}
            {(data.media || []).length > 0 && (
              <section><h2 className="font-display text-2xl font-bold text-espresso mb-3">From the workshop</h2>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">{data.media.map((m: any) => (
                  <figure key={m.url}>{m.kind === "video" ? <video controls src={`${API_BASE}${m.url}`} className="rounded-2xl w-full aspect-square object-cover" />
                    : <img src={`${API_BASE}${m.url}`} alt={m.caption || "Workshop"} className="rounded-2xl w-full aspect-square object-cover" />}
                    {m.caption && <figcaption className="text-xs text-walnut mt-1">{m.caption}</figcaption>}</figure>
                ))}</div></section>
            )}
          </div>
          <aside className="space-y-4">
            {data.trust_passport ? <Link to={data.trust_passport.public_path} className="flex items-center gap-2 p-4 rounded-2xl bg-green-50 border border-green-200 text-green-900 text-sm"><BadgeCheck className="w-5 h-5" /> View Trust Passport {data.trust_passport.kalai_artisan_id}</Link>
              : <p className="p-4 rounded-2xl bg-ivory border border-sand text-xs text-walnut">This artisan's Trust Passport is not yet issued.</p>}
            {data.product && <div className="p-4 rounded-2xl border border-terracotta"><p className="text-xs text-walnut">Featured product</p><p className="font-bold text-espresso">{data.product.title}</p>
              <p className="text-terracotta font-bold">{inr(data.product.price)}</p>
              <Link to="/marketplace" className="mt-2 block text-center px-4 py-2 rounded-xl bg-terracotta text-white text-sm font-semibold">Buy / enquire</Link></div>}
            {data.related_products.length > 0 && <div><p className="font-bold text-espresso text-sm mb-2">More from {data.artisan.name}</p>
              <ul className="space-y-1">{data.related_products.map((p: any) => <li key={p.id} className="text-sm flex justify-between"><span>{p.title}</span><span>{inr(p.price)}</span></li>)}</ul></div>}
            <p className="text-[11px] text-walnut">Story approved by the artisan{data.approved_at ? ` on ${new Date(data.approved_at).toLocaleDateString()}` : ""}.</p>
          </aside>
        </div>
      </article>
    </Shell>
  );
};

export const AckVerifyPage: React.FC = () => {
  const { code = "" } = useParams();
  const { data, err } = useLoad<any>(`/api/acknowledgements/verify/${encodeURIComponent(code)}`);
  return (
    <Shell>
      <section className="max-w-xl mx-auto p-8 rounded-3xl bg-white border border-sand text-center">
        <FileCheck2 className="w-10 h-10 mx-auto text-terracotta" />
        <h1 className="font-display text-2xl font-bold text-espresso mt-2">Digital Order Acknowledgement</h1>
        {err && <p className="mt-4 text-red-700">{err}</p>}
        {data && (data.valid ? (
          <div className="mt-4 space-y-1 text-sm">
            <p className="text-green-800 font-bold">✓ Authentic KALAI record</p>
            <p>Reference {data.ack_code} · Order {data.order_reference}</p>
            <p>Accepted {data.accepted_at} UTC</p>
            {!data.is_latest_version && <p className="text-amber-800">A newer version of this acknowledgement exists.</p>}
            <p className="text-[11px] text-walnut break-all">SHA-256 {data.content_hash}</p>
          </div>
        ) : <p className="mt-4 text-red-700 font-bold">No acknowledgement with this reference exists.</p>)}
        <p className="mt-4 text-[11px] text-walnut">This is a Digital Order Acknowledgement, not a legally qualified digital signature.</p>
      </section>
    </Shell>
  );
};
