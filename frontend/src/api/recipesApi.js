import { apiRequest } from "./client";

export async function listRecipes({ user_id, filters, sort } = {}) {
  const body = {};
  if (user_id !== undefined && user_id !== null) {
    body.user_id = user_id;
  }
  if (filters && Object.keys(filters).length > 0) {
    body.filters = filters;
  }
  if (sort) {
    body.sort = sort;
  }
  return apiRequest("/recipe", {
    method: "POST",
    body,
  });
}

export async function getRecipe(recipeId, userId) {
  const data = await listRecipes({
    user_id: userId,
    filters: { id: recipeId },
  });
  return data?.recipes?.[0] ?? null;
}
