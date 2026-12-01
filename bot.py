import random
import time
import json
import os
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

# ================== НАСТРОЙКИ ==================
# СЮДА ВСТАВЬТЕ СВОЙ ТОКЕН (в кавычках)
TOKEN = "vk1.a.vmduF0GIv6LDlVc10mlyr13KIUSQrEJ5ot_8ecqaerG_qXYxRzJm2HaAPB0UIujtPqdyNU5zOf5T8kgvri9ZD5WZvBXVXtnil6KxfZ7eTGRgddBktGo_RC-1jCkPDdMX15KivSMym-dKLQKSEndr7qsBvf22oRoXlka3TDHW2wdc0pqhDH94kPuqPVqr2TBIhB4jGKRVLUxbGkHimkzedA"
# СЮДА ВСТАВЬТЕ ID ВАШЕЙ ГРУППЫ (только цифры, без минуса)
GROUP_ID = 243286363 

DATA_FILE = "players.json"
WEEK_SECONDS = 7 * 24 * 60 * 60
DECAY_PER_WEEK = 10
REPAIR_BONUS = 10
MAX_DURABILITY = 100
START_DURABILITY = 40

BUILDINGS = {
    "walls_vetki": {"menu": "1. Проверить прочность стен ветвистых палат", "phrase": "стен ветвистых палат"},
    "walls_caves": {"menu": "2. Проверить прочность стен пещер", "phrase": "стен пещер"},
    "bedding":     {"menu": "3. Проверить прочность подстилок", "phrase": "подстилок"},
}
MENU_TEXT = "Что проверить?\n" + "\n".join(b["menu"] for b in BUILDINGS.values())

# ================== ПОЧИНКА ==================
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_player(data, user_id):
    uid = str(user_id)
    if uid not in data:
        data[uid] = {"step": "idle", "selected": None, "buildings": {}}
    player = data[uid]
    player.setdefault("step", "idle")
    player.setdefault("selected", None)
    player.setdefault("buildings", {})
    for key in BUILDINGS:
        if key not in player["buildings"]:
            player["buildings"][key] = {"durability": START_DURABILITY, "last_decay": time.time()}
    return player

def apply_decay(player):
    now = time.time()
    for b in player["buildings"].values():
        weeks = int((now - b["last_decay"]) // WEEK_SECONDS)
        if weeks > 0:
            b["durability"] = max(0, b["durability"] - DECAY_PER_WEEK * weeks)
            b["last_decay"] += weeks * WEEK_SECONDS

def repair(player, key):
    b = player["buildings"][key]
    b["durability"] = min(MAX_DURABILITY, b["durability"] + REPAIR_BONUS)
    return b["durability"]

def find_building(text):
    t = text.lower().strip()
    if t == "1" or "ветвист" in t:
        return "walls_vetki"
    if t == "2" or "пещер" in t:
        return "walls_caves"
    if t == "3" or "подстил" in t:
        return "bedding"
    return None

# ================== ОБРАБОТКА ==================
def handle_message(text, player):
    text = text.strip().lower()

    if text in ("привет", "начать", "start", "помощь", "help"):
        return (
            "Привет! Я бот игрового проекта.\n"
            "Доступные команды:\n"
            "• починка-река — осмотреть и укрепить постройки"
        )

    if text == "починка-река":
        player["step"] = "choose_building"
        player["selected"] = None
        return MENU_TEXT

    if player["step"] == "choose_building":
        key = find_building(text)
        if not key:
            return "Выберите один из пунктов:\n" + MENU_TEXT
        player["selected"] = key
        player["step"] = "confirm_repair"
        dur = player["buildings"][key]["durability"]
        phrase = BUILDINGS[key]["phrase"]
        return f"Прочность {phrase} составляет — {dur}%.\nУкрепить?\nДа / Нет"

    if player["step"] == "confirm_repair":
        key = player["selected"]
        phrase = BUILDINGS[key]["phrase"]
        if text in ("да", "укрепить", "yes"):
            dur = repair(player, key)
            player["step"] = "idle"
            player["selected"] = None
            return f"Прочность {phrase} составляет — {dur}%."
        if text in ("нет", "no"):
            dur = player["buildings"][key]["durability"]
            player["step"] = "idle"
            player["selected"] = None
            return f"Прочность {phrase} составляет — {dur}%."
        return "Ответьте «Да» или «Нет»."

    return "Неизвестная команда. Напишите «привет»."

# ================== ЗАПУСК ==================
vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkLongPoll(vk_session, group_id=GROUP_ID)

def send_message(user_id, message):
    vk.messages.send(
        user_id=user_id,
        message=message,
        random_id=random.randint(1, 2**31 - 1),
    )

print("Бот запущен и слушает сообщения...")
data = load_data()

for event in longpoll.listen():
    if event.type == VkEventType.MESSAGE_NEW and event.to_me:
        player = get_player(data, event.user_id)
        apply_decay(player)
        answer = handle_message(event.text, player)
        save_data(data)
        send_message(event.user_id, answer)