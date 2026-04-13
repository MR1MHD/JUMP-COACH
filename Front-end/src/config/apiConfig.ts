/**
 * API Configuration
 * Centralized configuration for API endpoints
 * https://jumpcoach-api.canadacentral.cloudapp.azure.com
 */

const API_BASE = "https://jumpcoach-api.canadacentral.cloudapp.azure.com";
//const API_BASE = "https://jumpcoach-api.canadacentral.cloudapp.azure.com";

export const USE_TTS = true;

export const API_ENDPOINTS = {
  STREAMS_OFFER: `${API_BASE}/api/v1/streams/offer`,
  FEEDBACK_SUMMARY: `${API_BASE}/api/v1/feedback/summary`,
  BASELINES_CREATE: `${API_BASE}/api/v1/baselines/create`,
  BASELINE_LIST: `${API_BASE}/api/v1/baselines/list`,
};
