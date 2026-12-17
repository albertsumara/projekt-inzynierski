import { useEffect, useState } from "react";
import { getCurrentUser, logoutUser } from "./api/authApi";
import { AUTH_LOGOUT_EVENT, getAuthToken } from "./api/client";
import { getUserGoal } from "./api/userApi";
import Navbar from "./components/Navbar";
import AuthPage from "./pages/AuthPage";
import DailySummaryPage from "./pages/DailySummaryPage";
import MealLogPage from "./pages/MealLogPage";
import PantryScannerPage from "./pages/PantryScannerPage";
import ProfileGoalsWeightPage from "./pages/ProfileGoalsWeightPage";
import RecipesPage from "./pages/RecipesPage";

export default function App() {
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(() => Boolean(getAuthToken()));
  const [activeTab, setActiveTab] = useState("summary");
  const [hasGoal, setHasGoal] = useState(null);
  const [mealsPerDay, setMealsPerDay] = useState(4);

  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      return;
    }

    getCurrentUser()
      .then((u) => setUser(u))
      .catch(() => {
        logoutUser();
        setUser(null);
      })
      .finally(() => setAuthLoading(false));
  }, []);

  useEffect(() => {
    window.addEventListener(AUTH_LOGOUT_EVENT, handleLogout);
    return () => window.removeEventListener(AUTH_LOGOUT_EVENT, handleLogout);
  }, []);

  useEffect(() => {
    // handleLogout resets hasGoal, so a logged-out user needs nothing here.
    if (!user) {
      return;
    }

    let active = true;
    getUserGoal()
      .then((goal) => {
        if (active) setHasGoal(Boolean(goal));
      })
      .catch(() => {
        if (active) setHasGoal(null);
      });
    return () => {
      active = false;
    };
  }, [user]);

  function handleLogout() {
    logoutUser();
    setUser(null);
    setHasGoal(null);
    setActiveTab("summary");
  }

  if (authLoading) {
    return (
      <div style={{ padding: "2rem", textAlign: "center" }}>Ładowanie...</div>
    );
  }

  if (!user) {
    return <AuthPage onAuthSuccess={setUser} />;
  }

  return (
    <div className="app-shell">
      <Navbar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        hasGoal={hasGoal}
        user={user}
        onLogout={handleLogout}
      />

      <main className="app-main">
        {activeTab === "summary" && (
          <DailySummaryPage
            onNavigate={setActiveTab}
            hasGoal={hasGoal}
            mealsPerDay={mealsPerDay}
            onChangeMealsPerDay={setMealsPerDay}
          />
        )}
        {activeTab === "pantry" && <PantryScannerPage />}
        {activeTab === "recipes" && (
          <RecipesPage
            hasGoal={hasGoal !== false}
            onNavigate={setActiveTab}
            mealsPerDay={mealsPerDay}
            onChangeMealsPerDay={setMealsPerDay}
          />
        )}
        {activeTab === "meals" && (
          <MealLogPage
            hasGoal={hasGoal}
            onNavigate={setActiveTab}
            mealsPerDay={mealsPerDay}
            onChangeMealsPerDay={setMealsPerDay}
          />
        )}
        {activeTab === "profile" && (
          <ProfileGoalsWeightPage onGoalStatusChange={setHasGoal} />
        )}
      </main>
    </div>
  );
}
