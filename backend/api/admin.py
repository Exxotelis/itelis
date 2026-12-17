from django.contrib import admin

from api.models import QuizResult


@admin.register(QuizResult)
class QuizResultAdmin(admin.ModelAdmin):
    list_display = ("user", "quiz", "mode", "correct", "total", "xp", "created_at")
    list_filter = ("quiz", "mode")
    search_fields = ("user__username",)
