from django.urls import path

from . import views

app_name = "automation"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("requests/", views.request_list, name="request_list"),
    path("requests/new/", views.request_create, name="request_create"),
    path("requests/<int:pk>/", views.request_detail, name="request_detail"),
    path("requests/<int:pk>/retriage/", views.request_retriage, name="request_retriage"),
    path("report/", views.weekly_report, name="weekly_report"),
]
