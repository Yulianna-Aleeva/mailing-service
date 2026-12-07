import secrets
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.views import (
    LoginView, LogoutView, PasswordResetCompleteView, PasswordResetConfirmView,
    PasswordResetDoneView, PasswordResetView,
)
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, View

from .forms import (
    CustomPasswordResetForm, CustomSetPasswordForm, UserLoginForm,
    UserProfileForm, UserRegisterForm,
)
from .models import CustomUser


class RegisterView(CreateView):
    model = CustomUser
    form_class = UserRegisterForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:login')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_active = False
        token = secrets.token_hex(16)
        user.token = token
        user.save()
        self.object = user

        host = self.request.get_host()
        url = f'http://{host}{reverse("users:email_confirm", args=[token])}'
        send_mail(
            subject='Подтверждение регистрации в сервисе рассылок «Депеша»',
            message=f'Здравствуйте!\nДля подтверждения email перейдите по ссылке: {url}',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        messages.info(self.request, 'Письмо с подтверждением отправлено на ваш email.')
        return redirect(self.get_success_url())


def email_verification(request, token):
    user = get_object_or_404(CustomUser, token=token)
    user.is_active = True
    user.token = None
    user.save(update_fields=['is_active', 'token'])
    messages.success(request, 'Email успешно подтверждён! Теперь вы можете войти.')
    return redirect('users:login')


class CustomLoginView(LoginView):
    form_class = UserLoginForm
    template_name = 'users/login.html'


class CustomLogoutView(LogoutView):
    pass


class ProfileView(LoginRequiredMixin, UpdateView):
    model = CustomUser
    form_class = UserProfileForm
    template_name = 'users/profile.html'
    success_url = reverse_lazy('users:profile')

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Профиль обновлён.')
        return super().form_valid(form)


# === ВОССТАНОВЛЕНИЕ ПАРОЛЯ ===

class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = 'users/password_reset_form.html'
    email_template_name = 'users/password_reset_email.html'
    success_url = reverse_lazy('users:password_reset_done')


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'users/password_reset_done.html'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    form_class = CustomSetPasswordForm
    template_name = 'users/password_reset_confirm.html'
    success_url = reverse_lazy('users:password_reset_complete')


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'users/password_reset_complete.html'


# === УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ ДЛЯ МЕНЕДЖЕРА ===

class UserListView(PermissionRequiredMixin, ListView):
    model = CustomUser
    template_name = 'users/user_list.html'
    context_object_name = 'users_list'
    permission_required = 'users.can_view_all_users'

    def get_queryset(self):
        return CustomUser.objects.filter(is_superuser=False).order_by('id')


class UserToggleActiveView(PermissionRequiredMixin, View):
    permission_required = 'users.can_block_user'

    def post(self, request, pk):
        user = get_object_or_404(CustomUser, pk=pk, is_superuser=False)
        if user == request.user:
            messages.error(request, 'Нельзя заблокировать собственный аккаунт.')
            return redirect('users:user_list')
        user.is_active = not user.is_active
        user.save(update_fields=['is_active'])
        status_text = 'разблокирован' if user.is_active else 'заблокирован'
        messages.info(request, f'Пользователь {user.email} {status_text}.')
        return redirect('users:user_list')
