import { apiFetch } from './client';

export async function getProfile(token) {
  return apiFetch('/profiles/', {
    headers: {
      Authorization: `Token ${token}`,
    },
  });
}

