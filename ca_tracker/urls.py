from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views import LoginView, UserViewSet
from apps.clients.views import ClientViewSet
from apps.interns.views import InternSummaryView, InternDetailView, MyTasksView
from apps.tasks.views import DailyLogViewSet, TaskViewSet

router = DefaultRouter()
router.register('users', UserViewSet, basename='user')
router.register('clients', ClientViewSet, basename='client')
router.register('tasks', TaskViewSet, basename='task')
router.register('logs', DailyLogViewSet, basename='dailylog')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include([
        path('auth/login/', LoginView.as_view(), name='login'),
        path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
        path('interns/summary/', InternSummaryView.as_view(), name='intern-summary'),
        path('interns/my-tasks/', MyTasksView.as_view(), name='intern-my-tasks'),
        path('interns/<int:pk>/', InternDetailView.as_view(), name='intern-detail'),
        path('', include(router.urls)),
    ])),
]
