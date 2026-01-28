from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError
from django.utils import timezone
from django.http import JsonResponse
from datetime import datetime, timedelta
import json
from .forms import SignupForm, LoginForm, StudyPlanForm, FeedbackForm
from .models import StudyPlan, Subject, ScheduledSession, Feedback


# ============ AUTH VIEWS ============

def home(request):
    if request.user.is_authenticated:
        plans = request.user.plans.order_by('-created_at')[:6]
        return render(request, 'home.html', {'plans': plans})
    return render(request, 'home.html', {'plans': []})


def signup_view(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                login(request, user)
                messages.success(request, 'Account created successfully!')
                return redirect('home')
            except IntegrityError:
                messages.error(request, 'An account with this email already exists.')
                return render(request, 'auth/signup.html', {'form': form})
    else:
        form = SignupForm()
    return render(request, 'auth/signup.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username_or_email = form.cleaned_data['username']
            password = form.cleaned_data['password']
            # Try to authenticate with username first
            user = authenticate(username=username_or_email, password=password)
            if not user:
                # If not found, try with email
                try:
                    from django.contrib.auth.models import User
                    user_obj = User.objects.get(email=username_or_email)
                    user = authenticate(username=user_obj.username, password=password)
                except User.DoesNotExist:
                    user = None
            if user:
                login(request, user)
                return redirect('home')
            messages.error(request, 'Invalid credentials.')
    else:
        form = LoginForm()
    return render(request, 'auth/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


# ============ PLAN VIEWS ============

@login_required
def plan_list(request):
    plans = request.user.plans.order_by('-created_at')
    return render(request, 'plans/list.html', {'plans': plans})


@login_required
def plan_detail(request, pk):
    plan = get_object_or_404(StudyPlan, pk=pk, user=request.user)
    subjects = plan.subjects.all()
    sessions = plan.sessions.all()

    return render(request, 'plans/detail.html', {
        'plan': plan,
        'subjects': subjects,
        'sessions': sessions,
    })


@login_required
def plan_delete(request, pk):
    plan = get_object_or_404(StudyPlan, pk=pk, user=request.user)
    if request.method == 'POST':
        plan.delete()
        messages.success(request, 'Study plan deleted successfully.')
        return redirect('home')
    return render(request, 'plans/delete.html', {'plan': plan})


@login_required
def plan_create(request):
    """
    Create a new study plan with dynamically added subjects
    
    Expects JSON data from AJAX:
    {
        "start_datetime": "2026-01-30T14:00",
        "days": 7,
        "subjects": [
            {"name": "Python", "minutes": 60},
            {"name": "Mathematics", "minutes": 45}
        ]
    }
    """
    if request.method == 'POST':
        # Handle AJAX JSON request
        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
                
                # Create StudyPlan
                plan = StudyPlan.objects.create(
                    user=request.user,
                    start_datetime=datetime.fromisoformat(data['start_datetime']),
                    days=int(data['days']),
                    email=request.user.email
                )
                
                # Create subjects and generate schedule
                subjects_data = data.get('subjects', [])
                if not subjects_data:
                    return JsonResponse({
                        'success': False,
                        'message': 'No subjects provided'
                    }, status=400)
                
                # Store subjects
                for idx, subj_data in enumerate(subjects_data):
                    Subject.objects.create(
                        plan=plan,
                        name=subj_data['name'],
                        duration_minutes=int(subj_data['minutes']),
                        order=idx
                    )
                
                # Generate schedule with breaks
                generate_schedule(plan)
                
                return JsonResponse({
                    'success': True,
                    'message': 'Study plan created successfully!',
                    'plan_id': plan.pk,
                    'redirect_url': f'/plan/{plan.pk}/'
                })
            
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'message': f'Error: {str(e)}'
                }, status=400)
        
        # Handle traditional form submission
        else:
            form = StudyPlanForm(request.POST)
            if form.is_valid():
                plan = form.save(commit=False)
                plan.user = request.user
                plan.email = request.user.email
                plan.save()
                messages.success(request, 'Study plan created successfully!')
                return redirect('plan_detail', pk=plan.pk)
    
    else:
        form = StudyPlanForm()
    
    return render(request, 'plans/create.html', {'form': form})


# ============ API ENDPOINTS ============

@login_required
def api_get_sessions(request, plan_id):
    """
    API endpoint to get all scheduled sessions (study + breaks)
    Used by JavaScript for browser notifications
    """
    plan = get_object_or_404(StudyPlan, pk=plan_id, user=request.user)
    sessions = plan.sessions.all().values(
        'id', 'session_type', 'day_number', 'session_start',
        'duration_minutes', 'subject__name'
    )
    
    return JsonResponse(list(sessions), safe=False)


# ============ INFO VIEWS ============

def about(request):
    return render(request, 'about.html')


def contact(request):
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            fb = form.save(commit=False)
            if request.user.is_authenticated:
                fb.user = request.user
            fb.save()
            messages.success(request, 'Thanks for your feedback!')
            return redirect('contact')
    else:
        form = FeedbackForm()
    return render(request, 'contact.html', {'form': form})


# ============ HELPER FUNCTIONS ============

def generate_schedule(plan):
    """
    Generate all study sessions + breaks for the plan
    
    Algorithm:
    1. Get all subjects in order
    2. For each day (1 to days):
        - Cycle through subjects
        - For each subject: create study session + 5-min break
    3. Calculate exact datetime for each session
    """
    subjects = plan.subjects.all().order_by('order')
    
    if not subjects.exists():
        return
    
    current_time = plan.start_datetime
    subject_index = 0
    
    for day in range(1, plan.days + 1):
        for subject in subjects:
            # Create study session
            session = ScheduledSession.objects.create(
                plan=plan,
                subject=subject,
                session_type=ScheduledSession.STUDY,
                day_number=day,
                session_start=current_time,
                duration_minutes=subject.duration_minutes
            )
            
            # Move time forward by study duration
            current_time += timedelta(minutes=subject.duration_minutes)
            
            # Create 5-minute break
            ScheduledSession.objects.create(
                plan=plan,
                subject=None,  # No subject for breaks
                session_type=ScheduledSession.BREAK,
                day_number=day,
                session_start=current_time,
                duration_minutes=5
            )
            
            # Move time forward by break duration
            current_time += timedelta(minutes=5)


@login_required
def api_upcoming_reminders(request):
    """
    API endpoint for browser notifications
    Returns all upcoming sessions in the next 24 hours that haven't been notified yet
    Used by base.html JavaScript to show browser notifications
    """
    now = timezone.now()
    tomorrow = now + timedelta(hours=24)
    
    # Get all user's sessions in the next 24 hours
    upcoming_sessions = ScheduledSession.objects.filter(
        plan__user=request.user,
        session_start__gte=now,
        session_start__lte=tomorrow
    ).select_related('subject', 'plan').values(
        'id',
        'subject__name',
        'session_type',
        'session_start',
        'duration_minutes',
        'day_number'
    ).order_by('session_start')
    
    # Convert to list and format timestamps
    reminders = []
    for session in upcoming_sessions:
        reminders.append({
            'id': session['id'],
            'subject_name': session['subject__name'] or 'Break',
            'session_type': session['session_type'],
            'session_start': session['session_start'].isoformat(),
            'duration_minutes': session['duration_minutes'],
            'day_number': session['day_number']
        })
    
    return JsonResponse({'reminders': reminders})

