"""
Django management command to send scheduled study plan notifications
Run this periodically (every 1-5 minutes) using cron or APScheduler

Usage:
    python manage.py send_scheduled_notifications
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from planner.models import ScheduledNotification
from planner.tasks import send_study_reminder_email
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Send scheduled study plan notifications (email and browser)'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be sent without actually sending',
        )
    
    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        
        # Get all pending notifications (scheduled time <= now, not yet sent)
        now = timezone.now()
        
        pending_notifications = ScheduledNotification.objects.filter(
            scheduled_time__lte=now,
            email_sent=False,
            plan__user__is_active=True,
        )
        
        if not pending_notifications.exists():
            self.stdout.write(
                self.style.SUCCESS('✓ No pending notifications to send')
            )
            return
        
        success_count = 0
        failure_count = 0
        
        for notification in pending_notifications:
            try:
                if dry_run:
                    self.stdout.write(
                        f'[DRY RUN] Would send email for: '
                        f'{notification.plan.user.username} - '
                        f'{notification.subject.name} (Day {notification.day_number})'
                    )
                    success_count += 1
                else:
                    # Send email
                    email_sent = send_study_reminder_email(notification)
                    
                    if email_sent:
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'✓ Email sent: {notification.plan.user.username} - '
                                f'{notification.subject.name} (Day {notification.day_number})'
                            )
                        )
                        success_count += 1
                    else:
                        self.stdout.write(
                            self.style.ERROR(
                                f'✗ Failed to send: {notification.plan.user.username} - '
                                f'{notification.subject.name}'
                            )
                        )
                        failure_count += 1
                        
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'✗ Error sending notification {notification.id}: {str(e)}'
                    )
                )
                failure_count += 1
                logger.exception(f"Error in send_scheduled_notifications for {notification.id}")
        
        # Summary
        self.stdout.write(
            self.style.SUCCESS(
                f'\n✓ Summary: {success_count} sent, {failure_count} failed'
            )
        )
