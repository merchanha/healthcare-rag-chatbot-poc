/** API origin. Default `/api` uses the Vite dev proxy (see vite.config.ts). */
export function getApiBase(): string {
  return import.meta.env.VITE_API_BASE_URL ?? '/api'
}
