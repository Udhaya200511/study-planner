"""
APScheduler Integration for Study Planner

This module sets up background scheduler for sending email notifications.

Usage:
1. Add to your studyplanner/wsgi.py or studyplanner/asgi.py
2. Call start_scheduler() on app startup
"""

from apscheduler.schedulers.background import BackgroundScheduler
from django.core.management import call_command
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)
scheduler = None


def start_scheduler():
    """
    Start the APScheduler background scheduler
    Call this once during app startup
    """
    global scheduler
    
    if scheduler is not None and scheduler.running:
        return
    
    scheduler = BackgroundScheduler()
    
    # Add job to send emails every minute
    scheduler.add_job(
        func=send_scheduled_emails,
        trigger='interval',
        minutes=1,
        id='send_session_emails',
        name='Send scheduled session emails',
        replace_existing=True,
        max_instances=1
    )
    
    try:
        scheduler.start()
        logger.info('✓ APScheduler started successfully')
    except Exception as e:
        logger.error(f'✗ Failed to start APScheduler: {str(e)}')


def send_scheduled_emails():
    """
    Execute the send_session_emails management command
    """
    try:
        call_command('send_session_emails')
    except Exception as e:
        logger.error(f'Error in scheduled email task: {str(e)}')


def stop_scheduler():
    """
    Stop the scheduler gracefully
    """
    global scheduler
    if scheduler and scheduler.running:
        scheduler.shutdown()
        logger.info('✓ APScheduler stopped')
