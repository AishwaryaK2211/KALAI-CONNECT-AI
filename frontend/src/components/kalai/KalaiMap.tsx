import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "leaflet.markercluster";
import "leaflet.markercluster/dist/MarkerCluster.css";
import "leaflet.markercluster/dist/MarkerCluster.Default.css";
import { BadgeCheck, LocateFixed, MapPin, Search } from "lucide-react";
import { apiFetch } from "../../lib/api";
import { Card, ErrorNote, PrimaryButton, SpeakerButton, TextField, inr } from "./shared";

const KEY = import.meta.env.VITE_MAPS_PUBLIC_KEY || "";
const TILE = KEY
  ? `https://tiles.locationiq.com/v3/streets/r/{z}/{x}/{y}.png?key=${KEY}`
  : "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTR = KEY ? '© <a href="https://locationiq.com">LocationIQ</a> © OpenStreetMap contributors' : "© OpenStreetMap contributors";

const pin = (color: string) =>
  L.divIcon({
    className: "",
    html: `<div style="width:30px;height:30px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:${color};border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.35)"></div>`,
    iconSize: [30, 30], iconAnchor: [15, 30],
  });

/** mode="buyer": find opted-in artisans. mode="artisan": find opted-in business buyers. */
export const KalaiMap: React.FC<{ mode: "buyer" | "artisan" }> = ({ mode }) => {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const layer = useRef<any>(null);
  const [items, setItems] = useState<any[]>([]);
  const [sel, setSel] = useState<any>(null);
  const [center, setCenter] = useState<{ lat: number; lng: number } | null>(null);
  const [filters, setFilters] = useState({ craft: "", category: "", verified_only: false, radius_km: "500" });
  const [q, setQ] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [me, setMe] = useState<any>(null);
  const [vis, setVis] = useState({ visibility: "area", area_label: "", business_categories: "" });
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!el.current || map.current) return;
    map.current = L.map(el.current, { zoomControl: true, scrollWheelZoom: true }).setView([11.0, 78.6], 7);
    L.tileLayer(TILE, { attribution: ATTR, maxZoom: 18 }).addTo(map.current);
    layer.current = (L as any).markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 45 });
    map.current.addLayer(layer.current);
    apiFetch("/api/map/me").then((m: any) => {
      setMe(m);
      if (m.opted_in || m.latitude) {
        setVis({ visibility: m.visibility, area_label: m.area_label || "", business_categories: (m.business_categories || []).join(", ") });
        setCenter({ lat: m.latitude, lng: m.longitude });
      }
    }).catch(() => setMe(null));
    return () => { map.current?.remove(); map.current = null; };
  }, []);

  const load = async () => {
    setErr(null);
    const p = new URLSearchParams();
    if (center) { p.set("lat", String(center.lat)); p.set("lng", String(center.lng)); p.set("radius_km", filters.radius_km || "500"); }
    if (mode === "buyer") {
      if (filters.craft) p.set("craft", filters.craft);
      if (filters.category) p.set("category", filters.category);
      if (filters.verified_only) p.set("verified_only", "true");
    } else if (filters.category) p.set("category", filters.category);
    try {
      setItems(await apiFetch<any[]>(`/api/map/${mode === "buyer" ? "artisans" : "buyers"}?${p.toString()}`));
    } catch (e: any) { setErr(e.message); }
  };
  useEffect(() => { load(); }, [center]);

  useEffect(() => {
    if (!layer.current || !map.current) return;
    layer.current.clearLayers();
    const pts: L.LatLngExpression[] = [];
    items.forEach((it) => {
      const m = L.marker([it.lat, it.lng], { icon: pin(mode === "buyer" ? (it.verification_status === "verified" ? "#B85C38" : "#8A7560") : "#35241D"), keyboard: true, title: it.name || it.organization });
      m.on("click", () => setSel(it));
      layer.current.addLayer(m);
      pts.push([it.lat, it.lng]);
    });
    if (center) {
      const c = L.circleMarker([center.lat, center.lng], { radius: 8, color: "#C9A227", fillOpacity: 0.8 });
      layer.current.addLayer(c); pts.push([center.lat, center.lng]);
    }
    if (pts.length) map.current.fitBounds(L.latLngBounds(pts).pad(0.2), { maxZoom: 11 });
  }, [items]);

  const search = async () => {
    if (!q.trim()) return;
    setErr(null);
    try {
      const r = await apiFetch<any[]>(`/api/map/geocode?q=${encodeURIComponent(q)}`);
      if (!r.length) { setErr("Place not found."); return; }
      setCenter({ lat: r[0].lat, lng: r[0].lng });
    } catch (e: any) { setErr(e.message); }
  };

  const locate = () => navigator.geolocation?.getCurrentPosition(
    (p) => setCenter({ lat: p.coords.latitude, lng: p.coords.longitude }),
    () => setErr("Location permission denied — search for a place instead."),
  );

  const saveMine = async () => {
    if (!center) { setErr("Search your area or use 'Near me' first, then save."); return; }
    try {
      await apiFetch("/api/map/me", { method: "PUT", body: JSON.stringify({
        latitude: center.lat, longitude: center.lng, area_label: vis.area_label, visibility: vis.visibility,
        business_categories: vis.business_categories.split(",").map((s) => s.trim()).filter(Boolean) }) });
      setSavedMsg(vis.visibility === "hidden" ? "You are hidden from the map." : `Saved. Others see your ${vis.visibility === "precise" ? "exact location" : "approximate area (~1 km)"}.`);
      load();
    } catch (e: any) { setErr(e.message); }
  };

  return (
    <div className="space-y-4">
      <Card className="!p-0 overflow-hidden">
        <div className="p-4 flex flex-wrap gap-2 items-end border-b border-sand bg-ivory/60">
          <div className="flex-1 min-w-[200px]"><TextField label="Search a place" value={q} onChange={setQ} placeholder="Madurai, Kanchipuram…" /></div>
          <button onClick={search} className="px-3 py-2 rounded-xl bg-espresso text-gold text-sm inline-flex items-center gap-1"><Search className="w-4 h-4" /> Go</button>
          <button onClick={locate} className="px-3 py-2 rounded-xl border border-sand text-sm inline-flex items-center gap-1"><LocateFixed className="w-4 h-4" /> Near me</button>
          {mode === "buyer" && <div className="w-36"><TextField label="Craft" value={filters.craft} onChange={(v) => setFilters({ ...filters, craft: v })} placeholder="Weaving" /></div>}
          <div className="w-36"><TextField label={mode === "buyer" ? "Product category" : "Business category"} value={filters.category} onChange={(v) => setFilters({ ...filters, category: v })} /></div>
          <div className="w-24"><TextField label="Radius km" value={filters.radius_km} onChange={(v) => setFilters({ ...filters, radius_km: v })} /></div>
          {mode === "buyer" && <label className="text-xs flex items-center gap-1 pb-2"><input type="checkbox" checked={filters.verified_only} onChange={(e) => setFilters({ ...filters, verified_only: e.target.checked })} /> Verified only</label>}
          <PrimaryButton onClick={load}>Apply</PrimaryButton>
        </div>
        <div className="grid lg:grid-cols-[1fr_340px]">
          <div ref={el} className="h-[520px] lg:h-[640px] w-full z-0" role="application" aria-label={mode === "buyer" ? "Map of artisans" : "Map of business buyers"} />
          <aside className="border-l border-sand p-4 overflow-y-auto max-h-[640px] bg-white">
            {!sel && (
              <>
                <p className="text-sm font-bold text-espresso">{items.length} {mode === "buyer" ? "artisans" : "business buyers"} on the map</p>
                <p className="text-xs text-walnut mb-3">Only people who chose to appear are shown. Locations are approximate unless they opted to share precisely.</p>
                <ul className="space-y-2">{items.map((it, i) => (
                  <li key={i}><button onClick={() => { setSel(it); map.current?.setView([it.lat, it.lng], 12); }} className="w-full text-left p-2 rounded-xl border border-sand hover:border-terracotta text-sm">
                    <b>{it.name || it.organization}</b><span className="block text-xs text-walnut">{it.craft || it.buyer_type} · {it.area_label || it.district || it.city}{it.distance_km != null ? ` · ${it.distance_km} km` : ""}</span>
                  </button></li>
                ))}</ul>
              </>
            )}
            {sel && mode === "buyer" && (
              <div className="space-y-2 text-sm">
                <button className="text-xs text-terracotta" onClick={() => setSel(null)}>← All results</button>
                <div className="flex items-center justify-between"><h4 className="text-lg font-bold text-espresso">{sel.name}</h4>
                  <SpeakerButton fetchText={async () => (await apiFetch<any>(`/api/profiles/artisan/${sel.artisan_id}/intro`)).text} /></div>
                <p className="text-walnut">{sel.craft} · {sel.district} · {sel.years_experience} yrs</p>
                {sel.kalai_artisan_id ? <a href={`/trust/${sel.kalai_artisan_id}`} className="inline-flex items-center gap-1 text-xs text-green-800 bg-green-50 border border-green-200 px-2 py-1 rounded-full"><BadgeCheck className="w-3 h-3" /> Trust Passport {sel.kalai_artisan_id}</a>
                  : <span className="text-xs text-walnut">Verification: {sel.verification_status}</span>}
                <p className="font-semibold mt-2">Products</p>
                {sel.products.length === 0 && <p className="text-xs text-walnut">No published products yet.</p>}
                <ul className="space-y-1">{sel.products.map((p: any) => <li key={p.id} className="flex justify-between text-xs"><a className="underline" href={`/marketplace?product=${p.id}`}>{p.title}</a><span>{inr(p.price)}</span></li>)}</ul>
                {sel.stories.length > 0 && <><p className="font-semibold mt-2">Stories</p><ul>{sel.stories.map((s: any) => <li key={s.id}><a className="text-xs underline text-terracotta" href={`/stories/${s.id}`}>{s.title}</a></li>)}</ul></>}
                <a href="/buyer" className="block mt-3 text-center px-3 py-2 rounded-xl bg-terracotta text-white text-sm">Send an enquiry from your studio</a>
              </div>
            )}
            {sel && mode === "artisan" && (
              <div className="space-y-2 text-sm">
                <button className="text-xs text-terracotta" onClick={() => setSel(null)}>← All results</button>
                <div className="flex items-center justify-between"><h4 className="text-lg font-bold text-espresso">{sel.organization}</h4>
                  <SpeakerButton label="Listen to buyer introduction" fetchText={async () => (await apiFetch<any>(`/api/profiles/buyer/${sel.buyer_id}/intro`)).text} /></div>
                <p className="text-walnut">{sel.buyer_type} · {sel.city}{sel.distance_km != null ? ` · ${sel.distance_km} km` : ""}</p>
                <p className="text-xs">{sel.gst_verified ? "GST verified" : "GST not verified"}</p>
                <p className="font-semibold">Business categories</p><p className="text-xs">{sel.business_categories.join(", ") || "—"}</p>
                <p className="font-semibold mt-2">Open requirements</p>
                {sel.open_requirements.length === 0 ? <p className="text-xs text-walnut">None posted right now.</p> :
                  <ul className="space-y-1">{sel.open_requirements.map((r: any) => <li key={r.id} className="text-xs p-2 rounded-lg bg-ivory border border-sand">{r.title} — {r.quantity} pcs by {r.deadline}</li>)}</ul>}
                <p className="text-[11px] text-walnut mt-2">Contact happens only through Cancelled Order Rescue or bulk requirements, after you approve it.</p>
              </div>
            )}
          </aside>
        </div>
      </Card>
      <ErrorNote msg={err} />
      <Card title="Your map visibility" subtitle="You control whether and how you appear. Your home address is never shown.">
        <div className="grid sm:grid-cols-4 gap-3 items-end">
          <label className="text-xs font-semibold text-walnut">Visibility
            <select value={vis.visibility} onChange={(e) => setVis({ ...vis, visibility: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl border border-sand bg-ivory">
              <option value="hidden">Hidden</option><option value="area">Approximate area (~1 km)</option><option value="precise">Exact (business premises)</option>
            </select>
          </label>
          <TextField label="Area label shown" value={vis.area_label} onChange={(v) => setVis({ ...vis, area_label: v })} placeholder="Kanchipuram town" />
          {mode === "buyer" && <TextField label="Business categories (comma-separated)" value={vis.business_categories} onChange={(v) => setVis({ ...vis, business_categories: v })} placeholder="Textiles, home decor" />}
          <PrimaryButton onClick={saveMine}><MapPin className="w-4 h-4" /> Save my location</PrimaryButton>
        </div>
        <p className="text-[11px] text-walnut mt-2">Uses the point you searched or “Near me”. {me?.opted_in ? `Currently: ${me.visibility}.` : "You are not on the map yet."}</p>
        {savedMsg && <p className="text-xs text-green-800 mt-2">{savedMsg}</p>}
      </Card>
    </div>
  );
};
