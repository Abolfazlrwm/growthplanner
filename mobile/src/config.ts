// Base URL of the deployed Django API. Override per build or per
// `expo start` run with EXPO_PUBLIC_API_URL (see env.d.ts); the fallback is
// the production site so a stock build talks to the real backend.
export const API_BASE_URL =
  process.env.EXPO_PUBLIC_API_URL || "https://growthplanner-kappa.vercel.app";
