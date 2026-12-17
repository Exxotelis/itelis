"""
Unlisted, login-only static HTML pages.

Files live in BASE_DIR/private_pages/ (never served by nginx). Routes are not
linked from any template; any authenticated user can open them.

Instructor-only parts of a page are wrapped in /*T[*/ ... /*]T*/ markers and
the "teacher" fields of the lesson data are blanked; both are removed
server-side for every user who is not staff, so students never receive them.
"""
import re

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_safe

_TEACHER_BLOCK = re.compile(r"/\*T\[\*/.*?/\*\]T\*/", re.S)
_TEACHER_NOTE = re.compile(r'"teacher": "(?:[^"\\]|\\.)*"')
_TEACHER_ONLY_TEXT = (
    "Χρησιμοποίησε την καρτέλα Αξιολόγηση για καταγραφή βαθμών.",
    "Δες την καρτέλα Αξιολόγηση.",
)


def _student_html(html):
    html = _TEACHER_BLOCK.sub("", html)
    html = _TEACHER_NOTE.sub('"teacher": ""', html)
    for text in _TEACHER_ONLY_TEXT:
        html = html.replace(text, "")
    return html


def _page_view(filename, hide_teacher_content=False, csrf=False, staff_only=False):
    @require_safe
    @login_required
    def view(request):
        path = settings.BASE_DIR / "private_pages" / filename
        if not path.is_file() or (staff_only and not request.user.is_staff):
            raise Http404
        if hide_teacher_content and not request.user.is_staff:
            html = _student_html(path.read_text(encoding="utf-8"))
            response = HttpResponse(html, content_type="text/html; charset=utf-8")
        else:
            response = FileResponse(open(path, "rb"), content_type="text/html; charset=utf-8")
        response["Cache-Control"] = "private, no-store"
        response["X-Robots-Tag"] = "noindex, nofollow"
        return response

    return ensure_csrf_cookie(view) if csrf else view


digital_skills_lesson_02 = _page_view(
    "Digital_Skills_Lesson_02_Visual_Expanded.html", hide_teacher_content=True
)
digital_skills_quiz_02 = _page_view("Digital_Skills_Lesson_02_Quiz.html", csrf=True)
# Staff-only until the instructor-only parts of lesson 03 are wrapped in /*T[*/ markers.
digital_skills_lesson_03 = _page_view(
    "Digital_Skills_Lesson_03_Visual_Expanded.html", hide_teacher_content=True, staff_only=True
)
