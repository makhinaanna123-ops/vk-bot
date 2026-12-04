import random
import time
import json
import os
import vk_api
import datetime
import threading
import queue
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor

# ================== НАСТРОЙКИ ==================
TOKEN = "vk1.a.vmduF0GIv6LDlVc10mlyr13KIUSQrEJ5ot_8ecqaerG_qXYxRzJm2HaAPB0UIujtPqdyNU5zOf5T8kgvri9ZD5WZvBXVXtnil6KxfZ7eTGRgddBktGo_RC-1jCkPDdMX15KivSMym-dKLQKSEndr7qsBvf22oRoXlka3TDHW2wdc0pqhDH94kPuqPVqr2TBIhB4jGKRVLUxbGkHimkzedA"
GROUP_ID = 243286363

DATA_FILE = "players.json"
WEEK_SECONDS = 7 * 24 * 60 * 60
TWO_DAYS_SECONDS = 2 * 24 * 60 * 60

DECAY_PER_WEEK = 10
REPAIR_BONUS = 10
MAX_DURABILITY = 100
START_DURABILITY = 80

START_DEADWOOD = 90
START_BRANCH = 90
START_TRASH = 90
START_SMELL = 60
SMELL_REPAIR = 5

DEADWOOD_LOCS = {
    "Большой платан": "у Большого платана",
    "Совиное дерево": "у Совиного дерева",
    "Высокие сосны": "у Высоких сосен",
    "Песчаный овраг": "у Песчаного оврага"
}
BRANCH_LOCS = {
    "Большой Платан": "у Большого Платана",
    "Совиное дерево": "у Совиного дерева",
    "Высокие сосны": "у Высоких сосен"
}
TRASH_LOCS = {
    "Тихая заводь": "в Тихой заводи",
    "Плёс": "на Плёсе",
    "Затон": "в Затоне",
    "Мелководье": "в мелководье"
}

LOCATIONS = {
    "река": {
        "walls_vetki": {"btn": "Стены ветвистых палат", "phrase": "стен ветвистых палат Реки"},
        "walls_nor":   {"btn": "Стены норных палат", "phrase": "стен норных палат Реки"},
        "bedding":     {"btn": "Подстилки", "phrase": "подстилок Реки"},
    },
    "гроза": {
        "walls_vetki": {"btn": "Стены ветвистых палат", "phrase": "стен ветвистых палат Грозы"},
        "walls_nor":   {"btn": "Стены норных палат", "phrase": "стен норных палат Грозы"},
        "bedding":     {"btn": "Подстилки", "phrase": "подстилок Грозы"},
    }
}

# ================== ДАННЫЕ ДЛЯ ОХОТЫ И РЫБАЛКИ ==================
HUNT_DATA = { ... } # Твой огромный словарь HUNT_DATA оставляем без изменений
FISH_DATA = { ... } # Твой словарь FISH_DATA оставляем без изменений

# ================== СИСТЕМА ПОГОДЫ ==================
def get_weather():
    msk_time = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))
    wd = msk_time.weekday()
    hour = msk_time.hour
    prev_day = (wd - 1) % 7

    if 0 <= hour < 6:
        if prev_day == 2: return "Последние отблески света тонут в сгущающихся сумерках... Температура: -7°С"
        elif prev_day == 4: return "Снегопад и не думает стихать... Температура: -13°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif prev_day == 5: return "С приходом сумерек стужа крепчает... Температура: -14°С.\n❗ ОСОБАЯ ОПАСНОСТЬ\nДебафф: Целитель крутит колесо на заболевание \"Белый кашель\"..."
        elif prev_day == 6: return "Ночь незаметно опускается... Температура: -6°С."
        else: return "Сейчас ночь, лес погружен во тьму."
    
    if wd == 2:
        if 18 <= hour < 19: return "Земли после промозглой ночи укутаны плотной пеленой осевшего тумана... Температура: -5°С, ощущается как -15°С...\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: Каждая пойманная дичь - хилая."
        elif 19 <= hour < 21: return "Рваные тучи клочьями волочатся по небу... Температура: -3°С."
        elif 21 <= hour < 23: return "Небо, еще недавно сплошь затянутое рваными сизыми клочьями... Температура: -4°С."
        elif hour == 23: return "Последние отблески света тонут в сгущающихся сумерках... Температура: -7°С"

    elif wd == 4:
        if 18 <= hour < 19: return "Рассветное небо разгорается медленно... Температура: -8°С."
        elif 19 <= hour < 21: return "Небеса окончательно затянулись серой мглой... Температура: -10°С\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif 21 <= hour < 23: return "С последними лучами заходящего солнца снегопад разошелся... Температура: -12°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif hour == 23: return "Снегопад и не думает стихать... Температура: -13°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."

    elif wd == 5:
        if 16 <= hour < 17: return "Рассветное небо затянуто мглистой пеленой... Температура: -11°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif 17 <= hour < 21: return "Высокое, до звона прозрачное небо... Температура: -11°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif 21 <= hour < 23: return "Сторона неба выцветает до бледной бирюзы... Температура: -13°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif hour == 23: return "С приходом сумерек стужа крепчает... Температура: -14°С.\n❗ ОСОБАЯ ОПАСНОСТЬ\nДебафф: Целитель крутит колесо на заболевание \"Белый кашель\"..."

    elif wd == 6:
        if 16 <= hour < 17: return "Утро приходит с переменой... Температура: -8°С."
        elif 17 <= hour < 21: return "День стоит ясный и чистый... Температура: -7°С."
        elif 21 <= hour < 23: return "Небо над лесом начинает меняться... Температура: -7°С."
        elif hour == 23: return "Ночь незаметно опускается... Температура: -6°С."

    return "Сейчас нет активных погодных явлений. Лес спокоен."

# ================== ПРОСТЫЕ КОМАНДЫ ==================
SIMPLE_COMMANDS = {
    "выбраться": {"results": ["Успешное освобождение.", "Освобождение с приемом.", "Неудача."], "weights": [40, 30, 30]},
    "инициатива2": {"results": ["Вы ходите первым.", "Вы ходите вторым."], "weights": [50, 50]}, # Исправлено!
    "инициатива3": {"results": ["Вы ходите первым.", "Вы ходите вторым.", "Вы ходите третьим."], "weights": [40, 30, 30]},
    "удар-новорожденный": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [100, 0]},
    "удар-начинающий": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [90, 10]},
    "удар-умелый": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [85, 15]},
    "удар-сноровистый": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [80, 20]},
    "удар-закаленный": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [75, 25]},
    "удар-стойкий": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [70, 30]},
    "удар-крепкий": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [65, 35]},
    "удар-опытный": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [60, 40]},
    "удар-бывалый": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [55, 45]},
    "удар-матерый": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [50, 50]},
    "удар-мощный": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [45, 55]},
    "удар-могучий": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [40, 60]},
    "удар-выдающийся": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [35, 65]},
    "удар-величавый": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [30, 70]},
    "удар-несокрушимый": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [25, 75]},
    "удар-непобедимый": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [20, 80]},
    "бой шишками": {"results": ["Вы меткий! Шишка попала прямо в противника. [+1 очко]", "Шишка не долетела...", "Шишка улетела...", "Шишка... подставилась...", "Вы случайно угодили шишкой..."], "weights": [30, 20, 20, 20, 10]},
    "листопад": {"results": ["Вы ловко поймали листок!", "Пришлось потрудиться...", "Вы неуклюже оступились...", "Вы оступились и упали..."], "weights": [30, 30, 20, 20]},
    "переправа": {"results": ["Вы успешно прошли дальше!", "Вы поскользнулись...", "Вы поскользнулись...", "Вы неловко споткнулись..."], "weights": [30, 30, 20, 20]}
}

# ================== БАЗА ДАННЫХ ==================
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except: return {}
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)

def get_player(data, user_id):
    uid = str(user_id)
    if uid not in data: data[uid] = {}
    player = data[uid]
    player.setdefault("step", "idle")
    player.setdefault("selected", None)
    player.setdefault("buildings", {})
    player.setdefault("smell", {
        "гроза": {"percent": START_SMELL, "last_decay": time.time()},
        "река": {"percent": START_SMELL, "last_decay": time.time()}
    })
    
    for loc_name, buildings in LOCATIONS.items():
        if loc_name not in player["buildings"]: player["buildings"][loc_name] = {}
        for key in buildings:
            if key not in player["buildings"][loc_name]:
                player["buildings"][loc_name][key] = {"durability": START_DURABILITY, "last_decay": time.time()}
                
    for system, locs_dict, start_val in [("deadwood", DEADWOOD_LOCS, START_DEADWOOD), ("branches", BRANCH_LOCS, START_BRANCH), ("trash", TRASH_LOCS, START_TRASH)]:
        if system not in player: player[system] = {}
        for loc in locs_dict.keys():
            if loc not in player[system]: player[system][loc] = {"percent": start_val, "last_decay": time.time()}
    return player

def apply_time_changes(player):
    now = time.time()
    for loc_name, buildings in player.get("buildings", {}).items():
        for b in buildings.values():
            weeks = int((now - b["last_decay"]) // WEEK_SECONDS)
            if weeks > 0:
                b["durability"] = max(0, b["durability"] - DECAY_PER_WEEK * weeks)
                b["last_decay"] += weeks * WEEK_SECONDS
    for loc, data in player.get("deadwood", {}).items():
        periods = int((now - data["last_decay"]) // TWO_DAYS_SECONDS)
        if periods > 0:
            data["percent"] = max(0, data["percent"] - 15 * periods)
            data["last_decay"] += periods * TWO_DAYS_SECONDS
    for loc, data in player.get("branches", {}).items():
        periods = int((now - data["last_decay"]) // TWO_DAYS_SECONDS)
        if periods > 0:
            data["percent"] = max(0, data["percent"] - 15 * periods)
            data["last_decay"] += periods * TWO_DAYS_SECONDS
    for loc, data in player.get("trash", {}).items():
        periods = int((now - data["last_decay"]) // TWO_DAYS_SECONDS)
        if periods > 0:
            data["percent"] = max(0, data["percent"] - 15 * periods)
            data["last_decay"] += periods * TWO_DAYS_SECONDS
    for camp, data in player.get("smell", {}).items():
        periods = int((now - data["last_decay"]) // TWO_DAYS_SECONDS)
        if periods > 0:
            data["percent"] = max(0, data["percent"] - 15 * periods)
            data["last_decay"] += periods * TWO_DAYS_SECONDS

# ================== ГЕНЕРАТОРЫ КЛАВИАТУР ==================
def get_repair_menu_kb(location): ...
def get_yes_no_kb(action_type, target_id=None): ...
def get_locations_kb(action_type, locs_dict): ...
def get_fish_place_kb(fish_name): ...

# ================== ОТПРАВКА ЧЕРЕЗ ОЧЕРЕДЬ ==================
message_queue = queue.Queue()

def message_worker():
    while True:
        task = message_queue.get()
        if task is None: break
        try:
            if task['action'] == 'send':
                vk.messages.send(**task['params'])
            elif task['action'] == 'edit':
                vk.messages.edit(**task['params'])
        except Exception as e:
            print(f"Ошибка воркера очереди: {e}")
        message_queue.task_done()

worker_thread = threading.Thread(target=message_worker, daemon=True)
worker_thread.start()

def send_message(peer_id, message, keyboard=None):
    params = {"peer_id": peer_id, "message": message, "random_id": random.randint(1, 2**31 - 1)}
    if keyboard: params["keyboard"] = keyboard
    message_queue.put({"action": "send", "params": params})

def edit_message(peer_id, cmid, message, keyboard=None):
    kb = keyboard if keyboard else '{"buttons": []}'
    params = {"peer_id": peer_id, "cmid": cmid, "message": message, "keyboard": kb}
    message_queue.put({"action": "edit", "params": params})

# ================== ТАЙМЕР ПЕРЕХОДА ==================
def transition_timer(peer_id, start_msg_id, to_loc):
    total_time = 15 * 60
    for remaining in range(total_time, -1, -60):
        time.sleep(60)
        minutes_left = remaining // 60
        edit_params = {
            "peer_id": peer_id,
            "cmid": start_msg_id,
            "message": f"Вы движетесь к {to_loc}. Осталось {minutes_left} мин до прибытия.",
            "keyboard": '{"buttons": []}'
        }
        message_queue.put({"action": "edit", "params": edit_params})
    
    final_params = {
        "peer_id": peer_id,
        "message": f"Вы добрались до {to_loc}.",
        "random_id": random.randint(1, 2**31 - 1)
    }
    message_queue.put({"action": "send", "params": final_params})

# ================== ОБРАБОТКА ТЕКСТА ==================
def handle_message(text, player):
    text = text.strip().lower()

    if player.get("step") == "hunt_wait_animal": ...
    if player.get("step") == "fish_wait_name": ...

    if text == "охота":
        player["step"] = "hunt_wait_animal"
        return "На кого вы хотите поохотиться?", None

    if text == "рыбалка": # Переименовано из "поймай рыбу"
        player["step"] = "fish_wait_name"
        return "На кого вы хотите рыбачить?", None

    if text in SIMPLE_COMMANDS:
        cmd = SIMPLE_COMMANDS[text]
        return random.choices(cmd["results"], weights=cmd["weights"], k=1)[0], None

    if text == "погода":
        return get_weather(), None

    if text.startswith("переход от ") and " до " in text: ...

    if "починка" in text and ("речное" in text or "река" in text): ...
    if "проверить запах границ грозового племени" in text: ...
    if "проверить запах границ речного племени" in text: ...
    if "проверить участок на наличие валежника" in text: ...
    if "проверить на участке прочность веток" in text: ...
    if "проверить участок реки на наличие мусора" in text: ...

    hunt_result = try_hunt(text)
    if hunt_result is not None: return hunt_result, None

    return None, None

# ================== ЗАПУСК И CALLBACK ==================
vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, group_id=GROUP_ID)

print("Бот запущен и слушает сообщения...")
data = load_data()

for event in longpoll.listen():
    if event.type == VkBotEventType.MESSAGE_NEW:
        text = event.object.message['text']
        peer_id = event.object.peer_id
        user_id = event.object.message['from_id']
        
        player = get_player(data, user_id)
        apply_time_changes(player)
        answer, kb = handle_message(text, player)
        save_data(data)
        
        if answer is not None:
            send_message(peer_id, answer, kb)

    elif event.type == VkBotEventType.MESSAGE_EVENT:
        user_id = event.object.user_id
        peer_id = event.object.peer_id
        cmid = event.object.conversation_message_id
        payload = event.object.payload
        action = payload.get("action")
        target = payload.get("target")
        
        player = get_player(data, user_id)
        apply_time_changes(player)
        
        if action == "confirm": ...
        elif action == "repair_select": ...
        elif action == "deadwood_select": ...
        elif action == "branches_select": ...
        elif action == "trash_select": ...
        elif action == "smell": ...
        elif action == "fish_water": ...
        elif action == "fish_shore": ...

        save_data(data)
