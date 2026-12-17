const NAV_ITEMS = [
  { id: "summary", label: "Podsumowanie dnia", icon: "📊" },
  { id: "pantry", label: "Spiżarnia i Skaner AI", icon: "🥬" },
  { id: "recipes", label: "Przepisy", icon: "🍳" },
  { id: "meals", label: "Dziennik posiłków", icon: "🍽️" },
  { id: "profile", label: "Profil, Cele i Waga", icon: "🎯" },
];

export default function Navbar({ activeTab, onSelectTab, hasGoal, user, onLogout }) {
  return (
    <header className="navbar">
      <div className="navbar-inner">
        <button
          type="button"
          className="navbar-brand"
          onClick={() => onSelectTab("summary")}
        >
          <span className="navbar-brand-badge" aria-hidden="true">
            🥗
          </span>
          <span>FitSpiżarnia</span>
        </button>

        <nav className="navbar-tabs" aria-label="Nawigacja główna">
          {NAV_ITEMS.map((item) => {
            const isActive = activeTab === item.id;
            const isMealLocked = item.id === "meals" && hasGoal === false;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectTab(item.id)}
                className={`nav-tab${isActive ? " active" : ""}${
                  isMealLocked ? " locked" : ""
                }`}
                aria-current={isActive ? "page" : undefined}
                title={
                  isMealLocked
                    ? "Ustaw cel żywieniowy, aby rejestrować nowe posiłki"
                    : item.label
                }
              >
                <span aria-hidden="true">{item.icon}</span>
                <span>{item.label}</span>
                {isMealLocked && (
                  <span className="nav-tab-lock" aria-label="Wymaga celu">
                    🔒
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {user && (
          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
            <span style={{ fontWeight: 500, fontSize: "0.9rem" }}>
              👤 {user.name}
            </span>
            <button
              type="button"
              onClick={onLogout}
              className="nav-tab"
              title="Wyloguj się z konta"
            >
              Wyloguj
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
