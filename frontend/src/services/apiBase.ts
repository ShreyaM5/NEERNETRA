/**
 * Base URL for the NEERNETRA API.
 *
 * In local development VITE_API_BASE is unset and requests use the relative
 * "/api" prefix, which the Vite dev server proxies to the FastAPI backend.
 * In production (Netlify/Pages) set VITE_API_BASE to the hosted API origin,
 * e.g. https://neernetra-api.onrender.com
 */
export const API_BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\/+$/, "");