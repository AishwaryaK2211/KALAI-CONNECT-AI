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
import { HomePage } from "./pages/HomePage";
import { MarketplacePage } from "./pages/MarketplacePage";
import { AdminStudio } from "./pages/studios/AdminStudio";
import { ArtisanStudio } from "./pages/studios/ArtisanStudio";
import { BuyerStudio } from "./pages/studios/BuyerStudio";
import { CooperativeStudio } from "./pages/studios/CooperativeStudio";

const ProtectedRoute: React.FC<{ role: string; children: React.ReactNode }> = ({ role, children }) => {
  const { user, loading } = useAuth();
  if (loading) return <div className="min-h-screen pt-28 text-center text-walnut">Loading studio...</div>;
  if (!user) return <Navigate to={role === "admin" ? "/admin-login" : `/auth?role=${role}`} replace />;
  if (user.role !== role) return <Navigate to="/" replace />;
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
            <Route path="/passport/:passportCode" element={<CraftPassportPage />} />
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
