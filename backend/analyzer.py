import re
import time
import uuid
from difflib import SequenceMatcher
from logger import log_event

# Common Twitch emotes and chat noise
NOISE_WORDS = {
    "kekw", "lul", "lulw", "omegalul", "pog", "pogchamp", "pogu", "kappa",
    "monkas", "monkaw", "pepehands", "sadge", "ez", "gg", "wp", "f", "w", "l",
    "catjam", "pepega", "copium", "based", "rip", "ok", "ок", "да", "нет",
    "ахах", "ахаха", "ахахах", "ахахаха", "хаха", "хахах", "лол", "кек",
    "кекв", "имба", "жиза", "найс", "топ", "круто", "огонь", "жесть", "ля",
    "привет", "прив", "ку", "хай", "здарова", "здорово", "всем", "чат",
    "стример", "го", "погнали", "ждем", "ждём", "красава", "база", "кринж",
    "пон", "понял", "ясно", "ура", "норм", "класс", "вау", "офигеть", "шок",
    "согласен", "плюс", "плюсую", "реально", "факт", "верю", "не", "ага",
}

INTENT_PATTERNS = [
    r"\bсделай\b",
    r"\bможешь\s+(?:сделать|добавить|убрать|поправить|исправить|изменить)",
    r"\bдобавь\b",
    r"\bдобавить\b",
    r"\bсоздай\b",
    r"\bреализуй\b",
    r"\bпопробуй\b",
    r"\bпоправь\b",
    r"\bисправь\b",
    r"\bпофикси\b",
    r"\bубери\b",
    r"\bизмени\b",
    r"\bуменьши\b",
    r"\bувеличь\b",
    r"\bпусть\b",
    r"\bчтоб[ы]?\b",
    r"\bчто\s+бы\b",
    r"\bбыло\s+бы\b",
    r"\bа\s+что\s+если\b",
    r"\bидея\b",
    r"\bпромпт\b",
    r"\bхочу\b",
    r"\bможно\s+(?:сделать|добавить|чтоб|что\s+бы)",
    r"\bнужно\s+(?:сделать|добавить|поправить|исправить)",
    r"\bприкрути\b",
    r"\bзапили\b",
    r"\bвведи\b",
    r"\badd\b",
    r"\bmake\b",
    r"\bidea\b",
    r"\bprompt\b",
]

DOMAIN_STEMS = [
    "крипер", "зомби", "скелет", "эндер", "дракон", "меч", "кирк", "топор",
    "брон", "блок", "биом", "данж", "босс", "моб", "зел", "маги", "портал",
    "крафт", "торт", "лав", "динамит", "тнт", "tnt", "алмаз", "незерит",
    "жител", "деревн", "питом", "рюкзак", "бэкпак", "крюк", "гарпун", "крыл",
    "элитр", "ракет", "телепорт", "погод", "торнадо", "смерч", "метеорит",
    "машин", "пушк", "лазер", "оружи", "щит", "инвентар", "сундук", "ферм",
    "рыбалк", "шахт", "пещер", "факел", "свет", "фонар", "анимац", "квест",
    "магазин", "эффект", "чар", "зачар", "мод", "майн", "дерев", "вампир",
    "миникарт", "карт", "прыж", "магнит", "лут", "сортир", "орд", "волн",
    "апокалипс", "взрыв", "спавн", "прируч", "оседла", "летать", "полет",
    "полёт", "корабл", "лодк", "поезд", "гравитац", "время", "замедл",
    "голов", "кост", "ног", "рук", "модел", "текстур", "скорост", "быстр",
    "размер", "звук", "физик", "крут", "кртил", "поворот", "урон", "хп",
    "creeper", "zombie", "dragon", "sword", "boss", "mob", "biome", "portal",
]

FILLER_WORDS = {
    "сделай", "добавь", "добавить", "создай", "реализуй", "попробуй", "плиз",
    "пж", "пжпж", "пожалуйста", "было", "бы", "круто", "классно", "прикольно",
    "чтобы", "чтоб", "типа", "короче", "стример", "брат", "бро", "чувак",
    "идея", "промпт", "если", "пусть", "можно", "еще", "ещё", "просто",
    "прям", "очень", "реально", "мод", "моде", "моду", "майнкрафт", "майн",
    "майне", "в", "на", "с", "со", "из", "при", "для", "от", "по", "и", "а",
    "но", "или", "не", "как", "это", "там", "тут", "вот", "у", "к", "ко",
    "же", "ли", "бы", "давай", "хочу", "нужно", "надо", "запили", "прикрути",
    "прикинь", "представь", "слушай", "смотри", "вообще", "кстати", "имба",
    "будет", "была", "были", "что", "когда", "если", "какой", "такой", "что-то",
}

# Canonical concept groups for accurate semantic-like deduplication in Russian & English
CONCEPT_RULES = [
    ("creeper", [r"крипер\w*", r"creeper\w*"]),
    ("cake", [r"торт\w*", r"cake\w*"]),
    ("explode", [r"взрыв\w*", r"взорв\w*", r"бабах\w*", r"бум", r"explod\w*"]),
    ("grapple", [r"крюк\w*", r"кошк\w*", r"гарпун\w*", r"grappl\w*", r"паутин\w*"]),
    ("backpack", [r"рюкзак\w*", r"бэкпак\w*", r"backpack\w*", r"ранец", r"сумк\w*"]),
    ("meteor", [r"метеорит\w*", r"астероид\w*", r"meteor\w*"]),
    ("dragon", [r"дракон\w*", r"dragon\w*"]),
    ("tame_fly", [r"прируч\w*", r"оседла\w*", r"летать", r"полет\w*", r"полёт\w*", r"питом\w*", r"ездов\w*"]),
    ("dynlight", [r"динамич\w*", r"факел\w*", r"фонар\w*", r"светил\w*", r"светит\w*", r"освещ\w*", r"руке", r"руках"]),
    ("treecap", [r"дерев\w*", r"сруб\w*", r"рубит\w*", r"рубить", r"целиком", r"сразу", r"лесоруб\w*", r"treecap\w*"]),
    ("portalgun", [r"портал\w*", r"portal\w*"]),
    ("gun", [r"пушк\w*", r"пистолет\w*", r"бластер\w*", r"ружь\w*", r"gun\w*"]),
    ("zombie", [r"зомб\w*", r"zombie\w*"]),
    ("horde", [r"орд\w*", r"волн\w*", r"апокалипс\w*", r"нашеств\w*", r"ночь\w*", r"ночью", r"толп\w*"]),
    ("autosort", [r"сортиров\w*", r"автосорт\w*", r"разложить", r"раскладыв\w*", r"порядок"]),
    ("chest", [r"сундук\w*", r"инвентар\w*", r"chest\w*", r"inventory"]),
    ("magnet", [r"магнит\w*", r"притягив\w*", r"притяжен\w*", r"лут\w*", r"дроп\w*", r"подбира\w*", r"magnet\w*"]),
    ("doublejump", [r"двойн\w*\s+прыж\w*", r"double\s*jump"]),
    ("vampire", [r"вампир\w*", r"кров\w*", r"vampir\w*"]),
    ("tornado", [r"торнадо", r"смерч\w*", r"ураган\w*", r"tornado"]),
    ("minimap", [r"миникарт\w*", r"мини-карт\w*", r"карт\w*", r"minimap", r"радар\w*"]),
    ("boss", [r"босс\w*", r"boss\w*"]),
    ("skeleton", [r"скелет\w*", r"skeleton\w*"]),
    ("time_slow", [r"замедл\w*", r"останов\w*", r"времен\w*", r"время", r"таймстоп\w*"]),
    ("laser", [r"лазер\w*", r"laser\w*"]),
    ("sword", [r"меч\w*", r"клинок", r"клинк\w*", r"sword\w*"]),
    ("villager", [r"жител\w*", r"деревн\w*", r"торгов\w*", r"villager\w*"]),
]

ROLE_WEIGHTS = {
    "MOD": 14,
    "VIP": 12,
    "SUB": 8,
    "PRIME": 6,
    "VIEWER": 0,
}

ROLE_PRIORITY_LABELS = [
    (80, "critical", "Горячо"),
    (60, "high", "Высокий"),
    (40, "medium", "Средний"),
    (0, "low", "Низкий"),
]


def _tokenize(text: str) -> list[str]:
    clean = re.sub(r"[^a-zA-Zа-яА-ЯёЁ0-9\- ]+", " ", text.lower())
    return [w for w in clean.split() if len(w) > 1]


def _stem_ru(word: str) -> str:
    if len(word) <= 4:
        return word
    for suffix in (
        "аться", "яться", "иться", "овать", "евать", "ание", "ение",
        "ость", "ами", "ями", "ого", "его", "ому", "ему", "ими", "ыми",
        "ать", "ять", "ить", "еть", "уть", "ться", "тся", "ешь", "ишь",
        "ает", "яет", "иет", "оет", "ует", "ют", "ут", "ат", "ят",
        "ой", "ей", "ий", "ый", "ая", "яя", "ое", "ее", "ые", "ие",
        "ов", "ев", "ам", "ям", "ах", "ях", "ом", "ем", "ую", "юю",
        "и", "ы", "а", "я", "у", "ю", "е", "о",
    ):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def extract_concepts(text: str) -> set[str]:
    low = text.lower()
    concepts = set()
    for name, patterns in CONCEPT_RULES:
        for pat in patterns:
            if re.search(pat, low):
                concepts.add(name)
                break
    return concepts


def extract_stems(text: str) -> set[str]:
    tokens = _tokenize(text)
    stems = set()
    for tok in tokens:
        if tok in FILLER_WORDS or tok in NOISE_WORDS:
            continue
        stems.add(_stem_ru(tok))
    return stems


def is_idea_message(text: str, trigger_word: str = "!idea") -> tuple[bool, int]:
    """Return (is_idea, confidence_0_to_100)."""
    stripped = text.strip()
    if not stripped:
        return False, 0

    low = stripped.lower()

    # Custom trigger word (guaranteed pass into idea pool)
    trig = (trigger_word or "!idea").strip().lower()
    if trig and (low.startswith(trig + " ") or low == trig):
        return True, 95

    tokens = _tokenize(stripped)
    if not tokens:
        return False, 0

    # Reject pure noise / emotes / very short messages
    non_noise = [t for t in tokens if t not in NOISE_WORDS]
    if not non_noise or len(stripped) < 12 or len(non_noise) < 2:
        return False, 0

    # Reject questions that are just personal chat banter
    if re.search(r"^(как дела|что делаешь|сколько времени|когда конец|привет|всем привет|кто тут|что за музыка)", low):
        return False, 0

    intent_hits = sum(1 for pat in INTENT_PATTERNS if re.search(pat, low))
    domain_hits = sum(1 for stem in DOMAIN_STEMS if stem in low)
    concepts = extract_concepts(low)

    score = 0
    score += min(45, intent_hits * 25)
    score += min(40, domain_hits * 16)
    score += min(25, len(concepts) * 12)
    if len(stripped) >= 24:
        score += 10
    if len(stripped) >= 42:
        score += 5

    # Must have either intent + some context, or strong domain/concept density
    if intent_hits >= 1 and (domain_hits >= 1 or len(concepts) >= 1 or len(non_noise) >= 4):
        return True, min(98, max(55, score))
    if (domain_hits >= 2 or len(concepts) >= 2) and len(non_noise) >= 3:
        return True, min(92, max(50, score))

    return False, score


def clean_idea_title(text: str) -> str:
    s = text.strip()
    s = re.sub(r"^!(?:idea|идея)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(
        r"^(?:стример|бро|брат|чувак|слушай|кстати|идея|промпт|а\s+что\s+если|было\s+бы\s+круто\s+если|было\s+бы\s+круто|можно\s+сделать|давай\s+сделаем|сделай\s+пожалуйста|сделай\s+пж+|добавь\s+пж+|сделай|добавь|запили|прикрути)\s*[,:\-!]?\s*",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"^(?:чтобы|чтоб|пусть)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s*(?:пж+|плиз|пожалуйста|имба\s+будет|будет\s+имба|реально\s+круто)[!?.]*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"[!?]{2,}$", "", s).strip(" ,.-")
    if not s:
        s = text.strip()
    s = s[0].upper() + s[1:]
    if len(s) > 92:
        s = s[:89].rstrip() + "..."
    return s


def build_vibe_prompt(title: str, original_messages: list[str]) -> str:
    examples = "\n".join(f"- {m}" for m in original_messages[:3])
    return (
        f"Реализуй новую механику для Minecraft-мода: «{title}».\n\n"
        f"Пожелания из чата:\n{examples}\n\n"
        f"Требования:\n"
        f"1. Сделай аккуратную, не ломающую баланс реализацию с понятными частицами и звуком.\n"
        f"2. Вынеси ключевые параметры (урон/радиус/кулдаун/шанс) в конфиг.\n"
        f"3. Проверь совместимость с серверной и клиентской частью (без крашей в мультиплеере)."
    )


PRIMARY_CONCEPTS = {
    "grapple", "backpack", "meteor", "dynlight", "treecap",
    "portalgun", "autosort", "magnet", "doublejump", "vampire",
    "tornado", "minimap", "time_slow", "cake",
}


def compute_similarity(
    concepts_a: set[str],
    stems_a: set[str],
    text_a: str,
    concepts_b: set[str],
    stems_b: set[str],
    text_b: str,
) -> float:
    shared_concepts = concepts_a & concepts_b

    # 1. Two or more shared canonical concepts -> strong match
    if len(shared_concepts) >= 2:
        return 0.92

    # 2. A distinctive primary mechanic concept matches (e.g. grapple, backpack, magnet, tornado, etc.)
    if shared_concepts & PRIMARY_CONCEPTS:
        return 0.88

    # 3. Asymmetric concept containment (short idea's concepts are inside a detailed idea)
    min_c = min(len(concepts_a), len(concepts_b))
    if min_c >= 1 and len(shared_concepts) / min_c >= 0.7:
        return 0.80

    # 4. Stem overlap (both symmetric Jaccard and asymmetric containment for short vs long messages)
    union_stems = stems_a | stems_b
    jaccard = len(stems_a & stems_b) / len(union_stems) if union_stems else 0.0
    min_s = min(len(stems_a), len(stems_b))
    containment = len(stems_a & stems_b) / min_s if min_s >= 2 else 0.0

    # 5. Character sequence ratio on normalized text
    seq_ratio = SequenceMatcher(None, text_a.lower(), text_b.lower()).ratio()

    concept_boost = 0.22 if shared_concepts else 0.0
    return min(
        1.0,
        max(
            jaccard + concept_boost,
            containment * 0.78 + concept_boost,
            seq_ratio * 0.85 + concept_boost,
        ),
    )


def calculate_priority(idea: dict) -> tuple[int, str, str]:
    unique_votes = len(idea["unique_authors"])
    base_specificity = idea.get("specificity", 24)
    role_bonus = min(18, idea.get("max_role_weight", 0) + (idea.get("vip_mentions", 0) * 3))
    vote_score = min(48, (unique_votes - 1) * 15)
    mention_extra = min(8, max(0, idea["mentions"] - unique_votes) * 2)

    score = min(99, max(10, int(base_specificity + vote_score + role_bonus + mention_extra)))
    for threshold, level, label in ROLE_PRIORITY_LABELS:
        if score >= threshold:
            return score, level, label
    return score, "low", "○ Низкий"


class IdeaStore:
    def __init__(self, get_banned_fn=None, get_trigger_fn=None):
        self._get_banned_fn = get_banned_fn
        self._get_trigger_fn = get_trigger_fn
        self.banned_users: set[str] = set()
        self.reset()

    def reset(self):
        self.ideas: list[dict] = []
        self.chat_log: list[dict] = []
        self.stats = {
            "total_messages": 0,
            "filtered_noise": 0,
            "unique_ideas": 0,
            "duplicates_caught": 0,
            "banned_ignored": 0,
        }

    def set_banned_users(self, users: list[str]):
        self.banned_users = {u.strip().lower() for u in users if u and u.strip()}

    def is_banned(self, author: str) -> bool:
        key = author.strip().lower()
        if self._get_banned_fn is not None:
            return key in self._get_banned_fn()
        return key in self.banned_users

    def process_message(self, author: str, role: str, color: str, text: str) -> dict:
        now = time.time()
        msg_id = str(uuid.uuid4())[:8]
        self.stats["total_messages"] += 1

        if self.is_banned(author):
            self.stats["banned_ignored"] += 1
            log_event("BAN", f"Игнор сообщения от забаненного @{author}", details={"text": text[:80]})
            chat_entry = {
                "id": msg_id,
                "author": author,
                "role": role,
                "color": color,
                "text": text,
                "timestamp": now,
                "classification": "banned",
                "linked_idea_id": None,
                "linked_idea_title": None,
            }
            self.chat_log.append(chat_entry)
            if len(self.chat_log) > 120:
                self.chat_log = self.chat_log[-120:]
            return chat_entry

        trigger = self._get_trigger_fn() if self._get_trigger_fn is not None else "!idea"
        is_idea, confidence = is_idea_message(text, trigger_word=trigger)
        classification = "noise"
        linked_idea_id = None
        linked_idea_title = None

        if not is_idea:
            self.stats["filtered_noise"] += 1
            log_event("CHAT", f"Шум от @{author}", details={"text": text[:60], "score": confidence})
        else:
            concepts = extract_concepts(text)
            stems = extract_stems(text)

            best_match = None
            best_sim = 0.0
            for idea in self.ideas:
                sim = compute_similarity(
                    concepts, stems, text,
                    idea["_concepts"], idea["_stems"], idea["title"],
                )
                if sim > best_sim:
                    best_sim = sim
                    best_match = idea

            if best_match is not None and best_sim >= 0.50:
                # Duplicate detected -> merge into existing idea
                classification = "duplicate"
                self.stats["duplicates_caught"] += 1
                linked_idea_id = best_match["id"]
                linked_idea_title = best_match["title"]

                best_match["mentions"] += 1
                best_match["updated_at"] = now
                best_match["_concepts"] |= concepts
                best_match["_stems"] |= stems

                if author not in best_match["unique_authors"]:
                    best_match["unique_authors"].add(author)
                    if role in ("VIP", "MOD", "SUB"):
                        best_match["vip_mentions"] += 1

                best_match["max_role_weight"] = max(
                    best_match["max_role_weight"], ROLE_WEIGHTS.get(role, 0)
                )
                best_match["duplicates"].append({
                    "author": author,
                    "role": role,
                    "color": color,
                    "text": text,
                    "timestamp": now,
                    "similarity": round(best_sim, 2),
                })

                # If the new message is notably more detailed than the current best description, save it as enrichment
                if len(text) > len(best_match.get("best_text", best_match["original_text"])) + 20:
                    best_match["best_text"] = text
                    best_match["best_author"] = author

                score, level, label = calculate_priority(best_match)
                best_match["priority_score"] = score
                best_match["priority_level"] = level
                best_match["priority_label"] = label
                all_msgs = [best_match["original_text"]] + [d["text"] for d in best_match["duplicates"]]
                best_match["vibe_prompt"] = build_vibe_prompt(best_match["title"], all_msgs)
                log_event(
                    "IDEA",
                    f"Склеен дубль от @{author} -> идея #{best_match['id']} (всего чел: {len(best_match['unique_authors'])})",
                    details={"sim": round(best_sim, 2), "text": text[:70]},
                )
            else:
                # Brand new unique idea
                classification = "idea"
                self.stats["unique_ideas"] += 1
                title = clean_idea_title(text)
                specificity = min(38, 18 + len(concepts) * 5 + (6 if len(text) > 35 else 0))
                idea_id = str(uuid.uuid4())[:8]
                new_idea = {
                    "id": idea_id,
                    "title": title,
                    "original_text": text,
                    "best_text": text,
                    "best_author": author,
                    "author": author,
                    "role": role,
                    "color": color,
                    "status": "inbox",
                    "mentions": 1,
                    "unique_authors": {author},
                    "vip_mentions": 1 if role in ("VIP", "MOD", "SUB") else 0,
                    "max_role_weight": ROLE_WEIGHTS.get(role, 0),
                    "specificity": specificity,
                    "confidence": confidence,
                    "created_at": now,
                    "updated_at": now,
                    "duplicates": [],
                    "vibe_prompt": build_vibe_prompt(title, [text]),
                    "_concepts": concepts,
                    "_stems": stems,
                }
                score, level, label = calculate_priority(new_idea)
                new_idea["priority_score"] = score
                new_idea["priority_level"] = level
                new_idea["priority_label"] = label

                self.ideas.append(new_idea)
                linked_idea_id = idea_id
                linked_idea_title = title
                log_event(
                    "IDEA",
                    f"Новая идея #{idea_id} от @{author} [{role}]",
                    details={"text": text[:80], "concepts": ",".join(sorted(concepts)) or "-"},
                )

        chat_entry = {
            "id": msg_id,
            "author": author,
            "role": role,
            "color": color,
            "text": text,
            "timestamp": now,
            "classification": classification,
            "linked_idea_id": linked_idea_id,
            "linked_idea_title": linked_idea_title,
        }
        self.chat_log.append(chat_entry)
        if len(self.chat_log) > 120:
            self.chat_log = self.chat_log[-120:]

        return chat_entry

    def update_status(self, idea_id: str, new_status: str) -> bool:
        if new_status not in ("inbox", "accepted", "rejected", "in_progress", "done"):
            return False
        for idea in self.ideas:
            if idea["id"] == idea_id:
                old_status = idea["status"]
                idea["status"] = new_status
                log_event("IDEA", f"Статус идеи #{idea_id}: {old_status} -> {new_status}", details={"author": idea["author"]})
                return True
        return False

    def serialize(self) -> dict:
        public_ideas = []
        for idea in self.ideas:
            public_ideas.append({
                "id": idea["id"],
                "title": idea["title"],
                "original_text": idea["original_text"],
                "best_text": idea.get("best_text", idea["original_text"]),
                "best_author": idea.get("best_author", idea["author"]),
                "author": idea["author"],
                "role": idea["role"],
                "color": idea["color"],
                "status": idea["status"],
                "mentions": idea["mentions"],
                "unique_votes": len(idea["unique_authors"]),
                "priority_score": idea["priority_score"],
                "priority_level": idea["priority_level"],
                "priority_label": idea["priority_label"],
                "confidence": idea["confidence"],
                "created_at": idea["created_at"],
                "updated_at": idea["updated_at"],
                "duplicates": idea["duplicates"],
                "vibe_prompt": idea["vibe_prompt"],
            })

        return {
            "stats": self.stats,
            "ideas": public_ideas,
            "chat": self.chat_log[-80:],
        }
