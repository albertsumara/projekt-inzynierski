import { apiRequest, ApiError } from "./client";

export async function listUserProducts({ user_id, filters, sort }) {
  const body = { user_id };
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
  user_id,
  product_id,
  quantity,
  quantity_measurement,
}) {
  const body = { user_id, product_id };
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
  user_id,
  old_entry_id,
  product_id,
  quantity,
  quantity_measurement,
}) {
  await addUserProduct({
    user_id,
    product_id,
    quantity,
    quantity_measurement,
  });
  await removeUserProduct(old_entry_id);
}

export async function addUserMeal({
  user_id,
  recipe_id,
  quantity = 1,
  consume_products = false,
}) {
  return apiRequest("/user/meal", {
    method: "POST",
    body: {
      user_id,
      recipe_id,
      quantity,
      consume_products,
    },
  });
}

export async function listUserMeals(userId, date) {
  return apiRequest("/user/meals", {
    query: { user_id: userId, date },
  });
}

export async function removeUserMeal(usersMealId, restoreProducts = true) {
  return apiRequest(`/user/meal/${usersMealId}`, {
    method: "DELETE",
    query: { restore_products: restoreProducts },
  });
}

export async function getUserProfile(userId) {
  try {
    return await apiRequest("/user/profile", {
      query: { user_id: userId },
    });
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function setUserProfile({ user_id, gender, birth_date, height_cm }) {
  return apiRequest("/user/profile", {
    method: "PUT",
    body: {
      user_id,
      gender,
      birth_date,
      height_cm,
    },
  });
}

export async function getUserGoal(userId, date = null) {
  try {
    return await apiRequest("/user/goal", {
      query: { user_id: userId, date },
    });
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function proposeUserGoal({
  user_id,
  weight_kg,
  activity_level,
  goal_type,
  target_weight_kg,
  target_date,
}) {
  const body = {
    user_id,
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
  user_id,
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
    user_id,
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

export async function addUserWeight({ user_id, weight_kg }) {
  return apiRequest("/user/weight", {
    method: "POST",
    body: { user_id, weight_kg },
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

export async function getUserProgress(userId) {
  return apiRequest("/user/progress", {
    query: { user_id: userId },
  });
}

export async function getUserSummary({ user_id, date_from, date_to }) {
  return apiRequest("/user/summary", {
    query: { user_id, date_from, date_to },
  });
}
