// ── Base API client ──────────────────────────────────────────────────────────

import { getToken, logout } from "./auth.js";

const BASE = "";   // same origin — FastAPI serves /api/*

async function request(method, path, body = null) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const opts = { method, headers };
  if (body !== null) opts.body = JSON.stringify(body);

  const res = await fetch(BASE + path, opts);

  if (res.status === 401) { logout(); return; }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.status === 204 ? null : res.json();
}

// ── Auth ─────────────────────────────────────────────────────────────────────

export const sendOtp    = (phone)       => request("POST", "/auth/send-otp",    { phone });
export const verifyOtp  = (phone, otp)  => request("POST", "/auth/verify-otp",  { phone, otp });
export const getMe      = ()            => request("GET",  "/auth/me");

// ── Documents ────────────────────────────────────────────────────────────────

export const listDocuments   = (params = {}) => {
  const qs = new URLSearchParams(params).toString();
  return request("GET", `/documents/${qs ? "?" + qs : ""}`);
};
export const getDocument     = (id)          => request("GET",    `/documents/${id}`);
export const createDocument  = (payload)     => request("POST",   "/documents/",   payload);
export const updateDocument  = (id, payload) => request("PUT",    `/documents/${id}`, payload);
export const deleteDocument  = (id)          => request("DELETE", `/documents/${id}`);

// ── Document types ───────────────────────────────────────────────────────────

export const listDocumentTypes = () => request("GET", "/document-types/");

// ── Locations ────────────────────────────────────────────────────────────────

export const listLocations  = ()        => request("GET",  "/locations/");
export const createLocation = (payload) => request("POST", "/locations/", payload);

// ── Files ────────────────────────────────────────────────────────────────────

export async function uploadFile(documentId, file, runOcr = true) {
  const token = getToken();
  const form  = new FormData();
  form.append("file", file);

  const res = await fetch(`/files/upload/${documentId}?run_ocr=${runOcr}`, {
    method:  "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body:    form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Upload failed");
  }
  return res.json();
}

export const getOcrData = (documentId) => request("GET", `/files/ocr/${documentId}`);

// ── Health ───────────────────────────────────────────────────────────────────

export const healthCheck   = () => request("GET", "/health");
export const dbHealthCheck = () => request("GET", "/health/db");
