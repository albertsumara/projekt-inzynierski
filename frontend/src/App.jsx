import { useEffect, useState } from "react";
import { getUserGoal } from "./api/userApi";
import Navbar from "./components/Navbar";
import { CURRENT_USER_ID } from "./config/constants";
import DailySummaryPage from "./pages/DailySummaryPage";
import MealLogPage from "./pages/MealLogPage";
import PantryScannerPage from "./pages/PantryScannerPage";
import ProfileGoalsWeightPage from "./pages/ProfileGoalsWeightPage";
import RecipesPage from "./pages/RecipesPage";

export default function App() {
  const [activeTab, setActiveTab] = useState("summary");
  const [hasGoal, setHasGoal] = useState(null);
  const [mealsPerDay, setMealsPerDay] = useState(4);

  useEffect(() => {
    let active = true;
    getUserGoal(CURRENT_USER_ID)
      .then((goal) => {
        if (active) setHasGoal(Boolean(goal));
      })
      .catch(() => {
        if (active) setHasGoal(null);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="app-shell">
      <Navbar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        hasGoal={hasGoal}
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
