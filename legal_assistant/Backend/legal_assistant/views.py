import logging

from django.conf import settings
from django.db import close_old_connections, connections

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.db.models import Q
from .models import (
    Category, LegalDocument, Question, Answer,
    Consultation, UserProfile,
)
from .serializers import (
    CategorySerializer, LegalDocumentSerializer, QuestionSerializer,
    AnswerSerializer, ConsultationSerializer, UserProfileSerializer,
    UserSerializer, QuestionCreateSerializer, UserRegistrationSerializer
)
from .services.llm_service import LLMService

logger = logging.getLogger(__name__)


class CategoryViewSet(viewsets.ModelViewSet):
    """ViewSet для категорий"""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    @action(detail=True, methods=['get'])
    def documents(self, request, pk=None):
        """Получить документы в категории"""
        category = self.get_object()
        documents = LegalDocument.objects.filter(categories=category)
        serializer = LegalDocumentSerializer(documents, many=True)
        return Response(serializer.data)


class LegalDocumentViewSet(viewsets.ModelViewSet):
    """ViewSet для юридических документов"""
    queryset = LegalDocument.objects.all()
    serializer_class = LegalDocumentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ['document_type', 'source']
    search_fields = ['title', 'content']

    @action(detail=False, methods=['get'])
    def search(self, request):
        """Поиск документов"""
        query = request.query_params.get('q', '')
        if query:
            documents = LegalDocument.objects.filter(
                Q(title__icontains=query) | Q(content__icontains=query)
            )
            serializer = self.get_serializer(documents, many=True)
            return Response(serializer.data)
        return Response([])


class QuestionViewSet(viewsets.ModelViewSet):
    """ViewSet для вопросов"""
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        """Пользователь видит только свои вопросы"""
        queryset = Question.objects.filter(user=self.request.user)
        
        # Фильтрация по статусу
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Фильтрация по категории
        category_filter = self.request.query_params.get('category', None)
        if category_filter:
            queryset = queryset.filter(category_id=category_filter)
        
        # Поиск по тексту
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(text__icontains=search)
        
        # Сортировка
        ordering = self.request.query_params.get('ordering', '-created_at')
        queryset = queryset.order_by(ordering)
        
        return queryset

    def get_serializer_class(self):
        if self.action == 'create':
            return QuestionCreateSerializer
        return QuestionSerializer

    def create(self, request, *args, **kwargs):
        """
        Создание вопроса и **синхронная** генерация ответа.

        Фоновый поток с таймаутом 180 с обрывал первую загрузку Qwen+LoRA (часто >3–10 мин),
        из‑за чего ответ не появлялся. Здесь после сохранения вопроса соединение с SQLite
        закрывается, затем в том же потоке вызывается LLM — без взаимной блокировки БД.
        Первый запрос может быть долгим (скачивание базы + загрузка весов).
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        question = serializer.save()
        question.status = "processing"
        question.save()

        qid = question.pk

        try:
            # Не держим соединение SQLite во время тяжёлой работы torch
            close_old_connections()
            connections["default"].close()

            service = LLMService()
            answer_obj = service.generate_answer(question)

            question = Question.objects.get(pk=qid)
            question.refresh_from_db()

            if answer_obj is not None or hasattr(question, "answer"):
                question.status = "answered"
            else:
                question.status = "failed"
                if not hasattr(question, "answer"):
                    Answer.objects.create(
                        question=question,
                        text=(
                            "Не удалось сформировать ответ (внутренняя ошибка сервера). "
                            "Попробуйте ещё раз или проверьте логи Django."
                        ),
                        verification_stage="stage1",
                        confidence_score=0.0,
                        rag_context="",
                    )

            question.save()

        except Exception:
            logger.exception("Сбой при создании вопроса / генерации для id=%s", qid)
            question = Question.objects.get(pk=qid)
            question.refresh_from_db()
            if question.status == "processing":
                if hasattr(question, "answer"):
                    question.status = "answered"
                else:
                    question.status = "failed"
                question.save(update_fields=["status"])
                if question.status == "failed" and not hasattr(question, "answer"):
                    try:
                        Answer.objects.create(
                            question=question,
                            text=(
                                "Ошибка сервера при генерации ответа. "
                                "Попробуйте ещё раз или обратитесь к администратору."
                            ),
                            verification_stage="stage1",
                            confidence_score=0.0,
                            rag_context="",
                        )
                    except IntegrityError:
                        question.refresh_from_db()
                        question.status = "answered"
                        question.save(update_fields=["status"])
        finally:
            try:
                q = Question.objects.get(pk=qid)
                if q.status == "processing":
                    if hasattr(q, "answer"):
                        q.status = "answered"
                        q.save(update_fields=["status"])
                    else:
                        q.status = "failed"
                        q.save(update_fields=["status"])
                        Answer.objects.get_or_create(
                            question=q,
                            defaults={
                                "text": (
                                    "Не удалось завершить обработку запроса. "
                                    "Попробуйте отправить вопрос ещё раз."
                                ),
                                "verification_stage": "stage1",
                                "confidence_score": 0.0,
                                "rag_context": "",
                            },
                        )
            except Exception:
                logger.exception("Не удалось сбросить статус processing для id=%s", qid)

        question = Question.objects.get(pk=qid)
        return Response(QuestionSerializer(question).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def answer(self, request, pk=None):
        """Получить ответ на вопрос"""
        question = self.get_object()
        if hasattr(question, 'answer'):
            serializer = AnswerSerializer(question.answer)
            return Response(serializer.data)
        return Response({'detail': 'Ответ еще не готов'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['get'])
    def history(self, request):
        """Получить историю запросов с дополнительной информацией"""
        questions = self.get_queryset()
        
        # Статистика
        total = questions.count()
        by_status = {}
        for status_choice in Question.STATUS_CHOICES:
            count = questions.filter(status=status_choice[0]).count()
            if count > 0:
                by_status[status_choice[0]] = {
                    'name': status_choice[1],
                    'count': count
                }
        
        # Последние вопросы
        recent = questions[:10]
        recent_serializer = QuestionSerializer(recent, many=True)
        
        return Response({
            'total': total,
            'by_status': by_status,
            'recent_questions': recent_serializer.data
        })

    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Получить статистику по вопросам пользователя"""
        questions = Question.objects.filter(user=request.user)
        
        total = questions.count()
        answered = questions.filter(status='answered').count()
        processing = questions.filter(status='processing').count()
        pending = questions.filter(status='pending').count()
        failed = questions.filter(status='failed').count()
        
        # Вопросы по категориям
        from django.db.models import Count
        by_category = questions.values('category__name').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Вопросы по датам (последние 30 дней)
        from django.utils import timezone
        from datetime import timedelta
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent_count = questions.filter(created_at__gte=thirty_days_ago).count()
        
        return Response({
            'total': total,
            'answered': answered,
            'processing': processing,
            'pending': pending,
            'failed': failed,
            'recent_30_days': recent_count,
            'by_category': list(by_category),
            'success_rate': round((answered / total * 100) if total > 0 else 0, 2)
        })


class AnswerViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для ответов (только чтение)"""
    queryset = Answer.objects.all()
    serializer_class = AnswerSerializer
    permission_classes = [permissions.IsAuthenticated]


class ConsultationViewSet(viewsets.ModelViewSet):
    """ViewSet для консультаций"""
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Пользователь видит только свои консультации"""
        return Consultation.objects.filter(question__user=self.request.user)

    serializer_class = ConsultationSerializer

    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        """Оценить консультацию"""
        consultation = self.get_object()
        rating = request.data.get('rating')
        feedback = request.data.get('feedback')
        is_helpful = request.data.get('is_helpful')

        if rating:
            consultation.user_rating = rating
        if feedback:
            consultation.user_feedback = feedback
        if is_helpful is not None:
            consultation.is_helpful = is_helpful
        consultation.save()

        serializer = self.get_serializer(consultation)
        return Response(serializer.data)


class UserProfileViewSet(viewsets.ModelViewSet):
    """ViewSet для профилей пользователей"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get_queryset(self):
        """Пользователь видит только свой профиль"""
        return UserProfile.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        """Создаем профиль для текущего пользователя"""
        serializer.save(user=self.request.user)


class CurrentUserView(APIView):
    """Получить информацию о текущем пользователе"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class UserRegistrationView(APIView):
    """Регистрация нового пользователя"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """Создание нового пользователя"""
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            
            # Создаем токен для нового пользователя
            from rest_framework.authtoken.models import Token
            token, created = Token.objects.get_or_create(user=user)
            
            return Response({
                'user': UserSerializer(user).data,
                'token': token.key,
                'message': 'Пользователь успешно зарегистрирован'
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
