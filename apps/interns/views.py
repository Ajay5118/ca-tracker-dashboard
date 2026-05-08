from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminUser, IsInternOrAdmin
from apps.tasks.models import Task, DailyLog
from apps.tasks.serializers import TaskSerializer, DailyLogSerializer


class InternSummaryView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        today = timezone.now().date()
        interns = User.objects.filter(role='intern', is_active=True)
        result = []

        for intern in interns:
            tasks = Task.objects.filter(assigned_to=intern)
            total = tasks.count()
            completed = tasks.filter(status='completed').count()
            in_progress = tasks.filter(status='in_progress').count()
            waiting_client = tasks.filter(status='waiting_client').count()
            overdue = tasks.exclude(status='completed').filter(deadline__lt=today).count()
            completion_pct = round(completed / total * 100) if total else 0

            logged_today = DailyLog.objects.filter(intern=intern, log_date=today).exists()
            blockers_today = list(
                DailyLog.objects.filter(intern=intern, log_date=today)
                .exclude(blocker='')
                .values('task__id', 'task__title', 'blocker')
            )

            result.append({
                'intern': {
                    'id': intern.id,
                    'name': intern.get_full_name() or intern.username,
                    'phone': intern.phone,
                },
                'logged_today': logged_today,
                'tasks': {
                    'total': total,
                    'completed': completed,
                    'in_progress': in_progress,
                    'overdue': overdue,
                    'waiting_client': waiting_client,
                    'completion_pct': completion_pct,
                },
                'blockers_today': blockers_today,
            })

        return Response(result)


class InternDetailView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request, pk):
        try:
            intern = User.objects.get(pk=pk, role='intern')
        except User.DoesNotExist:
            return Response({'detail': 'Intern not found.'}, status=status.HTTP_404_NOT_FOUND)

        tasks = (
            Task.objects.filter(assigned_to=intern)
            .select_related('client')
            .prefetch_related('daily_logs')
        )
        logs = (
            DailyLog.objects.filter(intern=intern)
            .select_related('task', 'task__client')
            .order_by('-log_date', '-created_at')[:20]
        )

        return Response({
            'intern': {
                'id': intern.id,
                'name': intern.get_full_name() or intern.username,
                'phone': intern.phone,
                'email': intern.email,
                'joined_date': intern.joined_date,
            },
            'tasks': TaskSerializer(tasks, many=True, context={'request': request}).data,
            'recent_logs': DailyLogSerializer(logs, many=True, context={'request': request}).data,
        })


class MyTasksView(APIView):
    permission_classes = [IsInternOrAdmin]

    def get(self, request):
        today = timezone.now().date()
        intern = request.user

        tasks = (
            Task.objects.filter(assigned_to=intern)
            .exclude(status='completed')
            .select_related('client')
            .prefetch_related('daily_logs')
        )

        today_logged_ids = set(
            DailyLog.objects.filter(intern=intern, log_date=today)
            .values_list('task_id', flat=True)
        )
        pending_log_count = tasks.exclude(id__in=today_logged_ids).count()

        tasks_data = []
        for task in tasks:
            logged_today = task.id in today_logged_ids
            all_logs = list(task.daily_logs.all())
            latest_log = all_logs[0] if all_logs else None
            log_data = None
            if latest_log:
                log_data = {
                    'work_done': latest_log.work_done,
                    'blocker': latest_log.blocker,
                    'date': str(latest_log.log_date),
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
                'logged_today': logged_today,
                'latest_log': log_data,
            })

        return Response({
            'intern_name': intern.get_full_name() or intern.username,
            'today': str(today),
            'pending_log_count': pending_log_count,
            'tasks': tasks_data,
        })
