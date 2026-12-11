from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path

from league import staff, views

urlpatterns = [
    path("", views.home, name="home"),
    path("division/", views.division_home, name="division_home"),
    path("division/player/", views.choose_player, name="choose_player"),
    path("division/games/<int:pk>/score/", views.player_score, name="player_score"),
    path("admin/", admin.site.urls),
    path("login/", auth.LoginView.as_view(template_name="league/login.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("desk/", staff.leagues, name="leagues"),
    path("desk/new/", staff.create, name="create"),
    path("desk/leagues/<int:pk>/<slug:step>/", staff.wizard, name="wizard"),
    path("desk/divisions/<int:pk>/", staff.division, name="manage"),
    path("desk/divisions/<int:pk>/players/", staff.add_players, name="add_players"),
    path("desk/divisions/<int:pk>/codes/<slug:role>/", staff.new_code, name="new_code"),
    path("desk/divisions/<int:pk>/regenerate/", staff.future, name="future"),
    path("desk/divisions/<int:pk>/games/<int:game_id>/", staff.edit_score, name="edit_score"),
    path("desk/admins/", staff.admins, name="admins"),
    path("desk/admins/<int:pk>/remove/", staff.remove_admin, name="remove_admin"),
]
