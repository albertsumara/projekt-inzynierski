import { useCallback, useEffect, useMemo, useState } from "react";
import {
  addUserWeight,
  editUserWeight,
  getUserGoal,
  getUserProfile,
  getUserProgress,
  proposeUserGoal,
  removeUserWeight,
  setUserGoal,
  setUserProfile,
} from "../api/userApi";
import AlertBanner from "../components/AlertBanner";
import LoadingState from "../components/LoadingState";
import WeightChart from "../components/WeightChart";
import { CURRENT_USER_ID } from "../config/constants";
import {
  calculateAgeUtc,
  formatDatePl,
  getUtcToday,
  shiftIsoDate,
} from "../utils/dates";
import { formatNumber } from "../utils/formatters";
import {
  translateActivityLevel,
  translateGender,
  translateGoalType,
  translateWarning,
} from "../utils/translations";

const ACTIVITY_LEVELS = [
  "sedentary",
  "light",
  "moderate",
  "active",
  "very_active",
];

const GOAL_TYPES = ["lose", "maintain", "gain"];

function getDeviation(value, proposed) {
  if (!proposed || proposed <= 0) return 0;
  return Math.abs(value - proposed) / proposed;
}

export default function ProfileGoalsWeightPage({ onGoalStatusChange }) {
  const todayUtc = getUtcToday();
  const defaultFutureDate = shiftIsoDate(todayUtc, 60);

  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState(null);
  const [statusMessage, setStatusMessage] = useState(null);

  const [profile, setProfile] = useState(null);
  const [activeGoal, setActiveGoal] = useState(null);
  const [progress, setProgress] = useState({ users_goals: [], users_weights: [] });

  const [gender, setGender] = useState("male");
  const [birthDate, setBirthDate] = useState("1996-06-01");
  const [heightCm, setHeightCm] = useState("180");
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileValidationError, setProfileValidationError] = useState(null);

  const [showGoalEditor, setShowGoalEditor] = useState(false);
  const [goalWeightKg, setGoalWeightKg] = useState("80");
  const [activityLevel, setActivityLevel] = useState("moderate");
  const [goalType, setGoalType] = useState("maintain");
  const [targetWeightKg, setTargetWeightKg] = useState("");
  const [targetDate, setTargetDate] = useState(defaultFutureDate);

  const [proposing, setProposing] = useState(false);
  const [goalValidationError, setGoalValidationError] = useState(null);
  const [proposal, setProposal] = useState(null);

  const [finalCalories, setFinalCalories] = useState("");
  const [finalProtein, setFinalProtein] = useState("");
  const [finalFat, setFinalFat] = useState("");
  const [finalCarbs, setFinalCarbs] = useState("");
  const [savingGoal, setSavingGoal] = useState(false);
  const [confirmDeviationModal, setConfirmDeviationModal] = useState(false);

  const [newWeightInput, setNewWeightInput] = useState("");
  const [savingWeight, setSavingWeight] = useState(false);
  const [editingWeightId, setEditingWeightId] = useState(null);
  const [editingWeightVal, setEditingWeightVal] = useState("");
  const [savingWeightEdit, setSavingWeightEdit] = useState(false);
  const [weightToDelete, setWeightToDelete] = useState(null);
  const [deletingWeight, setDeletingWeight] = useState(false);

  const [reloadTick, setReloadTick] = useState(0);

  const loadAll = useCallback(() => {
    setReloadTick((t) => t + 1);
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      getUserProfile(CURRENT_USER_ID),
      getUserGoal(CURRENT_USER_ID),
      getUserProgress(CURRENT_USER_ID),
    ])
      .then(([profileData, goalData, progressData]) => {
        if (!active) return;
        setPageError(null);
        setProfile(profileData);
        setActiveGoal(goalData);
        setProgress(progressData || { users_goals: [], users_weights: [] });
        onGoalStatusChange?.(Boolean(goalData));

        if (profileData) {
          setGender(profileData.gender);
          setBirthDate(profileData.birth_date);
          setHeightCm(String(profileData.height_cm));
        }

        const weights = progressData?.users_weights || [];
        const latestWeight =
          weights.length > 0 ? weights[weights.length - 1].weight_kg : null;

        if (goalData) {
          setGoalWeightKg(String(latestWeight ?? goalData.weight_kg));
          setActivityLevel(goalData.activity_level);
          setGoalType(goalData.goal_type);
          setTargetWeightKg(
            goalData.target_weight_kg ? String(goalData.target_weight_kg) : "",
          );
          if (goalData.target_date && goalData.target_date > todayUtc) {
            setTargetDate(goalData.target_date);
          }
        } else {
          if (latestWeight) {
            setGoalWeightKg(String(latestWeight));
          }
          if (profileData) {
            setShowGoalEditor(true);
          }
        }
      })
      .catch((err) => {
        if (!active) return;
        setPageError(err.message || "Nie udało się pobrać danych profilu i celów.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [onGoalStatusChange, todayUtc, reloadTick]);

  const endedGoalBanner = useMemo(() => {
    const goals = progress.users_goals || [];
    if (goals.length < 2) return false;
    const newest = goals[goals.length - 1];
    const prev = goals[goals.length - 2];
    if (newest.goal_type !== "maintain" || !prev.target_date) return false;
    const nextDay = shiftIsoDate(prev.target_date, 1);
    return String(newest.valid_from || "").slice(0, 10) === nextDay;
  }, [progress.users_goals]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setProfileValidationError(null);

    const age = calculateAgeUtc(birthDate);
    if (age === null || age < 18 || age > 120) {
      setProfileValidationError("Wiek użytkownika musi mieścić się w przedziale 18–120 lat.");
      return;
    }

    const h = Number(heightCm);
    if (!Number.isFinite(h) || h <= 50 || h >= 300) {
      setProfileValidationError("Wzrost musi być większy niż 50 cm i mniejszy niż 300 cm.");
      return;
    }

    const roundedHeight = Math.round(h * 10) / 10;

    setSavingProfile(true);
    setPageError(null);
    try {
      const saved = await setUserProfile({
        user_id: CURRENT_USER_ID,
        gender,
        birth_date: birthDate,
        height_cm: roundedHeight,
      });
      const wasNew = !profile;
      setProfile(saved);
      setStatusMessage(
        wasNew
          ? "Profil został utworzony! Teraz możesz obliczyć i zapisać swój dzienny cel żywieniowy."
          : "Profil został zaktualizowany. Zmiana profilu nie nadpisuje automatycznie bieżącego celu.",
      );
      if (!activeGoal) {
        setShowGoalEditor(true);
      }
    } catch (err) {
      setPageError(err.message || "Nie udało się zapisać profilu.");
    } finally {
      setSavingProfile(false);
    }
  };

  const validateGoalParams = () => {
    const w = Number(goalWeightKg);
    if (!Number.isFinite(w) || w <= 20 || w >= 400) {
      return "Aktualna waga musi być w przedziale 20–400 kg (maks. 2 miejsca po przecinku).";
    }

    if (goalType !== "maintain") {
      const tw = Number(targetWeightKg);
      if (!Number.isFinite(tw) || tw <= 20 || tw >= 400) {
        return "Podaj poprawną wagę docelową (20–400 kg).";
      }
      if (goalType === "lose" && tw >= w) {
        return "Przy redukcji waga docelowa musi być niższa niż aktualna waga.";
      }
      if (goalType === "gain" && tw <= w) {
        return "Przy przyroście masy waga docelowa musi być wyższa niż aktualna waga.";
      }
      if (!targetDate || targetDate <= todayUtc) {
        return "Data docelowa musi być późniejsza niż dzisiejsza data.";
      }
    }
    return null;
  };

  const handleCalculateProposal = async (e) => {
    e.preventDefault();
    const errMsg = validateGoalParams();
    if (errMsg) {
      setGoalValidationError(errMsg);
      return;
    }

    setGoalValidationError(null);
    setProposing(true);
    setPageError(null);

    try {
      const w = Math.round(Number(goalWeightKg) * 100) / 100;
      const tw =
        goalType !== "maintain"
          ? Math.round(Number(targetWeightKg) * 100) / 100
          : undefined;

      const res = await proposeUserGoal({
        user_id: CURRENT_USER_ID,
        weight_kg: w,
        activity_level: activityLevel,
        goal_type: goalType,
        target_weight_kg: tw,
        target_date: goalType !== "maintain" ? targetDate : undefined,
      });

      setProposal(res);
      setFinalCalories(String(res.calories));
      setFinalProtein(String(res.protein));
      setFinalFat(String(res.fat));
      setFinalCarbs(String(res.carbs));
    } catch (err) {
      setPageError(err.message || "Nie udało się obliczyć propozycji planu.");
    } finally {
      setProposing(false);
    }
  };

  const goalChecks = useMemo(() => {
    const kcal = parseInt(finalCalories, 10) || 0;
    const prot = parseInt(finalProtein, 10) || 0;
    const fat = parseInt(finalFat, 10) || 0;
    const carbs = parseInt(finalCarbs, 10) || 0;
    const macroKcal = 4 * prot + 4 * carbs + 9 * fat;
    const minSafeKcal = profile?.gender === "female" ? 1200 : 1500;

    const kcalDev = proposal ? getDeviation(kcal, proposal.calories) : 0;
    const protDev = proposal ? getDeviation(prot, proposal.protein) : 0;
    const fatDev = proposal ? getDeviation(fat, proposal.fat) : 0;
    const carbsDev = proposal ? getDeviation(carbs, proposal.carbs) : 0;

    const hasLargeDeviation =
      kcalDev > 0.1 || protDev > 0.1 || fatDev > 0.1 || carbsDev > 0.1;

    return {
      kcal,
      prot,
      fat,
      carbs,
      macroKcal,
      minSafeKcal,
      belowSafeMin: kcal > 0 && kcal < minSafeKcal,
      macroMismatch: kcal > 0 && Math.abs(macroKcal - kcal) > Math.max(80, kcal * 0.08),
      kcalDev,
      protDev,
      fatDev,
      carbsDev,
      hasLargeDeviation,
    };
  }, [finalCalories, finalProtein, finalFat, finalCarbs, proposal, profile]);

  const executeSaveGoal = async () => {
    const paramErr = validateGoalParams();
    if (paramErr) {
      setGoalValidationError(paramErr);
      return;
    }

    const { kcal, prot, fat, carbs } = goalChecks;
    if (kcal <= 0 || kcal >= 10000) {
      setGoalValidationError("Kalorie muszą być liczbą całkowitą z przedziału 1–9999 kcal.");
      return;
    }
    if (prot < 0 || prot >= 1000 || fat < 0 || fat >= 1000) {
      setGoalValidationError("Białko i tłuszcze muszą mieścić się w przedziale 0–999 g.");
      return;
    }
    if (carbs < 0 || carbs >= 2000) {
      setGoalValidationError("Węglowodany muszą mieścić się w przedziale 0–1999 g.");
      return;
    }

    setSavingGoal(true);
    setGoalValidationError(null);
    setPageError(null);
    setConfirmDeviationModal(false);

    try {
      const w = Math.round(Number(goalWeightKg) * 100) / 100;
      const tw =
        goalType !== "maintain"
          ? Math.round(Number(targetWeightKg) * 100) / 100
          : undefined;

      await setUserGoal({
        user_id: CURRENT_USER_ID,
        weight_kg: w,
        activity_level: activityLevel,
        goal_type: goalType,
        target_weight_kg: tw,
        target_date: goalType !== "maintain" ? targetDate : undefined,
        calories: kcal,
        protein: prot,
        fat: fat,
        carbs: carbs,
      });

      setProposal(null);
      setShowGoalEditor(false);
      setStatusMessage(
        "Cel żywieniowy został zapisany, a dzisiejsza waga została dopisana do historii! Możesz teraz rejestrować posiłki.",
      );
      loadAll();
    } catch (err) {
      setPageError(err.message || "Nie udało się zapisać celu żywieniowego.");
    } finally {
      setSavingGoal(false);
    }
  };

  const handleSaveGoalClick = (e) => {
    e.preventDefault();
    if (goalChecks.hasLargeDeviation) {
      setConfirmDeviationModal(true);
    } else {
      executeSaveGoal();
    }
  };

  const hasWeightToday = (progress.users_weights || []).some(
    (entry) => entry.date === todayUtc,
  );

  const handleAddWeight = async (e) => {
    e.preventDefault();
    if (hasWeightToday) {
      setPageError("Dzisiejsza waga jest już zapisana. Użyj „Popraw” w historii, aby ją zmienić.");
      return;
    }
    const val = Number(newWeightInput);
    if (!Number.isFinite(val) || val <= 20 || val >= 400) {
      setPageError("Podaj poprawną wagę w przedziale 20–400 kg (maks. 2 miejsca po przecinku).");
      return;
    }
    const rounded = Math.round(val * 100) / 100;
    setSavingWeight(true);
    setPageError(null);
    try {
      await addUserWeight({
        user_id: CURRENT_USER_ID,
        weight_kg: rounded,
      });
      setNewWeightInput("");
      setStatusMessage(
        `Zapisano dzisiejsze ważenie (${formatNumber(rounded, 2)} kg).`,
      );
      loadAll();
    } catch (err) {
      setPageError(err.message || "Nie udało się zapisać ważenia.");
    } finally {
      setSavingWeight(false);
    }
  };

  const handleSaveWeightEdit = async (entryId) => {
    const val = Number(editingWeightVal);
    if (!Number.isFinite(val) || val <= 20 || val >= 400) {
      setPageError("Podaj poprawną wagę w przedziale 20–400 kg.");
      return;
    }
    const rounded = Math.round(val * 100) / 100;
    setSavingWeightEdit(true);
    setPageError(null);
    try {
      await editUserWeight(entryId, rounded);
      setEditingWeightId(null);
      setStatusMessage("Zaktualizowano wpis w historii wagi.");
      loadAll();
    } catch (err) {
      setPageError(err.message || "Nie udało się poprawić wpisu wagi.");
    } finally {
      setSavingWeightEdit(false);
    }
  };

  const handleDeleteWeight = async () => {
    setDeletingWeight(true);
    setPageError(null);
    try {
      await removeUserWeight(weightToDelete.id);
      setStatusMessage("Usunięto wpis z historii wagi.");
      loadAll();
    } catch (err) {
      setPageError(err.message || "Nie udało się usunąć wpisu wagi.");
    } finally {
      setDeletingWeight(false);
      setWeightToDelete(null);
    }
  };

  const weightsDesc = useMemo(
    () => [...(progress.users_weights || [])].reverse(),
    [progress.users_weights],
  );

  const goalsDesc = useMemo(
    () => [...(progress.users_goals || [])].reverse(),
    [progress.users_goals],
  );

  if (loading) {
    return <LoadingState message="Ładowanie profilu, celów i historii wagi..." />;
  }

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div>
          <h1 className="page-title">Profil, Cele i Waga</h1>
          <p className="page-subtitle">
            Zarządzaj swoimi danymi, zapotrzebowaniem kalorycznym oraz śledź historię wagi.
          </p>
        </div>
      </div>

      {statusMessage && (
        <AlertBanner
          type="success"
          message={statusMessage}
          onClose={() => setStatusMessage(null)}
        />
      )}

      {pageError && (
        <AlertBanner
          type="error"
          message={pageError}
          onClose={() => setPageError(null)}
        />
      )}

      {endedGoalBanner && (
        <AlertBanner
          type="info"
          title="Zakończył się okres Twojego poprzedniego celu!"
          message="System automatycznie przełączył Twój plan na utrzymanie wagi. Zapisz aktualne ważenie poniżej i ustaw nowy cel, jeśli chcesz kontynuować zmianę wagi."
        />
      )}

      <section className="card stack-md">
        <div className="row-between">
          <div>
            <h2 className="card-title">
              {profile ? "👤 Twój profil" : "👋 Utwórz swój profil"}
            </h2>
            <p className="small muted">
              {profile
                ? `Wiek: ${profile.age} lat · Płeć: ${translateGender(profile.gender)} · Wzrost: ${formatNumber(profile.height_cm, 1)} cm`
                : "Twój profil nie istnieje jeszcze w bazie danych. Wypełnij poniższe dane, aby rozpocząć konfigurację celu."}
            </p>
          </div>
          {!profile && <span className="badge badge-yellow">Krok 1 z 2</span>}
        </div>

        {profileValidationError && (
          <AlertBanner
            type="error"
            message={profileValidationError}
            onClose={() => setProfileValidationError(null)}
          />
        )}

        <form onSubmit={handleSaveProfile} className="stack-md">
          <div className="grid-3">
            <div className="field">
              <label className="field-label" htmlFor="profile-gender">
                Płeć
              </label>
              <select
                id="profile-gender"
                className="select"
                value={gender}
                onChange={(e) => setGender(e.target.value)}
                required
              >
                <option value="male">{translateGender("male")}</option>
                <option value="female">{translateGender("female")}</option>
              </select>
            </div>

            <div className="field">
              <label className="field-label" htmlFor="profile-birth">
                Data urodzenia
              </label>
              <input
                id="profile-birth"
                type="date"
                className="input"
                value={birthDate}
                onChange={(e) => setBirthDate(e.target.value)}
                required
              />
              <span className="field-hint">Wymagany wiek: 18–120 lat</span>
            </div>

            <div className="field">
              <label className="field-label" htmlFor="profile-height">
                Wzrost (cm)
              </label>
              <input
                id="profile-height"
                type="number"
                min="51"
                max="299"
                step="0.1"
                className="input"
                value={heightCm}
                onChange={(e) => setHeightCm(e.target.value)}
                required
              />
              <span className="field-hint">Zakres: 51–299 cm (dokładność 0,1 cm)</span>
            </div>
          </div>

          <div className="row-between">
            <span className="small muted">
              {profile
                ? "Aktualizacja profilu nie zmienia bieżącego celu — aby przeliczyć limit, wygeneruj nową propozycję poniżej."
                : "Dane profilu służą do wyliczenia podstawowej przemiany materii (BMR)."}
            </span>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={savingProfile}
            >
              {savingProfile
                ? "Zapisywanie..."
                : profile
                  ? "Zapisz zmiany profilu"
                  : "Utwórz profil"}
            </button>
          </div>
        </form>
      </section>

      <section className="card stack-md">
        <div className="row-between">
          <div>
            <h2 className="card-title">🎯 Cel żywieniowy</h2>
            <p className="small muted">
              {activeGoal
                ? `Aktywny od ${formatDatePl(activeGoal.valid_from)}`
                : "Ustal dzienny limit kalorii i makroskładników, aby odblokować dziennik posiłków."}
            </p>
          </div>

          {profile && activeGoal && (
            <button
              type="button"
              className="btn btn-outline-primary btn-sm"
              onClick={() => {
                setShowGoalEditor((v) => !v);
                setProposal(null);
              }}
            >
              {showGoalEditor ? "Ukryj kalkulator celu" : "Zmień cel / przelicz plan"}
            </button>
          )}
        </div>

        {!profile ? (
          <AlertBanner
            type="info"
            message="Najpierw utwórz swój profil powyżej, aby móc obliczyć i zapisać cel żywieniowy."
          />
        ) : (
          <>
            {activeGoal && (
              <div className="card-subtle stack-md">
                <div className="row-between">
                  <div className="row" style={{ gap: 8 }}>
                    <span className="badge badge-green">
                      {translateGoalType(activeGoal.goal_type)}
                    </span>
                    <span className="badge badge-blue">
                      Aktywność: {translateActivityLevel(activeGoal.activity_level, true)}
                    </span>
                    <span className="badge badge-neutral">
                      Waga startowa: {formatNumber(activeGoal.weight_kg, 1)} kg
                    </span>
                    {activeGoal.target_weight_kg && (
                      <span className="badge badge-yellow">
                        Cel: {formatNumber(activeGoal.target_weight_kg, 1)} kg do{" "}
                        {formatDatePl(activeGoal.target_date)}
                      </span>
                    )}
                  </div>
                </div>

                <div className="grid-4">
                  <div>
                    <div className="small muted">Dzienne kalorie</div>
                    <strong style={{ fontSize: "1.2rem" }}>
                      {formatNumber(activeGoal.calories, 0)} kcal
                    </strong>
                  </div>
                  <div>
                    <div className="small muted">Białko</div>
                    <strong style={{ fontSize: "1.2rem" }}>
                      {formatNumber(activeGoal.protein, 0)} g
                    </strong>
                  </div>
                  <div>
                    <div className="small muted">Węglowodany</div>
                    <strong style={{ fontSize: "1.2rem" }}>
                      {formatNumber(activeGoal.carbs, 0)} g
                    </strong>
                  </div>
                  <div>
                    <div className="small muted">Tłuszcze</div>
                    <strong style={{ fontSize: "1.2rem" }}>
                      {formatNumber(activeGoal.fat, 0)} g
                    </strong>
                  </div>
                </div>
              </div>
            )}

            {(showGoalEditor || !activeGoal) && (
              <div className="stack-md" style={{ borderTop: activeGoal ? "1px solid var(--border)" : "none", paddingTop: activeGoal ? 16 : 0 }}>
                <h3 style={{ fontSize: "1rem", fontWeight: 650 }}>
                  {activeGoal ? "Nowy plan żywieniowy" : "Krok 2: Oblicz i zapisz swój cel"}
                </h3>

                {goalValidationError && (
                  <AlertBanner
                    type="error"
                    message={goalValidationError}
                    onClose={() => setGoalValidationError(null)}
                  />
                )}

                <form onSubmit={handleCalculateProposal} className="stack-md">
                  <div className="grid-3">
                    <div className="field">
                      <label className="field-label" htmlFor="goal-weight">
                        Aktualna waga (kg)
                      </label>
                      <input
                        id="goal-weight"
                        type="number"
                        min="20.1"
                        max="399.9"
                        step="0.1"
                        className="input"
                        value={goalWeightKg}
                        onChange={(e) => {
                          setGoalWeightKg(e.target.value);
                          setProposal(null);
                        }}
                        required
                      />
                    </div>

                    <div className="field">
                      <label className="field-label" htmlFor="goal-type">
                        Cel sylwetkowy
                      </label>
                      <select
                        id="goal-type"
                        className="select"
                        value={goalType}
                        onChange={(e) => {
                          setGoalType(e.target.value);
                          setProposal(null);
                        }}
                      >
                        {GOAL_TYPES.map((gt) => (
                          <option key={gt} value={gt}>
                            {translateGoalType(gt)}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div className="field">
                      <label className="field-label" htmlFor="goal-activity">
                        Poziom aktywności
                      </label>
                      <select
                        id="goal-activity"
                        className="select"
                        value={activityLevel}
                        onChange={(e) => {
                          setActivityLevel(e.target.value);
                          setProposal(null);
                        }}
                      >
                        {ACTIVITY_LEVELS.map((lvl) => (
                          <option key={lvl} value={lvl}>
                            {translateActivityLevel(lvl)}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {goalType !== "maintain" && (
                    <div className="grid-2">
                      <div className="field">
                        <label className="field-label" htmlFor="goal-target-weight">
                          Waga docelowa (kg)
                        </label>
                        <input
                          id="goal-target-weight"
                          type="number"
                          min="20.1"
                          max="399.9"
                          step="0.1"
                          className="input"
                          placeholder={
                            goalType === "lose"
                              ? "Mniejsza niż aktualna"
                              : "Większa niż aktualna"
                          }
                          value={targetWeightKg}
                          onChange={(e) => {
                            setTargetWeightKg(e.target.value);
                            setProposal(null);
                          }}
                          required
                        />
                      </div>

                      <div className="field">
                        <label className="field-label" htmlFor="goal-target-date">
                          Planowana data osiągnięcia celu
                        </label>
                        <input
                          id="goal-target-date"
                          type="date"
                          min={shiftIsoDate(todayUtc, 1)}
                          className="input"
                          value={targetDate}
                          onChange={(e) => {
                            setTargetDate(e.target.value);
                            setProposal(null);
                          }}
                          required
                        />
                      </div>
                    </div>
                  )}

                  <div className="row">
                    <button
                      type="submit"
                      className="btn btn-outline-primary"
                      disabled={proposing}
                    >
                      {proposing
                        ? "Obliczanie..."
                        : "🧮 Oblicz propozycję kalorii i makro"}
                    </button>
                  </div>
                </form>

                {proposal && (
                  <form
                    onSubmit={handleSaveGoalClick}
                    className="card-subtle stack-md"
                    style={{ borderColor: "var(--primary-border)" }}
                  >
                    <div className="row-between">
                      <strong>Propozycja Twojego dziennego planu</strong>
                      <div className="row small muted" style={{ gap: 12 }}>
                        <span>BMR: <strong>{proposal.bmr} kcal</strong></span>
                        <span>TDEE: <strong>{proposal.tdee} kcal</strong></span>
                        <span>
                          Bilans:{" "}
                          <strong>
                            {proposal.calorie_adjustment > 0 ? "+" : ""}
                            {proposal.calorie_adjustment} kcal/dzień
                          </strong>
                        </span>
                      </div>
                    </div>

                    {proposal.estimated_target_date && (
                      <div className="small">
                        Szacowana data osiągnięcia celu:{" "}
                        <strong>{formatDatePl(proposal.estimated_target_date)}</strong>
                        {goalType !== "maintain" &&
                          proposal.estimated_target_date !== targetDate && (
                            <span className="muted">
                              {" "}
                              (zamiast wybranej {formatDatePl(targetDate)})
                            </span>
                          )}
                      </div>
                    )}

                    {proposal.warnings && proposal.warnings.length > 0 && (
                      <div className="stack-sm">
                        {proposal.warnings.map((w) => (
                          <AlertBanner
                            key={w}
                            type="warning"
                            message={translateWarning(w)}
                          />
                        ))}
                      </div>
                    )}

                    <div className="grid-4">
                      <div className="field">
                        <label className="field-label" htmlFor="final-kcal">
                          Kalorie (kcal)
                        </label>
                        <input
                          id="final-kcal"
                          type="number"
                          min="1"
                          max="9999"
                          step="1"
                          className="input"
                          value={finalCalories}
                          onChange={(e) => setFinalCalories(e.target.value)}
                          required
                        />
                        {goalChecks.kcalDev > 0.1 && (
                          <span className="field-warning">
                            Odbiega o {Math.round(goalChecks.kcalDev * 100)}% od propozycji ({proposal.calories} kcal).
                          </span>
                        )}
                      </div>

                      <div className="field">
                        <label className="field-label" htmlFor="final-protein">
                          Białko (g)
                        </label>
                        <input
                          id="final-protein"
                          type="number"
                          min="0"
                          max="999"
                          step="1"
                          className="input"
                          value={finalProtein}
                          onChange={(e) => setFinalProtein(e.target.value)}
                          required
                        />
                        {goalChecks.protDev > 0.1 && (
                          <span className="field-warning">
                            Odbiega o {Math.round(goalChecks.protDev * 100)}% od propozycji ({proposal.protein} g).
                          </span>
                        )}
                      </div>

                      <div className="field">
                        <label className="field-label" htmlFor="final-carbs">
                          Węglowodany (g)
                        </label>
                        <input
                          id="final-carbs"
                          type="number"
                          min="0"
                          max="1999"
                          step="1"
                          className="input"
                          value={finalCarbs}
                          onChange={(e) => setFinalCarbs(e.target.value)}
                          required
                        />
                        {goalChecks.carbsDev > 0.1 && (
                          <span className="field-warning">
                            Odbiega o {Math.round(goalChecks.carbsDev * 100)}% od propozycji ({proposal.carbs} g).
                          </span>
                        )}
                      </div>

                      <div className="field">
                        <label className="field-label" htmlFor="final-fat">
                          Tłuszcze (g)
                        </label>
                        <input
                          id="final-fat"
                          type="number"
                          min="0"
                          max="999"
                          step="1"
                          className="input"
                          value={finalFat}
                          onChange={(e) => setFinalFat(e.target.value)}
                          required
                        />
                        {goalChecks.fatDev > 0.1 && (
                          <span className="field-warning">
                            Odbiega o {Math.round(goalChecks.fatDev * 100)}% od propozycji ({proposal.fat} g).
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="small muted">
                      Suma energii z makroskładników (4×B + 4×W + 9×T):{" "}
                      <strong>{goalChecks.macroKcal} kcal</strong>
                    </div>

                    {goalChecks.belowSafeMin && (
                      <AlertBanner
                        type="warning"
                        message={`Wpisana kaloryczność jest poniżej bezpiecznego minimum (${goalChecks.minSafeKcal} kcal).`}
                      />
                    )}

                    {goalChecks.macroMismatch && (
                      <AlertBanner
                        type="info"
                        message={`Suma kalorii z makroskładników (${goalChecks.macroKcal} kcal) różni się od wpisanego celu kalorycznego (${goalChecks.kcal} kcal).`}
                      />
                    )}

                    <div className="row-between">
                      <span className="small muted">
                        Zapisanie celu zarejestruje również wagę {formatNumber(goalWeightKg, 1)} kg jako dzisiejsze ważenie.
                      </span>
                      <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={savingGoal}
                      >
                        {savingGoal ? "Zapisywanie..." : "✓ Zaakceptuj i zapisz cel"}
                      </button>
                    </div>
                  </form>
                )}
              </div>
            )}
          </>
        )}
      </section>

      <section className="card stack-md">
        <div className="row-between">
          <div>
            <h2 className="card-title">⚖️ Historia wagi i postępy</h2>
            <p className="small muted">
              {hasWeightToday
                ? "Dzisiejsza waga jest już zapisana. Kolejne ważenie dodasz jutro, a istniejące wpisy możesz poprawić lub usunąć w historii."
                : "Dodaj dzisiejsze ważenie (raz dziennie) albo popraw lub usuń dowolny wpis w historii."}{" "}
              Ważenie nie zmienia aktywnego celu.
            </p>
          </div>

          <form onSubmit={handleAddWeight} className="row" style={{ gap: 8 }}>
            <input
              type="number"
              min="20.1"
              max="399.9"
              step="0.1"
              className="input"
              placeholder="Dzisiejsza waga (kg)"
              value={newWeightInput}
              onChange={(e) => setNewWeightInput(e.target.value)}
              style={{ width: 185 }}
              disabled={hasWeightToday || savingWeight}
              required
            />
            <button
              type="submit"
              className="btn btn-primary"
              disabled={hasWeightToday || savingWeight}
            >
              {savingWeight ? "Zapisywanie..." : "+ Zapisz ważenie"}
            </button>
          </form>
        </div>

        <WeightChart
          weights={progress.users_weights}
          goals={progress.users_goals}
        />

        {weightsDesc.length > 0 && (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Data</th>
                  <th>Waga</th>
                  <th style={{ textAlign: "right" }}>Akcja</th>
                </tr>
              </thead>
              <tbody>
                {weightsDesc.map((entry) => {
                  const isEditing = editingWeightId === entry.id;
                  return (
                    <tr key={entry.id}>
                      <td>
                        {formatDatePl(entry.date)}
                        {entry.date === todayUtc && (
                          <span
                            className="badge badge-green"
                            style={{ marginLeft: 8 }}
                          >
                            Dzisiaj
                          </span>
                        )}
                      </td>
                      <td>
                        {isEditing ? (
                          <input
                            type="number"
                            min="20.1"
                            max="399.9"
                            step="0.1"
                            value={editingWeightVal}
                            onChange={(e) => setEditingWeightVal(e.target.value)}
                            className="input"
                            style={{ width: 120, padding: "5px 8px" }}
                          />
                        ) : (
                          <strong>{formatNumber(entry.weight_kg, 2)} kg</strong>
                        )}
                      </td>
                      <td style={{ textAlign: "right" }}>
                        {isEditing ? (
                          <div className="row" style={{ justifyContent: "flex-end" }}>
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              disabled={savingWeightEdit}
                              onClick={() => handleSaveWeightEdit(entry.id)}
                            >
                              Zapisz
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              disabled={savingWeightEdit}
                              onClick={() => setEditingWeightId(null)}
                            >
                              Anuluj
                            </button>
                          </div>
                        ) : (
                          <div className="row" style={{ justifyContent: "flex-end" }}>
                            <button
                              type="button"
                              className="btn btn-ghost btn-sm"
                              onClick={() => {
                                setEditingWeightId(entry.id);
                                setEditingWeightVal(String(entry.weight_kg));
                              }}
                            >
                              ✏️ Popraw
                            </button>
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => setWeightToDelete(entry)}
                            >
                              🗑 Usuń
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {goalsDesc.length > 0 && (
        <section className="card stack-md">
          <h2 className="card-title">📜 Historia celów ({goalsDesc.length})</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Okres obowiązywania</th>
                  <th>Cel</th>
                  <th>Waga startowa</th>
                  <th>Kalorie</th>
                  <th>Makro (B / W / T)</th>
                </tr>
              </thead>
              <tbody>
                {goalsDesc.map((g) => (
                  <tr key={g.id}>
                    <td>
                      {formatDatePl(g.valid_from)} –{" "}
                      {g.valid_to ? (
                        formatDatePl(g.valid_to)
                      ) : (
                        <span className="badge badge-green">Aktywny</span>
                      )}
                    </td>
                    <td>{translateGoalType(g.goal_type)}</td>
                    <td>{formatNumber(g.weight_kg, 1)} kg</td>
                    <td>
                      <strong>{formatNumber(g.calories, 0)} kcal</strong>
                    </td>
                    <td className="small muted">
                      {g.protein} g / {g.carbs} g / {g.fat} g
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {weightToDelete && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-weight-modal-title"
        >
          <div className="modal-panel" style={{ maxWidth: 440 }}>
            <h3 id="delete-weight-modal-title" className="card-title">
              Usunąć ważenie?
            </h3>
            <p className="muted">
              Wpis z dnia <strong>{formatDatePl(weightToDelete.date)}</strong> (
              <strong>{formatNumber(weightToDelete.weight_kg, 2)} kg</strong>) zostanie trwale usunięty z historii. Tej operacji nie można cofnąć. Aktywny cel się nie zmieni.
            </p>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setWeightToDelete(null)}
                disabled={deletingWeight}
              >
                Anuluj
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={handleDeleteWeight}
                disabled={deletingWeight}
              >
                {deletingWeight ? "Usuwanie..." : "Tak, usuń"}
              </button>
            </div>
          </div>
        </div>
      )}

      {confirmDeviationModal && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="deviation-modal-title"
        >
          <div className="modal-panel" style={{ maxWidth: 440 }}>
            <h3 id="deviation-modal-title" className="card-title">
              Potwierdź własne wartości celu
            </h3>
            <p className="muted">
              Część wpisanych wartości odbiega o ponad 10% od wyliczonej propozycji. Może to spowolnić realizację celu lub wpłynąć na samopoczucie. Czy na pewno chcesz zapisać ten plan?
            </p>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setConfirmDeviationModal(false)}
              >
                Wróć do edycji
              </button>
              <button
                type="button"
                className="btn btn-primary"
                onClick={executeSaveGoal}
                disabled={savingGoal}
              >
                Tak, zapisz cel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
