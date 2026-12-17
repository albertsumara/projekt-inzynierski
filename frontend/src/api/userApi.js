import { apiRequest, ApiError } from "./client";

export async function listUserProducts({ filters, sort } = {}) {
  const body = {};
  if (filters && Object.keys(filters).length > 0) {
    body.filters = filters;
  }
  if (sort) {
    body.sort = sort;
  }
  return apiRequest("/user/products", {
    method: "POST",
    body,
  });
}

export async function addUserProduct({
  product_id,
  quantity,
  quantity_measurement,
}) {
  const body = { product_id };
  if (quantity !== undefined && quantity !== null) {
    body.quantity = quantity;
  }
  if (quantity_measurement !== undefined && quantity_measurement !== null) {
    body.quantity_measurement = quantity_measurement;
  }
  return apiRequest("/user/product", {
    method: "POST",
    body,
  });
}

export async function removeUserProduct(usersProductId) {
  return apiRequest(`/user/product/${usersProductId}`, {
    method: "DELETE",
  });
}

// brak endpointu PATCH - najpierw dodajemy nowy wpis, potem usuwamy stary
export async function updateUserProductEntry({
  old_entry_id,
  product_id,
  quantity,
  quantity_measurement,
}) {
  await addUserProduct({
    product_id,
    quantity,
    quantity_measurement,
  });
  await removeUserProduct(old_entry_id);
}

export async function addUserMeal({
  recipe_id,
  quantity = 1,
  consume_products = false,
}) {
  return apiRequest("/user/meal", {
    method: "POST",
    body: {
      recipe_id,
      quantity,
      consume_products,
    },
  });
}

export async function listUserMeals(date) {
  return apiRequest("/user/meals", {
    query: { date },
  });
}

export async function removeUserMeal(usersMealId, restoreProducts = true) {
  return apiRequest(`/user/meal/${usersMealId}`, {
    method: "DELETE",
    query: { restore_products: restoreProducts },
  });
}

export async function getUserProfile() {
  try {
    return await apiRequest("/user/profile");
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function setUserProfile({ gender, birth_date, height_cm }) {
  return apiRequest("/user/profile", {
    method: "PUT",
    body: {
      gender,
      birth_date,
      height_cm,
    },
  });
}

export async function getUserGoal(date = null) {
  try {
    return await apiRequest("/user/goal", {
      query: { date },
    });
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function proposeUserGoal({
  weight_kg,
  activity_level,
  goal_type,
  target_weight_kg,
  target_date,
}) {
  const body = {
    weight_kg,
    activity_level,
    goal_type,
  };
  if (goal_type !== "maintain") {
    body.target_weight_kg = target_weight_kg;
    body.target_date = target_date;
  }
  return apiRequest("/user/goal/proposal", {
    method: "POST",
    body,
  });
}

export async function setUserGoal({
  weight_kg,
  activity_level,
  goal_type,
  target_weight_kg,
  target_date,
  calories,
  protein,
  fat,
  carbs,
}) {
  const body = {
    weight_kg,
    activity_level,
    goal_type,
    calories,
    protein,
    fat,
    carbs,
  };
  if (goal_type !== "maintain") {
    body.target_weight_kg = target_weight_kg;
    body.target_date = target_date;
  }
  return apiRequest("/user/goal", {
    method: "POST",
    body,
  });
}

export async function addUserWeight({ weight_kg }) {
  return apiRequest("/user/weight", {
    method: "POST",
    body: { weight_kg },
  });
}

export async function editUserWeight(usersWeightId, weightKg) {
  return apiRequest(`/user/weight/${usersWeightId}`, {
    method: "PUT",
    body: { weight_kg: weightKg },
  });
}

export async function removeUserWeight(usersWeightId) {
  return apiRequest(`/user/weight/${usersWeightId}`, {
    method: "DELETE",
  });
}

export async function getUserProgress() {
  return apiRequest("/user/progress");
}

export async function getUserSummary({ date_from, date_to }) {
  return apiRequest("/user/summary", {
    query: { date_from, date_to },
  });
}
