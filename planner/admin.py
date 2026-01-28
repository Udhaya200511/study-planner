from django.contrib import admin
from .models import StudyPlan, Subject, ScheduledSession, Feedback


class SubjectInline(admin.TabularInline):
    model = Subject
    extra = 0
    fields = ('name', 'duration_minutes', 'order')


class ScheduledSessionInline(admin.TabularInline):
    model = ScheduledSession
    extra = 0
    fields = ('session_type', 'subject', 'day_number', 'session_start', 'duration_minutes', 'email_sent')
    readonly_fields = ('session_start',)


@admin.register(StudyPlan)
class StudyPlanAdmin(admin.ModelAdmin):
    list_display = ('user', 'days', 'start_datetime', 'email', 'created_at')
    list_filter = ('created_at', 'days')
    search_fields = ('user__username', 'email')
    inlines = [SubjectInline, ScheduledSessionInline]
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'plan', 'duration_minutes', 'order')
    list_filter = ('plan', 'duration_minutes')
    search_fields = ('name', 'plan__user__username')


@admin.register(ScheduledSession)
class ScheduledSessionAdmin(admin.ModelAdmin):
    list_display = ('get_subject_name', 'session_type', 'day_number', 'session_start', 'duration_minutes', 'email_sent')
    list_filter = ('session_type', 'email_sent', 'day_number')
    search_fields = ('subject__name', 'plan__user__username')
    readonly_fields = ('created_at', 'session_start')

    def get_subject_name(self, obj):
        if obj.session_type == ScheduledSession.BREAK:
            return 'Break'
        return obj.subject.name if obj.subject else 'N/A'
    get_subject_name.short_description = 'Subject'


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name', 'email')
    readonly_fields = ('created_at',)
