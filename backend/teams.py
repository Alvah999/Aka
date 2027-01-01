"""Ordered, bounded handoffs. A brief can choose a team, never a tool."""
import re

ORDER = "Тэмүүлэн Золбоо Билгүүн Тэнүүн Сондор Нандин Солонго Уянга Хулан Тэнгис Эрмүүн Сүлд".split()
TEAMS = {
    "brand": ("Брэнд", ORDER),
    "product": ("Веб ба апп", "Тэмүүлэн Ухаан Тулга Сондор Солонго Тэнгис Бат Сүлд".split()),
    "campaign": ("Кампанит ажил", "Тэмүүлэн Мэргэн Хүсэл Сондор Уянга Хулан Марал Алтан Энхжин Эрмүүн Сүлд".split()),
    "film": ("Видео", "Тэмүүлэн Сондор Мишээл Саруул Огторгуй Анир Дөлгөөн Сүлд".split()),
    "identity": ("Нэр ба савлагаа", "Тэмүүлэн Төгөлдөр Оюун Сондор Нандин Уран Эгшиг Сүлд".split()),
    "business": ("Бизнес санал", "Тэмүүлэн Золбоо Анударь Түшиг Арвижих Шударга Сүлд".split()),
}
RULES = {
    "film": r"видео|бичлэг|\bкино(?!а\b)|\b(video|film|reels?|animation)\b",
    "identity": r"савлагаа|сав баглаа|нэршил|\b(packaging|naming)\b",
    "product": r"\bапп(?!арат)|\bвеб|\bсайт(?!ар)|программ|\b(app|software|ui|ux|website|web|dashboard)\b",
    "campaign": r"кампанит|маркетинг|сошиал|\b(social|marketing|campaign|seo)\b",
    "business": r"борлуулалт|\bгэрээ(?![ср])|төсөв|\b(sales|contract|budget|proposal)\b",
}

def route(brief, team):
    if team == "auto":
        return next((key for key, pattern in RULES.items() if re.search(pattern, brief, re.I)), "brand")
    return team

def team_for(c, mid):
    row = c.execute("SELECT team FROM mission_teams WHERE mission=?", (mid,)).fetchone()
    return row[0] if row else "brand"

def handoff(brief, prior):
    # Reserve room for the original request and each specialist's contribution.
    size = 17000 // max(1, len(prior))
    return brief + "\n\n" + "\n".join(a["agent"] + ": " + a["content"][:size] for a in prior)
