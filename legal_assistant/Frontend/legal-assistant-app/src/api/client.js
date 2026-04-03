import Constants from 'expo-constants';

function getBaseUrl() {
  // Автоопределение IP из Expo (тот же IP, через который загрузилось приложение)
  const hostUri = Constants.expoConfig?.hostUri ?? Constants.manifest?.debuggerHost;
  const host = hostUri?.split(':')[0];
  if (host) {
    return `http://${host}:8000/api`;
  }
  return 'http://127.0.0.1:8000/api';
}

const CONFIG = {
  BASE_URL: getBaseUrl(),
};

export async function apiFetch(path, options = {}) {
  const url = `${CONFIG.BASE_URL}${path}`;

  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  console.log('[API] Запрос:', options.method || 'GET', url);
  console.log('[API] Данные:', options.body);

  try {
    const response = await fetch(url, {
      ...options,
      headers,
    });

    console.log('[API] Ответ статус:', response.status, response.statusText);

    if (!response.ok) {
      let errorText;
      try {
        errorText = await response.text();
        console.log('[API] Ошибка ответа:', errorText);
      } catch (e) {
        errorText = 'Не удалось прочитать ответ сервера';
      }
      
      // Попробуем распарсить JSON ошибки
      let errorData;
      try {
        errorData = JSON.parse(errorText);
      } catch (e) {
        errorData = { detail: errorText };
      }

      const error = new Error(errorData.detail || errorText || `HTTP ${response.status}`);
      error.status = response.status;
      error.data = errorData;
      throw error;
    }

    const data = await response.json();
    console.log('[API] Успешный ответ:', data);
    return data;
  } catch (error) {
    console.error('[API] Ошибка запроса:', error.message);
    
    // Обработка сетевых ошибок
    if (error.message.includes('Network request failed') || error.message.includes('Failed to fetch')) {
      throw new Error('Не удалось подключиться к серверу. Проверьте:\n1. Запущен ли Django сервер\n2. Правильный ли IP-адрес в client.js\n3. Доступен ли сервер по сети');
    }
    
    throw error;
  }
}

export default CONFIG;

