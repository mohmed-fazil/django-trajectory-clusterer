from django.urls import path
from . import views

urlpatterns = [
    # This is our main upload page
    path('upload/', views.upload_file, name='upload'),

    # This is the success page it redirects to
    path('success/<int:file_id>/', views.upload_success, name='upload-success'),
    path('results/<int:file_id>/', views.show_results, name='show-results'),
]