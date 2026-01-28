"""
Management command to send scheduled emails for study sessions
Run this periodically using cron or APScheduler

Usage:
    python manage.py send_session_emails
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta
from planner.models import StudyPlan, ScheduledSession


class Command(BaseCommand):
    help = 'Send email notifications for scheduled study sessions'

    def handle(self, *args, **options):
        # Get current time
        now = timezone.now()
        
        # Find sessions that should have notifications sent
        # (scheduled time is within the last 5 minutes and email not sent yet)
        cutoff_time = now - timedelta(minutes=5)
        
        sessions = ScheduledSession.objects.filter(
            session_start__lte=now,
            session_start__gte=cutoff_time,
            email_sent=False
        ).select_related('plan', 'subject')

        sent_count = 0
        for session in sessions:
            try:
                self.send_session_email(session)
                session.email_sent = True
                session.save()
                sent_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Email sent for {session} to {session.plan.email}'
                    )
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'✗ Failed to send email for {session}: {str(e)}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(f'\nTotal emails sent: {sent_count}')
        )

    @staticmethod
    def send_session_email(session):
        """
        Send email notification for a session
        
        Args:
            session: ScheduledSession object
        """
        plan = session.plan
        email = plan.email

        if not email:
            raise ValueError(f'No email address for plan {plan.id}')

        # Compose email based on session type
        if session.session_type == ScheduledSession.BREAK:
            subject = 'Break Time!'
            body = f"""
Study Break Reminder

It's time for a break!

Break Duration: 5 minutes
Scheduled Time: {session.session_start.strftime('%I:%M %p')}
Day: {session.day_number}

Take this time to refresh before your next study session.

---
Study Planner Notification
            """
        else:
            subject = f'Study Session: {session.subject.name}'
            body = f"""
Study Session Reminder

Subject: {session.subject.name}
Day: {session.day_number} of {plan.days}
Duration: {session.duration_minutes} minutes
Scheduled Time: {session.session_start.strftime('%I:%M %p on %B %d, %Y')}

Good luck with your study session!

---
Study Planner Notification
            """

        send_mail(
            subject=subject,
            message=body.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
