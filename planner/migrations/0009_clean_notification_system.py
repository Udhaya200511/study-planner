# Generated migration for new notification system

from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0008_rename_email_sent_notification_is_shown_and_more'),
    ]

    operations = [
        # Add email field to StudyPlan
        migrations.AddField(
            model_name='studyplan',
            name='email',
            field=models.EmailField(blank=True, null=True, max_length=254),
        ),
        
        # Add scheduled_notifications field to StudyPlan
        migrations.AddField(
            model_name='studyplan',
            name='scheduled_notifications',
            field=models.JSONField(blank=True, default=dict, null=True),
        ),
        
        # Add updated_at field to StudyPlan
        migrations.AddField(
            model_name='studyplan',
            name='updated_at',
            field=models.DateTimeField(auto_now=True),
        ),
        
        # Create new ScheduledNotification model
        migrations.CreateModel(
            name='ScheduledNotification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('day_number', models.PositiveIntegerField()),
                ('scheduled_time', models.DateTimeField()),
                ('duration_minutes', models.PositiveIntegerField()),
                ('email_sent', models.BooleanField(default=False)),
                ('browser_notified', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('last_notified_at', models.DateTimeField(blank=True, null=True)),
                ('plan', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='study_notifications', to='planner.studyplan')),
                ('subject', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='planner.subject')),
            ],
            options={
                'ordering': ['scheduled_time'],
            },
        ),
        
        # Add unique constraint on ScheduledNotification
        migrations.AddConstraint(
            model_name='schedulednotification',
            constraint=models.UniqueConstraint(fields=['plan', 'day_number', 'subject'], name='unique_plan_day_subject'),
        ),
        
        # Delete old notification-related models
        migrations.DeleteModel(
            name='Notification',
        ),
        
        migrations.DeleteModel(
            name='NotificationPreference',
        ),
    ]
