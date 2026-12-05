from django.urls import path
from .views import (
    CustomLoginView, CustomLogoutView, CustomPasswordResetCompleteView,
    CustomPasswordResetConfirmView, CustomPasswordResetDoneView,
    CustomPasswordResetView, ProfileView, RegisterView, UserListView,
    UserToggleActiveView, email_verification,
)

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('email-confirm/<str:token>/', email_verification, name='email_confirm'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', CustomLogoutView.as_view(), name='logout'),
    path('profile/', ProfileView.as_view(), name='profile'),

    path('password-reset/', CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', CustomPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', CustomPasswordResetCompleteView.as_view(), name='password_reset_complete'),

    path('list/', UserListView.as_view(), name='user_list'),
    path('<int:pk>/toggle-active/', UserToggleActiveView.as_view(), name='user_toggle_active'),
]
