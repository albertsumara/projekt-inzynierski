import { apiRequest } from "./client";

export async function listRecipes({ filters, sort } = {}) {
  const body = {};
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

export async function getRecipe(recipeId) {
  const data = await listRecipes({
    filters: { id: recipeId },
  });
  return data?.recipes?.[0] ?? null;
}
