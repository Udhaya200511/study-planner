from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from django.utils import timezone

from .models import StudyPlan, Subject, Feedback


# -------------------------
# SIGNUP FORM
# -------------------------
class SignupForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    username = forms.CharField(
        required=False,
        help_text="Optional: leave blank to use email as username"
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'password']

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        email = self.cleaned_data.get('email')

        if username:
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError("This username is already taken.")
        else:
            if email and User.objects.filter(username=email).exists():
                raise forms.ValidationError("An account with this email already exists.")
        return username

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['username'] or self.cleaned_data['email']
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


# -------------------------
# LOGIN FORM
# -------------------------
class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Email")


# -------------------------
# STUDY PLAN FORM (REFACTORED)
# -------------------------
class StudyPlanForm(forms.ModelForm):
    """
    Simple form to accept:
    - Start date and time
    - Number of days
    
    Subjects are added dynamically via JavaScript
    """
    
    start_datetime = forms.DateTimeField(
        widget=forms.DateTimeInput(
            attrs={
                'type': 'datetime-local',
                'class': 'form-control',
                'required': 'required'
            }
        ),
        label="Study Start Date & Time",
        help_text="When should your study plan start?"
    )

    days = forms.IntegerField(
        min_value=1,
        max_value=365,
        widget=forms.NumberInput(
            attrs={
                'class': 'form-control',
                'required': 'required'
            }
        ),
        label="Number of Days",
        help_text="How many days is your study plan?"
    )

    class Meta:
        model = StudyPlan
        fields = ['start_datetime', 'days']

    def clean_start_datetime(self):
        start_datetime = self.cleaned_data['start_datetime']
        if start_datetime <= timezone.now():
            raise forms.ValidationError(
                "Start date & time must be in the future."
            )
        return start_datetime



# -------------------------
# FEEDBACK FORM
# -------------------------
class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['name', 'email', 'message']
