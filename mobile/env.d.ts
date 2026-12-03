// Expo inlines every EXPO_PUBLIC_* environment variable at build time, so the
// API base URL is set per build (or per `expo start` invocation) without a
// native rebuild: EXPO_PUBLIC_API_URL=https://… npx expo start
declare var process: { env: { EXPO_PUBLIC_API_URL?: string } };
