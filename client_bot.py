import telebot
from telethon.sync import TelegramClient

from settings import TOKEN, api_hash, api_id

client = TelegramClient("check_users", api_id, api_hash)
client.start()
bot = telebot.TeleBot(TOKEN, parse_mode=None)
