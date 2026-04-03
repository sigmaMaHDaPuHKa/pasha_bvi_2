# API Документация - Помощник по юридическим вопросам

Базовый URL: `http://localhost:8000/api/`

## Аутентификация

Все запросы (кроме получения токена и чтения категорий/документов) требуют токен аутентификации в заголовке:
```
Authorization: Token <ваш_токен>
```

---

## 1. Аутентификация

### Регистрация нового пользователя
**POST** `/api/auth/register/`

**Доступ:** Без аутентификации

**Тело запроса (JSON):**
```json
{
    "username": "новый_пользователь",
    "email": "user@example.com",
    "password": "минимально8символов",
    "password_confirm": "минимально8символов",
    "first_name": "Имя",
    "last_name": "Фамилия"
}
```

**Ответ:**
```json
{
    "user": {
        "id": 1,
        "username": "новый_пользователь",
        "email": "user@example.com",
        "first_name": "Имя",
        "last_name": "Фамилия",
        "profile": {...}
    },
    "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
    "message": "Пользователь успешно зарегистрирован"
}
```

**Пример (curl):**
```bash
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "newuser",
    "email": "newuser@example.com",
    "password": "password123",
    "password_confirm": "password123",
    "first_name": "Иван",
    "last_name": "Иванов"
  }'
```

**Примечание:** После регистрации автоматически создается профиль пользователя и возвращается токен для немедленного использования.

### Получить токен аутентификации
**POST** `/api/auth/token/`

**Тело запроса (JSON):**
```json
{
    "username": "ваш_логин",
    "password": "ваш_пароль"
}
```

**Ответ:**
```json
{
    "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
}
```

**Пример (curl):**
```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "password": "password"}'
```

### Получить информацию о текущем пользователе
**GET** `/api/auth/me/`

**Заголовки:**
```
Authorization: Token <ваш_токен>
```

**Ответ:**
```json
{
    "id": 1,
    "username": "user",
    "email": "user@example.com",
    "first_name": "",
    "last_name": "",
    "profile": {...}
}
```

---

## 2. Категории

### Получить список всех категорий
**GET** `/api/categories/`

**Доступ:** Без аутентификации (только чтение)

**Ответ:**
```json
[
    {
        "id": 1,
        "name": "Гражданское право",
        "description": "Вопросы гражданского права",
        "parent": null,
        "children": [...],
        "created_at": "2026-01-25T20:00:00Z",
        "updated_at": "2026-01-25T20:00:00Z"
    }
]
```

### Получить детали категории
**GET** `/api/categories/{id}/`

### Получить документы в категории
**GET** `/api/categories/{id}/documents/`

**Пример:**
```bash
curl http://localhost:8000/api/categories/1/documents/
```

### Создать категорию (требует аутентификации)
**POST** `/api/categories/`

**Тело запроса:**
```json
{
    "name": "Новая категория",
    "description": "Описание",
    "parent": null
}
```

### Обновить категорию
**PUT** `/api/categories/{id}/` или **PATCH** `/api/categories/{id}/`

### Удалить категорию
**DELETE** `/api/categories/{id}/`

---

## 3. Юридические документы

### Получить список документов
**GET** `/api/documents/`

**Параметры запроса:**
- `?document_type=law` - фильтр по типу документа
- `?source=pravo.gov.ru` - фильтр по источнику
- `?search=запрос` - поиск по названию и содержанию
- `?ordering=-date_published` - сортировка

**Пример:**
```bash
curl "http://localhost:8000/api/documents/?document_type=law&search=трудовой"
```

### Получить детали документа
**GET** `/api/documents/{id}/`

### Поиск документов
**GET** `/api/documents/search/?q=запрос`

**Пример:**
```bash
curl "http://localhost:8000/api/documents/search/?q=трудовой%20кодекс"
```

### Создать документ (требует аутентификации)
**POST** `/api/documents/`

**Тело запроса:**
```json
{
    "title": "Название документа",
    "content": "Содержание документа...",
    "source": "pravo.gov.ru",
    "source_url": "https://pravo.gov.ru/...",
    "document_type": "law",
    "document_number": "123-ФЗ",
    "date_published": "2024-01-01",
    "category_ids": [1, 2]
}
```

### Обновить документ
**PUT** `/api/documents/{id}/` или **PATCH** `/api/documents/{id}/`

### Удалить документ
**DELETE** `/api/documents/{id}/`

---

## 4. Вопросы

**Все запросы требуют аутентификации!**

### Получить список своих вопросов (История запросов)
**GET** `/api/questions/`

**Заголовки:**
```
Authorization: Token <ваш_токен>
```

**Параметры запроса:**
- `?status=answered` - фильтр по статусу (pending, processing, answered, failed)
- `?category=1` - фильтр по категории (ID категории)
- `?search=текст` - поиск по тексту вопроса
- `?ordering=-created_at` - сортировка (по умолчанию: -created_at)

**Примеры:**
```bash
# Все вопросы
curl http://localhost:8000/api/questions/ \
  -H "Authorization: Token <токен>"

# Только отвеченные вопросы
curl "http://localhost:8000/api/questions/?status=answered" \
  -H "Authorization: Token <токен>"

# Поиск по тексту
curl "http://localhost:8000/api/questions/?search=трудовой" \
  -H "Authorization: Token <токен>"

# Фильтр по категории и статусу
curl "http://localhost:8000/api/questions/?category=1&status=answered" \
  -H "Authorization: Token <токен>"
```

**Ответ:**
```json
[
    {
        "id": 1,
        "user": "username",
        "text": "Текст вопроса",
        "category": {...},
        "status": "answered",
        "attached_document": null,
        "ocr_text": null,
        "answer": {...},
        "created_at": "2026-01-25T20:00:00Z",
        "updated_at": "2026-01-25T20:00:00Z"
    }
]
```

### Получить историю запросов с детальной информацией
**GET** `/api/questions/history/`

**Заголовки:**
```
Authorization: Token <ваш_токен>
```

**Ответ:**
```json
{
    "total": 25,
    "by_status": {
        "answered": {
            "name": "Отвечен",
            "count": 20
        },
        "processing": {
            "name": "Обрабатывается",
            "count": 3
        },
        "pending": {
            "name": "Ожидает ответа",
            "count": 2
        }
    },
    "recent_questions": [
        {
            "id": 25,
            "text": "Последний вопрос",
            "status": "answered",
            ...
        }
    ]
}
```

**Пример:**
```bash
curl http://localhost:8000/api/questions/history/ \
  -H "Authorization: Token <токен>"
```

### Получить статистику по вопросам
**GET** `/api/questions/statistics/`

**Заголовки:**
```
Authorization: Token <ваш_токен>
```

**Ответ:**
```json
{
    "total": 50,
    "answered": 40,
    "processing": 5,
    "pending": 3,
    "failed": 2,
    "recent_30_days": 15,
    "by_category": [
        {
            "category__name": "Трудовое право",
            "count": 20
        },
        {
            "category__name": "Гражданское право",
            "count": 15
        }
    ],
    "success_rate": 80.0
}
```

**Пример:**
```bash
curl http://localhost:8000/api/questions/statistics/ \
  -H "Authorization: Token <токен>"
```

### Создать новый вопрос
**POST** `/api/questions/`

**Тело запроса (multipart/form-data для загрузки файла):**
```json
{
    "text": "Мой юридический вопрос",
    "category_id": 1,
    "attached_document": <файл>  // опционально
}
```

**Или JSON (без файла):**
```json
{
    "text": "Мой юридический вопрос",
    "category_id": 1
}
```

**Пример:**
```bash
curl -X POST http://localhost:8000/api/questions/ \
  -H "Authorization: Token <ваш_токен>" \
  -H "Content-Type: application/json" \
  -d '{"text": "Как оформить трудовой договор?", "category_id": 1}'
```

**Примечание:** После создания вопроса автоматически запускается обработка LLM для генерации ответа.

### Получить детали вопроса
**GET** `/api/questions/{id}/`

### Получить ответ на вопрос
**GET** `/api/questions/{id}/answer/`

**Ответ:**
```json
{
    "id": 1,
    "question": {...},
    "text": "Сгенерированный ответ...",
    "verification_stage": "stage1",
    "confidence_score": 0.75,
    "related_documents": [...],
    "rag_context": "...",
    "created_at": "2026-01-25T20:00:00Z"
}
```

### Обновить вопрос
**PUT** `/api/questions/{id}/` или **PATCH** `/api/questions/{id}/`

### Удалить вопрос
**DELETE** `/api/questions/{id}/`

---

## 5. Ответы

**Все запросы требуют аутентификации!**

### Получить список ответов
**GET** `/api/answers/`

### Получить детали ответа
**GET** `/api/answers/{id}/`

**Ответ:**
```json
{
    "id": 1,
    "question": {...},
    "text": "Текст ответа",
    "verification_stage": "approved",
    "confidence_score": 0.85,
    "related_documents": [
        {
            "id": 1,
            "title": "Трудовой кодекс РФ",
            ...
        }
    ],
    "rag_context": "Контекст из RAG...",
    "created_at": "2026-01-25T20:00:00Z",
    "updated_at": "2026-01-25T20:00:00Z"
}
```

---

## 6. Консультации

**Все запросы требуют аутентификации!**

### Получить список своих консультаций
**GET** `/api/consultations/`

**Ответ:**
```json
[
    {
        "id": 1,
        "question": {...},
        "answer": {...},
        "user_rating": 5,
        "user_feedback": "Очень полезный ответ",
        "is_helpful": true,
        "created_at": "2026-01-25T20:00:00Z"
    }
]
```

### Создать консультацию
**POST** `/api/consultations/`

**Тело запроса:**
```json
{
    "question": 1,
    "answer": 1
}
```

### Оценить консультацию
**POST** `/api/consultations/{id}/rate/`

**Тело запроса:**
```json
{
    "rating": 5,
    "feedback": "Отличный ответ, помог решить проблему",
    "is_helpful": true
}
```

**Пример:**
```bash
curl -X POST http://localhost:8000/api/consultations/1/rate/ \
  -H "Authorization: Token <ваш_токен>" \
  -H "Content-Type: application/json" \
  -d '{"rating": 5, "feedback": "Спасибо!", "is_helpful": true}'
```

### Получить детали консультации
**GET** `/api/consultations/{id}/`

### Обновить консультацию
**PUT** `/api/consultations/{id}/` или **PATCH** `/api/consultations/{id}/`

### Удалить консультацию
**DELETE** `/api/consultations/{id}/`

---

## 7. Профили пользователей

**Все запросы требуют аутентификации!**

### Получить свой профиль
**GET** `/api/profiles/`

**Ответ:**
```json
[
    {
        "id": 1,
        "user": "username",
        "phone": "+79991234567",
        "preferred_categories": [...],
        "created_at": "2026-01-25T20:00:00Z",
        "updated_at": "2026-01-25T20:00:00Z"
    }
]
```

### Создать профиль
**POST** `/api/profiles/`

**Тело запроса:**
```json
{
    "phone": "+79991234567",
    "category_ids": [1, 2, 3]
}
```

### Обновить профиль
**PUT** `/api/profiles/{id}/` или **PATCH** `/api/profiles/{id}/`

**Пример:**
```bash
curl -X PATCH http://localhost:8000/api/profiles/1/ \
  -H "Authorization: Token <ваш_токен>" \
  -H "Content-Type: application/json" \
  -d '{"phone": "+79991234567", "category_ids": [1, 2]}'
```

### Удалить профиль
**DELETE** `/api/profiles/{id}/`

---

## Статусы вопросов

- `pending` - Ожидает ответа
- `processing` - Обрабатывается
- `answered` - Отвечен
- `failed` - Ошибка

## Этапы верификации ответов

- `stage1` - Этап 1: Первичная генерация
- `stage2` - Этап 2: Проверка релевантности
- `stage3` - Этап 3: Финальная верификация
- `approved` - Одобрен
- `rejected` - Отклонен

## Типы документов

- `law` - Закон
- `regulation` - Постановление
- `order` - Приказ
- `other` - Другое

---

## Примеры использования

### Полный цикл работы с API:

1. **Зарегистрироваться (или получить токен):**
```bash
# Регистрация нового пользователя
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "newuser",
    "email": "user@example.com",
    "password": "password123",
    "password_confirm": "password123"
  }'

# Или получить токен для существующего пользователя
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "password": "password"}'
```

2. **Создать вопрос:**
```bash
curl -X POST http://localhost:8000/api/questions/ \
  -H "Authorization: Token <полученный_токен>" \
  -H "Content-Type: application/json" \
  -d '{"text": "Как оформить трудовой договор?"}'
```

3. **Проверить статус вопроса:**
```bash
curl http://localhost:8000/api/questions/1/ \
  -H "Authorization: Token <токен>"
```

4. **Получить ответ:**
```bash
curl http://localhost:8000/api/questions/1/answer/ \
  -H "Authorization: Token <токен>"
```

5. **Посмотреть историю запросов:**
```bash
# Вся история
curl http://localhost:8000/api/questions/ \
  -H "Authorization: Token <токен>"

# История с деталями
curl http://localhost:8000/api/questions/history/ \
  -H "Authorization: Token <токен>"

# Статистика
curl http://localhost:8000/api/questions/statistics/ \
  -H "Authorization: Token <токен>"

# Фильтрация по статусу
curl "http://localhost:8000/api/questions/?status=answered" \
  -H "Authorization: Token <токен>"
```

6. **Оценить консультацию:**
```bash
curl -X POST http://localhost:8000/api/consultations/1/rate/ \
  -H "Authorization: Token <токен>" \
  -H "Content-Type: application/json" \
  -d '{"rating": 5, "is_helpful": true}'
```

---

## Коды ответов

- `200 OK` - Успешный запрос
- `201 Created` - Ресурс создан
- `400 Bad Request` - Неверный запрос
- `401 Unauthorized` - Требуется аутентификация
- `403 Forbidden` - Доступ запрещен
- `404 Not Found` - Ресурс не найден
- `500 Internal Server Error` - Ошибка сервера
