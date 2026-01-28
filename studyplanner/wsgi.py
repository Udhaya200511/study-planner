"""
WSGI config for studyplanner project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os
import atexit

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'studyplanner.settings')

application = get_wsgi_application()

# Start the APScheduler on app startup
try:
    from studyplanner.scheduler import start_scheduler, stop_scheduler
    start_scheduler()
    atexit.register(stop_scheduler)
except Exception as e:
    print(f'Warning: Could not start scheduler: {e}')

