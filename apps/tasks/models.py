from datetime import date

from django.conf import settings
from django.db import models


class Task(models.Model):
    WORK_TYPE_CHOICES = [
        ('gst_return', 'GST Return'),
        ('gst_recon', 'GST Reconciliation'),
        ('itr', 'ITR Filing'),
        ('tds', 'TDS Filing'),
        ('audit', 'Audit'),
        ('mca', 'MCA Filing'),
        ('balance_sheet', 'Balance Sheet'),
        ('accounting', 'Accounting'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('unassigned', 'Unassigned'),
        ('in_progress', 'In Progress'),
        ('waiting_client', 'Waiting for Client'),
        ('under_review', 'Under Review'),
        ('completed', 'Completed'),
        ('overdue', 'Overdue'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    client = models.ForeignKey(
        'clients.Client',
        on_delete=models.PROTECT,
        related_name='tasks',
    )
    work_type = models.CharField(max_length=20, choices=WORK_TYPE_CHOICES)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks',
        limit_choices_to={'role': 'intern'},
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='unassigned')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='normal')
    progress = models.PositiveSmallIntegerField(default=0)
    deadline = models.DateField()
    completed_on = models.DateField(null=True, blank=True)
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['deadline', '-priority']

    @property
    def is_overdue(self):
        return self.status not in ['completed'] and self.deadline < date.today()

    def __str__(self):
        return self.title


class DailyLog(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='daily_logs')
    intern = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'intern'},
    )
    log_date = models.DateField()
    work_done = models.TextField()
    blocker = models.TextField(blank=True)
    progress_after = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-log_date']
        unique_together = ['task', 'intern', 'log_date']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        task = self.task
        task.progress = self.progress_after
        if self.progress_after == 100:
            task.status = 'completed'
            task.completed_on = date.today()
        elif task.status == 'unassigned':
            task.status = 'in_progress'
        task.save(update_fields=['progress', 'status', 'completed_on'])

    def __str__(self):
        return f"{self.intern} — {self.task} — {self.log_date}"
