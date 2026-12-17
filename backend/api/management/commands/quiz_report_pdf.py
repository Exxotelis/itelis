from collections import OrderedDict
from xml.sax.saxutils import escape

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from api.models import QuizResult

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
NAVY, TEAL, OK, BAD, SOFT = "#153d59", "#087f82", "#12a36b", "#e0484f", "#eef5fa"
RANKS = [
    (15, "Windows Master", "Άψογο! Δεν σου ξέφυγε τίποτα."),
    (13, "Windows Pro", "Εξαιρετική γνώση, σχεδόν τέλειο."),
    (10, "Power User", "Πολύ καλά! Μερικές λεπτομέρειες ακόμη."),
    (6, "Explorer", "Καλή βάση. Ξαναδές τα σημεία που έχασες."),
    (0, "Starter", "Ωραία αρχή! Ξαναδιάβασε το μάθημα και ξαναδοκίμασε."),
]


def _rank(correct, total):
    scaled = round(correct / total * 15) if total else 0
    return next(r for r in RANKS if scaled >= r[0])


class Command(BaseCommand):
    help = "Generate a Greek PDF report for the latest full quiz attempt of a user."

    def add_arguments(self, parser):
        parser.add_argument("--user", required=True)
        parser.add_argument("--out", required=True)
        parser.add_argument("--name", help="Display name (defaults to the username)")

    def handle(self, *args, user, out, name=None, **opts):
        User = get_user_model()
        try:
            account = User.objects.get(username=user)
        except User.DoesNotExist:
            raise CommandError(f"Unknown user {user}")
        result = QuizResult.objects.filter(user=account, mode="full").first()
        if not result:
            raise CommandError(f"{user} has no saved quiz attempt yet")
        self.build(result, name or account.get_full_name() or account.username, out)
        self.stdout.write(f"{result.correct}/{result.total} -> {out}")

    def build(self, r, name, out):
        pdfmetrics.registerFont(TTFont("DV", FONT_DIR + "DejaVuSans.ttf"))
        pdfmetrics.registerFont(TTFont("DV-B", FONT_DIR + "DejaVuSans-Bold.ttf"))
        pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B")

        def st(n, **kw):
            base = dict(fontName="DV", fontSize=10, leading=14, textColor=colors.HexColor(NAVY))
            base.update(kw)
            return ParagraphStyle(n, **base)

        body, small = st("b"), st("s", fontSize=8.5, leading=12, textColor=colors.HexColor("#5b7186"))
        h2 = st("h2", fontName="DV-B", fontSize=13, leading=17, spaceBefore=14, spaceAfter=6, textColor=colors.HexColor(TEAL))
        cell = st("c", fontSize=9, leading=12)
        rank_name, rank_msg = _rank(r.correct, r.total)[1:]
        pct = round(r.correct / r.total * 100)
        wrong = [a for a in r.answers if not a["ok"]]
        date = timezone.localtime(r.created_at).strftime("%d/%m/%Y")
        minutes, seconds = divmod(r.duration_seconds, 60)

        def footer(canvas, doc):
            canvas.saveState()
            canvas.setFont("DV", 8)
            canvas.setFillColor(colors.HexColor("#5b7186"))
            canvas.drawString(20 * mm, 10 * mm, "Digital Skills Academy · Lesson 02 · Windows Mastery & Productivity")
            canvas.drawRightString(190 * mm, 10 * mm, f"Σελίδα {doc.page}")
            canvas.restoreState()

        doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
                                title="Αναφορά βαθμολόγησης · Windows Mastery Quiz", author="Digital Skills Academy")
        story = []

        head = Table([[Paragraph("Αναφορά βαθμολόγησης", st("t", fontName="DV-B", fontSize=20, leading=25, textColor=colors.white)),
                       ],
                      [Paragraph(f"Windows Mastery Quiz · Μάθημα 02 &nbsp;|&nbsp; {escape(name)} &nbsp;|&nbsp; {date}",
                                 st("t2", fontSize=10, textColor=colors.HexColor("#d5f3f3")))]],
                     colWidths=[170 * mm])
        head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(NAVY)), ("LEFTPADDING", (0, 0), (-1, -1), 14),
                                  ("TOPPADDING", (0, 0), (-1, 0), 14), ("BOTTOMPADDING", (0, -1), (-1, -1), 14)]))
        story += [head, Spacer(1, 10)]

        big = st("big", fontName="DV-B", fontSize=34, leading=40, alignment=TA_CENTER, textColor=colors.HexColor(TEAL))
        lab = st("lab", fontSize=8.5, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#5b7186"))
        stats = Table([[Paragraph(f"{r.correct}/{r.total}", big), Paragraph(f"{pct}%", big), Paragraph(f"{r.xp}", big),
                        Paragraph(f"{r.max_streak}", big)],
                       [Paragraph("Σωστές απαντήσεις", lab), Paragraph("Ποσοστό επιτυχίας", lab), Paragraph("Πόντοι XP", lab),
                        Paragraph("Μεγαλύτερο σερί", lab)]], colWidths=[42.5 * mm] * 4)
        stats.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(SOFT)), ("BOX", (0, 0), (-1, -1), .5, colors.HexColor("#d9e4ee")),
                                   ("INNERGRID", (0, 0), (-1, -1), .5, colors.HexColor("#d9e4ee")), ("TOPPADDING", (0, 0), (-1, 0), 10),
                                   ("BOTTOMPADDING", (0, -1), (-1, -1), 9)]))
        story += [stats, Spacer(1, 10)]
        story.append(Paragraph(f"Τίτλος: <b>{rank_name}</b> — {rank_msg}", st("rk", fontSize=12, leading=17)))
        story.append(Paragraph(f"Χρόνος ολοκλήρωσης: {minutes}′ {seconds:02d}″", small))

        topics = OrderedDict()
        for a in r.answers:
            t = topics.setdefault(a["topic"] or "Γενικά", [0, 0])
            t[1] += 1
            t[0] += a["ok"]
        story.append(Paragraph("Αποτέλεσμα ανά θεματική", h2))
        rows = [[Paragraph("<b>Θεματική</b>", cell), Paragraph("<b>Σωστές</b>", cell), Paragraph("<b>Επίπεδο</b>", cell)]]
        for t, (c, n) in topics.items():
            bar = "█" * round(c / n * 10) + "░" * (10 - round(c / n * 10))
            col = OK if c == n else BAD if c == 0 else "#c98300"
            rows.append([Paragraph(escape(t), cell), Paragraph(f"{c}/{n}", cell), Paragraph(f'<font color="{col}">{bar}</font>', cell)])
        tt = Table(rows, colWidths=[85 * mm, 25 * mm, 60 * mm], repeatRows=1)
        tt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(SOFT)), ("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#d9e4ee")),
                                ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(tt)

        story.append(Paragraph("Οι απαντήσεις σου μία προς μία", h2))
        rows = [[Paragraph("<b>#</b>", cell), Paragraph("<b>Ερώτηση</b>", cell), Paragraph("<b>Η απάντησή σου</b>", cell), Paragraph("<b>Αποτέλεσμα</b>", cell)]]
        for i, a in enumerate(r.answers, 1):
            res = f'<font color="{OK}"><b>Σωστό</b></font>' if a["ok"] else f'<font color="{BAD}"><b>Λάθος</b></font><br/>Σωστή: {escape(a["correct"])}'
            rows.append([Paragraph(str(i), cell), Paragraph(escape(a["q"]), cell), Paragraph(escape(a["picked"]), cell), Paragraph(res, cell)])
        at = Table(rows, colWidths=[10 * mm, 65 * mm, 42 * mm, 53 * mm], repeatRows=1)
        at.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(SOFT)), ("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#d9e4ee")),
                                ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        story.append(at)

        story.append(Paragraph("Τι να προσέξεις" if wrong else "Συγχαρητήρια!", h2))
        if wrong:
            story.append(Paragraph("Εδώ είναι τα σημεία όπου έκανες λάθος, μαζί με την εξήγηση:", body))
            for a in wrong:
                box = Table([[Paragraph(f"<b>{escape(a['q'])}</b><br/>"
                                        f"Απάντησες: <font color='{BAD}'>{escape(a['picked'])}</font> · "
                                        f"Σωστή: <font color='{OK}'><b>{escape(a['correct'])}</b></font><br/>"
                                        f"{escape(a['explanation'])}", cell)]], colWidths=[170 * mm])
                box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#f4b5ba")), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff7f7")),
                                         ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
                story += [Spacer(1, 5), KeepTogether(box)]
            weak = [t for t, (c, n) in topics.items() if c < n]
            story.append(Paragraph("Προτεινόμενα επόμενα βήματα", h2))
            story.append(Paragraph("• Ξαναδές στο μάθημα τις ενότητες: <b>" + escape(", ".join(weak)) + "</b>.<br/>"
                                   "• Στο quiz πάτησε «Ξανά μόνο τα λάθη» μέχρι να τα απαντάς όλα σωστά.<br/>"
                                   "• Δοκίμασε τις συντομεύσεις στον υπολογιστή σου, όχι μόνο στην προσομοίωση. Η εξάσκηση είναι ο γρηγορότερος τρόπος να τις θυμάσαι.", body))
        else:
            story.append(Paragraph("Απάντησες σωστά σε όλες τις ερωτήσεις. Συνέχισε με την εργασία του μαθήματος και δοκίμασε τις συντομεύσεις στην καθημερινή σου δουλειά.", body))
        doc.build(story, onFirstPage=footer, onLaterPages=footer)
