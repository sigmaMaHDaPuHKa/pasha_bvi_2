from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token
from .views import (
    CategoryViewSet, LegalDocumentViewSet, QuestionViewSet,
    AnswerViewSet, ConsultationViewSet, UserProfileViewSet,
    CurrentUserView, UserRegistrationView
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'documents', LegalDocumentViewSet, basename='document')
router.register(r'questions', QuestionViewSet, basename='question')
router.register(r'answers', AnswerViewSet, basename='answer')
router.register(r'consultations', ConsultationViewSet, basename='consultation')
router.register(r'profiles', UserProfileViewSet, basename='profile')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/register/', UserRegistrationView.as_view(), name='user_registration'),
    path('auth/token/', obtain_auth_token, name='api_token_auth'),
    path('auth/me/', CurrentUserView.as_view(), name='current_user'),
]
