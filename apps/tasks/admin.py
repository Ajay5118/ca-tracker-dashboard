from django.contrib import admin
from django.utils.html import format_html

from .models import Task, DailyLog

STATUS_COLORS = {
    'unassigned': '#888888',
    'in_progress': '#185FA5',
    'waiting_client': '#BA7517',
    'under_review': '#0F6E56',
    'completed': '#1D9E75',
    'overdue': '#A32D2D',
}


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'client', 'work_type', 'assigned_to',
        'colored_status', 'priority', 'progress_bar', 'deadline',
    ]
    list_filter = ['status', 'work_type', 'priority']
    search_fields = ['title', 'client__name', 'assigned_to__username']
    raw_id_fields = ['client', 'assigned_to']
    date_hierarchy = 'deadline'
    readonly_fields = ['created_at', 'updated_at']

    @admin.display(description='Status')
    def colored_status(self, obj):
        color = STATUS_COLORS.get(obj.status, '#888888')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 8px;'
            'border-radius:4px;font-size:12px;font-weight:600;">{}</span>',
            color,
            obj.get_status_display(),
        )

    @admin.display(description='Progress')
    def progress_bar(self, obj):
        color = '#1D9E75' if obj.progress == 100 else '#185FA5'
        return format_html(
            '<div style="width:100px;background:#e0e0e0;border-radius:4px;overflow:hidden;">'
            '<div style="width:{pct}%;background:{color};height:16px;'
            'text-align:center;color:#fff;font-size:11px;line-height:16px;">'
            '{pct}%</div></div>',
            pct=obj.progress,
            color=color,
        )


@admin.register(DailyLog)
class DailyLogAdmin(admin.ModelAdmin):
    list_display = ['log_date', 'intern', 'task', 'progress_after', 'has_blocker']
    list_filter = ['log_date', 'intern']
    date_hierarchy = 'log_date'
    search_fields = [
        'intern__first_name', 'intern__last_name', 'intern__username',
        'task__title', 'task__client__name',
    ]
    raw_id_fields = ['task', 'intern']
    readonly_fields = ['created_at']

    @admin.display(description='Blocker')
    def has_blocker(self, obj):
        if obj.blocker:
            return format_html('<span style="color:#BA7517;font-size:16px;" title="{}">⚠</span>', obj.blocker)
        return format_html('<span style="color:#1D9E75;font-size:16px;">✓</span>')
