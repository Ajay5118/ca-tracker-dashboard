from django.utils import timezone
from rest_framework import serializers

from .models import Task, DailyLog


class LatestLogSerializer(serializers.ModelSerializer):
    date = serializers.DateField(source='log_date')

    class Meta:
        model = DailyLog
        fields = ['date', 'work_done', 'blocker', 'progress_after']


class TaskSerializer(serializers.ModelSerializer):
    client_name = serializers.SerializerMethodField()
    assigned_to_name = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    latest_log = serializers.SerializerMethodField()
    work_type_display = serializers.CharField(source='get_work_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Task
        fields = [
            'id', 'client', 'client_name', 'work_type', 'work_type_display',
            'title', 'description', 'assigned_to', 'assigned_to_name',
            'status', 'status_display', 'priority', 'progress', 'deadline',
            'completed_on', 'admin_notes', 'is_overdue', 'latest_log',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_client_name(self, obj):
        return obj.client.name if obj.client_id else None

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return obj.assigned_to.get_full_name() or obj.assigned_to.username
        return None

    def get_is_overdue(self, obj):
        return obj.is_overdue

    def get_latest_log(self, obj):
        logs = list(obj.daily_logs.all())
        if logs:
            return LatestLogSerializer(logs[0]).data
        return None


class DailyLogSerializer(serializers.ModelSerializer):
    intern_name = serializers.SerializerMethodField()
    intern = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = DailyLog
        fields = [
            'id', 'task', 'intern', 'intern_name',
            'log_date', 'work_done', 'blocker', 'progress_after', 'created_at',
        ]
        read_only_fields = ['id', 'intern', 'created_at']

    def get_intern_name(self, obj):
        return obj.intern.get_full_name() or obj.intern.username

    def validate_log_date(self, value):
        if value > timezone.now().date():
            raise serializers.ValidationError("Log date cannot be in the future.")
        return value

    def validate_progress_after(self, value):
        if not (0 <= value <= 100):
            raise serializers.ValidationError("Progress must be between 0 and 100.")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user.is_intern:
            task = attrs.get('task')
            if task and task.assigned_to != request.user:
                raise serializers.ValidationError(
                    {'task': 'You can only log for tasks assigned to you.'}
                )
        return attrs

    def create(self, validated_data):
        validated_data['intern'] = self.context['request'].user
        return super().create(validated_data)
