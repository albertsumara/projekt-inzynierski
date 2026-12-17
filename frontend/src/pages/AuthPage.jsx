import { useState } from "react";
import { getCurrentUser, loginUser, registerUser } from "../api/authApi";

// Same rules as the backend (RegisterRequest).
const USERNAME_PATTERN = "\\s*[A-Za-z][A-Za-z0-9_]*\\s*";
const PASSWORD_MIN_LENGTH = 6;
// bcrypt reads at most 72 bytes, and a Polish letter takes 2 bytes in UTF-8.
const PASSWORD_MAX_BYTES = 72;

function passwordByteLength(password) {
  return new TextEncoder().encode(password).length;
}

export default function AuthPage({ onAuthSuccess }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (mode === "register" && passwordByteLength(password) > PASSWORD_MAX_BYTES) {
      setError(
        `Hasło jest za długie (maksymalnie ${PASSWORD_MAX_BYTES} bajty, polskie znaki liczą się podwójnie).`,
      );
      return;
    }

    setLoading(true);

    try {
      if (mode === "register") {
        await registerUser(name.trim(), password);
      }
      await loginUser(name.trim(), password);
      const user = await getCurrentUser();
      onAuthSuccess(user);
    } catch (err) {
      setError(err?.message || "Wystąpił błąd. Spróbuj ponownie.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "1.5rem",
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: "400px",
          background: "#ffffff",
          borderRadius: "16px",
          padding: "2rem",
          boxShadow: "0 10px 30px rgba(0, 0, 0, 0.08)",
          border: "1px solid #e5e7eb",
        }}
      >
        <h1 style={{ marginTop: 0, marginBottom: "0.5rem", fontSize: "1.5rem" }}>
          {mode === "login" ? "Zaloguj się" : "Utwórz konto"}
        </h1>
        <p style={{ marginTop: 0, marginBottom: "1.5rem", color: "#6b7280", fontSize: "0.95rem" }}>
          {mode === "login"
            ? "Wpisz swoją nazwę użytkownika i hasło."
            : "Załóż konto, aby zapisywać spiżarnię, posiłki i cele."}
        </p>

        {error && (
          <div
            style={{
              background: "#fef2f2",
              color: "#b91c1c",
              border: "1px solid #fecaca",
              borderRadius: "8px",
              padding: "0.75rem 1rem",
              marginBottom: "1rem",
              fontSize: "0.9rem",
            }}
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div>
            <label style={{ display: "block", marginBottom: "0.35rem", fontWeight: 500 }}>
              Nazwa użytkownika
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              minLength={3}
              maxLength={50}
              pattern={USERNAME_PATTERN}
              title="Od 3 do 50 znaków: litery łacińskie, cyfry i _. Musi zaczynać się od litery."
              required
              placeholder="np. Julia"
              style={{
                width: "100%",
                padding: "0.65rem 0.85rem",
                borderRadius: "8px",
                border: "1px solid #d1d5db",
                boxSizing: "border-box",
              }}
            />
          </div>

          <div>
            <label style={{ display: "block", marginBottom: "0.35rem", fontWeight: 500 }}>
              Hasło
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={PASSWORD_MIN_LENGTH}
              maxLength={PASSWORD_MAX_BYTES}
              required
              placeholder="Minimum 6 znaków"
              style={{
                width: "100%",
                padding: "0.65rem 0.85rem",
                borderRadius: "8px",
                border: "1px solid #d1d5db",
                boxSizing: "border-box",
              }}
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            style={{
              marginTop: "0.5rem",
              padding: "0.75rem",
              borderRadius: "8px",
              border: "none",
              background: "#16a34a",
              color: "#ffffff",
              fontWeight: 600,
              cursor: loading ? "not-allowed" : "pointer",
              opacity: loading ? 0.7 : 1,
            }}
          >
            {loading
              ? "Przetwarzanie..."
              : mode === "login"
                ? "Zaloguj się"
                : "Zarejestruj się"}
          </button>
        </form>

        <div style={{ marginTop: "1.25rem", textAlign: "center", fontSize: "0.9rem", color: "#4b5563" }}>
          {mode === "login" ? "Nie masz jeszcze konta? " : "Masz już konto? "}
          <button
            type="button"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
            }}
            style={{
              background: "none",
              border: "none",
              color: "#16a34a",
              fontWeight: 600,
              cursor: "pointer",
              padding: 0,
            }}
          >
            {mode === "login" ? "Zarejestruj się" : "Zaloguj się"}
          </button>
        </div>
      </div>
    </div>
  );
}
