from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class StudyPlan(models.Model):
    """
    Main study plan model - stores plan metadata and user info
    Subjects and their durations are stored in the Subject model
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='plans')
    days = models.PositiveIntegerField()  # Number of days in plan
    start_datetime = models.DateTimeField(default=timezone.now) # When the plan starts
    email = models.EmailField(null=True, blank=True)  # User's email for notifications

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.days} days"

    def save(self, *args, **kwargs):
        # Automatically set email from user if not provided
        if not self.email and self.user.email:
            self.email = self.user.email
        super().save(*args, **kwargs)


class Subject(models.Model):
    """
    Dynamically created subjects by user
    Each subject has a duration in minutes
    """
    plan = models.ForeignKey(StudyPlan, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=120)  # Subject name (e.g., "Python", "History")
    duration_minutes = models.IntegerField(default=60)
  # Study time in minutes
    order = models.PositiveIntegerField(default=0)  # Order in which subject appears

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.name} ({self.duration_minutes}min)"


class ScheduledSession(models.Model):
    """
    Represents either a study session or a break in the schedule
    Generated automatically when a plan is created
    """
    STUDY = 'study'
    BREAK = 'break'
    SESSION_TYPE_CHOICES = [
        (STUDY, 'Study'),
        (BREAK, 'Break'),
    ]

    plan = models.ForeignKey(StudyPlan, on_delete=models.CASCADE, related_name='sessions')
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True)
    
    session_type = models.CharField(max_length=10, choices=SESSION_TYPE_CHOICES, default=STUDY)
    day_number = models.PositiveIntegerField()  # Which day (1-N)
    session_start = models.DateTimeField()  # Exact datetime when session starts
    duration_minutes = models.PositiveIntegerField()  # Duration in minutes
    
    email_sent = models.BooleanField(default=False)  # Track if email was sent
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['session_start']

    def __str__(self):
        if self.session_type == self.BREAK:
            return f"Day {self.day_number} - Break - {self.duration_minutes}min"
        return f"Day {self.day_number} - {self.subject.name} - {self.duration_minutes}min"


class Feedback(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback from {self.name}"
