import axios from 'axios';

const API_BASE_URL: string =
  ((import.meta as any).env && (import.meta as any).env.VITE_API_URL) || '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('medvision_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      if (!window.location.pathname.includes('/login') && !window.location.pathname.includes('/register')) {
        localStorage.removeItem('medvision_token');
        localStorage.removeItem('medvision_user');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export function withAuthToken(url?: string | null): string | undefined {
  if (!url) return undefined;
  let resolved = url;
  if (url.startsWith('/') && /^https?:\/\//i.test(API_BASE_URL)) {
    const origin = new URL(API_BASE_URL).origin;
    resolved = `${origin}${url}`;
  }
  const token = localStorage.getItem('medvision_token');
  if (!token) return resolved;
  const sep = resolved.includes('?') ? '&' : '?';
  return `${resolved}${sep}token=${encodeURIComponent(token)}`;
}

export default api;
