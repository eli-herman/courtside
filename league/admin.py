from django.contrib import admin

from .models import Division, DivisionCode, Game, League, Player, ScoreEdit, Session, Team

admin.site.register([League, Division, Session, Player, Team])


@admin.register(DivisionCode)
class CodeAdmin(admin.ModelAdmin):
    list_display = ("division", "role", "value")
    readonly_fields = list_display


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ("division", "session", "round", "wave", "court", "score_a", "score_b")
    readonly_fields = ("score_a", "score_b", "entered_at", "entered_by")


@admin.register(ScoreEdit)
class ScoreEditAdmin(admin.ModelAdmin):
    list_display = ("game", "who", "when", "old_a", "old_b", "new_a", "new_b")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
