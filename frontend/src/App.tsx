import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AmmuAssistantPage } from "./pages/AmmuAssistantPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { CookingCopilotPage } from "./pages/CookingCopilotPage";
import { DashboardPage } from "./pages/DashboardPage";
import { DecisionEnginePage } from "./pages/DecisionEnginePage";
import { FamilyProfilesPage } from "./pages/FamilyProfilesPage";
import { FoodWastePage } from "./pages/FoodWastePage";
import { GroceryOptimizerPage } from "./pages/GroceryOptimizerPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MealPlannerPage } from "./pages/MealPlannerPage";
import { NutritionPage } from "./pages/NutritionPage";
import { RecipeDetailPage } from "./pages/RecipeDetailPage";
import { RecipeExplorerPage } from "./pages/RecipeExplorerPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SettingsPage } from "./pages/SettingsPage";
import { SmartPantryPage } from "./pages/SmartPantryPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return <div style={{ padding: 40, textAlign: "center" }}>Loading BHOJAN...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => (
  <AuthProvider>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/pantry" element={<SmartPantryPage />} />
          <Route path="/decision" element={<DecisionEnginePage />} />
          <Route path="/recipes" element={<RecipeExplorerPage />} />
          <Route path="/recipes/:id" element={<RecipeDetailPage />} />
          <Route path="/family" element={<FamilyProfilesPage />} />
          <Route path="/groceries" element={<GroceryOptimizerPage />} />
          <Route path="/meal-plans" element={<MealPlannerPage />} />
          <Route path="/nutrition" element={<NutritionPage />} />
          <Route path="/waste" element={<FoodWastePage />} />
          <Route path="/ammu" element={<AmmuAssistantPage />} />
          <Route path="/copilot" element={<CookingCopilotPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </AuthProvider>
);

export default App;
