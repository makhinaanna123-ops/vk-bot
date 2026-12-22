

    if text.startswith("переход от ") and " до " in text:
        parts = text[10:].split(" до ")
        if len(parts) == 2:
            from_loc = parts[0].strip()
            to_loc = parts[1].strip().capitalize()

            res = vk.messages.send(
                peer_id=peer_id,
                message=f"Вы движетесь от {from_loc} к {to_loc}. Осталось 15 мин до прибытия.",
                random_id=random.randint(1, 2 ** 31 - 1)
            )
            threading.Thread(target=transition_timer, args=(peer_id, res['message_id'], to_loc)).start()
            return None, None
        else:
            return "Неверный формат. Напиши: переход от [Локация] до [Локация]", None

    if "починка" in text and ("речное" in text or "река" in text):
        return "Что хотите проверить?", get_repair_menu_kb("река")
    if "починка" in text and ("грозовое" in text or "гроза" in text):
        return "Что хотите проверить?", get_repair_menu_kb("гроза")

    if "проверить запах границ грозового племени" in text:
        p = player["smell"]["гроза"]["percent"]
        msg = f"Процент запаха границ Грозового племени составляет — {p}%."
        if p <= 60:
            msg += "\nЗапах выветрился. На территорию может проникнуть чужак."
        msg += "\nВы хотите обновить запах границ?"
        return msg, get_yes_no_kb("smell", target_id="гроза")

    if "проверить запах границ речного племени" in text:
        p = player["smell"]["река"]["percent"]
        msg = f"Процент запаха границ Речного племени составляет — {p}%."
        if p <= 60:
            msg += "\nЗапах выветрился. На территорию может проникнуть чужак."
        msg += "\nВы хотите обновить запах границ?"
        return msg, get_yes_no_kb("smell", target_id="река")

    if "проверить участок на наличие валежника" in text:
        return "Какой участок вы хотите проверить?", get_locations_kb("deadwood_select", DEADWOOD_LOCS)
    if "проверить участок на наличие ломких веток" in text:
        return "Где вы хотите проверить прочность веток?", get_locations_kb("branches_select", BRANCH_LOCS)
    if "проверить участок реки на наличие мусора" in text:
        return "Какой участок вы хотите проверить?", get_locations_kb("trash_select", TRASH_LOCS)

    return None, None


vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, group_id=GROUP_ID)

print("Бот запущен и слушает сообщения...")
data = load_data()

for event in longpoll.listen():
    if event.type == VkBotEventType.MESSAGE_NEW:
        message_data = event.object.message

        text = message_data.get('text', '')
        peer_id = message_data.get('peer_id')
        user_id = message_data.get('from_id')

        if not peer_id:
            print("Не удалось получить peer_id:", event.object)
            continue

        player = get_player(data, user_id)
        apply_time_changes(player)
        answer, kb = handle_message(text, player, peer_id)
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

        if action == "confirm":
            val, action_type = payload["value"], payload["type"]

            if action_type == "hunt_40":
                if val == "yes":
                    animal = HUNT_DATA[player["selected"]]
                    res = random.choices(animal["territory"]["results"], weights=animal["territory"]["weights"], k=1)[0]
                    edit_message(peer_id, cmid, res, None)
                else:
                    edit_message(peer_id, cmid, "Вы решили не преследовать добычу.", None)
                player["step"] = "idle"
                player["selected"] = None

            elif action_type == "hunt_30":
                if val == "yes":
                    player["step"] = "hunt_30_catch"
                    animal = HUNT_DATA[player["selected"]]
                    msg = f"{animal['nom'].capitalize()} беззаботно расхаживала вдоль границы вражеского племени, не подозревая, что беда уже подкрадывается к ней на мягких лапах.\nХотите попытаться поймать {animal['nom']}?"
                    edit_message(peer_id, cmid, msg, get_yes_no_kb("hunt_30_catch"))
                else:
                    edit_message(peer_id, cmid,
                                 "Вы решили не переступать границу, чтобы не навлечь беду. Одна попытка охоты потрачена впустую.",
                                 None)
                    player["step"] = "idle"
                    player["selected"] = None

            elif action_type == "hunt_30_catch":
                if val == "yes":
                    animal = HUNT_DATA[player["selected"]]
                    res = random.choices(animal["border"]["results"], weights=animal["border"]["weights"], k=1)[0]
                    edit_message(peer_id, cmid, res, None)
                else:
                    edit_message(peer_id, cmid,
                                 "Вы решили не переступать границу, чтобы не навлечь беду. Одна попытка охоты потрачена впустую.",
                                 None)
                player["step"] = "idle"
                player["selected"] = None

            elif action_type == "repair":
                loc, key = target.split("|")
                phrase = LOCATIONS[loc][key]["phrase"]
                if val == "yes":
                    player["buildings"][loc][key]["durability"] = min(MAX_DURABILITY, player["buildings"][loc][key][
                        "durability"] + REPAIR_BONUS)
                msg = f"Прочность {phrase} составляет — {player['buildings'][loc][key]['durability']}%."
                edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "deadwood":
                grammar_loc = DEADWOOD_LOCS[target]
                if val == "yes":
                    add_val = random.randint(8, 10)
                    player["deadwood"][target]["percent"] = min(100, player["deadwood"][target]["percent"] + add_val)
                    p = player["deadwood"][target]["percent"]
                    msg = f"Процент очищенности {grammar_loc} составляет — {p}%."
                    if p < 60:
                        msg += "\nС 60% считается что участок сильно замусорен и подлежит полной очистке."
                    msg += "\nОчистить участок?"
                    edit_message(peer_id, cmid, msg, get_yes_no_kb("deadwood", target_id=target))
                else:
                    p = player["deadwood"][target]["percent"]
                    msg = f"Процент очищенности {grammar_loc} составляет — {p}%.\nВы решили не трогать валежник."
                    edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "branches":
                grammar_loc = BRANCH_LOCS[target]
                if val == "yes":
                    add_val = random.randint(8, 10)
                    player["branches"][target]["percent"] = min(100, player["branches"][target]["percent"] + add_val)
                    p = player["branches"][target]["percent"]
                    msg = f"Процент прочности веток {grammar_loc} составляет — {p}%\nСломать ветку?"
                    edit_message(peer_id, cmid, msg, get_yes_no_kb("branches", target_id=target))
                else:
                    p = player["branches"][target]["percent"]
                    msg = f"Процент прочности веток {grammar_loc} составляет — {p}%.\nВы решили не трогать ветку."
                    edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "trash":
                grammar_loc = TRASH_LOCS[target]
                if val == "yes":
                    add_val = random.randint(8, 10)
                    player["trash"][target]["percent"] = min(100, player["trash"][target]["percent"] + add_val)
                    p = player["trash"][target]["percent"]
                    msg = f"Процент очищенности {grammar_loc} составляет — {p}%."
                    if p < 60:
                        msg += "\nС 60% считается что участок сильно замусорен и подлежит полной очистке."
                    msg += "\nОчистить участок?"
                    edit_message(peer_id, cmid, msg, get_yes_no_kb("trash", target_id=target))
                else:
                    p = player["trash"][target]["percent"]
                    msg = f"Процент очищенности {grammar_loc} составляет — {p}%.\nВы решили не трогать мусор."
                    edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

            elif action_type == "smell":
                name = "Грозового" if target == "гроза" else "Речного"
                if val == "yes":
                    add_val = random.randint(5, 8)
                    player["smell"][target]["percent"] = min(100, player["smell"][target]["percent"] + add_val)
                    p = player["smell"][target]["percent"]
                    msg = f"Обновленный процент запаха границ {name} племени составляет — {p}%."
                    if p <= 60:
                        msg += "\nЗапах выветрился. На территорию может проникнуть чужак."
                    msg += "\nВы хотите обновить запах границ?"
                    edit_message(peer_id, cmid, msg, get_yes_no_kb("smell", target_id=target))
                else:
                    p = player["smell"][target]["percent"]
                    msg = f"Процент запаха границ {name} племени составляет — {p}%."
                    edit_message(peer_id, cmid, msg, None)
                vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "repair_select":
            loc, key = payload["loc"], payload["key"]
            dur = player["buildings"][loc][key]["durability"]
            phrase = LOCATIONS[loc][key]["phrase"]
            msg = f"Процент {phrase} составляет — {dur}%.\nУкрепить?"
            edit_message(peer_id, cmid, msg, get_yes_no_kb("repair", target_id=f"{loc}|{key}"))
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "deadwood_select":
            loc = payload["target"]
            p = player["deadwood"][loc]["percent"]
            msg = f"Процент очищенности {DEADWOOD_LOCS[loc]} составляет — {p}%."
            if p < 60:
                msg += "\nС 60% считается что участок сильно замусорен и подлежит полной очистке."
            msg += "\nОчистить участок?"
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
            msg = f"Процент очищенности {TRASH_LOCS[loc]} составляет — {p}%."
            if p < 60:
                msg += "\nС 60% считается что участок сильно замусорен и подлежит полной очистке."
            msg += "\nОчистить участок?"
            edit_message(peer_id, cmid, msg, get_yes_no_kb("trash", target_id=loc))
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "plant_care":
            tribe = payload.get("tribe")
            plant_key = payload.get("plant")
            care = payload.get("care")
            pl = player.get("plants", {}).get(tribe, {}).get(plant_key)

            if pl:
                if pl["growth"] < 100:
                    add_val = random.randint(5, 8)
                    pl["growth"] = min(100, pl["growth"] + add_val)

                if pl["growth"] >= 100:
                    edit_message(peer_id, cmid, f"Вы успешно вырастили {pl['name']}.", None)
                else:
                    if care == "water":
                        msg = f"Вы полили {pl['name']}. Текущий процент роста составляет — {pl['growth']}%."
                    else:
                        msg = f"Вы разрыхлили землю у {pl['name']}. Текущий процент роста составляет — {pl['growth']}%."
                    edit_message(peer_id, cmid, msg, get_plant_care_kb(tribe, plant_key))
            else:
                edit_message(peer_id, cmid, "Растение не найдено.", None)

            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "fish_water":
            fish = FISH_DATA[target]
            res = random.choices(fish["water"]["results"], weights=fish["water"]["weights"], k=1)[0]
            edit_message(peer_id, cmid, res, None)
            player["step"] = "idle"
            player["selected"] = None
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        elif action == "fish_shore":
            fish = FISH_DATA[target]
            res = random.choices(fish["water"]["results"], weights=fish["water"]["weights"], k=1)[0]
            edit_message(peer_id, cmid, res, None)
            player["step"] = "idle"
            player["selected"] = None
            vk.messages.sendMessageEventAnswer(event_id=event.object.event_id, user_id=user_id, peer_id=peer_id)

        save_data(data)
