from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page, cache_control
from django.views.decorators.vary import vary_on_cookie
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView, View

from .forms import ClientForm, MailingForm, MessageForm
from .models import Client, Mailing, MailingAttempt, Message
from .services import send_mailing, get_cached_mailings


class OwnerQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.has_perm('mailings.can_view_all_mailings'):
            return qs
        return qs.filter(owner=user)


class OwnerOnlyMixin(LoginRequiredMixin):
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.owner != self.request.user and not self.request.user.is_superuser:
            raise PermissionDenied
        return obj


# === ГЛАВНАЯ И СТАТИСТИКА ===

@method_decorator(vary_on_cookie, name='dispatch')
@method_decorator(cache_page(60 * 5), name='dispatch')
@method_decorator(cache_control(private=True, max_age=300), name='dispatch')
class HomeView(TemplateView):
    template_name = 'mailings/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        user = self.request.user

        mailings = Mailing.objects.all()
        clients = Client.objects.all()
        attempts = MailingAttempt.objects.all()

        if user.is_authenticated and not (user.is_superuser or user.has_perm('mailings.can_view_all_mailings')):
            user_mailings = mailings.filter(owner=user)
            user_attempts = attempts.filter(mailing__owner=user)
            context['user_success_attempts'] = user_attempts.filter(status=MailingAttempt.SUCCESS).count()
            context['user_failed_attempts'] = user_attempts.filter(status=MailingAttempt.FAILED).count()
            context['user_mailings_count'] = user_mailings.count()

        context['total_mailings'] = mailings.count()
        context['active_mailings'] = mailings.filter(
            is_active=True,
            start_time__lte=now,
            end_time__gte=now,
        ).count()

        context['unique_clients'] = clients.values('email').distinct().count()
        return context


class MailingAttemptListView(OwnerQuerysetMixin, ListView):
    model = MailingAttempt
    template_name = 'mailings/attempt_list.html'
    context_object_name = 'attempts'

    def get_base_queryset(self):
        qs = MailingAttempt.objects.select_related('mailing', 'mailing__message').order_by('-attempt_time')
        user = self.request.user
        if user.is_superuser or user.has_perm('mailings.can_view_all_mailings'):
            return qs
        return qs.filter(mailing__owner=user)

    def get_queryset(self):
        qs = self.get_base_queryset()

        mailing_id = self.request.GET.get('mailing', '')
        if mailing_id.isdigit():
            qs = qs.filter(mailing_id=int(mailing_id))

        status = self.request.GET.get('status', '')
        if status:
            qs = qs.filter(status=status)

        sort = self.request.GET.get('sort', '-attempt_time')
        if sort == 'attempt_time':
            qs = qs.order_by('attempt_time')
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filtered_qs = self.get_queryset()
        success_count = filtered_qs.filter(status=MailingAttempt.SUCCESS).count()
        failed_count = filtered_qs.filter(status=MailingAttempt.FAILED).count()
        total_count = success_count + failed_count

        context['success_count'] = success_count
        context['failed_count'] = failed_count
        context['total_count'] = total_count
        context['success_percent'] = round((success_count / total_count) * 100) if total_count else 0
        context['failed_percent'] = round((failed_count / total_count) * 100) if total_count else 0

        user = self.request.user
        mailings_qs = Mailing.objects.select_related('message').all()
        if not (user.is_superuser or user.has_perm('mailings.can_view_all_mailings')):
            mailings_qs = mailings_qs.filter(owner=user)
        context['user_mailings'] = mailings_qs
        context['selected_mailing'] = self.request.GET.get('mailing', '')
        context['selected_status'] = self.request.GET.get('status', '')
        context['selected_sort'] = self.request.GET.get('sort', '-attempt_time')
        return context


# === ПОЛУЧАТЕЛИ (КЛИЕНТЫ) ===

class ClientListView(OwnerQuerysetMixin, ListView):
    model = Client
    template_name = 'mailings/client_list.html'
    context_object_name = 'clients'


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailings/client_form.html'
    success_url = reverse_lazy('mailings:client_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ClientUpdateView(OwnerOnlyMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'mailings/client_form.html'
    success_url = reverse_lazy('mailings:client_list')


class ClientDeleteView(OwnerOnlyMixin, DeleteView):
    model = Client
    template_name = 'mailings/confirm_delete.html'
    success_url = reverse_lazy('mailings:client_list')


# === СООБЩЕНИЯ ===

class MessageListView(OwnerQuerysetMixin, ListView):
    model = Message
    template_name = 'mailings/message_list.html'
    context_object_name = 'messages_list'


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailings/message_form.html'
    success_url = reverse_lazy('mailings:message_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(OwnerOnlyMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = 'mailings/message_form.html'
    success_url = reverse_lazy('mailings:message_list')


class MessageDeleteView(OwnerOnlyMixin, DeleteView):
    model = Message
    template_name = 'mailings/confirm_delete.html'
    success_url = reverse_lazy('mailings:message_list')


# === РАССЫЛКИ ===

class MailingListView(OwnerQuerysetMixin, ListView):
    model = Mailing
    template_name = 'mailings/mailing_list.html'
    context_object_name = 'mailings'

    def get_queryset(self):
        all_mailings = get_cached_mailings()
        for mailing in all_mailings:
            mailing.update_status()
        user = self.request.user
        if user.is_superuser or user.has_perm('mailings.can_view_all_mailings'):
            qs = list(all_mailings)
        else:
            qs = [m for m in all_mailings if m.owner_id == user.id]

        # Поиск по теме сообщения
        q = self.request.GET.get('q', '').strip().lower()
        if q:
            qs = [m for m in qs if q in m.message.subject.lower()]

        # Фильтр по статусу
        status = self.request.GET.get('status', '')
        if status == 'disabled':
            qs = [m for m in qs if not m.is_active]
        elif status:
            qs = [m for m in qs if m.is_active and m.status == status]

        # Сортировка
        sort = self.request.GET.get('sort', '-start_time')
        if sort == 'start_time':
            qs.sort(key=lambda m: m.start_time)
        elif sort == 'status':
            qs.sort(key=lambda m: m.status)
        else:
            qs.sort(key=lambda m: m.start_time, reverse=True)

        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        context['selected_status'] = self.request.GET.get('status', '')
        context['selected_sort'] = self.request.GET.get('sort', '-start_time')
        return context


class MailingDetailView(OwnerQuerysetMixin, DetailView):
    model = Mailing
    template_name = 'mailings/mailing_detail.html'
    context_object_name = 'mailing'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailings/mailing_form.html'
    success_url = reverse_lazy('mailings:mailing_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        self.object.update_status()
        return response


class MailingUpdateView(OwnerOnlyMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = 'mailings/mailing_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse('mailings:mailing_detail', args=[self.object.pk])

    def form_valid(self, form):
        response = super().form_valid(form)
        self.object.update_status()
        return response


class MailingDeleteView(OwnerOnlyMixin, DeleteView):
    model = Mailing
    template_name = 'mailings/confirm_delete.html'
    success_url = reverse_lazy('mailings:mailing_list')


class MailingSendView(LoginRequiredMixin, View):
    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)
        if mailing.owner != request.user and not request.user.is_superuser:
            raise PermissionDenied
        success, text = send_mailing(mailing)
        if success:
            messages.success(request, text)
        else:
            messages.error(request, text)
        return redirect('mailings:mailing_detail', pk=mailing.pk)


class MailingToggleActiveView(LoginRequiredMixin, View):
    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)
        if not (request.user.is_superuser or request.user.has_perm('mailings.can_disable_mailing')):
            raise PermissionDenied
        mailing.is_active = not mailing.is_active
        mailing.save(update_fields=['is_active'])
        status_text = 'включена' if mailing.is_active else 'отключена'
        messages.info(request, f'Рассылка #{mailing.pk} {status_text}.')
        return redirect(request.META.get('HTTP_REFERER', 'mailings:mailing_list'))
