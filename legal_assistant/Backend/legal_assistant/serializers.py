from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    Category, LegalDocument, Question, Answer,
    Consultation, UserProfile
)


class CategorySerializer(serializers.ModelSerializer):
    """Сериализатор для категорий"""
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'parent', 'children', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def get_children(self, obj):
        """Рекурсивно получаем дочерние категории"""
        children = obj.children.all()
        if children:
            return CategorySerializer(children, many=True).data
        return []


class LegalDocumentSerializer(serializers.ModelSerializer):
    """Сериализатор для юридических документов"""
    categories = CategorySerializer(many=True, read_only=True)
    category_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Category.objects.all(),
        source='categories',
        write_only=True,
        required=False
    )

    class Meta:
        model = LegalDocument
        fields = [
            'id', 'title', 'content', 'source', 'source_url',
            'document_type', 'document_number', 'date_published',
            'categories', 'category_ids', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class QuestionSerializer(serializers.ModelSerializer):
    """Сериализатор для вопросов"""
    user = serializers.StringRelatedField(read_only=True)
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source='category',
        write_only=True,
        required=False
    )
    answer = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = [
            'id', 'user', 'text', 'category', 'category_id',
            'status', 'attached_document', 'ocr_text',
            'answer', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'status', 'created_at', 'updated_at']

    def get_answer(self, obj):
        """Легкий preview ответа для списков (без тяжелого контекста)."""
        if hasattr(obj, 'answer'):
            preview_len = 280
            text = obj.answer.text or ''
            short_text = text[:preview_len] + ('...' if len(text) > preview_len else '')
            return {
                'id': obj.answer.id,
                'text': short_text,
                'is_preview': True,
            }
        return None

    def create(self, validated_data):
        """Создаем вопрос от текущего пользователя"""
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class AnswerSerializer(serializers.ModelSerializer):
    """Сериализатор для ответов"""
    # Чтобы избежать бесконечной рекурсии (вопрос -> ответ -> вопрос -> ...),
    # здесь возвращаем только идентификатор вопроса, а не полный QuestionSerializer.
    question = serializers.PrimaryKeyRelatedField(read_only=True)
    question_id = serializers.PrimaryKeyRelatedField(
        queryset=Question.objects.all(),
        source='question',
        write_only=True
    )
    related_documents = LegalDocumentSerializer(many=True, read_only=True)
    document_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=LegalDocument.objects.all(),
        source='related_documents',
        write_only=True,
        required=False
    )

    class Meta:
        model = Answer
        fields = [
            'id', 'question', 'question_id', 'text', 'verification_stage',
            'confidence_score', 'related_documents', 'document_ids',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class ConsultationSerializer(serializers.ModelSerializer):
    """Сериализатор для консультаций"""
    question = QuestionSerializer(read_only=True)
    answer = AnswerSerializer(read_only=True)

    class Meta:
        model = Consultation
        fields = [
            'id', 'question', 'answer', 'user_rating',
            'user_feedback', 'is_helpful', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class UserProfileSerializer(serializers.ModelSerializer):
    """Сериализатор для профиля пользователя"""
    user = serializers.StringRelatedField(read_only=True)
    preferred_categories = CategorySerializer(many=True, read_only=True)
    category_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Category.objects.all(),
        source='preferred_categories',
        write_only=True,
        required=False
    )

    class Meta:
        model = UserProfile
        fields = [
            'id', 'user', 'phone', 'preferred_categories',
            'category_ids', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для пользователя"""
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'profile']
        read_only_fields = ['id']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Сериализатор для регистрации пользователя"""
    password = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm', 'first_name', 'last_name']

    def validate(self, attrs):
        """Проверка совпадения паролей"""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password_confirm": "Пароли не совпадают"})
        return attrs

    def create(self, validated_data):
        """Создание пользователя"""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create(**validated_data)
        user.set_password(password)
        user.save()
        
        # Создаем профиль пользователя
        UserProfile.objects.create(user=user)
        
        return user


class QuestionCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для создания вопроса"""
    class Meta:
        model = Question
        fields = ['text', 'category_id', 'attached_document']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        if 'category_id' in validated_data:
            validated_data['category'] = validated_data.pop('category_id')
        return super().create(validated_data)
