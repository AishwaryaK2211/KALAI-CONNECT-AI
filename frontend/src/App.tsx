import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { MotionConfig } from "framer-motion";
import { Navbar } from "./components/common/Navbar";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AdminLoginPage } from "./pages/AdminLoginPage";
import { ArtisansPage } from "./pages/ArtisansPage";
import { AuthPage } from "./pages/AuthPage";
import { CraftPassportPage } from "./pages/CraftPassportPage";
import { HeritageLibraryPage } from "./pages/HeritageLibraryPage";
import { CraftLibraryPage } from "./pages/CraftLibraryPage";
import { HomePage } from "./pages/HomePage";
import { MarketplacePage } from "./pages/MarketplacePage";
import { AckVerifyPage, CraftStoryPage, TrustPassportPublicPage } from "./pages/PublicTrustPages";
import { AdminStudio } from "./pages/studios/AdminStudio";
import { ArtisanStudio } from "./pages/studios/ArtisanStudio";
import { BuyerStudio } from "./pages/studios/BuyerStudio";
import { CooperativeStudio } from "./pages/studios/CooperativeStudio";

import kalaiLogo from "./assets/kalai-logo.jpg";

const ProtectedRoute: React.FC<{ role: string; children: React.ReactNode }> = ({ role, children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen pt-28 flex flex-col items-center justify-center gap-3 bg-ivory text-walnut">
        <img src={kalaiLogo} alt="KALAI" className="w-14 h-14 object-contain rounded-2xl border border-gold/40 bg-[#FCF9F2] p-1 shadow-sm" />
        <span className="font-serif text-lg font-semibold text-espresso">Loading KALAI...</span>
      </div>
    );
  }
  if (!user) return <Navigate to={role === "admin" ? "/admin-login" : `/auth?role=${role}`} replace />;
  // Signed in with a different role: send them to their own dashboard instead of a dead end.
  if (user.role !== role) return <Navigate to={`/${user.role}`} replace />;
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <MotionConfig reducedMotion="user">
      <AuthProvider>
        <BrowserRouter>
          <Navbar />
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/marketplace" element={<MarketplacePage />} />
            <Route path="/artisans" element={<ArtisansPage />} />
            <Route path="/heritage" element={<HeritageLibraryPage />} />
            <Route path="/heritage/:publicationCode" element={<HeritageLibraryPage />} />
            <Route path="/craft-library" element={<CraftLibraryPage />} />
            <Route path="/passport/:passportCode" element={<CraftPassportPage />} />
            <Route path="/trust/:kalaiId" element={<TrustPassportPublicPage />} />
            <Route path="/stories/:storyId" element={<CraftStoryPage />} />
            <Route path="/verify-ack/:code" element={<AckVerifyPage />} />
            <Route path="/auth" element={<AuthPage />} />
            <Route path="/admin-login" element={<AdminLoginPage />} />

            <Route
              path="/artisan/*"
              element={
                <ProtectedRoute role="artisan">
                  <ArtisanStudio />
                </ProtectedRoute>
              }
            />
            <Route
              path="/buyer/*"
              element={
                <ProtectedRoute role="buyer">
                  <BuyerStudio />
                </ProtectedRoute>
              }
            />
            <Route
              path="/cooperative/*"
              element={
                <ProtectedRoute role="cooperative">
                  <CooperativeStudio />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/*"
              element={
                <ProtectedRoute role="admin">
                  <AdminStudio />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </MotionConfig>
  );
};

export default App;
