import { apiFetch } from './client';

export async function createQuestion(token, { text, category_id = null }) {
  return apiFetch('/questions/', {
    method: 'POST',
    headers: {
      Authorization: `Token ${token}`,
    },
    body: JSON.stringify({ text, category_id }),
  });
}

export async function getQuestions(token, params = '') {
  const query = params ? `?${params}` : '';
  return apiFetch(`/questions/${query}`, {
    headers: {
      Authorization: `Token ${token}`,
    },
  });
}

export async function getQuestionAnswer(token, id) {
  return apiFetch(`/questions/${id}/answer/`, {
    headers: {
      Authorization: `Token ${token}`,
    },
  });
}

