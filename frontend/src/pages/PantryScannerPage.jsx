import { useCallback, useEffect, useMemo, useState } from "react";
import { listProducts, recognizeProduct } from "../api/productsApi";
import {
  addUserProduct,
  listUserProducts,
  removeUserProduct,
  updateUserProductEntry,
} from "../api/userApi";
import AlertBanner from "../components/AlertBanner";
import LoadingState from "../components/LoadingState";
import {
  ALLOWED_IMAGE_EXTENSIONS,
  ALLOWED_IMAGE_TYPES,
  CURRENT_USER_ID,
  MAX_IMAGE_SIZE_BYTES,
} from "../config/constants";
import { formatFridgeAmount, formatNumber } from "../utils/formatters";
import {
  getUnitForMeasurementType,
  translateMeasurementType,
  translateProduct,
  translateUnit,
} from "../utils/translations";

const FRIDGE_SORT_OPTIONS = [
  { value: "shelf_life_left:asc", label: "Najszybciej wygasające" },
  { value: "created_at:desc", label: "Ostatnio dodane" },
  { value: "quantity:desc", label: "Największa liczba szt./opak." },
  { value: "total_measurement:desc", label: "Największa łączna masa/obj." },
  { value: "calories:desc", label: "Najwięcej kalorii (w całości)" },
  { value: "protein:desc", label: "Najwięcej białka (w całości)" },
];

const CATALOG_SORT_OPTIONS = [
  { value: "name:asc", label: "Alfabetycznie (A–Z)" },
  { value: "calories:asc", label: "Kalorie (rosnąco)" },
  { value: "calories:desc", label: "Kalorie (malejąco)" },
  { value: "protein:desc", label: "Białko (malejąco)" },
  { value: "shelf_life:desc", label: "Najdłuższa trwałość" },
];

// The best result is pre-selected only when it clearly beats the second one.
const MIN_CONFIDENCE_LEAD = 0.15;

export default function PantryScannerPage() {
  const [statusMessage, setStatusMessage] = useState(null);
  const [pageError, setPageError] = useState(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [scanError, setScanError] = useState(null);
  const [recognitions, setRecognitions] = useState([]);
  const [selectedRecIds, setSelectedRecIds] = useState({});
  const [recQuantities, setRecQuantities] = useState({});
  const [addingRec, setAddingRec] = useState(false);

  const [catalog, setCatalog] = useState([]);
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [catalogSearch, setCatalogSearch] = useState("");
  const [catalogMaxKcal, setCatalogMaxKcal] = useState("");
  const [catalogMinShelfLife, setCatalogMinShelfLife] = useState("");
  const [catalogSort, setCatalogSort] = useState("name:asc");

  const [selectedCatalogId, setSelectedCatalogId] = useState("");
  const [manualQuantity, setManualQuantity] = useState("1");
  const [manualUnitSize, setManualUnitSize] = useState("");
  const [addingManual, setAddingManual] = useState(false);

  const [fridge, setFridge] = useState([]);
  const [fridgeLoading, setFridgeLoading] = useState(true);
  const [fridgeSearch, setFridgeSearch] = useState("");
  const [fridgeExpiringOnly, setFridgeExpiringOnly] = useState(false);
  const [fridgeSort, setFridgeSort] = useState("shelf_life_left:asc");

  const [editingId, setEditingId] = useState(null);
  const [editValue, setEditValue] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const [fridgeReloadTick, setFridgeReloadTick] = useState(0);

  useEffect(() => {
    let active = true;
    const [field, order] = catalogSort.split(":");
    const filters = {};
    if (catalogMaxKcal !== "" && Number(catalogMaxKcal) > 0) {
      filters.calories = { operator: "less", value: Number(catalogMaxKcal) + 0.01 };
    }
    if (catalogMinShelfLife !== "" && Number(catalogMinShelfLife) > 0) {
      filters.shelf_life = {
        operator: "more",
        value: Math.floor(Number(catalogMinShelfLife)) - 1,
      };
    }

    listProducts({
      filters: Object.keys(filters).length > 0 ? filters : undefined,
      sort: { field, order },
    })
      .then((res) => {
        if (active) setCatalog(res?.products || []);
      })
      .catch((err) => {
        if (active) {
          setPageError(err.message || "Nie udało się pobrać katalogu produktów.");
        }
      })
      .finally(() => {
        if (active) setCatalogLoading(false);
      });

    return () => {
      active = false;
    };
  }, [catalogSort, catalogMaxKcal, catalogMinShelfLife]);

  const loadFridge = useCallback(() => {
    setFridgeLoading(true);
    setFridgeReloadTick((t) => t + 1);
  }, []);

  useEffect(() => {
    let active = true;
    const [field, order] = fridgeSort.split(":");
    const filters = {};
    if (fridgeExpiringOnly) {
      filters.shelf_life_left = { operator: "less", value: 3 };
    }

    listUserProducts({
      user_id: CURRENT_USER_ID,
      filters: Object.keys(filters).length > 0 ? filters : undefined,
      sort: { field, order },
    })
      .then((res) => {
        if (active) setFridge(res?.users_products || []);
      })
      .catch((err) => {
        if (active) {
          setPageError(err.message || "Nie udało się załadować Twojej spiżarni.");
        }
      })
      .finally(() => {
        if (active) setFridgeLoading(false);
      });

    return () => {
      active = false;
    };
  }, [fridgeSort, fridgeExpiringOnly, fridgeReloadTick]);

  const catalogById = useMemo(() => {
    const map = {};
    for (const p of catalog) {
      map[p.id] = p;
    }
    return map;
  }, [catalog]);

  const filteredCatalog = useMemo(() => {
    const q = catalogSearch.trim().toLowerCase();
    if (!q) return catalog;
    return catalog.filter((p) => {
      const pl = translateProduct(p.name).toLowerCase();
      return pl.includes(q) || p.name.toLowerCase().includes(q);
    });
  }, [catalog, catalogSearch]);

  const filteredFridge = useMemo(() => {
    const q = fridgeSearch.trim().toLowerCase();
    if (!q) return fridge;
    return fridge.filter((item) => {
      const pl = translateProduct(item.product_name).toLowerCase();
      return pl.includes(q) || item.product_name.toLowerCase().includes(q);
    });
  }, [fridge, fridgeSearch]);

  const selectedCatalogProduct = useMemo(
    () => catalog.find((p) => String(p.id) === String(selectedCatalogId)) || null,
    [catalog, selectedCatalogId],
  );

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const lowerName = file.name.toLowerCase();
    const hasValidExt = ALLOWED_IMAGE_EXTENSIONS.some((ext) =>
      lowerName.endsWith(ext),
    );
    const hasValidMime = ALLOWED_IMAGE_TYPES.includes(file.type);

    if (!hasValidMime && !hasValidExt) {
      setScanError("Wybierz plik w formacie JPEG/JFIF, PNG lub WEBP.");
      return;
    }
    if (file.size > MAX_IMAGE_SIZE_BYTES) {
      setScanError("Plik jest zbyt duży — maksymalny rozmiar to 8 MB.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setRecognitions([]);
    setSelectedRecIds({});
    setRecQuantities({});
    setScanError(null);
  };

  const handleRecognize = async () => {
    if (!selectedFile) return;
    setIsAnalyzing(true);
    setScanError(null);
    setRecognitions([]);

    try {
      const data = await recognizeProduct(selectedFile);
      const list = [...(data?.recognitions || [])]
        .sort((a, b) => b.confidence - a.confidence)
        .slice(0, 3);

      if (list.length === 0) {
        setScanError(
          "Model nie rozpoznał żadnego produktu z katalogu na tym zdjęciu. Dodaj produkt ręcznie z listy obok.",
        );
        return;
      }

      setRecognitions(list);

      const initSelected = {};
      const initQty = {};
      const hasClearLeader =
        list.length === 1 ||
        list[0].confidence - list[1].confidence >= MIN_CONFIDENCE_LEAD;
      list.forEach((r, idx) => {
        initSelected[r.id] = idx === 0 && hasClearLeader;
        initQty[r.id] = "1";
      });
      setSelectedRecIds(initSelected);
      setRecQuantities(initQty);
    } catch (err) {
      setScanError(
        err.message ||
          "Nie udało się rozpoznać produktu. Sprawdź połączenie z serwerem lub dodaj produkt ręcznie.",
      );
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleAddSingleRecognized = async (rec) => {
    const qty = Math.max(1, parseInt(recQuantities[rec.id] || "1", 10) || 1);
    setAddingRec(true);
    setScanError(null);
    try {
      await addUserProduct({
        user_id: CURRENT_USER_ID,
        product_id: rec.id,
        quantity: qty,
      });
      setStatusMessage(
        `Dodano do spiżarni: ${translateProduct(rec.name)} (${qty}×).`,
      );
      loadFridge();
    } catch (err) {
      setScanError(err.message || "Nie udało się dodać produktu do spiżarni.");
    } finally {
      setAddingRec(false);
    }
  };

  const handleAddCheckedRecognized = async () => {
    const chosen = recognitions.filter((r) => selectedRecIds[r.id]);
    if (chosen.length === 0) return;

    setAddingRec(true);
    setScanError(null);
    try {
      for (const rec of chosen) {
        const qty = Math.max(1, parseInt(recQuantities[rec.id] || "1", 10) || 1);
        await addUserProduct({
          user_id: CURRENT_USER_ID,
          product_id: rec.id,
          quantity: qty,
        });
      }
      setStatusMessage(
        `Dodano ${chosen.length} rozpoznane produkty do spiżarni.`,
      );
      loadFridge();
    } catch (err) {
      setScanError(err.message || "Nie udało się dodać zaznaczonych produktów.");
    } finally {
      setAddingRec(false);
    }
  };

  const handleSelectCatalogProduct = (productId) => {
    setSelectedCatalogId(productId);
    const prod = catalog.find((p) => String(p.id) === String(productId));
    setManualQuantity("1");
    setManualUnitSize(prod ? String(prod.ingredients.average_size) : "");
  };

  const handleManualAdd = async (e) => {
    e.preventDefault();
    if (!selectedCatalogProduct) return;

    const parsedQty = parseInt(manualQuantity, 10);
    if (!Number.isInteger(parsedQty) || parsedQty <= 0) {
      setPageError("Liczba sztuk/opakowań musi być liczbą całkowitą większą od 0.");
      return;
    }

    const parsedSize =
      manualUnitSize !== "" ? Number(manualUnitSize) : undefined;
    if (parsedSize !== undefined && (!Number.isFinite(parsedSize) || parsedSize <= 0)) {
      setPageError("Rozmiar sztuki lub opakowania musi być liczbą większą od 0.");
      return;
    }

    setAddingManual(true);
    setPageError(null);
    try {
      await addUserProduct({
        user_id: CURRENT_USER_ID,
        product_id: selectedCatalogProduct.id,
        quantity: parsedQty,
        quantity_measurement: parsedSize,
      });
      setStatusMessage(
        `Dodano „${translateProduct(selectedCatalogProduct.name)}” do spiżarni.`,
      );
      setManualQuantity("1");
      loadFridge();
    } catch (err) {
      setPageError(err.message || "Nie udało się dodać produktu do spiżarni.");
    } finally {
      setAddingManual(false);
    }
  };

  const startEditing = (item) => {
    setEditingId(item.id);
    if (item.measurement === "pcs") {
      setEditValue(String(Math.max(1, Math.round(item.quantity))));
    } else {
      setEditValue(String(Math.round(item.total_measurement)));
    }
  };

  const handleSaveEdit = async (item) => {
    const val = Number(editValue);
    if (!Number.isFinite(val) || val <= 0) {
      setPageError("Wpisz poprawną ilość większą od zera.");
      return;
    }

    setSavingEdit(true);
    setPageError(null);
    try {
      if (item.measurement === "pcs") {
        const pieces = Math.max(1, Math.round(val));
        await updateUserProductEntry({
          user_id: CURRENT_USER_ID,
          old_entry_id: item.id,
          product_id: item.product_id,
          quantity: pieces,
          quantity_measurement: item.quantity_measurement,
        });
      } else {
        await updateUserProductEntry({
          user_id: CURRENT_USER_ID,
          old_entry_id: item.id,
          product_id: item.product_id,
          quantity: 1,
          quantity_measurement: val,
        });
      }
      setEditingId(null);
      setStatusMessage(
        `Zaktualizowano ilość produktu „${translateProduct(item.product_name)}”.`,
      );
      loadFridge();
    } catch (err) {
      setPageError(err.message || "Nie udało się zaktualizować ilości produktu.");
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDeleteFridgeItem = async (item) => {
    setDeletingId(item.id);
    setPageError(null);
    try {
      await removeUserProduct(item.id);
      setStatusMessage(
        `Usunięto „${translateProduct(item.product_name)}” ze spiżarni.`,
      );
      loadFridge();
    } catch (err) {
      setPageError(err.message || "Nie udało się usunąć produktu ze spiżarni.");
    } finally {
      setDeletingId(null);
    }
  };

  const checkedRecCount = recognitions.filter((r) => selectedRecIds[r.id]).length;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div>
          <h1 className="page-title">Spiżarnia i Skaner AI</h1>
          <p className="page-subtitle">
            Zeskanuj produkt ze zdjęcia, wybierz z Top 3 rozpoznanych pozycji lub dodaj ręcznie z katalogu.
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

      <div className="grid-2">
        <section className="card stack-md">
          <div className="row-between">
            <h2 className="card-title">📸 Skaner produktów AI</h2>
            {selectedFile && (
              <span className="badge badge-neutral">{selectedFile.name}</span>
            )}
          </div>

          <label className="dropzone">
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp,.jfif"
              onChange={handleFileChange}
              style={{ display: "none" }}
            />
            <div className="stack-sm" style={{ alignItems: "center", gap: 6 }}>
              <span style={{ fontSize: "1.8rem" }} aria-hidden="true">
                📷
              </span>
              <strong>Kliknij, aby wybrać zdjęcie produktu</strong>
              <span className="small muted">
                Formaty: JPEG/JFIF, PNG, WEBP · maks. 8 MB
              </span>
            </div>
            {previewUrl && (
              <img
                src={previewUrl}
                alt="Podgląd wybranego zdjęcia"
                className="preview-img"
              />
            )}
          </label>

          <button
            type="button"
            className="btn btn-primary"
            onClick={handleRecognize}
            disabled={!selectedFile || isAnalyzing}
          >
            {isAnalyzing ? "Analizowanie zdjęcia..." : "🔍 Rozpoznaj produkt (Top 3)"}
          </button>

          {isAnalyzing && (
            <LoadingState message="Sieć neuronowa analizuje zdjęcie..." />
          )}

          {scanError && (
            <AlertBanner
              type="error"
              message={scanError}
              onClose={() => setScanError(null)}
            />
          )}

          {!isAnalyzing && recognitions.length > 0 && (
            <div className="stack-sm">
              <div className="row-between">
                <strong style={{ color: "var(--primary)" }}>
                  Top {recognitions.length} rozpoznane produkty:
                </strong>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={checkedRecCount === 0 || addingRec}
                  onClick={handleAddCheckedRecognized}
                >
                  {addingRec
                    ? "Dodawanie..."
                    : `Dodaj zaznaczone (${checkedRecCount})`}
                </button>
              </div>

              {recognitions.map((rec, idx) => {
                // Rounded down, so the percentages never add up to more than 100.
                const percent = Math.floor(Math.round(rec.confidence * 10000) / 100);
                const isChecked = !!selectedRecIds[rec.id];
                const catalogMatch = catalogById[rec.id];
                const unitLabel = catalogMatch
                  ? catalogMatch.measurement_type === "countable"
                    ? "szt."
                    : `opak. (${formatNumber(catalogMatch.ingredients.average_size, 0)} ${translateUnit(getUnitForMeasurementType(catalogMatch.measurement_type))})`
                  : "szt./opak.";

                return (
                  <div
                    key={rec.id}
                    className="card-subtle stack-sm"
                    style={{
                      borderColor:
                        idx === 0 ? "var(--primary-border)" : "var(--border)",
                      background: idx === 0 ? "#f0fdf4" : "var(--surface-subtle)",
                    }}
                  >
                    <div className="row-between">
                      <label className="checkbox-row" style={{ fontWeight: 600 }}>
                        <input
                          type="checkbox"
                          checked={isChecked}
                          onChange={(e) =>
                            setSelectedRecIds((prev) => ({
                              ...prev,
                              [rec.id]: e.target.checked,
                            }))
                          }
                        />
                        <span>
                          {idx + 1}. {translateProduct(rec.name)}
                        </span>
                      </label>
                      <span
                        className={`badge ${
                          percent >= 60 ? "badge-green" : "badge-yellow"
                        }`}
                      >
                        {percent}% pewności
                      </span>
                    </div>

                    <div className="progress-track">
                      <div
                        className={`progress-fill ${
                          percent >= 60 ? "green" : "yellow"
                        }`}
                        style={{ width: `${percent}%` }}
                      />
                    </div>

                    <div className="row-between">
                      <div className="row" style={{ gap: 6 }}>
                        <span className="small muted">Ilość:</span>
                        <input
                          type="number"
                          min="1"
                          max="99"
                          step="1"
                          value={recQuantities[rec.id] || "1"}
                          onChange={(e) =>
                            setRecQuantities((prev) => ({
                              ...prev,
                              [rec.id]: e.target.value,
                            }))
                          }
                          className="input"
                          style={{ width: 70, padding: "4px 8px" }}
                        />
                        <span className="small muted">{unitLabel}</span>
                      </div>

                      <button
                        type="button"
                        className="btn btn-outline-primary btn-sm"
                        disabled={addingRec}
                        onClick={() => handleAddSingleRecognized(rec)}
                      >
                        + Dodaj
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>

        <section className="card stack-md">
          <div className="row-between">
            <h2 className="card-title">➕ Dodaj ręcznie z katalogu</h2>
            <span className="badge badge-neutral">
              {filteredCatalog.length} produktów
            </span>
          </div>

          <div className="form-grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
            <div className="field">
              <label className="field-label" htmlFor="catalog-search">
                Szukaj produktu
              </label>
              <input
                id="catalog-search"
                type="text"
                className="input"
                placeholder="np. jabłko, mleko, kurczak..."
                value={catalogSearch}
                onChange={(e) => setCatalogSearch(e.target.value)}
              />
            </div>

            <div className="field">
              <label className="field-label" htmlFor="catalog-sort">
                Sortowanie katalogu
              </label>
              <select
                id="catalog-sort"
                className="select"
                value={catalogSort}
                onChange={(e) => setCatalogSort(e.target.value)}
              >
                {CATALOG_SORT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label className="field-label" htmlFor="catalog-max-kcal">
                Maks. kcal / 100 g
              </label>
              <input
                id="catalog-max-kcal"
                type="number"
                min="0"
                step="10"
                className="input"
                placeholder="Dowolna"
                value={catalogMaxKcal}
                onChange={(e) => setCatalogMaxKcal(e.target.value)}
              />
            </div>

            <div className="field">
              <label className="field-label" htmlFor="catalog-min-shelf">
                Min. trwałość (dni)
              </label>
              <input
                id="catalog-min-shelf"
                type="number"
                min="0"
                step="1"
                className="input"
                placeholder="Dowolna"
                value={catalogMinShelfLife}
                onChange={(e) => setCatalogMinShelfLife(e.target.value)}
              />
            </div>
          </div>

          {catalogLoading ? (
            <LoadingState message="Ładowanie katalogu produktów..." />
          ) : (
            <form onSubmit={handleManualAdd} className="stack-md">
              <div className="field">
                <label className="field-label" htmlFor="catalog-select">
                  Wybierz produkt z katalogu
                </label>
                <select
                  id="catalog-select"
                  className="select"
                  value={selectedCatalogId}
                  onChange={(e) => handleSelectCatalogProduct(e.target.value)}
                  required
                >
                  <option value="">— Wybierz produkt —</option>
                  {filteredCatalog.map((prod) => (
                    <option key={prod.id} value={prod.id}>
                      {translateProduct(prod.name)} (
                      {formatNumber(prod.ingredients.calories, 0)} kcal/100
                      {prod.measurement_type === "volume" ? "ml" : "g"}, trwałość{" "}
                      {prod.ingredients.shelf_life} dni)
                    </option>
                  ))}
                </select>
              </div>

              {selectedCatalogProduct && (
                <div className="card-subtle stack-sm">
                  <div className="row-between">
                    <strong>{translateProduct(selectedCatalogProduct.name)}</strong>
                    <span className="badge badge-blue">
                      {translateMeasurementType(
                        selectedCatalogProduct.measurement_type,
                      )}
                    </span>
                  </div>
                  <div className="small muted">
                    Na 100 {selectedCatalogProduct.measurement_type === "volume" ? "ml" : "g"}:{" "}
                    <strong>
                      {formatNumber(selectedCatalogProduct.ingredients.calories, 0)} kcal
                    </strong>{" "}
                    · B: {formatNumber(selectedCatalogProduct.ingredients.protein, 1)} g · W:{" "}
                    {formatNumber(selectedCatalogProduct.ingredients.carbs, 1)} g · T:{" "}
                    {formatNumber(selectedCatalogProduct.ingredients.fat, 1)} g · Trwałość:{" "}
                    {selectedCatalogProduct.ingredients.shelf_life} dni
                  </div>
                </div>
              )}

              <div className="grid-2">
                <div className="field">
                  <label className="field-label" htmlFor="manual-qty">
                    {selectedCatalogProduct?.measurement_type === "countable"
                      ? "Liczba sztuk"
                      : "Liczba opakowań"}
                  </label>
                  <input
                    id="manual-qty"
                    type="number"
                    min="1"
                    step="1"
                    className="input"
                    value={manualQuantity}
                    onChange={(e) => setManualQuantity(e.target.value)}
                    required
                  />
                </div>

                <div className="field">
                  <label className="field-label" htmlFor="manual-unit-size">
                    Rozmiar 1{" "}
                    {selectedCatalogProduct?.measurement_type === "countable"
                      ? "sztuki (g)"
                      : `opakowania (${selectedCatalogProduct?.measurement_type === "volume" ? "ml" : "g"})`}
                  </label>
                  <input
                    id="manual-unit-size"
                    type="number"
                    min="1"
                    step="any"
                    className="input"
                    placeholder="Domyślny"
                    value={manualUnitSize}
                    onChange={(e) => setManualUnitSize(e.target.value)}
                  />
                  {selectedCatalogProduct && (
                    <span className="field-hint">
                      Typowo: {formatNumber(selectedCatalogProduct.ingredients.average_size, 0)}{" "}
                      {selectedCatalogProduct.measurement_type === "volume" ? "ml" : "g"}
                    </span>
                  )}
                </div>
              </div>

              {selectedCatalogProduct && Number(manualQuantity) > 0 && (
                <div className="small muted">
                  Łącznie zostanie dodane:{" "}
                  <strong>
                    {selectedCatalogProduct.measurement_type === "countable"
                      ? `${parseInt(manualQuantity, 10) || 1} szt.`
                      : `${formatNumber(
                          (parseInt(manualQuantity, 10) || 1) *
                            (Number(manualUnitSize) ||
                              selectedCatalogProduct.ingredients.average_size),
                          0,
                        )} ${selectedCatalogProduct.measurement_type === "volume" ? "ml" : "g"}`}
                  </strong>
                </div>
              )}

              <button
                type="submit"
                className="btn btn-primary"
                disabled={!selectedCatalogProduct || addingManual}
              >
                {addingManual ? "Dodawanie..." : "+ Dodaj do spiżarni"}
              </button>
            </form>
          )}
        </section>
      </div>

      <section className="card stack-md">
        <div className="row-between">
          <div>
            <h2 className="card-title">
              🧊 Moja spiżarnia ({filteredFridge.length})
            </h2>
            <p className="small muted">
              Produkty posortowane według wybranego kryterium. Możesz zmienić ilość lub usunąć wpis.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={loadFridge}
            disabled={fridgeLoading}
          >
            ↻ Odśwież
          </button>
        </div>

        <div className="row" style={{ gap: 12 }}>
          <input
            type="text"
            className="input"
            placeholder="Filtruj po nazwie produktu..."
            value={fridgeSearch}
            onChange={(e) => setFridgeSearch(e.target.value)}
            style={{ maxWidth: 260 }}
          />

          <select
            className="select"
            value={fridgeSort}
            onChange={(e) => setFridgeSort(e.target.value)}
            style={{ maxWidth: 260 }}
            aria-label="Sortuj spiżarnię"
          >
            {FRIDGE_SORT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                Sortuj: {opt.label}
              </option>
            ))}
          </select>

          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={fridgeExpiringOnly}
              onChange={(e) => setFridgeExpiringOnly(e.target.checked)}
            />
            <span>Tylko wygasające wkrótce (&lt; 3 dni)</span>
          </label>
        </div>

        {fridgeLoading ? (
          <LoadingState message="Ładowanie produktów ze spiżarni..." />
        ) : filteredFridge.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state-icon" aria-hidden="true">
              🧺
            </span>
            <div>
              {fridge.length === 0
                ? "Twoja spiżarnia jest pusta."
                : "Brak produktów spełniających wybrane kryteria filtrowania."}
            </div>
            <div className="small muted">
              Zeskanuj produkt aparatem lub dodaj go ręcznie z katalogu powyżej.
            </div>
          </div>
        ) : (
          <div className="grid-auto">
            {filteredFridge.map((item) => {
              const isEditing = editingId === item.id;
              const expiryBadge =
                item.shelf_life_left === 0
                  ? { cls: "badge-red", text: "Wygasa dziś" }
                  : item.shelf_life_left <= 2
                    ? { cls: "badge-yellow", text: `Zostało ${item.shelf_life_left} dni` }
                    : { cls: "badge-green", text: `Świeże: ${item.shelf_life_left} dni` };

              return (
                <div key={item.id} className="card-subtle stack-sm">
                  <div className="row-between">
                    <strong style={{ fontSize: "1rem" }}>
                      {translateProduct(item.product_name)}
                    </strong>
                    <span className={`badge ${expiryBadge.cls}`}>
                      {expiryBadge.text}
                    </span>
                  </div>

                  <div className="small" style={{ fontWeight: 500 }}>
                    Stan: {formatFridgeAmount(item)}
                  </div>

                  {isEditing ? (
                    <div className="stack-sm" style={{ marginTop: 4 }}>
                      <div className="row" style={{ gap: 6 }}>
                        <input
                          type="number"
                          min="1"
                          step={item.measurement === "pcs" ? "1" : "any"}
                          value={editValue}
                          onChange={(e) => setEditValue(e.target.value)}
                          className="input"
                          style={{ width: 110, padding: "6px 10px" }}
                          aria-label="Nowa ilość"
                        />
                        <span className="small muted">
                          {translateUnit(item.measurement)}
                        </span>
                      </div>
                      <div className="row" style={{ gap: 8 }}>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          disabled={savingEdit}
                          onClick={() => handleSaveEdit(item)}
                        >
                          {savingEdit ? "Zapisywanie..." : "Zapisz"}
                        </button>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={savingEdit}
                          onClick={() => setEditingId(null)}
                        >
                          Anuluj
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="row" style={{ marginTop: 4 }}>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => startEditing(item)}
                      >
                        ✏️ Zmień ilość
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        disabled={deletingId === item.id}
                        onClick={() => handleDeleteFridgeItem(item)}
                      >
                        {deletingId === item.id ? "Usuwanie..." : "🗑 Usuń"}
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
