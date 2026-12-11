from django.urls import path
from outcomes import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("batch/<int:batch_id>/", views.batch_detail, name="batch_detail"),
    path("batch/<int:batch_id>/student/<int:student_id>/decision/", views.save_decision, name="save_decision"),
    path("batch/<int:batch_id>/finalize/", views.finalize_batch, name="finalize_batch"),
    path("batch/<int:batch_id>/export/<str:kind>/", views.download_export, name="download_export"),
]
