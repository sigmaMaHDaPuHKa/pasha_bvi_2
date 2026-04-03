import { apiFetch } from './client';

export async function registerUser(payload) {
  return apiFetch('/auth/register/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function obtainToken(username, password) {
  return apiFetch('/auth/token/', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
}

export async function getCurrentUser(token) {
  return apiFetch('/auth/me/', {
    headers: {
      Authorization: `Token ${token}`,
    },
  });
}

