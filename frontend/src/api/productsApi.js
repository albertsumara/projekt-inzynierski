import { apiRequest } from "./client";

export async function recognizeProduct(file) {
  const formData = new FormData();
  formData.append("file", file);
  return apiRequest("/product/recognize", {
    method: "POST",
    body: formData,
    isFormData: true,
  });
}

export async function listProducts({ filters, sort } = {}) {
  const body = {};
  if (filters && Object.keys(filters).length > 0) {
    body.filters = filters;
  }
  if (sort) {
    body.sort = sort;
  }
  return apiRequest("/products", {
    method: "POST",
    body,
  });
}

export async function getProduct(productId) {
  return apiRequest(`/product/${productId}`);
}

export async function addProduct(product) {
  return apiRequest("/product", {
    method: "POST",
    body: { product },
  });
}
