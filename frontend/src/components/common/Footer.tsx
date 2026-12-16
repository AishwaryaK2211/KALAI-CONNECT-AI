import React from "react";
import { Link } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import kalaiLogo from "../../assets/kalai-logo.jpg";

export const Footer: React.FC = () => (
  <footer className="bg-espresso text-ivory border-t-4 border-gold/70">
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
      <div className="grid grid-cols-1 md:grid-cols-4 gap-10">
        <div className="md:col-span-2">
          <div className="flex items-center gap-3.5 mb-4">
            <img
              src={kalaiLogo}
              alt="KALAI logo"
              className="w-12 h-12 object-contain rounded-xl bg-[#FCF9F2] p-0.5 border border-gold/40 shadow-sm shrink-0"
            />
            <div>
              <div className="font-serif text-xl font-bold tracking-[0.14em]">KALAI</div>
              <div className="text-xs text-gold uppercase tracking-widest mt-0.5">
                From the Hands of Artisans to the Hearts of the World
              </div>
            </div>
          </div>
          <p className="text-sm text-ivory/80 max-w-md leading-relaxed">
            An independent artisan empowerment, heritage preservation, and direct production platform connecting
            India’s master weavers, potters, embroiderers, and craft collectives with buyers worldwide — while
            keeping every maker in control of pricing, capacity, and cultural provenance.
          </p>
        </div>

        <div>
          <h4 className="font-serif text-gold text-base font-semibold mb-3">Studios</h4>
          <ul className="space-y-2 text-sm text-ivory/80">
            <li><Link to="/auth?role=artisan" className="hover:text-gold">Artisan Studio</Link></li>
            <li><Link to="/auth?role=buyer" className="hover:text-gold">Buyer Discovery Studio</Link></li>
            <li><Link to="/auth?role=cooperative" className="hover:text-gold">Collective Cooperative Studio</Link></li>
            <li>
              <Link to="/admin-login" className="inline-flex items-center gap-1.5 hover:text-gold">
                <ShieldCheck className="w-3.5 h-3.5" /> Verification Governance Portal
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <h4 className="font-serif text-gold text-base font-semibold mb-3">Explore Heritage</h4>
          <ul className="space-y-2 text-sm text-ivory/80">
            <li><Link to="/marketplace" className="hover:text-gold">Explore Crafts</Link></li>
            <li><Link to="/artisans" className="hover:text-gold">Meet Artisans</Link></li>
            <li><Link to="/heritage" className="hover:text-gold">Living Heritage Archive</Link></li>
            <li><Link to="/craft-library" className="hover:text-gold">Craft Library</Link></li>
            <li><Link to="/passport/KP-0001-KAN" className="hover:text-gold">Craft Passport Verification</Link></li>
          </ul>
        </div>
      </div>

      <div className="mt-12 pt-6 border-t border-ivory/15 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-ivory/65">
        <div>© {new Date().getFullYear()} KALAI · Artisan Empowerment &amp; Craft Provenance Platform</div>
        <div>Supporting 12 Indian Regional Languages · Artisan-Controlled Commitments</div>
      </div>
    </div>
  </footer>
);
