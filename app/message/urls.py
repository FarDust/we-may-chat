from django.urls import re_path

from .views import get_data

urlpatterns = [
    re_path(r'^getData/', get_data, name='data-source'),
]
