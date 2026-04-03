from django.contrib import admin
from .models import (
    Category, LegalDocument, Question, Answer,
    Consultation, UserProfile
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    raw_id_fields = ['parent']


@admin.register(LegalDocument)
class LegalDocumentAdmin(admin.ModelAdmin):
    list_display = ['title', 'document_type', 'source', 'date_published', 'created_at']
    list_filter = ['document_type', 'source', 'date_published']
    search_fields = ['title', 'content', 'document_number']
    filter_horizontal = ['categories']
    date_hierarchy = 'date_published'


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'text_preview', 'category', 'status', 'created_at']
    list_filter = ['status', 'category', 'created_at']
    search_fields = ['text', 'user__username']
    raw_id_fields = ['user', 'category']
    readonly_fields = ['created_at', 'updated_at']

    def text_preview(self, obj):
        return obj.text[:100] + '...' if len(obj.text) > 100 else obj.text
    text_preview.short_description = 'Текст вопроса'


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['id', 'question', 'verification_stage', 'confidence_score', 'created_at']
    list_filter = ['verification_stage', 'created_at']
    search_fields = ['text', 'question__text']
    raw_id_fields = ['question']
    filter_horizontal = ['related_documents']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Consultation)
class ConsultationAdmin(admin.ModelAdmin):
    list_display = ['id', 'question', 'user_rating', 'is_helpful', 'created_at']
    list_filter = ['user_rating', 'is_helpful', 'created_at']
    search_fields = ['question__text', 'user_feedback']
    raw_id_fields = ['question', 'answer']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'created_at']
    search_fields = ['user__username', 'phone']
    raw_id_fields = ['user']
    filter_horizontal = ['preferred_categories']
    readonly_fields = ['created_at', 'updated_at']
