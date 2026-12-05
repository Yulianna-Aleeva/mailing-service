from django.urls import path
from .views import (
    ClientCreateView, ClientDeleteView, ClientListView, ClientUpdateView,
    HomeView, MailingAttemptListView, MailingCreateView, MailingDeleteView,
    MailingDetailView, MailingListView, MailingSendView, MailingToggleActiveView,
    MailingUpdateView, MessageCreateView, MessageDeleteView, MessageListView,
    MessageUpdateView,
)

app_name = 'mailings'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('attempts/', MailingAttemptListView.as_view(), name='attempt_list'),

    path('clients/', ClientListView.as_view(), name='client_list'),
    path('clients/create/', ClientCreateView.as_view(), name='client_create'),
    path('clients/<int:pk>/update/', ClientUpdateView.as_view(), name='client_update'),
    path('clients/<int:pk>/delete/', ClientDeleteView.as_view(), name='client_delete'),

    path('messages/', MessageListView.as_view(), name='message_list'),
    path('messages/create/', MessageCreateView.as_view(), name='message_create'),
    path('messages/<int:pk>/update/', MessageUpdateView.as_view(), name='message_update'),
    path('messages/<int:pk>/delete/', MessageDeleteView.as_view(), name='message_delete'),

    path('mailings/', MailingListView.as_view(), name='mailing_list'),
    path('mailings/create/', MailingCreateView.as_view(), name='mailing_create'),
    path('mailings/<int:pk>/', MailingDetailView.as_view(), name='mailing_detail'),
    path('mailings/<int:pk>/update/', MailingUpdateView.as_view(), name='mailing_update'),
    path('mailings/<int:pk>/delete/', MailingDeleteView.as_view(), name='mailing_delete'),
    path('mailings/<int:pk>/send/', MailingSendView.as_view(), name='mailing_send'),
    path('mailings/<int:pk>/toggle-active/', MailingToggleActiveView.as_view(), name='mailing_toggle_active'),
]
