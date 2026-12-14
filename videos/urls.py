from django.urls import path

from . import views

app_name = 'videos'

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.home, name='search'),
    path('categories/', views.categories, name='categories'),
    path('category/<slug:slug>/', views.category, name='category'),
    path('<slug:slug>/', views.detail, name='detail'),
]
