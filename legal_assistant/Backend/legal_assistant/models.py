from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Category(models.Model):
    """Категории юридических вопросов"""
    name = models.CharField(max_length=200, verbose_name="Название категории")
    description = models.TextField(blank=True, verbose_name="Описание")
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name="Родительская категория"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ['name']

    def __str__(self):
        return self.name


class LegalDocument(models.Model):
    """Юридические документы из баз данных"""
    title = models.CharField(max_length=500, verbose_name="Название документа")
    content = models.TextField(verbose_name="Содержание документа")
    source = models.CharField(max_length=200, verbose_name="Источник", help_text="Например: pravo.gov.ru")
    source_url = models.URLField(blank=True, null=True, verbose_name="URL источника")
    document_type = models.CharField(
        max_length=100,
        choices=[
            ('law', 'Закон'),
            ('regulation', 'Постановление'),
            ('order', 'Приказ'),
            ('other', 'Другое'),
        ],
        default='other',
        verbose_name="Тип документа"
    )
    document_number = models.CharField(max_length=100, blank=True, verbose_name="Номер документа")
    date_published = models.DateField(null=True, blank=True, verbose_name="Дата публикации")
    categories = models.ManyToManyField(Category, related_name='documents', blank=True, verbose_name="Категории")
    embedding = models.TextField(blank=True, null=True, verbose_name="Векторное представление для RAG")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Юридический документ"
        verbose_name_plural = "Юридические документы"
        ordering = ['-date_published', 'title']

    def __str__(self):
        return self.title


class Question(models.Model):
    """Вопросы пользователей"""
    STATUS_CHOICES = [
        ('pending', 'Ожидает ответа'),
        ('processing', 'Обрабатывается'),
        ('answered', 'Отвечен'),
        ('failed', 'Ошибка'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='questions', verbose_name="Пользователь")
    text = models.TextField(verbose_name="Текст вопроса")
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='questions',
        verbose_name="Категория"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Статус")
    attached_document = models.FileField(
        upload_to='question_documents/',
        blank=True,
        null=True,
        verbose_name="Прикрепленный документ"
    )
    ocr_text = models.TextField(blank=True, null=True, verbose_name="Текст из OCR")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"
        ordering = ['-created_at']

    def __str__(self):
        return f"Вопрос от {self.user.username} ({self.created_at.strftime('%d.%m.%Y %H:%M')})"


class Answer(models.Model):
    """Ответы, сгенерированные LLM"""
    VERIFICATION_STAGE_CHOICES = [
        ('stage1', 'Этап 1: Первичная генерация'),
        ('stage2', 'Этап 2: Проверка релевантности'),
        ('stage3', 'Этап 3: Финальная верификация'),
        ('approved', 'Одобрен'),
        ('rejected', 'Отклонен'),
    ]

    question = models.OneToOneField(
        Question,
        on_delete=models.CASCADE,
        related_name='answer',
        verbose_name="Вопрос"
    )
    text = models.TextField(verbose_name="Текст ответа")
    verification_stage = models.CharField(
        max_length=20,
        choices=VERIFICATION_STAGE_CHOICES,
        default='stage1',
        verbose_name="Этап верификации"
    )
    confidence_score = models.FloatField(
        null=True,
        blank=True,
        verbose_name="Оценка уверенности",
        help_text="От 0 до 1"
    )
    related_documents = models.ManyToManyField(
        LegalDocument,
        related_name='answers',
        blank=True,
        verbose_name="Связанные документы"
    )
    rag_context = models.TextField(
        blank=True,
        null=True,
        verbose_name="Контекст из RAG",
        help_text="Извлеченные релевантные фрагменты документов"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Ответ"
        verbose_name_plural = "Ответы"
        ordering = ['-created_at']

    def __str__(self):
        return f"Ответ на вопрос #{self.question.id}"


class Consultation(models.Model):
    """Консультация - связь вопроса и ответа с дополнительной информацией"""
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='consultations',
        verbose_name="Вопрос"
    )
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        related_name='consultations',
        verbose_name="Ответ"
    )
    user_rating = models.IntegerField(
        null=True,
        blank=True,
        choices=[(i, i) for i in range(1, 6)],
        verbose_name="Оценка пользователя",
        help_text="От 1 до 5"
    )
    user_feedback = models.TextField(blank=True, null=True, verbose_name="Отзыв пользователя")
    is_helpful = models.BooleanField(null=True, blank=True, verbose_name="Был ли ответ полезен")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Консультация"
        verbose_name_plural = "Консультации"
        ordering = ['-created_at']

    def __str__(self):
        return f"Консультация #{self.id}"


class UserProfile(models.Model):
    """Расширенный профиль пользователя"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name="Пользователь")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    preferred_categories = models.ManyToManyField(
        Category,
        related_name='interested_users',
        blank=True,
        verbose_name="Предпочитаемые категории"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"

    def __str__(self):
        return f"Профиль {self.user.username}"
