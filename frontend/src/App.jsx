import { useEffect, useState } from "react";
import { getCurrentUser, logoutUser } from "./api/authApi";
import { getAuthToken } from "./api/client";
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
  const [authLoading, setAuthLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("summary");
  const [hasGoal, setHasGoal] = useState(null);
  const [mealsPerDay, setMealsPerDay] = useState(4);

  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      setAuthLoading(false);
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
    if (!user) {
      setHasGoal(null);
      return;
    }

    let active = true;
    getUserGoal(user.id)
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
      <div style={{ padding: "2rem", textAlign: "center" }}>
        Ładowanie...
      </div>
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