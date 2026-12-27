import random
import threading
import time

USERS = [
    ("PixelCraft_RU", "SUB", "#FF6B6B"),
    ("VibeCoder99", "VIP", "#A970FF"),
    ("CreeperHunter", "VIEWER", "#1ABC9C"),
    ("DarkNether", "SUB", "#E67E22"),
    ("ModMaster_GG", "MOD", "#00F593"),
    ("KawaiiMiner", "PRIME", "#FF79C6"),
    ("RedstoneGod", "VIP", "#F1C40F"),
    ("JustAlex228", "VIEWER", "#5DADE2"),
    ("EnderWolf", "SUB", "#BB8FCE"),
    ("BlockBuster77", "VIEWER", "#58D68D"),
    ("TurboSteve", "PRIME", "#F5B041"),
    ("NightShiftDev", "SUB", "#48C9B0"),
    ("LootGoblin", "VIEWER", "#EC7063"),
    ("DiamondHands", "VIP", "#85C1E9"),
    ("JavaEnjoyer", "SUB", "#AF7AC5"),
    ("ChillingCat", "VIEWER", "#F7DC6F"),
    ("SpeedrunPro", "PRIME", "#76D7C4"),
    ("VoxelWizard", "MOD", "#00F593"),
]

NOISE_MESSAGES = [
    "АХАХАХАХА KEKW",
    "привет всем в чате!",
    "имбаааа PogChamp",
    "LULW опять крашнулось",
    "как дела стример?",
    "о, вайбкодинг пошел!",
    "кто тут с ютуба?",
    "жесть чат летит",
    "KEKW",
    "найс, продолжай!",
    "а какая версия майна?",
    "Pog",
    "ОГОНЬ",
    "я только зашел, что мы делаем?",
    "ахахах кринж",
    "GG WP",
    "плюсую",
    "жиза",
    "стример топ, смотрю каждый день",
    "MonkaS аккуратнее с кодом",
    "Sadge не скомпилилось",
    "О, заработало!! PogU",
    "база",
    "всем ку",
    "ахахахах реально",
    "LUL",
    "красиво выглядит!",
    "чат, не спамьте пж",
]

# Clusters of Minecraft mod ideas with multiple realistic viewer paraphrases
# so the user can watch deduplication & priority bumping live!
IDEA_CLUSTERS = [
    [
        "сделай чтобы криперы при взрыве спавнили торты вместо разрушения блоков, а если это заряженный крипер, то пусть спавнит огромный трёхэтажный торт с эффектом регенерации для всех вокруг!",
        "а что если крипер будет взрываться тортами? было бы имба",
        "добавь крипера который взрывается тортом пжпж",
        "пусть после взрыва крипера остаётся торт вместо ямы",
    ],
    [
        "добавь крюк-кошку чтобы можно было летать между деревьями и горами, с физикой раскачивания как в террарии и отдельным крафтом из цепей и железного блока чтобы не было слишком легко в начале игры",
        "сделай крюк кошку как в террарии пж",
        "было бы круто добавить гарпун-крюк чтобы цепляться за блоки",
        "!idea крюк-кошка для быстрого перемещения по пещерам",
    ],
    [
        "сделай чтобы факел в руке давал динамический свет в пещерах",
        "добавь динамическое освещение когда держишь факел в руке",
        "пусть фонарь и факел светят прямо в руках без установки блока",
    ],
    [
        "добавь рюкзак который можно надеть на спину и хранить там лут",
        "сделай бэкпак с дополнительными слотами инвентаря",
        "нужен крафтовый рюкзак для походов в шахту",
    ],
    [
        "сделай чтобы всё дерево рубилось целиком когда ломаешь нижний блок топором",
        "добавь механику лесоруба чтобы дерево падало сразу целиком",
        "пусть деревья срубаются полностью за один удар топором пж",
    ],
    [
        "добавь портальную пушку как в Portal чтобы ставить синий и оранжевый портал",
        "сделай пушку с порталами для телепортации по базе",
        "а что если добавить портал ган в мод?",
    ],
    [
        "сделай магнит который притягивает весь дроп и лут вокруг игрока",
        "добавь кольцо-магнит чтобы лут сам подбирался в инвентарь",
        "пусть будет магнит для притягивания ресурсов в шахте",
    ],
    [
        "добавь кнопку автосортировки в сундуках и инвентаре",
        "сделай сортировку вещей в сундуке по одной кнопке пж",
        "было бы круто автоматически раскладывать порядок в сундуках",
    ],
    [
        "добавь двойной прыжок как чары на ботинки!",
        "сделай зачарование на двойной прыжок для паркура",
        "пусть можно будет делать двойной прыжок в воздухе",
    ],
    [
        "сделай случайный метеорит который падает с неба и оставляет редкую руду",
        "добавь событие падения метеорита с лутом внутри",
        "а что если с неба иногда будет падать астероид с кратером?",
    ],
    [
        "добавь возможность приручить эндер дракона и летать на нём",
        "сделай чтобы можно было оседлать дракона как питомца",
    ],
    [
        "сделай торнадо во время грозы которое засасывает мобов и блоки",
        "добавь погодное явление смерч и ураган",
    ],
    [
        "добавь режим вампира чтобы ночью были баффы, а днём горел на солнце",
        "сделай механику вампиризма с питьём крови у мобов",
    ],
    [
        "сделай артефакт для замедления времени вокруг игрока на 5 секунд",
        "добавь способность таймстоп чтобы останавливать время в бою",
    ],
    [
        "добавь ночные волны зомби-апокалипсиса каждую 5-ю ночь с боссом",
        "сделай орду зомби которая штурмует базу ночью",
    ],
]

SPEED_INTERVALS = {
    "slow": (2.2, 3.8),
    "normal": (0.9, 1.9),
    "chaos": (0.3, 0.7),
}


class ChatEmulator:
    def __init__(self, store):
        self.store = store
        self.running = False
        self.speed = "normal"
        self._stop_event = threading.Event()
        self._thread = None
        self._used_phrases = set()
        self._active_clusters = random.sample(IDEA_CLUSTERS, k=min(8, len(IDEA_CLUSTERS)))

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def reset_pool(self):
        self._used_phrases.clear()
        self._active_clusters = random.sample(IDEA_CLUSTERS, k=min(8, len(IDEA_CLUSTERS)))

    def emit_one(self, force_idea: bool = False):
        author, role, color = random.choice(USERS)
        if not force_idea and random.random() < 0.48:
            text = random.choice(NOISE_MESSAGES)
        else:
            if random.random() < 0.78:
                cluster = random.choice(self._active_clusters)
            else:
                cluster = random.choice(IDEA_CLUSTERS)
            unused = [p for p in cluster if p not in self._used_phrases]
            if unused:
                text = random.choice(unused)
                self._used_phrases.add(text)
            else:
                text = random.choice(cluster)

        return self.store.process_message(author, role, color, text)

    def emit_burst(self, count: int = 5):
        results = []
        for i in range(count):
            results.append(self.emit_one(force_idea=(i % 2 == 0)))
        return results

    def _loop(self):
        while not self._stop_event.is_set():
            if self.running:
                self.emit_one()
            lo, hi = SPEED_INTERVALS.get(self.speed, (0.9, 1.9))
            delay = random.uniform(lo, hi)
            waited = 0.0
            while waited < delay and not self._stop_event.is_set():
                step = min(0.15, delay - waited)
                time.sleep(step)
                waited += step
