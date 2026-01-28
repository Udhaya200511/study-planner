"""
URL configuration for studyplanner project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from planner import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('planner/', views.plan_create, name='planner'),
    path('plans/', views.plan_list, name='plans'),
    path('plan/<int:pk>/', views.plan_detail, name='plan_detail'),
    path('plans/<int:pk>/delete/', views.plan_delete, name='plan_delete'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    
    # API endpoints
    path('api/sessions/<int:plan_id>/', views.api_get_sessions, name='api_get_sessions'),
    path('api/upcoming-reminders/', views.api_upcoming_reminders, name='api_upcoming_reminders'),
]
