import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from api.models import QuizResult

MAX_ANSWERS = 60


def _text(value, limit=400):
    return str(value or "")[:limit]


@require_POST
@login_required
def save_quiz_result(request):
    try:
        data = json.loads(request.body[:100_000])
        answers = [
            {
                "q": _text(a.get("q")),
                "topic": _text(a.get("topic"), 80),
                "picked": _text(a.get("picked"), 200),
                "correct": _text(a.get("correct"), 200),
                "ok": bool(a.get("ok")),
                "explanation": _text(a.get("explanation"), 600),
            }
            for a in data.get("answers", [])[:MAX_ANSWERS]
        ]
        total = len(answers)
        if not total:
            raise ValueError("no answers")
        result = QuizResult.objects.create(
            user=request.user,
            quiz="lesson-02",
            mode="retry" if data.get("mode") == "retry" else "full",
            correct=sum(a["ok"] for a in answers),
            total=total,
            xp=max(0, min(int(data.get("xp", 0)), 100_000)),
            max_streak=max(0, min(int(data.get("maxStreak", 0)), total)),
            duration_seconds=max(0, min(int(data.get("duration", 0)), 86_400)),
            answers=answers,
        )
    except (ValueError, TypeError, AttributeError, json.JSONDecodeError):
        return JsonResponse({"ok": False}, status=400)
    return JsonResponse({"ok": True, "id": result.pk})
