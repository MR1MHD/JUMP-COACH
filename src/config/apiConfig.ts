/**
 * API Configuration
 * Centralized configuration for API endpoints
 */

export const API_BASE = "http://192.168.31.89:7999";

export const API_ENDPOINTS = {
  STREAMS_OFFER: `${API_BASE}/api/v1/streams/offer`,
  FEEDBACK_SUMMARY: `${API_BASE}/api/v1/feedback/summary`,
  BASELINES_CREATE: `${API_BASE}/api/v1/baselines/create`,
  BASELINE_LIST: `${API_BASE}/api/v1/baselines/list`,
};
