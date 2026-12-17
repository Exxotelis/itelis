from django.conf import settings
from django.db import models


class QuizResult(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_results")
    quiz = models.CharField(max_length=60, default="lesson-02")
    mode = models.CharField(max_length=10, default="full")
    correct = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    xp = models.PositiveIntegerField(default=0)
    max_streak = models.PositiveSmallIntegerField(default=0)
    duration_seconds = models.PositiveIntegerField(default=0)
    answers = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} · {self.quiz} · {self.correct}/{self.total}"
