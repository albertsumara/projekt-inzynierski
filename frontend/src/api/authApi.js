import { apiRequest, clearAuthToken, setAuthToken } from "./client";

export async function registerUser(name, password) {
  return apiRequest("/auth/register", {
    method: "POST",
    body: { name, password },
  });
}

export async function loginUser(username, password) {
  const formData = new URLSearchParams();
  formData.append("username", username);
  formData.append("password", password);

  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: formData,
    isFormData: true,
  });

  if (data?.access_token) {
    setAuthToken(data.access_token);
  }
  return data;
}

export async function getCurrentUser() {
  return apiRequest("/auth/me", {
    method: "GET",
  });
}

export function logoutUser() {
  clearAuthToken();
}
