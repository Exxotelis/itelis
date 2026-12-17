from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import TemplateView

from api.private_pages import digital_skills_lesson_02, digital_skills_lesson_03, digital_skills_quiz_02
from api.quiz_views import save_quiz_result

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    path("l2/", digital_skills_lesson_02, name="digital-skills-lesson-02"),
    path("l3/", digital_skills_lesson_03, name="digital-skills-lesson-03"),
    path("l2/quiz/result/", save_quiz_result, name="digital-skills-quiz-02-result"),
    path("l2/quiz/", digital_skills_quiz_02, name="digital-skills-quiz-02"),
    path("", TemplateView.as_view(template_name="index.html")),
    re_path(r"^(?!api/)(?!static/)(?!media/).*$", TemplateView.as_view(template_name="index.html")),
]
