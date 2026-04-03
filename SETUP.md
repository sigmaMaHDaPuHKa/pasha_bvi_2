# Legal Assistant — Установка и запуск

Юридический ассистент по Трудовому кодексу РФ на основе RAG + Qwen3-4B.

## Требования

- Windows 10/11
- Python 3.11+ (https://python.org/downloads)
- Node.js 18+ (https://nodejs.org)
- Ollama (https://ollama.com/download/windows)
- Expo Go на телефоне (Google Play / App Store)
- ~6 ГБ свободной RAM
- ~4 ГБ свободного места на диске

## Пошаговая установка

### Шаг 1: Клонировать репозиторий

```
git clone https://github.com/ТВОЙ_ЮЗЕРНЕЙМ/legal-assistant.git
cd legal-assistant
```

### Шаг 2: Скачать модель Qwen3-4B

1. Установить Ollama: https://ollama.com/download/windows
2. Закрыть и открыть CMD заново
3. Скачать модель (~2.5 ГБ):

Если `ollama pull` работает:
```
ollama pull qwen3:4b
```

Если не работает (проблемы с DNS) — скачать вручную:
1. Скачать файл: https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf
2. Положить в корень проекта
3. Создать файл `Modelfile` с содержимым:
```
FROM ./Qwen3-4B-Q4_K_M.gguf
```
4. Зарегистрировать модель:
```
ollama create qwen3:4b -f Modelfile
```

### Шаг 3: Настроить бэкенд (Django)

```
cd legal_assistant\Backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
```

### Шаг 4: Настроить пути

Открыть файл `legal_assistant\Backend\legal_assistant\services\llm_service.py`

Найти строки 24-30 и заменить пути на свои:
```python
DATASET_PATH = Path(
    r"ПОЛНЫЙ_ПУТЬ_К_ПРОЕКТУ\KodeksMIN.csv"
)

MODEL_DIR = Path(
    r"ПОЛНЫЙ_ПУТЬ_К_ПРОЕКТУ\Qwen3-4B-legal-assistant"
)
```

Например, если проект в `C:\Projects\legal-assistant`:
```python
DATASET_PATH = Path(r"C:\Projects\legal-assistant\KodeksMIN.csv")
MODEL_DIR = Path(r"C:\Projects\legal-assistant\Qwen3-4B-legal-assistant")
```

### Шаг 5: Настроить фронтенд (React Native / Expo)

```
cd legal_assistant\Frontend\legal-assistant-app
npm install
```

### Шаг 6: Запуск

Нужно 3 окна CMD (все НЕ закрывать):

**Окно 1 — Модель:**
```
ollama serve
```
(Если пишет "address already in use" — Ollama уже запущена, пропусти)

**Окно 2 — Бэкенд:**
```
cd legal_assistant\Backend
.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

**Окно 3 — Фронтенд:**
```
cd legal_assistant\Frontend\legal-assistant-app
npx expo start --clear --offline
```

### Шаг 7: Открыть приложение

1. Телефон и ПК должны быть в ОДНОЙ Wi-Fi сети (можно раздать хотспот с телефона)
2. В терминале Expo появится QR-код
3. Сканировать QR через Expo Go
4. Зарегистрировать аккаунт и задать вопрос

## Как это работает

```
Пользователь задаёт вопрос
        ↓
RAG ищет релевантные статьи ТК РФ (527 статей в базе)
        ↓
Qwen3-4B генерирует развёрнутый ответ на основе найденных статей
        ↓
Ответ отображается в приложении
```

Цепочка fallback:
- Есть GPU (CUDA) → локальная модель через PyTorch
- Нет GPU → Ollama (Qwen3-4B на CPU, 30-60 сек на ответ)
- Нет Ollama → сырые статьи из RAG

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| `ollama` не найдена | Переоткрой CMD после установки Ollama |
| `ollama pull` ошибка DNS | Скачай GGUF вручную (см. Шаг 2) |
| Network request failed | Телефон и ПК в разных сетях — подключи к одной |
| Ответ — просто статьи без генерации | Ollama не запущена: `ollama serve` |
| Порт 8000 заблокирован | PowerShell от админа: `netsh advfirewall firewall add rule name="Django" dir=in action=allow protocol=TCP localport=8000` |
| Expo "fetch failed" | Используй флаг `--offline` |
