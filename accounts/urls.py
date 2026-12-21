from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("sign-in/", views.sign_in, name="sign_in"),
    path("sign-in/callback/", views.sign_in_callback, name="sign_in_callback"),
    path("sign-in/username/", views.choose_username, name="choose_username"),
    path("sign-in/cancel/", views.cancel_sign_in, name="cancel_sign_in"),
    path("sign-out/", views.sign_out, name="sign_out"),
]
