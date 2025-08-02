import datetime
import os
import threading
import time

import pandas as pd
import telebot
from telethon.tl.functions.messages import GetDialogsRequest
from telethon.tl.types import InputPeerEmpty

from client_bot import *
from my_logger import *
from settings import *

logger.info("Загрузка чатов...")
result = client(
    GetDialogsRequest(
        offset_date=last_date,
        offset_id=0,
        offset_peer=InputPeerEmpty(),
        limit=chunk_size,
        hash=0,
    )
)
chats.extend(result.chats)

logger.info(f"Загружено {len(chats)} чатов из Telegram.")
chats = list(filter(lambda x: x.title in directions, chats))
logger.info(f"Чаты после фильтрации: {len(chats)}. Список: {[x.title for x in chats]}")

for chat in chats:
    try:
        if chat.title in directions:
            groups.append(chat.title)
            logger.info(f"Добавлена группа: {chat.title}")
    except Exception as ex:
        logger.warning(f"Ошибка при обработке чата: {chat} | Исключение: {ex}")
        continue

if os.path.exists("Все_студенты_в_чатах.csv"):
    all_students = pd.read_csv("Все_студенты_в_чатах.csv")
    logger.info("Загружен существующий файл студентов.")
else:
    pd.DataFrame(
        columns=["chat_id", "Фамилия", "Имя", "Отчество", "Чат", "Находится ли в чате?"]
    ).to_csv("Все_студенты_в_чатах.csv")
    all_students = pd.read_csv("Все_студенты_в_чатах.csv")
    logger.info("Создан новый файл для студентов.")

for i in groups:
    all_participants[i] = list(
        map(
            lambda x: x.id,
            list(
                filter(
                    lambda x: x.id not in all_students["chat_id"].values,
                    client.get_participants(i, aggressive=True),
                )
            ),
        )
    )
    logger.info(f"Участники группы {i} успешно получены.")


def background_task():
    logger.info("Фоновый поток запущен.")
    while True:
        tmp_files = []
        for direction in directions:
            if not os.path.exists(direction):
                os.mkdir(direction)
                logger.info(f"Создана папка для направления: {direction}")
            else:
                files = list(filter(lambda x: ".csv" in x, os.listdir(direction)))
                logger.info(f"Найдено {len(files)} CSV файлов в {direction}")
                tmp_files += [pd.read_csv(f"{direction}/{i}") for i in files]
        if len(tmp_files):
            all_users = pd.concat(tmp_files)
            all_users.to_csv("Все_студенты_в_чатах.csv")
            logger.info(
                f"Объединены все пользователи из файлов. Всего: {len(all_users)}"
            )
        else:
            all_users = pd.DataFrame(
                columns=[
                    "chat_id",
                    "Фамилия",
                    "Имя",
                    "Отчество",
                    "Чат",
                    "Находится ли в чате?",
                ]
            )
            all_users.to_csv("Все_студенты_в_чатах.csv")
            logger.info("Пользователи не найдены, создан пустой файл студентов.")
        all_users = pd.read_csv("Все_студенты_в_чатах.csv")
        result = dict()
        for i in all_participants.keys():
            result[datetime.datetime.now()] = {i: all_participants[i]}
        to_remove = []
        for date, direct_data in result.items():
            for direct, students in direct_data.items():
                for student in students:
                    if (
                        student not in all_users["chat_id"].values
                        and student not in deleted_users
                    ):
                        if student not in not_verifyed_users:
                            not_verifyed_users[student] = date + datetime.timedelta(
                                seconds=DELETE_SECONDS
                            )
                            logger.info(
                                f"Пользователь {student} добавлен в список неподтверждённых для направления {direct}"
                            )
                        if 1:  # student != 419270931:
                            try:
                                bot.send_message(
                                    student,
                                    f"Здравствуйте! Вам необходимо подтвердить ваше ФИО для актуализации данных о студентах в чатах направлений. Иначе вы будете удалены с чата {direct} в {not_verifyed_users[student]} Отправьте /start",
                                )
                                logger.info(
                                    f"Отправлено сообщение для подтверждения пользователю {student} (направление {direct})"
                                )
                            except Exception as ex:
                                logger.warning(
                                    f"Не удалось отправить сообщение пользователю {student}: {ex}"
                                )
                            least_time = not_verifyed_users[student]
                            chat_id = list(filter(lambda x: x.title == direct, chats))[
                                0
                            ]
                            if (
                                datetime.datetime.now() - least_time
                                >= datetime.timedelta(seconds=DELETE_SECONDS)
                            ):
                                try:
                                    if (
                                        student != 7640116189
                                    ):  # or student != 419270931:
                                        deleted_users.append(student)
                                        bot.kick_chat_member(-chat_id.id, student)
                                        logger.info(
                                            f"Пользователь {student} удалён из чата {direct}"
                                        )
                                    not_verifyed_users.pop(student)
                                    logger.info(
                                        f"Пользователь {student} удалён из списка неподтверждённых"
                                    )
                                except Exception as ex:
                                    logger.error(
                                        f"Ошибка при удалении пользователя {student}: {ex}"
                                    )
        time.sleep(CYCLE_SECONDS)


def get_main_keyboard():
    keyboard = telebot.types.InlineKeyboardMarkup()
    button_voice = telebot.types.InlineKeyboardButton(
        text="Подать заявку", callback_data="get_voice"
    )
    keyboard.add(button_voice)
    logger.info("Главная клавиатура создана.")
    return keyboard


@bot.message_handler(commands=["start", "help"])
def handle_start_help(message):
    chat_id = message.chat.id
    logger.info(f"Пользователь {chat_id} отправил команду /start или /help")
    if os.path.exists("Все_студенты_в_чатах.csv"):
        all_students = pd.read_csv("Все_студенты_в_чатах.csv")
    else:
        pd.DataFrame(
            columns=[
                "chat_id",
                "Фамилия",
                "Имя",
                "Отчество",
                "Чат",
                "Находится ли в чате?",
            ]
        ).to_csv("Все_студенты_в_чатах.csv")
        all_students = pd.read_csv("Все_студенты_в_чатах.csv")
    if chat_id in all_students["chat_id"]:
        if (
            all_students[all_students["chat_id"] == chat_id]["Чат"].values[0] is None
            or all_students["Находится ли в чате?"] == True
        ):
            user_states[chat_id] = STATE_DONE
            bot.send_message(chat_id, "Вы уже состоите в чате своего направления.")
            logger.info(f"Пользователь {chat_id} уже состоит в чате.")
            return
    tmp_students[chat_id] = {
        "Фамилия": None,
        "Имя": None,
        "Отчество": None,
        "Чат": None,
        "Находится ли в чате?": False,
    }
    logger.info(f"Пользователь {chat_id} начал регистрацию.")
    bot.send_message(
        chat_id,
        "Здравствуйте!\nОбращаем внимание, что добавление студентов происходит в течение 1 рабочего дня.",
        reply_markup=get_main_keyboard(),
    )
    user_states[message.from_user.id] = STATE_NONE


@bot.callback_query_handler(func=lambda call: call.data == "get_voice")
def add_fio(call):
    message = call.message
    chat_id = message.chat.id
    logger.info(f"Пользователь {chat_id} начал подачу заявки.")
    all_students = pd.read_csv("Все_студенты_в_чатах.csv")
    if chat_id in all_students["chat_id"].values:
        if (
            all_students[all_students["chat_id"] == chat_id]["Чат"].values[0] is None
            or all_students["Находится ли в чате?"].values[0] == True
        ):
            user_states[message.from_user.id] = STATE_DONE
            bot.send_message(chat_id, "Вы уже состоите в чате своего направления.")
            logger.info(f"Пользователь {chat_id} уже состоит в чате.")
            return
    bot.send_message(chat_id, f"Введите ФИО")
    user_states[chat_id] = STATE_NAME
    logger.info(f"Пользователь {chat_id} приглашён ввести ФИО.")


@bot.message_handler(
    func=lambda message: user_states.get(message.from_user.id) == STATE_NAME
)
def get_fio(message):
    chat_id = message.chat.id
    logger.info(f"Пользователь {chat_id} ввёл ФИО: {message.text}")
    if not all([x.isalpha() for x in message.text.split()]):
        bot.send_message(
            chat_id, "ФИО должно содержать только буквы. Попробуйте ещё раз."
        )
        logger.warning(f"Пользователь {chat_id} ввёл некорректное ФИО: {message.text}")
        return
    try:
        f, i, o = message.text.split()
    except Exception as ex:
        bot.send_message(
            chat_id,
            "ФИО должно идти в порядке Фамилия Имя Отчество. Попробуйте ещё раз.",
        )
        logger.warning(
            f"Пользователь {chat_id} ввёл ФИО в неверном формате: {message.text}"
        )
        return
    tmp_students[chat_id]["Фамилия"] = f
    tmp_students[chat_id]["Имя"] = i
    tmp_students[chat_id]["Отчество"] = o
    user_states[message.from_user.id] = STATE_DIRECTION
    logger.info(f"ФИО пользователя {chat_id} сохранено: {f} {i} {o}")
    markup = telebot.types.InlineKeyboardMarkup()
    for direction in CHAT_OPTIONS:
        markup.add(
            telebot.types.InlineKeyboardButton(
                direction, callback_data=f"join_{direction}"
            )
        )
    bot.send_message(
        chat_id,
        "Выберите направление, в чат которого хотите вступить:",
        reply_markup=markup,
    )
    logger.info(f"Пользователь {chat_id} приглашён выбрать направление.")


def get_fio_from_chat_id(df, chat_id):
    tmp = df[df["chat_id"] == chat_id]
    return (
        tmp["Фамилия"].values[0]
        + " "
        + tmp["Имя"].values[0]
        + " "
        + tmp["Отчество"].values[0]
    )


def get_group_from_chat_id(df, chat_id):
    tmp = df[df["chat_id"] == chat_id]
    return tmp["Группа"].values[0]


def get_chat_from_chat_id(df, chat_id):
    tmp = df[df["chat_id"] == chat_id]
    return tmp["Чат"].values[0]


@bot.callback_query_handler(func=lambda call: call.data.startswith("join_"))
def get_chat(call):
    chat = call.data[5:]
    chat_id = call.message.chat.id
    logger.info(f"Пользователь {chat_id} выбрал направление {chat}")
    all_students = pd.read_csv("Все_студенты_в_чатах.csv")
    if chat_id in all_students["chat_id"].values:
        if (
            all_students[all_students["chat_id"] == chat_id]["Чат"].values[0] is None
            or all_students["Находится ли в чате?"].values[0] == True
        ):
            user_states[chat_id] = STATE_DONE
            bot.send_message(chat_id, "Вы уже состоите в чате своего направления.")
            logger.info(f"Пользователь {chat_id} уже состоит в чате.")
            return
    tmp_students[chat_id]["Чат"] = chat

    bot.send_message(chat_id, "Вы успешно подали заявку. Ожидайте добавления.")
    user_states[chat_id] = STATE_DONE
    logger.info(f"Заявка пользователя {chat_id} отправлена. Ожидание подтверждения.")

    tmp_student = tmp_students.get(chat_id)
    df = pd.DataFrame([{"chat_id": chat_id, **tmp_student}])
    df.to_csv(f"{get_fio_from_chat_id(df, chat_id)}.csv")
    logger.info(
        f"Данные пользователя {chat_id} сохранены в {get_fio_from_chat_id(df, chat_id)}.csv"
    )
    bot.send_message(
        admin_chat_id,
        f"Студент: {get_fio_from_chat_id(df, chat_id)}\nНаправление: {get_chat_from_chat_id(df, chat_id)}\nОдобрить?\n/approve_{call.from_user.id}",
    )
    logger.info(f"Администратор уведомлён о заявке пользователя {chat_id}")


@bot.message_handler(
    func=lambda message: message.text
    and message.text.startswith("/approve_")
    and message.from_user.id == admin_chat_id
)
def approve_user(message):
    chat_id = int(message.text.split("_")[1])
    logger.info(
        f"Администратор {message.from_user.id} подтверждает пользователя {chat_id}"
    )
    student = tmp_students.get(chat_id)
    if not student:
        bot.reply_to(message, "Нет такой заявки или она уже обработана.")
        logger.warning(
            f"Администратор попытался одобрить несуществующую заявку {chat_id}"
        )
        return
    direction = student.get("Чат")
    if direction:
        invite_link = CHAT_OPTIONS[direction]
        bot.send_message(
            chat_id,
            f"Ваша заявка одобрена! Вот ссылка для вступления в чат направления '{direction}':\n{invite_link}",
        )
        bot.reply_to(message, f"Пользователь {chat_id} приглашён в '{direction}'.")
        student["Находится ли в чате?"] = True
        user_states[chat_id] = STATE_DONE

        if os.path.exists("Все_студенты_в_чатах.csv"):
            df = pd.read_csv("Все_студенты_в_чатах.csv")
        else:
            df = pd.DataFrame(
                columns=[
                    "chat_id",
                    "Фамилия",
                    "Имя",
                    "Отчество",
                    "Чат",
                    "Находится ли в чате?",
                ]
            )
        new_row = pd.DataFrame(
            [
                {
                    "chat_id": chat_id,
                    "Фамилия": student["Фамилия"],
                    "Имя": student["Имя"],
                    "Отчество": student["Отчество"],
                    "Чат": student["Чат"],
                    "Находится ли в чате?": True,
                }
            ]
        )
        df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv(
            f"{new_row['Чат'].values[0]}/{get_fio_from_chat_id(df, chat_id)}.csv",
            index=False,
        )
        logger.info(f"Пользователь {chat_id} приглашён в группу '{direction}'.")
        os.remove(f"{get_fio_from_chat_id(new_row, chat_id)}.csv")
        del tmp_students[chat_id]
    else:
        bot.reply_to(message, "Нет такой заявки или она уже обработана.")
        logger.warning(
            f"Администратор попытался одобрить заявку пользователя {chat_id}, но направление не найдено."
        )


def main():
    logger.info("Бот запущен.")
    threading.Thread(target=background_task, daemon=True).start()
    bot.infinity_polling()


if __name__ == "__main__":
    main()
