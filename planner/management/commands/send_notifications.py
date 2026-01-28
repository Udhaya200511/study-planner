from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q
from planner.models import NotificationPreference, StudyPlan, Notification
from planner.views import send_notification_email
from datetime import date, time, datetime, timedelta


class Command(BaseCommand):
    help = 'Send scheduled notifications to users'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be sent without actually sending',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        now = timezone.now()
        today = now.date()
        current_time = now.time()

        self.stdout.write(f'Sending notifications at {now}')

        # Send daily reminders
        self.send_daily_reminders(dry_run, today, current_time)

        # Send study time notifications
        self.send_study_reminders(dry_run, today, current_time)

        # Check for completed plans
        self.check_completed_plans(dry_run, today)

        if dry_run:
            self.stdout.write(self.style.SUCCESS('Dry run completed'))
        else:
            self.stdout.write(self.style.SUCCESS('Notifications sent'))

    def send_daily_reminders(self, dry_run, today, current_time):
        """Send daily reminders to users who have them enabled"""
        # Find users who want daily reminders at current time
        preferences = NotificationPreference.objects.filter(
            daily_reminder=True,
            reminder_time__hour=current_time.hour,
            reminder_time__minute=current_time.minute
        ).select_related('user')

        for pref in preferences:
            user = pref.user

            # Check if user has active plans
            active_plans = StudyPlan.objects.filter(
                user=user,
                start_date__lte=today
            ).exclude(
                # Exclude plans that have ended
                start_date__lt=today - timedelta(days=1)  # Adjust based on plan.days
            )

            if active_plans.exists():
                plan = active_plans.first()  # Get the most recent plan
                days_into_plan = (today - plan.start_date).days + 1

                if days_into_plan <= plan.days:
                    notification = Notification.objects.create(
                        user=user,
                        notification_type='daily_reminder',
                        subject=f'Daily Study Reminder - Day {days_into_plan}',
                        message=f"It's time for your daily study session!\n\nToday is Day {days_into_plan} of your {plan.days}-day study plan.\nYou have {plan.total_minutes_per_day} minutes of study time scheduled.\n\nKeep up the great work!",
                        plan=plan
                    )

                    if not dry_run and pref.email_notifications:
                        send_notification_email(notification)
                        notification.is_shown = True
                        notification.save()

                    self.stdout.write(f'Sent daily reminder to {user.username}')

    def send_study_reminders(self, dry_run, today, current_time):
        """Send study time notifications for specific subjects"""
        # This is a simplified version - in a real app, you'd have scheduled study times
        # For now, we'll send reminders at common study times
        study_times = [time(9, 0), time(14, 0), time(19, 0)]  # 9 AM, 2 PM, 7 PM

        if current_time.replace(second=0, microsecond=0) in study_times:
            preferences = NotificationPreference.objects.filter(
                study_reminders=True
            ).select_related('user')

            for pref in preferences:
                user = pref.user

                # Check if user has active plans
                active_plans = StudyPlan.objects.filter(
                    user=user,
                    start_date__lte=today
                )

                if active_plans.exists():
                    plan = active_plans.first()
                    days_into_plan = (today - plan.start_date).days + 1

                    if days_into_plan <= plan.days:
                        notification = Notification.objects.create(
                            user=user,
                            notification_type='study_time',
                            subject=f'Study Time! - Day {days_into_plan}',
                            message=f"It's time to study!\n\nDay {days_into_plan} of your study plan.\nScheduled study time: {plan.total_minutes_per_day} minutes.\n\nRemember to take breaks and stay hydrated!",
                            plan=plan
                        )

                        if not dry_run and pref.email_notifications:
                            send_notification_email(notification)
                            notification.is_shown = True
                            notification.save()

                        self.stdout.write(f'Sent study reminder to {user.username}')

    def check_completed_plans(self, dry_run, today):
        """Check for completed plans and send completion notifications"""
        # Find plans that ended yesterday
        yesterday = today - timedelta(days=1)
        completed_plans = StudyPlan.objects.filter(
            start_date__lte=yesterday
        ).exclude(
            # Plans that should have ended
            start_date__lt=yesterday - timedelta(days=1)
        )

        for plan in completed_plans:
            days_since_start = (today - plan.start_date).days
            if days_since_start >= plan.days:
                # Check if we already sent a completion notification
                existing_notification = Notification.objects.filter(
                    user=plan.user,
                    plan=plan,
                    notification_type='plan_completed'
                ).exists()

                if not existing_notification:
                    notification = Notification.objects.create(
                        user=plan.user,
                        notification_type='plan_completed',
                        subject='Congratulations! Study Plan Completed',
                        message=f"Congratulations! You have successfully completed your {plan.days}-day study plan.\n\nTotal study time: {plan.days * plan.total_minutes_per_day} minutes\n\nGreat job! Ready to create a new plan?",
                        plan=plan
                    )

                    try:
                        pref = NotificationPreference.objects.get(user=plan.user)
                        if not dry_run and pref.email_notifications:
                            send_notification_email(notification)
                            notification.is_shown = True
                            notification.save()
                    except NotificationPreference.DoesNotExist:
                        if not dry_run:
                            send_notification_email(notification)
                            notification.is_shown = True
                            notification.save()

                    self.stdout.write(f'Sent completion notification to {plan.user.username}')