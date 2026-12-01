import random
import time
import json
import os
import vk_api
import datetime
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor

# ================== НАСТРОЙКИ ==================
# ВСТАВЬ СЮДА СВОЙ ТОКЕН (в кавычках)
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
DEADWOOD_INCREASE = 30
START_BRANCH = 90
BRANCH_DECAY = 15
START_TRASH = 90
TRASH_INCREASE = 30

START_SMELL = 60
SMELL_DECAY = 10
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

# ================== СИСТЕМА ПОГОДЫ ==================
def get_weather():
    # Время по Москве (UTC+3)
    msk_time = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))
    wd = msk_time.weekday() # 0-Пн, 1-Вт, 2-Ср, 3-Чт, 4-Пт, 5-Сб, 6-Вс
    hour = msk_time.hour

    # --- ПРОВЕРКА НА РОЛЕВОЙ ДЕНЬ ---
    is_active = False
    if wd == 0 and 6 <= hour <= 23: is_active = True       # Пн: 06:00 - 23:59
    elif wd == 1: is_active = True                         # Вт: 00:00 - 23:59
    elif wd == 2 and 0 <= hour <= 17: is_active = True     # Ср: 00:00 - 17:59
    elif wd == 3 and 6 <= hour <= 23: is_active = True     # Чт: 06:00 - 23:59
    elif wd == 4 and 0 <= hour <= 17: is_active = True     # Пт: 00:00 - 17:59
    elif wd == 5 and 6 <= hour <= 15: is_active = True     # Сб: 06:00 - 15:59
    elif wd == 6 and 6 <= hour <= 15: is_active = True     # Вс: 06:00 - 15:59

    if not is_active:
        return "Сегодня не ролевой день."

    # --- ЕСЛИ РОЛЕВОЙ ДЕНЬ, ВЫДАЕМ ПОГОДУ ---

    # Проверка на ночь (с 00:00 до 06:00 относится к предыдущему дню)
    if 0 <= hour < 6:
        prev_day = (wd - 1) % 7
        if prev_day == 2: # Ночь со среды на четверг
            return "Последние отблески света тонут в сгущающихся сумерках, и ночь неслышно накрывает лес своим темным покрывалом. Мороз крепчает, сковывая все невидимым панцирем. Холодный свет луны заливает снег, превращая его в серебристое покрывало. Воздух неподвижен и жгуч: каждый вдох обжигает горло, а выдох оседает белым облачком.\nТемпература: -7°С"
        elif prev_day == 4: # Ночь с пятницы на субботу
            return "Снегопад и не думает стихать. Он тянется сквозь помрачневший покров все той же плотной, тяжелой пеленой. Небо и земля слились в сплошной мутной черноте, и лишь снег светится в ней бледным, призрачным блеском.\nТемпература: -13°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif prev_day == 5: # Ночь с субботы на воскресенье
            return "С приходом сумерек стужа крепчает, наливаясь силой. Луна поднялась высоко и льет на снег ровное, призрачное сияние. Ветер угомонился, но воздух стоит такой густой и жгучий, что каждый вдох оставляет в горле сухой, царапающий след. Находиться за пределами лагеря в такую ночь опасно.\nТемпература: -14°С.\n❗ ОСОБАЯ ОПАСНОСТЬ\nДебафф: Целитель крутит колесо на заболевание \"Белый кашель\" для тех, кто покидал пределы лагеря."
        elif prev_day == 6: # Ночь с воскресенья на понедельник
            return "Ночь незаметно опускается на могучие земли племен, принося с собой безмолвие. Небесный свод затянут ровной, невысокой пеленой, сквозь которую сеется мелкий, ленивый снежок, что не спешит, а медленно кружит, опускаясь на ветки и сугробы. Ни ветра, ни скрипа, ни дальнего крика — только беззвучное падение снежинок да едва различимый мягкий шорох, когда они касаются земли.\nТемпература: -6°С."
        else:
            return "Сейчас ночь, лес погружен во тьму."

    # Среда
    if wd == 2:
        if 18 <= hour < 19:
            return "Земли после промозглой ночи укутаны плотной пеленой осевшего тумана, который стелется низко, пряча дальние деревья в мутной дымке. Мельчайшие ледяные иглы оседают инеем на каждой ветке, одевая ее в тонкую серебряную коросту. Сквозь мглу, еще не сошедшую с ночи, изредка пролетают редкие снежные хлопья и беззвучно ложатся на зимний покров.\nТемпература: -5°С, ощущается как -15°С из-за влажности.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: Каждая пойманная дичь - хилая."
        elif 19 <= hour < 21:
            return "Рваные тучи клочьями волочатся по небу, и сквозь них сочится тусклый дневной свет. Утренняя туманная дымка рассеялась, и на фоне посеревшего, схваченного морозом снега проступили четкие очертания стволов и кустарников, покрытых тонким слоем инея.\nТемпература: -3°С."
        elif 21 <= hour < 23:
            return "Небо, еще недавно сплошь затянутое рваными сизыми клочьями, постепенно очищается. На вечереющем небосводе тлеет узкая полоса бледно-розового света — последний отблеск солнца, уходящего из зенита. Ветер поднимается, запутывается в ветвях и начинает протяжно завывать, отдаваясь звенящим эхом в кронах деревьев.\nТемпература: -4°С."
        elif hour == 23:
            return "Последние отблески света тонут в сгущающихся сумерках, и ночь неслышно накрывает лес своим темным покрывалом. Мороз крепчает, сковывая все невидимым панцирем. Холодный свет луны заливает снег, превращая его в серебристое покрывало. Воздух неподвижен и жгуч: каждый вдох обжигает горло, а выдох оседает белым облачком.\nТемпература: -7°С"

    # Пятница
    elif wd == 4:
        if 18 <= hour < 19:
            return "Рассветное небо разгорается медленно, но свет с него льется холодный, точно сквозь толщу льда. Воздух сухой и жгучий, от него слезятся глаза и немеет нос. Редкие ледяные хлопья, что сеются сверху, подхватывает ветер и превращает в снежную пыль, хлещущую по морде. Снег под лапами жесткий, схваченный тонкой коркой наста, что неприятно морозит подушечки лап.\nТемпература: -8°С."
        elif 19 <= hour < 21:
            return "Небеса окончательно затянулись серой мглой, и снег повалил густой, тяжелой периной. Крупные хлопья падают беззвучно, и в их белой круговерти тонут дальние деревья, теряя очертания, а кусты невольно расплываются. Мир сужается до нескольких шагов вокруг, и все, что находится дальше, превращается в мутную белую дымку.\nТемпература: -10°С\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif 21 <= hour < 23:
            return "С последними лучами заходящего солнца снегопад разошелся не на шутку. Небо окончательно слилось с землей в сплошной белой мгле, и уже не понять, где кончаются тучи и начинается лес. Крупные хлопья сменились плотной, тяжелой крупой, которая сечет морду и забивается в мех, а ветер усилился, подхватывая снег с земли и швыряя его в глаза.\nТемпература: -12°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif hour == 23:
            return "Снегопад и не думает стихать. Он тянется сквозь помрачневший покров все той же плотной, тяжелой пеленой. Небо и земля слились в сплошной мутной черноте, и лишь снег светится в ней бледным, призрачным блеском.\nТемпература: -13°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."

    # Суббота
    elif wd == 5:
        if 16 <= hour < 17:
            return "Рассветное небо затянуто мглистой пеленой, сквозь которую едва сочится бледный, холодный свет. Снегопад еще идет, но заметно выдохся и ослаб; редкие хлопья лениво кружатся в воздухе, создавая непроглядную снежную дымку, сквозь которую дальние стволы проступают смутными, серыми тенями.\nТемпература: -11°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif 17 <= hour < 21:
            return "Высокое, до звона прозрачное небо и ледяное, безжизненное сияние, что струится с него, не даря ни капли тепла. Снегопад утих, и лишь ветер, еще не угомонившийся после белой ночи, срывает с ветвей и настов остатки снега, растирая их в колючую пыль, что стелется низом и забивается в подушечки лап и нос.\nТемпература: -11°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif 21 <= hour < 23:
            return "Сторона неба выцветает до бледной бирюзы, и последний свет лежит на снегу тонким, негреющим слоем. Снегопад давно кончился, зато ветер то и дело срывает с ветвей белую труху и носит ее над землей, так что дышать приходится сквозь стиснутые зубы, ибо промозглый холод то и дело, что дерет нутро.\nТемпература: -13°С.\n❗ОСОБАЯ ОПАСНОСТЬ\nДебафф: -1 попытка на нахождение дичи."
        elif hour == 23:
            return "С приходом сумерек стужа крепчает, наливаясь силой. Луна поднялась высоко и льет на снег ровное, призрачное сияние. Ветер угомонился, но воздух стоит такой густой и жгучий, что каждый вдох оставляет в горле сухой, царапающий след. Находиться за пределами лагеря в такую ночь опасно.\nТемпература: -14°С.\n❗ ОСОБАЯ ОПАСНОСТЬ\nДебафф: Целитель крутит колесо на заболевание \"Белый кашель\" для тех, кто покидал пределы лагеря."

    # Воскресенье
    elif wd == 6:
        if 16 <= hour < 17:
            return "Утро приходит с переменой: стужа, всю ночь сжимавшая лес, понемногу отступает. Небо затянуто ровной, светлой пеленой, сквозь которую сочится мягкий, рассеянный свет, уже не колкий, а приглушенный. Луна побледнела и растаяла в вышине, а звезды погасли одна за другой, уступая месту выходящему солнцу.\nТемпература: -8°С."
        elif 17 <= hour < 21:
            return "День стоит ясный и чистый, и небо над лесом — высокое, промытое до последней глубины, без единого облачка. Солнце поднялось, но свет неизменно остается студеным и негреющим, заливающий снег ровным, белым сиянием, от которого только резче проступают синие тени. Воздух прозрачен до звона, но все так же сух и колок.\nТемпература: -7°С."
        elif 21 <= hour < 23:
            return "Небо над лесом начинает меняться. Там, где днем стояла ровная голубизна, теперь разливается мягкое золото, а у самого горизонта тлеет узкая полоса багрянца. Выше небо еще хранит прозрачную бирюзу, но в ней уже проклюнулась первая, робкая звезда. Ветер не завывает, а мягко поглаживает снежные бугры, что осели пушистой периной на вытянутых сучьях и, кажется, стали еще мягче под его легкой струей.\nТемпература: -7°С."
        elif hour == 23:
            return "Ночь незаметно опускается на могучие земли племен, принося с собой безмолвие. Небесный свод затянут ровной, невысокой пеленой, сквозь которую сеется мелкий, ленивый снежок, что не спешит, а медленно кружит, опускаясь на ветки и сугробы. Ни ветра, ни скрипа, ни дальнего крика — только беззвучное падение снежинок да едва различимый мягкий шорох, когда они касаются земли.\nТемпература: -6°С."

    return "Сейчас нет активных погодных явлений. Лес спокоен."


# ================== КОМАНДЫ И ОХОТА ==================
SIMPLE_COMMANDS = {
    "выбраться": {"results": ["Успешное освобождение.", "Освобождение с приемом.", "Неудача."], "weights": [40, 30, 30]},
    "инициатива2": {"results": ["Вы ходите первым.", "Вы ходите вторым."], "weights": [50, 50]},
    "инициатива3": {"results": ["Вы ходите первым.", "Вы ходите вторым.", "Вы ходите третьим."], "weights": [40, 30, 30]},
    "удар-новорожденный": {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [100, 0]},
    "удар-начинающий":    {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [90, 10]},
    "удар-умелый":        {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [80, 20]},
    "удар-закаленный":    {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [70, 30]},
    "удар-стойкий":       {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [65, 35]},
    "удар-крепкий":       {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [60, 40]},
    "удар-опытный":       {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [55, 45]},
    "удар-бывалый":       {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [50, 50]},
    "удар-матерый":       {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [45, 55]},
    "удар-мощный":        {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [45, 55]},
    "удар-могучий":       {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [40, 60]},
    "удар-выдающийся":    {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [40, 60]},
    "удар-величавый":     {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [35, 65]},
    "удар-несокрушимый":  {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [30, 70]},
    "удар-непобедимый":   {"results": ["Вы промахнулись.", "Вы ударяете по противнику."], "weights": [25, 75]},
    "бой шишками": {"results": ["Вы меткий! Шишка попала прямо в противника. [+1 очко]", "Шишка не долетела до противника и упала на середине. [+0 очков]", "Шишка улетела, не попав во врага. [+0 очков]", "Шишка, казалось бы, летела мимо, но в последний момент враг будто бы специально подставился под нее. [+1 очко]", "Вы случайно угодили шишкой прямо по напарнику. Будьте внимательнее! [-1 очко]"], "weights": [30, 20, 20, 20, 10]},
    "листопад": {"results": ["Вы ловко поймали листок!", "Пришлось потрудиться держать равновесие, но вы смогли поймать листок.", "Вы неуклюже оступились. Остались на возвышенности, но поймать листок не удалось.", "Вы оступились и упали с возвышенности на землю."], "weights": [30, 30, 20, 20]},
    "рыбалка": {"results": ["Вы шустро поймали рыбу!", "Вы среагировали слишком медленно и упустили рыбу.", "Вы среагировали достаточно шустро, но есть, куда стремиться!", "Ваша лапа заставила вас потерять равновесие и упасть с возвышенности прямо на котенка, изображающего рыбу. Повезет в следующий раз!"], "weights": [30, 20, 30, 20]},
    "переправа": {"results": ["Вы успешно прошли дальше!", "Вы поскользнулись, но удержались на переправе и не наступили на землю.", "Вы поскользнулись, лапы разъехались в разные стороны и тело плюхнулось на землю. Возвращайтесь в начало!", "Вы неловко споткнулись и вас повело вбок. Потеряв равновесие, вы всей тяжестью рухнули на землю, уткнувшись мордой в грязь. Возвращайтесь к началу!"], "weights": [30, 30, 20, 20]}
}

HUNT_PREFIX = "преследовать запах "
def hunt4(weak, normal, fat, lost, weights=(30, 30, 20, 20), extra=None):
    results = [weak, normal, fat, lost]; w = list(weights)
    if extra: results.append(extra[0]); w.append(extra[1])
    return {"results": results, "weights": w}

HUNT_TARGETS = { 
    "мыши": hunt4("Вы настигли тощую мышь.", "Вы настигли нормальную мышь.", "Вы настигли упитанную мышь.", "Запах мыши оборвался."), 
    "лесной сони": hunt4("Вы настигли тощую лесную соню.", "Вы настигли нормальную лесную соню.", "Вы настигли упитанную лесную соню.", "Запах лесной сони оборвался."), 
    "лемминга": hunt4("Вы настигли тощего лемминга.", "Вы настигли нормального лемминга.", "Вы настигли упитанного лемминга.", "Запах лемминга оборвался."), 
    "бурундука": hunt4("Вы настигли тощего бурундука.", "Вы настигли нормального бурундука.", "Вы настигли упитанного бурундука.", "Запах бурундука оборвался."), 
    "белки-летяги": hunt4("Вы настигли тощую белку-летягу.", "Вы настигли нормальную белку-летягу.", "Вы настигли упитанную белку-летягу.", "Запах белки-летяги оборвался."), 
    "белки": hunt4("Вы настигли тощую белку.", "Вы настигли нормальную белку.", "Вы настигли упитанную белку.", "Запах белки оборвался.", weights=(30, 20, 20, 20), extra=("Вы хватаете белку за хвост, но она вырывается из захвата и, стрелой взлетев по стволу наверх и усевшись на ветвях, принимается с явным удовольствием и беличьим азартом метать в вас шишки одну за другой.", 10)), 
    "ласки": hunt4("Вы настигли тощую ласку.", "Вы настигли нормальную ласку.", "Вы настигли упитанную ласку.", "Запах ласки оборвался."), 
    "королька": hunt4("Вы настигли тощего королька.", "Вы настигли нормального королька.", "Вы настигли упитанного королька.", "Запах королька оборвался."), 
    "крапивника": hunt4("Вы настигли тощего крапивника.", "Вы настигли нормального крапивника.", "Вы настигли упитанного крапивника.", "Запах крапивника оборвался."), 
    "синицы": hunt4("Вы настигли тощую синицу.", "Вы настигли нормальную синицу.", "Вы настигли упитанную синицу.", "Запах синицы оборвался.", weights=(40, 30, 20, 10)), 
    "воробья": hunt4("Вы настигли тощего воробья.", "Вы настигли нормального воробья.", "Вы настигли упитанного воробья.", "Запах воробья оборвался.", weights=(40, 30, 20, 10)), 
    "ласточки": hunt4("Вы настигли тощую ласточку.", "Вы настигли нормальную ласточку.", "Вы настигли упитанную ласточку.", "Запах ласточки оборвался."), 
    "скворца": hunt4("Вы настигли тощего скворца.", "Вы настигли нормального скворца.", "Вы настигли упитанного скворца.", "Запах скворца оборвался."), 
    "чибиса": hunt4("Вы настигли тощего чибиса.", "Вы настигли нормального чибиса.", "Вы настигли упитанного чибиса.", "Запах чибиса оборвался."), 
    "голубя": hunt4("Вы настигли тощего голубя.", "Вы настигли нормального голубя.", "Вы настигли упитанного голубя.", "Запах голубя оборвался.", weights=(40, 30, 20, 10)), 
    "кукушки": hunt4("Вы настигли тощую кукушку.", "Вы настигли нормальную кукушку.", "Вы настигли упитанную кукушку.", "Запах кукушки оборвался."), 
    "фазана": hunt4("Вы настигли тощего фазана.", "Вы настигли нормального фазана.", "Вы настигли упитанного фазана.", "Запах фазана оборвался."), 
    "тетерева": hunt4("Вы настигли тощего тетерева.", "Вы настигли нормального тетерева.", "Вы настигли упитанного тетерева.", "Запах тетерева оборвался."), 
    "ящерицы": {"results": ["Вы настигли ящерицу.", "Запах ящерицы оборвался."], "weights": [60, 40]}, 
    "ужа": hunt4("Вы настигли тощего ужа.", "Вы настигли нормального ужа.", "Вы настигли упитанного ужа.", "Запах ужа оборвался."), 
    "землеройки": hunt4("Вы настигли тощую землеройку.", "Вы настигли нормальную землеройку.", "Вы настигли упитанную землеройку.", "Запах землеройки оборвался."), 
    "камышовки": hunt4("Вы настигли тощую камышовку.", "Вы настигли нормальную камышовку.", "Вы настигли упитанную камышовку.", "Запах камышовки оборвался."), 
    "пастушка": hunt4("Вы настигли тощего пастушка.", "Вы настигли нормального пастушка.", "Вы настигли упитанного пастушка.", "Запах пастушка оборвался."), 
    "горлицы": hunt4("Вы настигли тощую горлицу.", "Вы настигли нормальную горлицу.", "Вы настигли упитанную горлицу.", "Запах горлицы оборвался.") 
}

TRACK_PREFIX = "выслеживать "
TRACK_TARGETS = { 
    "колюшку в воде": hunt4("Вы настигли тощую колюшку в воде.", "Вы настигли нормальную колюшку в воде.", "Вы настигли упитанную колюшку в воде.", "Колюшка пропала из виду.", weights=(30, 30, 20, 20)), 
    "гольяна в воде": hunt4("Вы настигли тощего гольяна в воде.", "Вы настигли нормального гольяна в воде.", "Вы настигли упитанного гольяна в воде.", "Гольян пропал из виду.", weights=(30, 30, 20, 20)), 
    "корюшку в воде": hunt4("Вы настигли тощую корюшку в воде.", "Вы настигли нормальную корюшку в воде.", "Вы настигли упитанную корюшку в воде.", "Корюшка укрылась в сумраке вод.", weights=(30, 30, 20, 20)), 
    "миногу в воде": hunt4("Вы настигли тощую миногу в воде.", "Вы настигли нормальную миногу в воде.", "Вы настигли упитанную миногу в воде.", "Минога растворилась в зарослях водорослей.", weights=(30, 30, 20, 20)), 
    "сельдь в воде": hunt4("Вы настигли тощую сельдь в воде.", "Вы настигли нормальную сельдь в воде.", "Вы настигли упитанную сельдь в воде.", "Сельдь растворилась в воде.", weights=(40, 30, 20, 10)), 
    "чукучана в воде": hunt4("Вы настигли тощего чукучана в воде.", "Вы настигли нормального чукучана в воде.", "Вы настигли упитанного чукучана в воде.", "Чукучан укрылся в сумраке вод.", weights=(30, 30, 20, 20)), 
    "окуня в воде": hunt4("Вы настигли тощего окуня в воде.", "Вы настигли нормального окуня в воде.", "Вы настигли упитанного окуня в воде.", "Окунь укрылся в сумраке вод.", weights=(30, 30, 30, 20)), 
    "карпа в воде": hunt4("Вы настигли тощего карпа в воде.", "Вы настигли нормального карпа в воде.", "Вы настигли упитанного карпа в воде.", "Карп укрылся в сумраке вод.", weights=(30, 30, 20, 20)), 
    "судака в воде": hunt4("Вы настигли тощего судака в воде.", "Вы настигли нормального судака в воде.", "Вы настигли упитанного судака в воде.", "Судак укрылся в сумраке вод.", weights=(30, 30, 20, 20)), 
    "щуку в воде": hunt4("Вы настигли тощую щуку в воде.", "Вы настигли нормальную щуку в воде.", "Вы настигли упитанную щуку в воде.", "Щука растворилась в воде.", weights=(30, 30, 20, 20)), 
    "сома в воде": hunt4("Вы настигли тощего сома в воде.", "Вы настигли нормального сома в воде.", "Вы настигли упитанного сома в воде.", "Сом укрылся в сумраке вод.", weights=(30, 30, 20, 20)), 
    "колюшку с берега": hunt4("Вы заметили тощую колюшку в воде.", "Вы заметили нормальную колюшку в воде.", "Вы заметили упитанную колюшку в воде.", "Водная гладь спокойна.", weights=(30, 30, 20, 20)), 
    "гольяна с берега": hunt4("Вы заметили тощего гольяна в воде.", "Вы заметили нормального гольяна в воде.", "Вы заметили упитанного гольяна в воде.", "Водная гладь спокойна.", weights=(30, 30, 20, 20)), 
    "корюшку с берега": hunt4("Вы заметили тощую корюшку в воде.", "Вы заметили нормальную корюшку в воде.", "Вы заметили упитанную корюшку в воде.", "Водная гладь спокойна.", weights=(30, 30, 20, 20)), 
    "миногу с берега": hunt4("Вы заметили тощую миногу в воде.", "Вы заметили нормальную миногу в воде.", "Вы заметили упитанную миногу в воде.", "Водная гладь спокойна.", weights=(30, 30, 20, 20)), 
    "сельдь с берега": hunt4("Вы заметили тощую сельдь в воде.", "Вы заметили нормальную сельдь в воде.", "Вы заметили упитанную сельдь в воде.", "Водная гладь спокойна.", weights=(30, 30, 20, 20)), 
    "чукучана с берега": hunt4("Вы заметили тощего чукучана в воде.", "Вы заметили нормального чукучана в воде.", "Вы заметили упитанного чукучана в воде.", "Водная гладь спокойна.", weights=(30, 20, 20, 30)), 
    "окуня с берега": hunt4("Вы заметили тощего окуня в воде.", "Вы заметили нормального окуня в воде.", "Вы заметили упитанного окуня в воде.", "Водная гладь спокойна.", weights=(30, 20, 20, 30)), 
    "карпа с берега": hunt4("Вы заметили тощего карпа в воде.", "Вы заметили нормального карпа в воде.", "Вы заметили упитанного карпа в воде.", "Водная гладь спокойна.", weights=(30, 20, 20, 30)), 
    "судака с берега": hunt4("Вы заметили тощего судака в воде.", "Вы заметили нормального судака в воде.", "Вы заметили упитанного судака в воде.", "Водная гладь спокойна.", weights=(30, 20, 20, 30)), 
    "щуку с берега": hunt4("Вы заметили тощую щуку в воде.", "Вы заметили нормальную щуку в воде.", "Вы заметили упитанную щуку в воде.", "Водная гладь спокойна.", weights=(30, 20, 20, 20), extra=("Вы, выследив да словив хищную рыбину, не успеваете опомниться, как щука с размаху хлещет вас хвостом по щеке, а затем, скользнув из ослабевших лап, уходит в темные речные глубины, оставив после себя лишь рябь да саднящий след на морде.", 10)), 
    "сома с берега": hunt4("Вы заметили тощего сома в воде.", "Вы заметили нормального сома в воде.", "Вы заметили упитанного сома в воде.", "Водная гладь спокойна.", weights=(20, 20, 20, 40)) 
}

def try_hunt(text):
    if text.startswith(HUNT_PREFIX):
        animal = text[len(HUNT_PREFIX):].strip()
        if animal in HUNT_TARGETS: return random.choices(HUNT_TARGETS[animal]["results"], weights=HUNT_TARGETS[animal]["weights"], k=1)[0]
    if text.startswith(TRACK_PREFIX):
        target = text[len(TRACK_PREFIX):].strip().replace(".", "")
        if target in TRACK_TARGETS: return random.choices(TRACK_TARGETS[target]["results"], weights=TRACK_TARGETS[target]["weights"], k=1)[0]
    return None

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
    player.setdefault("current_location", None)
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
        weeks = int((now - data["last_decay"]) // WEEK_SECONDS)
        if weeks > 0:
            data["percent"] = min(100, data["percent"] + DEADWOOD_INCREASE * weeks)
            data["last_decay"] += weeks * WEEK_SECONDS
            
    for loc, data in player.get("branches", {}).items():
        weeks = int((now - data["last_decay"]) // WEEK_SECONDS)
        if weeks > 0:
            data["percent"] = max(0, data["percent"] - BRANCH_DECAY * weeks)
            data["last_decay"] += weeks * WEEK_SECONDS
            
    for loc, data in player.get("trash", {}).items():
        weeks = int((now - data["last_decay"]) // WEEK_SECONDS)
        if weeks > 0:
            data["percent"] = min(100, data["percent"] + TRASH_INCREASE * weeks)
            data["last_decay"] += weeks * WEEK_SECONDS
            
    for camp, data in player.get("smell", {}).items():
        periods = int((now - data["last_decay"]) // TWO_DAYS_SECONDS)
        if periods > 0:
            data["percent"] = max(0, data["percent"] - SMELL_DECAY * periods)
            data["last_decay"] += periods * TWO_DAYS_SECONDS

# ================== ГЕНЕРАТОРЫ КЛАВИАТУР ==================
def get_repair_menu_kb(location):
    keyboard = VkKeyboard(inline=True)
    keys = list(LOCATIONS[location].keys())
    for i, key in enumerate(keys):
        keyboard.add_callback_button(
            label=LOCATIONS[location][key]["btn"], 
            color=VkKeyboardColor.PRIMARY,
            payload={"action": "repair_select", "loc": location, "key": key}
        )
        if i < len(keys) - 1: keyboard.add_line()
    return keyboard.get_keyboard()

def get_yes_no_kb(action_type, target_id=None):
    keyboard = VkKeyboard(inline=True)
    payload_yes = {"action": "confirm", "value": "yes", "type": action_type}
    payload_no = {"action": "confirm", "value": "no", "type": action_type}
    if target_id: 
        payload_yes["target"] = target_id
        payload_no["target"] = target_id
        
    keyboard.add_callback_button(label="Да", color=VkKeyboardColor.POSITIVE, payload=payload_yes)
    keyboard.add_line()
    keyboard.add_callback_button(label="Нет", color=VkKeyboardColor.NEGATIVE, payload=payload_no)
    return keyboard.get_keyboard()

def get_locations_kb(action_type, locs_dict):
    keyboard = VkKeyboard(inline=True)
    keys = list(locs_dict.keys())
    for i, loc in enumerate(keys):
        keyboard.add_callback_button(
            label=loc, 
            color=VkKeyboardColor.SECONDARY,
            payload={"action": action_type, "target": loc}
        )
        if i < len(keys) - 1: keyboard.add_line()
    return keyboard.get_keyboard()

# ================== ОТПРАВКА И РЕДАКТИРОВАНИЕ ==================
def send_message(peer_id, message, keyboard=None):
    params = {"peer_id": peer_id, "message": message, "random_id": random.randint(1, 2**31 - 1)}
    if keyboard: params["keyboard"] = keyboard
    vk.messages.send(**params)

def edit_message(peer_id, cmid, message, keyboard=None):
    try:
        kb = keyboard if keyboard else '{"buttons": []}' 
        vk.messages.edit(peer_id=peer_id, cmid=cmid, message=message, keyboard=kb)
    except Exception as e:
        print(f"Ошибка при редактировании: {e}")

# ================== ОБРАБОТКА ТЕКСТА ==================
def handle_message(text, player):
    text = text.strip().lower()

    if text in SIMPLE_COMMANDS:
        cmd = SIMPLE_COMMANDS[text]
        return random.choices(cmd["results"], weights=cmd["weights"], k=1)[0], None

    if text == "погода":
        return get_weather(), None

    if "починка" in text and ("речное" in text or "река" in text):
        return "Что хотите проверить?", get_repair_menu_kb("река")
    if "починка" in text and ("грозовое" in text or "гроза" in text):
        return "Что хотите проверить?", get_repair_menu_kb("гроза")

    if "проверить запах границ грозового племени" in text:
        p = player["smell"]["гроза"]["percent"]
        return f"Процент запаха границ Грозового племени составляет — {p}%.\nВы хотите обновить запах границ?", get_yes_no_kb("smell", target_id="гроза")
        
    if "проверить запах границ речного племени" in text:
        p = player["smell"]["река"]["percent"]
        return f"Процент запаха границ Речного племени составляет — {p}%.\nВы хотите обновить запах границ?", get_yes_no_kb("smell", target_id="река")

    hunt_result = try_hunt(text)
    if hunt_result is not None: return hunt_result, None

    if "проверить участок на наличие валежника" in text:
        return "Какой участок вы хотите проверить на наличие валежника?", get_locations_kb("deadwood_select", DEADWOOD_LOCS)
    if "проверить прочность веток" in text:
        return "Где вы хотите проверить прочность веток?", get_locations_kb("branches_select", BRANCH_LOCS)
    if "проверить участок реки на наличие мусора" in text:
        return "Какой участок вы хотите проверить на наличие мусора?", get_locations_kb("trash_select", TRASH_LOCS)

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
        peer_id = event.object.message['peer_id']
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
        
        player = get_player(data, user_id)
        apply_time_changes(player)
        
        if action == "repair_select":
            loc, key = payload["loc"], payload["key"]
            dur = player["buildings"][loc][key]["durability"]
            phrase = LOCATIONS[loc][key]["phrase"]
            msg = f"Прочность {phrase} составляет — {dur}%.\nУкрепить?"
            edit_message(peer_id, cmid, msg, get_yes_no_kb("repair", target_id=f"{loc}|{key}"))
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "deadwood_select":
            loc = payload["target"]
            p = player["deadwood"][loc]["percent"]
            msg = f"Процент заваленности валежником {DEADWOOD_LOCS[loc]} составляет — {p}%.\nОчистить участок?"
            edit_message(peer_id, cmid, msg, get_yes_no_kb("deadwood", target_id=loc))
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "branches_select":
            loc = payload["target"]
            p = player["branches"][loc]["percent"]
            msg = f"Процент прочности веток {BRANCH_LOCS[loc]} составляет — {p}%\nСломать ветку?"
            edit_message(peer_id, cmid, msg, get_yes_no_kb("branches", target_id=loc))
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "trash_select":
            loc = payload["target"]
            p = player["trash"][loc]["percent"]
            msg = f"Процент замусоренности {TRASH_LOCS[loc]} составляет — {p}%.\nОчистить участок?"
            edit_message(peer_id, cmid, msg, get_yes_no_kb("trash", target_id=loc))
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "confirm":
            val, action_type, target = payload["value"], payload["type"], payload.get("target")
            
            if action_type == "repair":
                loc, key = target.split("|")
                phrase = LOCATIONS[loc][key]["phrase"]
                if val == "yes":
                    player["buildings"][loc][key]["durability"] = min(MAX_DURABILITY, player["buildings"][loc][key]["durability"] + REPAIR_BONUS)
                msg = f"Прочность {phrase} составляет — {player['buildings'][loc][key]['durability']}%."
                edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "deadwood":
                grammar_loc = DEADWOOD_LOCS[target]
                if val == "yes":
                    player["deadwood"][target]["percent"] = max(0, player["deadwood"][target]["percent"] - 15)
                    p = player["deadwood"][target]["percent"]
                    if p <= 50:
                        msg = f"Процент заваленности валежником {grammar_loc} составляет — {p}%.\nВы очистили участок. Теперь он выглядит опрятнее."
                        edit_message(peer_id, cmid, msg, None)
                    else:
                        msg = f"Процент заваленности валежником {grammar_loc} составляет — {p}%.\nНа участке остались остатки валежника. Очистить участок?"
                        edit_message(peer_id, cmid, msg, get_yes_no_kb("deadwood", target_id=target))
                else:
                    p = player["deadwood"][target]["percent"]
                    msg = f"Процент заваленности валежником {grammar_loc} составляет — {p}%.\nВы решили не трогать валежник."
                    edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "branches":
                grammar_loc = BRANCH_LOCS[target]
                if val == "yes":
                    player["branches"][target]["percent"] = min(100, player["branches"][target]["percent"] + 5)
                    p = player["branches"][target]["percent"]
                    msg = f"Процент прочности веток {grammar_loc} составляет — {p}%"
                else:
                    p = player["branches"][target]["percent"]
                    msg = f"Процент прочности веток {grammar_loc} составляет — {p}%.\nВы решили не трогать ветку."
                edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "trash":
                grammar_loc = TRASH_LOCS[target]
                if val == "yes":
                    player["trash"][target]["percent"] = max(0, player["trash"][target]["percent"] - 15)
                    p = player["trash"][target]["percent"]
                    if p <= 50:
                        msg = f"Процент замусоренности {grammar_loc} составляет — {p}%.\nВы полностью очистили этот участок реки."
                        edit_message(peer_id, cmid, msg, None)
                    else:
                        msg = f"Процент замусоренности {grammar_loc} составляет — {p}%.\nНа участке остались остатки мусора. Очистить участок?"
                        edit_message(peer_id, cmid, msg, get_yes_no_kb("trash", target_id=target))
                else:
                    p = player["trash"][target]["percent"]
                    msg = f"Процент замусоренности {grammar_loc} составляет — {p}%.\nВы решили не трогать мусор."
                    edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "smell":
                name = "Грозового" if target == "гроза" else "Речного"
                if val == "yes":
                    player["smell"][target]["percent"] = min(100, player["smell"][target]["percent"] + SMELL_REPAIR)
                    p = player["smell"][target]["percent"]
                    msg = f"Обновленный процент запаха границ {name} племени составляет — {p}%."
                else:
                    p = player["smell"][target]["percent"]
                    msg = f"Процент запаха границ {name} племени составляет — {p}%."
                edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        save_data(data)
