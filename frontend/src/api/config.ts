/** Centralized frontend runtime API configuration from Vite environment variables. */

const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

export const API_CONFIG = {
  baseUrl: rawBase.trim().replace(/\/+$/, ""),
} as const;
