from django.urls import path

from . import views

app_name = 'gallery'

urlpatterns = [
    path('', views.home, name='home'),
    path('category/<slug:slug>/', views.category, name='category'),
]
