DELETE_SECONDS = 21600
CYCLE_SECONDS = 5
STATE_NONE = 0
STATE_NAME = 1
STATE_DIRECTION = 2
STATE_DONE = 3
CHAT_OPTIONS = {
    "37.03.01 Психология": "https://t.me/joinchat/LinkCat",
    "40.03.01 Юриспруденция": "https://t.me/joinchat/Link_Law",
    "38.03.01 Экономика": "https://t.me/joinchat/Link_Eco",
    "38.03.02 Менеджмент": "https://t.me/joinchat/Link_Man",
}
TOKEN = ""


directions = [
    "37.03.01 Психология",
    "40.03.01 Юриспруденция",
    "38.03.01 Экономика",
    "38.03.02 Менеджмент",
]
tmp_students = {}
last_date = None
chunk_size = 200
api_id = None
api_hash = ""
admin_chat_id = None
chats = []
groups = []
user_states = {}
not_verifyed_users = dict()
deleted_users = []
all_participants = dict()
