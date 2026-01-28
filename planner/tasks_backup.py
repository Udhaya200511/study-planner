"""
Note: Old Celery-based tasks have been removed.
Email notifications are now handled via APScheduler.

See:
- studyplanner/scheduler.py - APScheduler setup
- planner/management/commands/send_session_emails.py - Email sending logic
- views.py - generate_schedule() function for session creation
"""
