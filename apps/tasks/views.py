from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminUser, IsInternOrAdmin
from apps.clients.models import Client
from .models import Task, DailyLog
from .serializers import TaskSerializer, DailyLogSerializer


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'work_type', 'assigned_to', 'client']
    search_fields = ['title', 'client__name']
    ordering_fields = ['deadline', 'priority', 'created_at']
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_permissions(self):
        admin_only = ['create', 'partial_update', 'dashboard', 'today', 'assign']
        if self.action in admin_only:
            return [IsAdminUser()]
        return [IsInternOrAdmin()]

    def get_queryset(self):
        qs = Task.objects.select_related('client', 'assigned_to').prefetch_related('daily_logs')
        if self.request.user.is_authenticated and self.request.user.is_intern:
            qs = qs.filter(assigned_to=self.request.user)
        return qs

    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        today = timezone.now().date()
        interns_active_today = (
            DailyLog.objects.filter(log_date=today)
            .values('intern')
            .distinct()
            .count()
        )
        return Response({
            'total_clients': Client.objects.filter(is_active=True).count(),
            'total_interns': User.objects.filter(role='intern', is_active=True).count(),
            'interns_active_today': interns_active_today,
            'tasks_in_progress': Task.objects.filter(status='in_progress').count(),
            'tasks_completed_today': Task.objects.filter(completed_on=today).count(),
            'overdue_count': Task.objects.exclude(status='completed').filter(deadline__lt=today).count(),
            'unassigned_count': Task.objects.filter(status='unassigned').count(),
        })

    @action(detail=False, methods=['get'])
    def today(self, request):
        today = timezone.now().date()
        interns = User.objects.filter(role='intern', is_active=True)
        result = []

        for intern in interns:
            active_tasks = (
                Task.objects.filter(assigned_to=intern)
                .exclude(status='completed')
                .select_related('client')
                .prefetch_related('daily_logs')
            )

            today_logs = DailyLog.objects.filter(
                intern=intern, log_date=today
            ).order_by('-created_at')
            logged_today = today_logs.exists()
            last_log_time = None
            if logged_today:
                first = today_logs.first()
                if first:
                    last_log_time = first.created_at.isoformat()

            tasks_data = []
            for task in active_tasks:
                all_logs = list(task.daily_logs.all())
                latest_log = all_logs[0] if all_logs else None
                log_data = None
                if latest_log:
                    log_data = {
                        'date': str(latest_log.log_date),
                        'work_done': latest_log.work_done,
                        'blocker': latest_log.blocker,
                    }
                tasks_data.append({
                    'id': task.id,
                    'title': task.title,
                    'client_name': task.client.name,
                    'work_type': task.get_work_type_display(),
                    'status': task.status,
                    'progress': task.progress,
                    'deadline': str(task.deadline),
                    'is_overdue': task.is_overdue,
                    'latest_log': log_data,
                })

            name = intern.get_full_name() or intern.username
            initials = ''.join(p[0].upper() for p in name.split()[:2])

            result.append({
                'intern': {'id': intern.id, 'name': name, 'initials': initials},
                'logged_today': logged_today,
                'last_log_time': last_log_time,
                'active_tasks': tasks_data,
            })

        return Response(result)

    @action(detail=False, methods=['get'])
    def overdue(self, request):
        today = timezone.now().date()
        qs = self.get_queryset().exclude(status='completed').filter(deadline__lt=today)
        return Response(TaskSerializer(qs, many=True, context={'request': request}).data)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        qs = (
            self.get_queryset()
            .filter(status__in=['unassigned', 'in_progress'])
            .order_by('deadline')
        )
        return Response(TaskSerializer(qs, many=True, context={'request': request}).data)

    @action(detail=True, methods=['patch'])
    def assign(self, request, pk=None):
        task = self.get_object()
        user_id = request.data.get('assigned_to')
        try:
            intern = User.objects.get(id=user_id, role='intern')
        except User.DoesNotExist:
            return Response({'detail': 'Intern not found.'}, status=status.HTTP_400_BAD_REQUEST)
        task.assigned_to = intern
        if task.status == 'unassigned':
            task.status = 'in_progress'
        task.save(update_fields=['assigned_to', 'status'])
        return Response(TaskSerializer(task, context={'request': request}).data)

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        task = self.get_object()
        new_status = request.data.get('status')
        valid_statuses = [s[0] for s in Task.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return Response({'detail': 'Invalid status.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.user.is_intern:
            intern_allowed = ['in_progress', 'waiting_client', 'under_review']
            if new_status not in intern_allowed:
                return Response(
                    {'detail': 'Interns cannot set this status.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
        task.status = new_status
        task.save(update_fields=['status'])
        return Response(TaskSerializer(task, context={'request': request}).data)


class DailyLogViewSet(viewsets.ModelViewSet):
    serializer_class = DailyLogSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['task', 'intern', 'log_date']
    http_method_names = ['get', 'post', 'head', 'options']

    def get_permissions(self):
        if self.action == 'today':
            return [IsAdminUser()]
        return [IsInternOrAdmin()]

    def get_queryset(self):
        qs = DailyLog.objects.select_related('task', 'task__client', 'intern')
        if self.request.user.is_authenticated and self.request.user.is_intern:
            qs = qs.filter(intern=self.request.user)
        return qs

    @action(detail=False, methods=['get'])
    def today(self, request):
        today = timezone.now().date()
        qs = DailyLog.objects.filter(log_date=today).select_related(
            'task', 'task__client', 'intern'
        )
        return Response(DailyLogSerializer(qs, many=True, context={'request': request}).data)
