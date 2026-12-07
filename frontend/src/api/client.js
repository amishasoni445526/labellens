import axios from 'axios';

export const apiClient = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 30000,
});

export function extractApiError(error, fallback = 'Something went wrong. Please try again.') {
  if (error?.response?.status === 429) {
    return error.response.data?.detail || 'Rate limit reached. Please wait a bit before trying again.';
  }
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) {
    return detail;
  }
  if (error?.message) {
    return error.message;
  }
  return fallback;
}
