from django.urls import path

from . import views

app_name = 'learning'

urlpatterns = [
    path('', views.home, name='home'),
    path('materials/', views.materials, name='materials'),
    path('articles/', views.articles, name='articles'),
    path('articles/search/', views.articles, name='search'),
    path('tutorials/', views.tutorials, name='tutorials'),
    path('programmes/', views.programmes, name='programmes'),
    path('programme/<slug:slug>/', views.programme_detail, name='programme_detail'),
    path('sessions/', views.sessions, name='sessions'),
    path('book/', views.book, name='book'),
    path('booking/<str:reference>/', views.booking_confirmation, name='booking_confirmation'),
    path('my-bookings/', views.booking_status, name='booking_status'),
    path('category/<slug:slug>/', views.category, name='category'),
    path('faq/', views.faq, name='faq'),
    path('article/<slug:slug>/', views.article_detail, name='article_detail'),
]
