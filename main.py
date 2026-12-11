import json
import math
import os
import random
import socket
import struct
import tempfile
import threading
import time
import wave

IS_ANDROID = "ANDROID_ARGUMENT" in os.environ

from kivy.config import Config
if not IS_ANDROID:
    Config.set("graphics", "width", "1024")
    Config.set("height" if False else "graphics", "height", "640")
    Config.set("input", "mouse", "mouse,multitouch_on_demand")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Quad, Rectangle, RoundedRectangle, Triangle
from kivy.uix.widget import Widget

try:
    from kivy.core.audio import SoundLoader
except Exception:
    SoundLoader = None

# === ОРУЖИЕ ===
WEAPONS = [
    {
        "id": "spear", "name": "Копьё", "short": "КОПЬЁ",
        "cost": 0, "unlocked": True, "dmg": 3, "cooldown": 4.0, "cd_left": 0.0,
        "max_ammo": 5, "ammo": 5, "reload_spd": 0.06,
        "speed": 15.0, "gravity": 0.35, "pellets": 1, "spread": 0.0, "pierce": True,
    },
    {
        "id": "bow", "name": "Лук", "short": "ЛУК",
        "cost": 8, "unlocked": False, "dmg": 2, "cooldown": 2.0, "cd_left": 0.0,
        "max_ammo": 10, "ammo": 10, "reload_spd": 0.055,
        "speed": 19.0, "gravity": 0.18, "pellets": 1, "spread": 0.0, "pierce": False,
    },
    {
        "id": "rifle", "name": "Винтовка", "short": "ВИНТ.",
        "cost": 15, "unlocked": False, "dmg": 3, "cooldown": 0.0, "cd_left": 0.0,
        "max_ammo": 8, "ammo": 8, "reload_spd": 0.045,
        "speed": 25.0, "gravity": 0.0, "pellets": 1, "spread": 0.0, "pierce": False,
    },
    {
        "id": "shotgun", "name": "Дробовик", "short": "ДРОБ.",
        "cost": 25, "unlocked": False, "dmg": 1, "cooldown": 0.0, "cd_left": 0.0,
        "max_ammo": 6, "ammo": 6, "reload_spd": 0.035,
        "speed": 20.0, "gravity": 0.0, "pellets": 4, "spread": 0.16, "pierce": False,
    },
    {
        "id": "boomerang", "name": "Бумеранг", "short": "БУМЕР.",
        "cost": 20, "unlocked": False, "dmg": 2, "cooldown": 0.8, "cd_left": 0.0,
        "max_ammo": 6, "ammo": 6, "reload_spd": 0.06,
        "speed": 16.0, "gravity": 0.0, "pellets": 1, "spread": 0.0, "pierce": True,
    },
    {
        "id": "rocket", "name": "Ракетница", "short": "РАКЕТА",
        "cost": 35, "unlocked": False, "dmg": 4, "cooldown": 1.5, "cd_left": 0.0,
        "max_ammo": 4, "ammo": 4, "reload_spd": 0.04,
        "speed": 14.0, "gravity": 0.08, "pellets": 1, "spread": 0.0, "pierce": False,
    },
]

# === УРОВНИ ===
LEVEL_ORDER = ["savanna", "winter", "mountains"]
LEVELS = {
    "savanna": {
        "title": "Саванна",
        "animal_name": "Африканский слон",
        "size_label": "Средний • 100 HP",
        "trait_label": "2x Прыжок • Умение: Вихрь",
        "animal": "african",
        "scale": 1.0,
        "base_hp": 100,
        "max_jumps": 2,
        "ability_name": "ВИХРЬ",
        "ability_cd": 12.0,
        "ability_dur": 2.0,
        "card_bg": "#4A2C18",
        "card_accent": "#F4A261",
        "sky_bands": ["#E07A5F", "#EE9B5B", "#F4B860", "#F9D689", "#FCE6A8"],
        "cloud_color": "#FFF1D0",
        "sun_halo": "#FDE49E",
        "sun_core": "#FFF3B0",
        "hill1": "#C98A42",
        "hill2": "#BA7B34",
        "ground1": "#D4A338",
        "ground2": "#C7942E",
        "tuft_colors": ["#9E741E", "#B5892A", "#855E14", "#C49A38"],
        "dust_color": "#E8C67D",
        "shadow_color": "#A67A28",
        "obs_kinds": ["rock", "log", "bush"],
    },
    "winter": {
        "title": "Зима",
        "animal_name": "Мамонт",
        "size_label": "Самый большой • 120 HP",
        "trait_label": "Умение: Рёв мамонта (КД 12с)",
        "animal": "mammoth",
        "scale": 1.28,
        "base_hp": 120,
        "max_jumps": 1,
        "ability_name": "РЁВ",
        "ability_cd": 12.0,
        "ability_dur": 0.0,
        "card_bg": "#1D3557",
        "card_accent": "#A8DADC",
        "sky_bands": ["#3D5A80", "#5C7FA3", "#89A8C9", "#B8D0E6", "#DCEBF7"],
        "cloud_color": "#FFFFFF",
        "sun_halo": "#E8F4FC",
        "sun_core": "#FFFFFF",
        "hill1": "#B8C9D9",
        "hill2": "#9BB1C7",
        "ground1": "#EBF4FA",
        "ground2": "#D3E4F0",
        "tuft_colors": ["#8AA4B8", "#9DB8CC", "#7690A6"],
        "dust_color": "#FFFFFF",
        "shadow_color": "#9BB2C7",
        "obs_kinds": ["ice", "snowdrift", "frozen_log"],
    },
    "mountains": {
        "title": "Горы",
        "animal_name": "Индийский слон",
        "size_label": "Самый мал. • 75 HP",
        "trait_label": "Умение: Прятки 5с (КД 15с)",
        "animal": "indian",
        "scale": 0.74,
        "base_hp": 75,
        "max_jumps": 1,
        "ability_name": "ПРЯТКИ",
        "ability_cd": 15.0,
        "ability_dur": 5.0,
        "card_bg": "#2B3A42",
        "card_accent": "#7AE582",
        "sky_bands": ["#3A7CA5", "#5B9EC4", "#81BBD9", "#AED6EA", "#D7ECF5"],
        "cloud_color": "#FFFFFF",
        "sun_halo": "#FFF0B5",
        "sun_core": "#FFF8D6",
        "hill1": "#6C7A89",
        "hill2": "#52606D",
        "ground1": "#7B8C5B",
        "ground2": "#657548",
        "tuft_colors": ["#4D5E33", "#5F7340", "#8D99AE", "#6D7A50"],
        "dust_color": "#B8BFA8",
        "shadow_color": "#4F5C38",
        "obs_kinds": ["rock", "boulder", "pine_stump"],
    },
}

LEVEL_BOSSES = {
    "savanna": [
        {"kind": "eagle", "mode": "air", "name": "ГИГАНТСКИЙ ОРЁЛ", "short": "Орёл", "hp": 18, "hp_step": 8, "reward": 15, "proj": "feather", "fx_col": "#FFD166"},
        {"kind": "hippo", "mode": "ground", "name": "СВИРЕПЫЙ БЕГЕМОТ", "short": "Бегемот", "hp": 24, "hp_step": 10, "reward": 25, "proj": "boulder", "fx_col": "#6D597A"},
        {"kind": "rhino", "mode": "ground", "name": "ГРОЗНЫЙ НОСОРОГ", "short": "Носорог", "hp": 30, "hp_step": 12, "reward": 32, "proj": "horn_rock", "fx_col": "#8D99AE"},
    ],
    "winter": [
        {"kind": "snow_owl", "mode": "air", "name": "ЛЕДЯНАЯ СОВА", "short": "Сова", "hp": 20, "hp_step": 8, "reward": 18, "proj": "icicle", "fx_col": "#90E0EF"},
        {"kind": "yeti", "mode": "ground", "name": "СНЕЖНЫЙ ЙЕТИ", "short": "Йети", "hp": 26, "hp_step": 10, "reward": 28, "proj": "snowball", "fx_col": "#DCEBF7"},
        {"kind": "polar_bear", "mode": "ground", "name": "ЛЕДЯНОЙ МЕДВЕДЬ", "short": "Медведь", "hp": 32, "hp_step": 12, "reward": 35, "proj": "ice_shard", "fx_col": "#4CC9F0"},
    ],
    "mountains": [
        {"kind": "condor", "mode": "air", "name": "ГИГАНТСКИЙ КОНДОР", "short": "Кондор", "hp": 19, "hp_step": 8, "reward": 16, "proj": "stone_feather", "fx_col": "#ADB5BD"},
        {"kind": "leopard", "mode": "ground", "name": "СНЕЖНЫЙ БАРС", "short": "Барс", "hp": 23, "hp_step": 10, "reward": 25, "proj": "rock_shot", "fx_col": "#E5E5E5"},
        {"kind": "wyvern", "mode": "air", "name": "ГОРНАЯ ВИВЕРНА", "short": "Виверна", "hp": 29, "hp_step": 12, "reward": 34, "proj": "fireball", "fx_col": "#FF6B35"},
    ],
}
ALL_BOSSES_RUSH = (
    LEVEL_BOSSES["savanna"] + LEVEL_BOSSES["winter"] + LEVEL_BOSSES["mountains"]
)

# === СОСТОЯНИЕ ИГРЫ И СЕТИ ===
win_w, win_h = 1024, 640

cur_level = "savanna"
screen_mode = "start_menu"  # start_menu, level_select, lan_menu, lan_host_lobby, lan_join, lan_client_lobby, playing
menu_open = True
can_resume = False
score = 0
game_over = False
paused = False
shop_open = False

shield_spawn_cd = 240
mouse_x, mouse_y = 500.0, 260.0
current_sc = 1.0
t = 0.0
last_tick = time.monotonic()
shake_timer = 0
shake_mag = 0.0
explosions = []


def trigger_shake(frames=8, mag=5.0):
    global shake_timer, shake_mag
    shake_timer = max(shake_timer, int(frames))
    shake_mag = max(shake_mag, float(mag))

PLAYER_COLORS = ["#C0392B", "#2A9D8F", "#3A86FF", "#F77F00"]
ANIMAL_TO_LVL = {"african": "savanna", "mammoth": "winter", "indian": "mountains"}
ELE_ORDER = ["african", "mammoth", "indian"]
ELE_NAMES = {"african": "Афр. слон", "mammoth": "Мамонт", "indian": "Инд. слон"}
TCP_PORT = 5055
UDP_PORT = 5056
MAX_NET_BUF = 65536

net_mode = "solo"  # solo, host, client
room_mode = "coop"  # coop, duel
duel_winner = -1
duel_score = [0, 0]
duel_target_wins = 3
pin_required = False
room_pin = "1234"
pin_input = ""
pending_join_room = None
sound_enabled = True
music_enabled = True
vibration_enabled = True
boss_rush_mode = False
new_record_flag = False
_sfx_cache = {}
_sfx_ready = False
_music_cache = {}
_music_ready = False
_cur_music_name = None
_cur_music_snd = None
_vibrator_svc = None
_vibrator_checked = False

SKINS = [
    {"id": "default", "name": "Обычный", "desc": "Базовый наездник", "unlock_txt": "Открыт сразу", "col": "#D4AE72"},
    {"id": "shades", "name": "Очки", "desc": "Тёмные крутые очки", "unlock_txt": "Сбить 15 птиц", "col": "#4CC9F0"},
    {"id": "pirate", "name": "Пират", "desc": "Пиратская треуголка", "unlock_txt": "Одолеть 1 босса", "col": "#E63946"},
    {"id": "crown", "name": "Корона", "desc": "Золотая корона", "unlock_txt": "1 дуэль или 100 оч.", "col": "#FFD700"},
    {"id": "neon", "name": "Неон", "desc": "Светящийся шарф", "unlock_txt": "80 оч. (Зима/Горы)", "col": "#00F5D4"},
    {"id": "gold", "name": "Золотой", "desc": "Золотой слон!", "unlock_txt": "3 босса или 3 дуэли", "col": "#FFB703"},
]
SKIN_IDS = [s["id"] for s in SKINS]

ACHIEVEMENTS = [
    {"id": "hunter", "name": "Охотник", "desc": "Сбить 15 птиц", "check": lambda d: d["total_birds"] >= 15},
    {"id": "boss1", "name": "Гроза боссов", "desc": "Победить 1 босса", "check": lambda d: d["bosses_killed"] >= 1},
    {"id": "duelist", "name": "Дуэлянт", "desc": "Победить в Дуэли", "check": lambda d: d["duel_wins"] >= 1},
    {"id": "hundred", "name": "Сотня!", "desc": "Набрать 100 очков", "check": lambda d: max(d["best_scores"].values() or [0]) >= 100},
    {"id": "master", "name": "Босс-мастер", "desc": "Победить 5 боссов", "check": lambda d: d["bosses_killed"] >= 5},
]


def _default_progress():
    return {
        "best_scores": {"savanna": 0, "winter": 0, "mountains": 0, "boss_rush": 0},
        "bosses_killed": 0,
        "duel_wins": 0,
        "total_birds": 0,
        "unlocked_skins": ["default"],
        "equipped_skin": "default",
        "achievements": [],
    }


progress_data = _default_progress()


def _get_save_path():
    try:
        get_app = getattr(App, "get_running_app", None)
        app = get_app() if callable(get_app) else None
        if app is not None and getattr(app, "user_data_dir", None):
            os.makedirs(app.user_data_dir, exist_ok=True)
            return os.path.join(app.user_data_dir, "ele_save.json")
    except Exception:
        pass
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        if os.access(base, os.W_OK):
            return os.path.join(base, "ele_save.json")
    except Exception:
        pass
    return os.path.join(tempfile.gettempdir(), "ele_savanna_save.json")


def load_progress():
    global progress_data
    d = _default_progress()
    try:
        path = _get_save_path()
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                bs = raw.get("best_scores", {})
                if isinstance(bs, dict):
                    for k in d["best_scores"]:
                        d["best_scores"][k] = max(0, int(bs.get(k, 0)))
                d["bosses_killed"] = max(0, int(raw.get("bosses_killed", 0)))
                d["duel_wins"] = max(0, int(raw.get("duel_wins", 0)))
                d["total_birds"] = max(0, int(raw.get("total_birds", 0)))
                us = [s for s in raw.get("unlocked_skins", []) if s in SKIN_IDS]
                if "default" not in us:
                    us.insert(0, "default")
                d["unlocked_skins"] = us
                eq = raw.get("equipped_skin", "default")
                d["equipped_skin"] = eq if eq in us else "default"
                d["achievements"] = [a for a in raw.get("achievements", []) if isinstance(a, str)]
    except Exception:
        pass
    progress_data = d
    return d


def save_progress():
    try:
        path = _get_save_path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(progress_data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def check_progress_unlocks(announce=True):
    changed = False
    d = progress_data
    rules = [
        ("shades", d["total_birds"] >= 15),
        ("pirate", d["bosses_killed"] >= 1),
        ("crown", d["duel_wins"] >= 1 or max(d["best_scores"].values() or [0]) >= 100),
        ("neon", max(d["best_scores"].get("winter", 0), d["best_scores"].get("mountains", 0)) >= 80),
        ("gold", d["bosses_killed"] >= 3 or d["duel_wins"] >= 3),
    ]
    for sid, cond in rules:
        if cond and sid not in d["unlocked_skins"]:
            d["unlocked_skins"].append(sid)
            changed = True
            if announce:
                sname = next((s["name"] for s in SKINS if s["id"] == sid), sid)
                floating_texts.append({"x": win_w / 2, "y": win_h * 0.28, "text": f"НОВЫЙ СКИН: {sname}!", "color": "#FFD700", "life": 45})
                play_sfx("coin")
    for ach in ACHIEVEMENTS:
        aid = ach["id"]
        if aid not in d["achievements"] and ach["check"](d):
            d["achievements"].append(aid)
            changed = True
            if announce:
                floating_texts.append({"x": win_w / 2, "y": win_h * 0.34, "text": f"ДОСТИЖЕНИЕ: {ach['name']}!", "color": "#7AE582", "life": 45})
                play_sfx("coin")
    if changed:
        save_progress()


def record_score_progress():
    global new_record_flag
    if net_mode == "client":
        return
    key = "boss_rush" if boss_rush_mode else cur_level
    if score > progress_data["best_scores"].get(key, 0):
        if not new_record_flag and progress_data["best_scores"].get(key, 0) > 0:
            floating_texts.append({"x": win_w / 2, "y": win_h * 0.22, "text": "НОВЫЙ РЕКОРД!", "color": "#FFD700", "life": 40})
        new_record_flag = True
        progress_data["best_scores"][key] = score
        save_progress()
    check_progress_unlocks(announce=True)


def equip_skin(skin_id):
    if skin_id not in progress_data["unlocked_skins"]:
        return False
    progress_data["equipped_skin"] = skin_id
    save_progress()
    with net_lock:
        lp = get_local_player()
        lp["skin"] = skin_id
    if net_mode == "client":
        lan_send_client({"type": "set_skin", "skin": skin_id})
    elif net_mode == "host":
        lan_broadcast_lobby()
    return True


load_progress()


def trigger_vibrate(ms=45):
    global _vibrator_svc, _vibrator_checked
    if not vibration_enabled or not IS_ANDROID:
        return
    try:
        if not _vibrator_checked:
            _vibrator_checked = True
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            act = PythonActivity.mActivity
            if act is not None:
                _vibrator_svc = act.getSystemService(Context.VIBRATOR_SERVICE)
        if _vibrator_svc is not None:
            _vibrator_svc.vibrate(int(ms))
    except Exception:
        pass
local_pid = 0
next_pid = 1
net_lock = threading.Lock()
host_ip_str = "127.0.0.1"
host_port_actual = TCP_PORT
host_srv_sock = None
host_clients = {}  # pid -> {"sock": sock, "lock": lock}
client_sock = None
client_send_lock = threading.Lock()
net_running = False
disco_running = False
disco_sock = None
lan_rooms = {}  # ip -> {"ip": ip, "port": port, "level": lvl, "count": n, "started": bool, "seen": ts}
ip_input = ""
lan_status = ""
pending_net_state = None
last_net_send = 0.0
last_aim_send = 0.0
net_state_seq = 0


def _write_wav(path, samples, sr=22050):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for v in samples:
            iv = max(-32767, min(32767, int(v * 32767)))
            frames.extend(struct.pack("<h", iv))
        wf.writeframes(bytes(frames))


def _gen_sfx_samples(name, sr=22050):
    out = []
    if name == "jump":
        n = int(sr * 0.14)
        for i in range(n):
            p = i / n
            f = 210 + 360 * p
            out.append(0.32 * (1.0 - p) * math.sin(2 * math.pi * f * (i / sr)))
    elif name == "spear":
        n = int(sr * 0.14)
        for i in range(n):
            p = i / n
            f = 520 - 300 * p
            out.append(0.28 * (1.0 - p) * (0.6 * math.sin(2 * math.pi * f * (i / sr)) + 0.4 * random.uniform(-1, 1)))
    elif name == "bow":
        n = int(sr * 0.12)
        for i in range(n):
            p = i / n
            f = 680 - 360 * p
            out.append(0.30 * (1.0 - p) * math.sin(2 * math.pi * f * (i / sr)))
    elif name == "rifle":
        n = int(sr * 0.11)
        for i in range(n):
            p = i / n
            env = (1.0 - p) ** 2
            out.append(0.45 * env * (0.5 * math.sin(2 * math.pi * 160 * (i / sr)) + 0.5 * random.uniform(-1, 1)))
    elif name == "shotgun":
        n = int(sr * 0.22)
        for i in range(n):
            p = i / n
            env = (1.0 - p) ** 1.6
            out.append(0.55 * env * (0.4 * math.sin(2 * math.pi * 95 * (i / sr)) + 0.6 * random.uniform(-1, 1)))
    elif name == "boomerang":
        n = int(sr * 0.24)
        for i in range(n):
            p = i / n
            env = math.sin(math.pi * p) * (0.6 + 0.4 * math.sin(2 * math.pi * 14 * p))
            out.append(0.28 * env * math.sin(2 * math.pi * 340 * (i / sr)))
    elif name == "rocket":
        n = int(sr * 0.22)
        for i in range(n):
            p = i / n
            f = 180 + 260 * p
            out.append(0.36 * (1.0 - p * 0.7) * (0.4 * math.sin(2 * math.pi * f * (i / sr)) + 0.6 * random.uniform(-1, 1)))
    elif name == "boom":
        n = int(sr * 0.34)
        for i in range(n):
            p = i / n
            env = (1.0 - p) ** 1.5
            f = 120 - 80 * p
            out.append(0.65 * env * (0.5 * math.sin(2 * math.pi * f * (i / sr)) + 0.5 * random.uniform(-1, 1)))
    elif name == "coin":
        n = int(sr * 0.15)
        for i in range(n):
            p = i / n
            f = 880 if p < 0.4 else 1320
            out.append(0.26 * (1.0 - p * 0.8) * math.sin(2 * math.pi * f * (i / sr)))
    elif name == "hit":
        n = int(sr * 0.14)
        for i in range(n):
            p = i / n
            out.append(0.45 * (1.0 - p) * math.sin(2 * math.pi * (150 - 90 * p) * (i / sr)))
    elif name == "boss":
        n = int(sr * 0.36)
        for i in range(n):
            p = i / n
            f = 180 if int(p * 4) % 2 == 0 else 240
            out.append(0.35 * (1.0 - p * 0.4) * math.sin(2 * math.pi * f * (i / sr)))
    else:  # roar
        n = int(sr * 0.28)
        for i in range(n):
            p = i / n
            f = 140 - 65 * p
            out.append(0.42 * (1.0 - p) * (0.65 * math.sin(2 * math.pi * f * (i / sr)) + 0.35 * random.uniform(-1, 1)))
    return out


def _ensure_sfx():
    global _sfx_ready
    if _sfx_ready:
        return
    _sfx_ready = True
    if SoundLoader is None:
        return
    try:
        sfx_dir = os.path.join(tempfile.gettempdir(), "ele_savanna_sfx")
        os.makedirs(sfx_dir, exist_ok=True)
        for name in ("jump", "spear", "bow", "rifle", "shotgun", "boomerang", "rocket", "boom", "coin", "hit", "boss", "roar"):
            path = os.path.join(sfx_dir, f"{name}.wav")
            if not os.path.exists(path):
                _write_wav(path, _gen_sfx_samples(name))
            snd = SoundLoader.load(path)
            if snd is not None:
                _sfx_cache[name] = snd
    except Exception:
        pass


def play_sfx(name):
    if not sound_enabled:
        return
    if not _sfx_ready:
        _ensure_sfx()
    snd = _sfx_cache.get(name)
    if snd is not None:
        try:
            snd.play()
        except Exception:
            pass


def _gen_music_samples(track, sr=11025):
    dur = 3.2
    n = int(sr * dur)
    fade = int(sr * 0.04)
    if track == "savanna":
        notes = [220, 261.63, 293.66, 329.63, 392.0, 329.63, 293.66, 261.63]
        bass = 110.0
    elif track == "winter":
        notes = [329.63, 392.0, 493.88, 523.25, 493.88, 392.0, 329.63, 293.66]
        bass = 164.81
    elif track == "mountains":
        notes = [293.66, 349.23, 440.0, 523.25, 440.0, 392.0, 349.23, 293.66]
        bass = 146.83
    else:
        notes = [261.63, 329.63, 392.0, 523.25, 392.0, 329.63, 293.66, 329.63]
        bass = 130.81
    step_n = max(1, n // len(notes))
    out = []
    for i in range(n):
        idx = min(len(notes) - 1, i // step_n)
        local_p = (i % step_n) / step_n
        env = math.sin(math.pi * min(1.0, local_p * 1.1))
        t_s = i / sr
        f = notes[idx]
        val = 0.11 * env * (math.sin(2 * math.pi * f * t_s) + 0.25 * math.sin(4 * math.pi * f * t_s))
        val += 0.07 * math.sin(2 * math.pi * bass * t_s)
        if i < fade:
            val *= i / fade
        elif i >= n - fade:
            val *= (n - 1 - i) / fade
        out.append(val)
    return out


def _ensure_music():
    global _music_ready
    if _music_ready:
        return
    _music_ready = True
    if SoundLoader is None:
        return
    try:
        mdir = os.path.join(tempfile.gettempdir(), "ele_savanna_music")
        os.makedirs(mdir, exist_ok=True)
        for name in ("menu", "savanna", "winter", "mountains"):
            path = os.path.join(mdir, f"{name}.wav")
            if not os.path.exists(path):
                _write_wav(path, _gen_music_samples(name), sr=11025)
            snd = SoundLoader.load(path)
            if snd is not None:
                try:
                    snd.loop = True
                    snd.volume = 0.35
                except Exception:
                    pass
                _music_cache[name] = snd
    except Exception:
        pass


def update_music():
    global _cur_music_name, _cur_music_snd
    desired = None if not music_enabled else ("menu" if menu_open else cur_level)
    if desired == _cur_music_name:
        return
    if _cur_music_snd is not None:
        try:
            _cur_music_snd.stop()
        except Exception:
            pass
        _cur_music_snd = None
    _cur_music_name = desired
    if desired is None:
        return
    if not _music_ready:
        _ensure_music()
    snd = _music_cache.get(desired)
    if snd is not None:
        try:
            snd.loop = True
            snd.play()
            _cur_music_snd = snd
        except Exception:
            pass


def get_player_lvl(p=None):
    if room_mode == "duel" and net_mode != "solo" and p is not None:
        lid = ANIMAL_TO_LVL.get(p.get("ele", "african"), cur_level)
        return LEVELS[lid]
    return LEVELS[cur_level]


def make_player(pid=0, is_host=True, team=None, ele=None, skin=None):
    ele_id = ele if ele in ANIMAL_TO_LVL else LEVELS[cur_level]["animal"]
    lvl = LEVELS[ANIMAL_TO_LVL.get(ele_id, cur_level)] if (room_mode == "duel" and net_mode != "solo") else LEVELS[cur_level]
    tm = (pid % 2) if team is None else team
    sk = skin if skin in SKIN_IDS else (progress_data.get("equipped_skin", "default") if is_host else "default")
    return {
        "id": pid,
        "name": "Вы" if pid == 0 else f"Друг {pid}",
        "is_host": is_host,
        "team": tm,
        "ele": ele_id,
        "skin": sk,
        "scarf": PLAYER_COLORS[pid % len(PLAYER_COLORS)],
        "cur_w": 0,
        "coins": 0,
        "hp": lvl["base_hp"],
        "max_hp": lvl["base_hp"],
        "invuln": 0,
        "reloading": False,
        "reload_prog": 0.0,
        "jump_y": 0.0,
        "jump_vy": 0.0,
        "jump_power": 15.5,
        "jumps_left": lvl["max_jumps"],
        "armor_lvl": 0,
        "ability_active": 0.0,
        "ability_cd": 0.0,
        "shield_timer": 0.0,
        "x2_timer": 0.0,
        "combo": 0,
        "combo_timer": 0.0,
        "pet": False,
        "pet_cd": 0.0,
        "aim_angle": -0.35,
        "recoil": 0.0,
        "flash_timer": 0,
        "gun_x": 200.0,
        "gun_y": 200.0,
        "down_timer": 0.0,
        "weapons": [
            {"unlocked": (i == 0), "ammo": w["max_ammo"], "cd_left": 0.0}
            for i, w in enumerate(WEAPONS)
        ],
        "ele_upg": {
            "hp": {"lvl": 0, "max": 4, "cost": 5},
            "jump": {"lvl": 0, "max": 3, "cost": 6},
            "armor": {"lvl": 0, "max": 3, "cost": 10},
        },
    }


players = [make_player(0, True)]


def get_local_player():
    for p in players:
        if p["id"] == local_pid:
            return p
    return players[0] if players else make_player(0, True)


def get_elephant_slot(idx, total, W, H, sc, p=None):
    cx = W / 2.0
    ground_y = H / 2.0 + 80.0 * sc
    if room_mode == "duel" and net_mode != "solo" and p is not None and not menu_open:
        team = p.get("team", idx % 2)
        same_team = [pl for pl in players if pl.get("team", 0) == team]
        t_idx = 0
        for ti, pl in enumerate(same_team):
            if pl is p or pl["id"] == p["id"]:
                t_idx = ti
                break
        if len(same_team) <= 1:
            ex = (W * 0.16) if team == 0 else (W * 0.84)
            return ex, ground_y
        y_off = (-10 * sc) if t_idx % 2 == 0 else (12 * sc)
        if team == 0:
            ex = W * (0.14 if t_idx % 2 == 0 else 0.25)
        else:
            ex = W * (0.86 if t_idx % 2 == 0 else 0.75)
        return ex, ground_y + y_off

    if total <= 1:
        ex = min(cx - 12 * sc, W * 0.28) if W > H else cx - 12 * sc
        return ex, ground_y
    base_x = W * 0.22 if W > H else cx - 24 * sc
    offsets = [
        (-24 * sc, -10 * sc),
        (36 * sc, 10 * sc),
        (-60 * sc, 14 * sc),
        (68 * sc, -14 * sc),
    ]
    ox, oy = offsets[idx % len(offsets)]
    return base_x + ox, ground_y + oy


# Кнопки HUD и меню
pause_btn_box = (0, 0, 0, 0)
shop_btn_box = (0, 0, 0, 0)
menu_btn_box = (0, 0, 0, 0)
jump_btn_box = (0, 0, 0, 0)
switch_btn_box = (0, 0, 0, 0)
reload_btn_box = (0, 0, 0, 0)
ability_btn_box = (0, 0, 0, 0)
restart_btn_box = (0, 0, 0, 0)
go_menu_btn_box = (0, 0, 0, 0)
pause_menu_btn_box = (0, 0, 0, 0)
shop_close_box = (0, 0, 0, 0)
sound_btn_box = (0, 0, 0, 0)
music_btn_box = (0, 0, 0, 0)
shop_boxes = {}
menu_boxes = {}
ui_boxes = {}

# Фон
stars = [
    {"x": random.uniform(0.03, 0.97), "y": random.uniform(0.06, 0.85), "r": random.uniform(1.0, 2.2), "p": random.uniform(0, 6.28)}
    for _ in range(32)
]
clouds = [
    {"x": 0.15, "y": 0.20, "s": 1.0, "v": 0.0008},
    {"x": 0.55, "y": 0.16, "s": 1.2, "v": 0.0005},
    {"x": 0.85, "y": 0.24, "s": 0.85, "v": 0.0009},
]
snowflakes = [
    {
        "x": random.uniform(0.0, 1.0),
        "y": random.uniform(0.0, 1.0),
        "r": random.uniform(1.5, 3.6),
        "vy": random.uniform(0.005, 0.011),
        "vx": random.uniform(-0.0025, -0.0005),
    }
    for _ in range(45)
]
acacias = [
    {"x": 0.18, "s": 1.0},
    {"x": 0.58, "s": 0.8},
    {"x": 0.95, "s": 1.15},
]
grass_tufts = [
    {
        "x": random.uniform(0.0, 1.0),
        "y": random.uniform(0.05, 0.95),
        "s": random.uniform(0.7, 1.3),
        "color": random.choice(LEVELS[cur_level]["tuft_colors"]),
    }
    for _ in range(35)
]


def make_bird(start_x=None):
    is_gold = random.random() < 0.18
    return {
        "x": start_x if start_x is not None else random.uniform(1.05, 1.4),
        "y": random.uniform(0.24, 0.62),
        "v": random.uniform(0.004, 0.007) * (1.3 if is_gold else 1.0),
        "p": random.uniform(0, 6.28),
        "s": random.uniform(0.85, 1.2),
        "gold": is_gold,
        "color": "#FFD700" if is_gold else random.choice(["#3D2B1F", "#5C3D24", "#2B3A42", "#7A2E1D"]),
    }


def make_obstacle(start_x=1.25):
    return {
        "x": start_x,
        "kind": random.choice(LEVELS[cur_level]["obs_kinds"]),
        "hit": False,
        "broken": False,
    }


def make_shield_target(kind=None):
    if kind is None:
        r = random.random()
        kind = "shield" if r < 0.30 else ("med" if r < 0.60 else ("x2" if r < 0.85 else "bomb"))
    return {
        "x": 1.12,
        "y": random.uniform(0.24, 0.56),
        "v": 0.0046,
        "p": random.uniform(0.0, 6.28),
        "kind": kind,
    }


birds = [make_bird(random.uniform(0.2, 1.1)) for _ in range(5)]
obstacles = [make_obstacle(1.3)]
obstacle_cd = 60

projectiles = []
boss_projectiles = []
shield_targets = []
feathers = []
dust_particles = []
floating_texts = []

kills_since_boss = 0
boss_index = 0
boss = None
boss_banner = ""
boss_banner_timer = 0

# Кэш цветов и текстур текста для Kivy
_color_cache = {}
_text_cache = {}


def C(col):
    if isinstance(col, tuple):
        if len(col) == 4:
            return col
        return (col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, 1.0)
    res = _color_cache.get(col)
    if res is None:
        hx = col.lstrip("#")
        if len(hx) == 6:
            res = (int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0, 1.0)
        elif len(hx) == 8:
            res = (int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0, int(hx[6:8], 16) / 255.0)
        else:
            res = (1.0, 1.0, 1.0, 1.0)
        _color_cache[col] = res
    return res


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127."):
                return ip
    except Exception:
        pass
    return "127.0.0.1"


def _send_json_line(sock, lock, obj):
    if sock is None:
        return False
    try:
        data = (json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
        with lock:
            sock.sendall(data)
        return True
    except Exception:
        return False


def lan_stop_discovery():
    global disco_running, disco_sock
    disco_running = False
    if disco_sock is not None:
        try:
            disco_sock.close()
        except Exception:
            pass
        disco_sock = None


def lan_stop():
    global net_running, disco_running, host_srv_sock, client_sock, net_mode, room_mode, duel_winner
    global local_pid, players, pending_net_state, lan_status, duel_score, pin_required, pin_input, pending_join_room
    net_running = False
    lan_stop_discovery()
    if host_srv_sock is not None:
        try:
            host_srv_sock.close()
        except Exception:
            pass
        host_srv_sock = None
    with net_lock:
        for info in list(host_clients.values()):
            try:
                info["sock"].close()
            except Exception:
                pass
        host_clients.clear()
        if client_sock is not None:
            try:
                client_sock.close()
            except Exception:
                pass
            client_sock = None
        pending_net_state = None
    net_mode = "solo"
    room_mode = "coop"
    duel_winner = -1
    duel_score = [0, 0]
    pin_required = False
    pin_input = ""
    pending_join_room = None
    local_pid = 0
    players = [make_player(0, True)]
    lan_status = ""


def _host_send_all(obj):
    dead = []
    with net_lock:
        items = list(host_clients.items())
    for pid, info in items:
        if not _send_json_line(info["sock"], info["lock"], obj):
            dead.append(pid)
    if dead:
        with net_lock:
            for pid in dead:
                info = host_clients.pop(pid, None)
                if info:
                    try:
                        info["sock"].close()
                    except Exception:
                        pass
                players[:] = [pl for pl in players if pl["id"] != pid]


def lan_broadcast_lobby():
    if net_mode != "host":
        return
    with net_lock:
        plist = [
            {
                "id": p["id"],
                "name": p["name"],
                "is_host": p["is_host"],
                "team": p["team"],
                "ele": p.get("ele", "african"),
            }
            for p in players
        ]
    _host_send_all({
        "type": "lobby",
        "level": cur_level,
        "rm": room_mode,
        "ds": list(duel_score),
        "started": (screen_mode == "playing"),
        "players": plist,
    })


def _host_client_reader(pid, sock):
    buf = ""
    try:
        while net_running and net_mode == "host":
            chunk = sock.recv(4096)
            if not chunk:
                break
            buf += chunk.decode("utf-8", errors="ignore")
            if len(buf) > MAX_NET_BUF:
                break
            while "\n" in buf:
                line, buf = buf.split("\n", 1)
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except Exception:
                    continue
                if isinstance(msg, dict):
                    _handle_client_msg_on_host(pid, msg)
    except Exception:
        pass
    with net_lock:
        info = host_clients.pop(pid, None)
        if info:
            try:
                info["sock"].close()
            except Exception:
                pass
        players[:] = [pl for pl in players if pl["id"] != pid]
    lan_broadcast_lobby()


def _is_valid_shop_key(key):
    if not isinstance(key, str):
        return False
    if key in ("hp", "jump", "armor", "heal", "pet"):
        return True
    if key.startswith("w_") and key[2:].isdigit():
        return 0 <= int(key[2:]) < len(WEAPONS)
    return False


def _handle_client_msg_on_host(pid, msg):
    mtype = msg.get("type")
    if mtype == "set_ele":
        ele = msg.get("ele")
        if isinstance(ele, str) and ele in ANIMAL_TO_LVL and room_mode == "duel" and screen_mode != "playing":
            with net_lock:
                for pl in players:
                    if pl["id"] == pid:
                        pl["ele"] = ele
                        _reset_player_stats(pl)
                        break
            lan_broadcast_lobby()
        return
    if mtype == "set_skin":
        sk = msg.get("skin")
        if isinstance(sk, str) and sk in SKIN_IDS:
            with net_lock:
                for pl in players:
                    if pl["id"] == pid:
                        pl["skin"] = sk
                        break
            if screen_mode != "playing":
                lan_broadcast_lobby()
        return
    if screen_mode != "playing":
        return
    with net_lock:
        target = None
        for pl in players:
            if pl["id"] == pid:
                target = pl
                break
        if target is None:
            return
        if mtype == "aim":
            ang = msg.get("ang")
            if isinstance(ang, (int, float)) and not isinstance(ang, bool) and math.isfinite(ang):
                target["aim_angle"] = float(ang)
        elif mtype == "jump":
            do_jump_p(target)
        elif mtype == "ability":
            use_ability_p(target)
        elif mtype == "reload":
            start_reload_p(target)
        elif mtype == "cycle":
            cycle_weapon_p(target)
        elif mtype == "select_w":
            idx = msg.get("idx")
            if isinstance(idx, int) and not isinstance(idx, bool) and 0 <= idx < len(WEAPONS):
                select_weapon_p(target, idx)
        elif mtype == "shoot":
            ang = msg.get("ang")
            if isinstance(ang, (int, float)) and not isinstance(ang, bool) and math.isfinite(ang):
                target["aim_angle"] = float(ang)
                shoot_angle_p(target, float(ang))
        elif mtype == "buy":
            key = msg.get("key")
            if _is_valid_shop_key(key):
                handle_shop_click_p(target, key)


def lan_start_host(mode="coop"):
    global net_mode, room_mode, duel_winner, duel_score, local_pid, next_pid, players, net_running, host_srv_sock
    global host_ip_str, host_port_actual, lan_status, screen_mode, menu_open, can_resume, room_pin
    lan_stop()
    can_resume = False
    net_mode = "host"
    room_mode = mode if mode in ("coop", "duel") else "coop"
    duel_winner = -1
    duel_score = [0, 0]
    room_pin = f"{random.randint(1000, 9999)}"
    local_pid = 0
    next_pid = 1
    players = [make_player(0, True, team=0, ele=LEVELS[cur_level]["animal"])]
    host_ip_str = get_local_ip()

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    bound_port = TCP_PORT
    for p in range(TCP_PORT, TCP_PORT + 6):
        try:
            srv.bind(("0.0.0.0", p))
            bound_port = p
            break
        except Exception:
            continue
    else:
        lan_status = "Не удалось открыть порт"
        try:
            srv.close()
        except Exception:
            pass
        net_mode = "solo"
        return

    srv.listen(4)
    srv.settimeout(0.5)
    host_srv_sock = srv
    host_port_actual = bound_port
    net_running = True
    lan_status = "Комната создана! Ждём друзей..."
    screen_mode = "lan_host_lobby"
    menu_open = True

    def _handle_new_client(csock):
        global next_pid
        clock_lock = threading.Lock()
        if pin_required:
            try:
                csock.settimeout(4.0)
                raw = b""
                while b"\n" not in raw and len(raw) < 1024:
                    ch = csock.recv(256)
                    if not ch:
                        break
                    raw += ch
                csock.settimeout(None)
                auth_msg = json.loads(raw.decode("utf-8", errors="ignore").split("\n", 1)[0].strip() or "{}")
            except Exception:
                auth_msg = {}
            if not isinstance(auth_msg, dict) or auth_msg.get("type") != "auth" or str(auth_msg.get("pin", "")) != room_pin:
                _send_json_line(csock, clock_lock, {"type": "bad_pin"})
                try:
                    csock.close()
                except Exception:
                    pass
                return
        with net_lock:
            if len(players) >= 4:
                _send_json_line(csock, clock_lock, {"type": "full"})
                try:
                    csock.close()
                except Exception:
                    pass
                return
            pid = next_pid
            next_pid += 1
            new_p = make_player(pid, False, team=(len(players) % 2), ele=LEVELS[cur_level]["animal"])
            players.append(new_p)
            host_clients[pid] = {"sock": csock, "lock": clock_lock}
            plist = [
                {
                    "id": pl["id"],
                    "name": pl["name"],
                    "is_host": pl["is_host"],
                    "team": pl["team"],
                    "ele": pl.get("ele", "african"),
                }
                for pl in players
            ]
        _send_json_line(csock, clock_lock, {
            "type": "welcome",
            "pid": pid,
            "level": cur_level,
            "rm": room_mode,
            "ds": list(duel_score),
            "started": (screen_mode == "playing"),
            "players": plist,
        })
        lan_broadcast_lobby()
        threading.Thread(target=_host_client_reader, args=(pid, csock), daemon=True).start()

    def accept_loop():
        while net_running and net_mode == "host":
            try:
                csock, _addr = srv.accept()
            except socket.timeout:
                continue
            except Exception:
                break
            try:
                csock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except Exception:
                pass
            if pin_required:
                threading.Thread(target=_handle_new_client, args=(csock,), daemon=True).start()
            else:
                _handle_new_client(csock)

    def beacon_loop():
        usock = None
        try:
            usock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            usock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception:
            return
        while net_running and net_mode == "host":
            try:
                with net_lock:
                    cnt = len(players)
                pkt = json.dumps({
                    "app": "ele2d",
                    "port": host_port_actual,
                    "level": cur_level,
                    "rm": room_mode,
                    "count": cnt,
                    "pin": int(pin_required),
                    "started": (screen_mode == "playing"),
                }, separators=(",", ":")).encode("utf-8")
                targets = ["255.255.255.255"]
                parts = host_ip_str.split(".")
                if len(parts) == 4:
                    targets.append(".".join(parts[:3] + ["255"]))
                for tgt in targets:
                    try:
                        usock.sendto(pkt, (tgt, UDP_PORT))
                    except Exception:
                        pass
            except Exception:
                pass
            time.sleep(0.6)
        try:
            usock.close()
        except Exception:
            pass

    threading.Thread(target=accept_loop, daemon=True).start()
    threading.Thread(target=beacon_loop, daemon=True).start()


def lan_start_discovery():
    global disco_running, disco_sock, lan_rooms
    lan_stop_discovery()
    lan_rooms = {}
    try:
        ds = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        ds.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            ds.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception:
            pass
        ds.bind(("0.0.0.0", UDP_PORT))
        ds.settimeout(0.4)
        disco_sock = ds
    except Exception:
        disco_sock = None
        return
    disco_running = True

    def listen_loop():
        while disco_running:
            try:
                data, addr = ds.recvfrom(1024)
            except socket.timeout:
                now_t = time.monotonic()
                with net_lock:
                    for k in list(lan_rooms.keys()):
                        if now_t - lan_rooms[k]["seen"] > 3.2:
                            lan_rooms.pop(k, None)
                continue
            except Exception:
                break
            try:
                info = json.loads(data.decode("utf-8", errors="ignore"))
                if info.get("app") == "ele2d":
                    rip = addr[0]
                    with net_lock:
                        lan_rooms[rip] = {
                            "ip": rip,
                            "port": int(info.get("port", TCP_PORT)),
                            "level": info.get("level", "savanna"),
                            "rm": info.get("rm", "coop"),
                            "count": int(info.get("count", 1)),
                            "pin": bool(info.get("pin", 0)),
                            "started": bool(info.get("started", False)),
                            "seen": time.monotonic(),
                        }
            except Exception:
                pass

    threading.Thread(target=listen_loop, daemon=True).start()


def lan_send_client(obj):
    if net_mode == "client" and client_sock is not None:
        _send_json_line(client_sock, client_send_lock, obj)


def lan_connect(ip, port=TCP_PORT, pin=""):
    global lan_status
    ip = (ip or "").strip()
    if not ip:
        lan_status = "Введите IP-адрес друга!"
        return
    lan_status = f"Подключение к {ip}..."

    def worker():
        global net_mode, room_mode, duel_winner, duel_score, net_running, client_sock, local_pid, cur_level
        global players, screen_mode, menu_open, lan_status, pending_net_state
        try:
            cs = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            cs.settimeout(3.5)
            cs.connect((ip, int(port)))
            cs.settimeout(None)
            try:
                cs.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except Exception:
                pass
        except Exception:
            lan_status = f"Не удалось подключиться к {ip}"
            return

        lan_stop_discovery()
        with net_lock:
            client_sock = cs
            net_mode = "client"
            net_running = True
            pending_net_state = None

        if pin:
            _send_json_line(cs, client_send_lock, {"type": "auth", "pin": str(pin)})

        close_reason = "Связь с хостом потеряна"
        buf = ""
        try:
            while net_running and net_mode == "client":
                chunk = cs.recv(8192)
                if not chunk:
                    break
                buf += chunk.decode("utf-8", errors="ignore")
                if len(buf) > MAX_NET_BUF:
                    close_reason = "Ошибка сетевого буфера"
                    break
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        msg = json.loads(line)
                    except Exception:
                        continue
                    if not isinstance(msg, dict):
                        continue
                    mtype = msg.get("type")
                    if mtype == "full":
                        close_reason = "Комната заполнена (макс. 4)"
                        net_running = False
                        break
                    elif mtype == "bad_pin":
                        close_reason = "Неверный PIN-код комнаты!"
                        net_running = False
                        break
                    elif mtype == "welcome":
                        with net_lock:
                            local_pid = int(msg.get("pid", 1))
                            cur_level = msg.get("level", "savanna")
                            room_mode = msg.get("rm", "coop")
                            ds = msg.get("ds")
                            if isinstance(ds, list) and len(ds) == 2:
                                duel_score = [int(ds[0]), int(ds[1])]
                            players = [
                                make_player(
                                    pl["id"],
                                    pl.get("is_host", False),
                                    team=pl.get("team", pl["id"] % 2),
                                    ele=pl.get("ele", LEVELS.get(cur_level, LEVELS["savanna"])["animal"]),
                                )
                                for pl in msg.get("players", [])
                            ]
                            for pl in players:
                                pl["name"] = "Вы" if pl["id"] == local_pid else ("Хост" if pl["id"] == 0 else f"Друг {pl['id']}")
                        lan_status = "Подключено к комнате!"
                        if msg.get("started"):
                            menu_open = False
                            screen_mode = "playing"
                            globals()["can_resume"] = True
                        else:
                            menu_open = True
                            screen_mode = "lan_client_lobby"
                            globals()["can_resume"] = False
                    elif mtype == "lobby":
                        with net_lock:
                            cur_level = msg.get("level", cur_level)
                            room_mode = msg.get("rm", room_mode)
                            ds = msg.get("ds")
                            if isinstance(ds, list) and len(ds) == 2:
                                duel_score = [int(ds[0]), int(ds[1])]
                            players = [
                                make_player(
                                    pl["id"],
                                    pl.get("is_host", False),
                                    team=pl.get("team", pl["id"] % 2),
                                    ele=pl.get("ele", LEVELS.get(cur_level, LEVELS["savanna"])["animal"]),
                                )
                                for pl in msg.get("players", [])
                            ]
                            for pl in players:
                                pl["name"] = "Вы" if pl["id"] == local_pid else ("Хост" if pl["id"] == 0 else f"Друг {pl['id']}")
                        if msg.get("started"):
                            menu_open = False
                            screen_mode = "playing"
                            globals()["can_resume"] = True
                    elif mtype == "start":
                        cur_level = msg.get("level", cur_level)
                        room_mode = msg.get("rm", room_mode)
                        ds = msg.get("ds")
                        if isinstance(ds, list) and len(ds) == 2:
                            duel_score = [int(ds[0]), int(ds[1])]
                        reset_game(keep_players=True)
                        menu_open = False
                        screen_mode = "playing"
                        globals()["can_resume"] = True
                    elif mtype == "state":
                        with net_lock:
                            pending_net_state = msg
        except Exception:
            pass

        was_client = (net_mode == "client")
        if was_client:
            lan_stop()
            lan_status = close_reason
            menu_open = True
            screen_mode = "lan_join"
            lan_start_discovery()

    threading.Thread(target=worker, daemon=True).start()


def lan_broadcast_state(W, H, sc):
    global last_net_send
    if net_mode != "host":
        return
    now = time.monotonic()
    if now - last_net_send < 0.032:
        return
    last_net_send = now
    W = max(1.0, float(W))
    H = max(1.0, float(H))
    sc = max(0.1, float(sc))
    with net_lock:
        pkt = {
            "type": "state",
            "t": round(t, 3),
            "lvl": cur_level,
            "rm": room_mode,
            "dw": duel_winner,
            "ds": list(duel_score),
            "sc": score,
            "shk": shake_timer,
            "smg": round(shake_mag, 1),
            "ksb": kills_since_boss,
            "bi": boss_index,
            "bb": boss_banner if boss_banner_timer > 0 else "",
            "bbt": boss_banner_timer,
            "go": game_over,
            "pl": [
                {
                    "id": p["id"],
                    "ih": int(p["is_host"]),
                    "tm": p.get("team", 0),
                    "el": p.get("ele", "african"),
                    "sk": p.get("skin", "default"),
                    "pt": int(p.get("pet", False)),
                    "cb": p.get("combo", 0),
                    "cw": p["cur_w"],
                    "c": p["coins"],
                    "hp": p["hp"],
                    "mhp": p["max_hp"],
                    "inv": p["invuln"],
                    "rl": int(p["reloading"]),
                    "rp": round(p["reload_prog"], 2),
                    "jy": round(p["jump_y"], 1),
                    "jl": p["jumps_left"],
                    "ar": p["armor_lvl"],
                    "aa": round(p["ability_active"], 2),
                    "ac": round(p["ability_cd"], 2),
                    "sh": round(p["shield_timer"], 2),
                    "x2": round(p.get("x2_timer", 0.0), 1),
                    "aim": round(p["aim_angle"], 3),
                    "rec": round(p["recoil"], 1),
                    "fl": p["flash_timer"],
                    "dt": round(p["down_timer"], 1),
                    "wp": [[int(w["unlocked"]), w["ammo"], round(w["cd_left"], 2)] for w in p["weapons"]],
                    "up": [
                        p["ele_upg"]["hp"]["lvl"], p["ele_upg"]["hp"]["cost"],
                        p["ele_upg"]["jump"]["lvl"], p["ele_upg"]["jump"]["cost"],
                        p["ele_upg"]["armor"]["lvl"], p["ele_upg"]["armor"]["cost"],
                    ],
                }
                for p in players
            ],
            "br": [
                [round(b["x"], 4), round(b["y"], 4), round(b["v"], 4), round(b["p"], 2), round(b["s"], 2), int(b["gold"]), b["color"]]
                for b in birds
            ],
            "ob": [
                [round(o["x"], 4), o["kind"], int(o["hit"]), int(o["broken"])]
                for o in obstacles
            ],
            "st": [
                [round(s["x"], 4), round(s["y"], 4), round(s["p"], 2), s.get("kind", "shield")]
                for s in shield_targets
            ],
            "bs": None if boss is None else {
                "k": boss["kind"], "m": boss["mode"], "nm": boss["name"], "fx": boss["fx_col"],
                "x": round(boss["x"], 4), "y": round(boss["y"], 4),
                "hp": boss["hp"], "mhp": boss["max_hp"], "tr": boss["tier"],
                "ph": round(boss["phase"], 2), "hf": boss["hit_flash"],
                "st": boss["state"], "stt": boss["state_timer"],
            },
            "pr": [
                [round(pr["x"] / W, 4), round(pr["y"] / H, 4), round(pr["vx"] / W, 5), round(pr["vy"] / H, 5), pr["kind"], round(pr.get("spin", 0.0), 2)]
                for pr in projectiles
            ],
            "bp": [
                [round(bp["x"] / W, 4), round(bp["y"] / H, 4), round(bp["vx"] / W, 5), round(bp["vy"] / H, 5), bp["kind"]]
                for bp in boss_projectiles
            ],
            "ex": [
                [round(e["x"] / W, 4), round(e["y"] / H, 4), round(e["r"] / sc, 1), e["color"]]
                for e in explosions[-10:]
            ],
            "ft": [
                [round(ft["x"] / W, 4), round(ft["y"] / H, 4), ft["text"], ft["color"]]
                for ft in floating_texts[-12:]
            ],
            "du": [
                [round(d["x"] / W, 4), round(d["y"] / H, 4), round(d["r"] / sc, 2)]
                for d in dust_particles[-18:]
            ],
            "fe": [
                [round(f["x"] / W, 4), round(f["y"] / H, 4), f["color"]]
                for f in feathers[-24:]
            ],
        }
    _host_send_all(pkt)


def apply_net_state(W, H, sc):
    global pending_net_state, t, cur_level, room_mode, duel_winner, duel_score, score, kills_since_boss, boss_index
    global boss_banner, boss_banner_timer, game_over, boss, shake_timer, shake_mag
    with net_lock:
        pkt = pending_net_state
        pending_net_state = None
    if pkt is None:
        return
    prev_score = score
    prev_bbt = boss_banner_timer
    prev_ex_len = len(explosions)

    t = float(pkt.get("t", t))
    cur_level = pkt.get("lvl", cur_level)
    room_mode = pkt.get("rm", room_mode)
    duel_winner = int(pkt.get("dw", -1))
    ds = pkt.get("ds")
    if isinstance(ds, list) and len(ds) == 2:
        duel_score = [int(ds[0]), int(ds[1])]
    score = int(pkt.get("sc", score))
    shk = int(pkt.get("shk", 0))
    if shk > shake_timer:
        shake_timer = shk
        shake_mag = float(pkt.get("smg", 4.0))
    kills_since_boss = int(pkt.get("ksb", 0))
    boss_index = int(pkt.get("bi", 0))
    boss_banner = pkt.get("bb", "")
    boss_banner_timer = int(pkt.get("bbt", 0))
    game_over = bool(pkt.get("go", False))

    if score > prev_score:
        play_sfx("coin")
    if boss_banner_timer >= 72 and prev_bbt < 72:
        play_sfx("boss")
    if len(pkt.get("ex", [])) > prev_ex_len:
        play_sfx("boom")

    new_players = []
    for sp in pkt.get("pl", []):
        pid = int(sp["id"])
        pl = make_player(
            pid,
            bool(sp.get("ih", 0)),
            team=int(sp.get("tm", pid % 2)),
            ele=sp.get("el", LEVELS.get(cur_level, LEVELS["savanna"])["animal"]),
            skin=sp.get("sk", "default"),
        )
        pl["pet"] = bool(sp.get("pt", 0))
        pl["combo"] = int(sp.get("cb", 0))
        pl["name"] = "Вы" if pid == local_pid else ("Хост" if pid == 0 else f"Друг {pid}")
        if room_mode == "duel":
            pl["scarf"] = "#2A9D8F" if pl["team"] == 0 else "#E63946"
        pl["cur_w"] = int(sp["cw"])
        pl["coins"] = int(sp["c"])
        pl["hp"] = int(sp["hp"])
        pl["max_hp"] = int(sp["mhp"])
        pl["invuln"] = int(sp["inv"])
        pl["reloading"] = bool(sp["rl"])
        pl["reload_prog"] = float(sp["rp"])
        pl["jump_y"] = float(sp["jy"])
        pl["jumps_left"] = int(sp["jl"])
        pl["armor_lvl"] = int(sp["ar"])
        pl["ability_active"] = float(sp["aa"])
        pl["ability_cd"] = float(sp["ac"])
        pl["shield_timer"] = float(sp["sh"])
        pl["x2_timer"] = float(sp.get("x2", 0.0))
        pl["aim_angle"] = float(sp["aim"])
        pl["recoil"] = float(sp["rec"])
        pl["flash_timer"] = int(sp["fl"])
        pl["down_timer"] = float(sp.get("dt", 0.0))
        wps = sp.get("wp", [])
        for i in range(min(len(pl["weapons"]), len(wps))):
            pl["weapons"][i]["unlocked"] = bool(wps[i][0])
            pl["weapons"][i]["ammo"] = int(wps[i][1])
            pl["weapons"][i]["cd_left"] = float(wps[i][2])
        up = sp.get("up", [])
        if len(up) == 6:
            pl["ele_upg"]["hp"]["lvl"], pl["ele_upg"]["hp"]["cost"] = int(up[0]), int(up[1])
            pl["ele_upg"]["jump"]["lvl"], pl["ele_upg"]["jump"]["cost"] = int(up[2]), int(up[3])
            pl["ele_upg"]["armor"]["lvl"], pl["ele_upg"]["armor"]["cost"] = int(up[4]), int(up[5])
        new_players.append(pl)
    if new_players:
        players[:] = new_players

    birds[:] = [
        {"x": b[0], "y": b[1], "v": b[2], "p": b[3], "s": b[4], "gold": bool(b[5]), "color": b[6]}
        for b in pkt.get("br", [])
    ]
    obstacles[:] = [
        {"x": o[0], "kind": o[1], "hit": bool(o[2]), "broken": bool(o[3])}
        for o in pkt.get("ob", [])
    ]
    shield_targets[:] = [
        {"x": s[0], "y": s[1], "p": s[2], "kind": s[3] if len(s) > 3 else "shield"}
        for s in pkt.get("st", [])
    ]
    bs = pkt.get("bs")
    if bs is None:
        boss = None
    else:
        boss = {
            "kind": bs["k"], "mode": bs["m"], "name": bs["nm"], "fx_col": bs["fx"],
            "x": bs["x"], "y": bs["y"], "hp": bs["hp"], "max_hp": bs["mhp"],
            "tier": bs["tr"], "phase": bs["ph"], "hit_flash": bs["hf"],
            "state": bs["st"], "state_timer": bs["stt"],
        }
    projectiles[:] = [
        {"x": p[0] * W, "y": p[1] * H, "vx": p[2] * W, "vy": p[3] * H, "kind": p[4], "spin": p[5] if len(p) > 5 else 0.0}
        for p in pkt.get("pr", [])
    ]
    boss_projectiles[:] = [
        {"x": p[0] * W, "y": p[1] * H, "vx": p[2] * W, "vy": p[3] * H, "kind": p[4]}
        for p in pkt.get("bp", [])
    ]
    explosions[:] = [
        {"x": e[0] * W, "y": e[1] * H, "r": e[2] * sc, "max_r": e[2] * sc, "color": e[3], "life": 4}
        for e in pkt.get("ex", [])
    ]
    floating_texts[:] = [
        {"x": ft[0] * W, "y": ft[1] * H, "text": ft[2], "color": ft[3], "life": 10}
        for ft in pkt.get("ft", [])
    ]
    dust_particles[:] = [
        {"x": d[0] * W, "y": d[1] * H, "r": d[2] * sc, "life": 10}
        for d in pkt.get("du", [])
    ]
    feathers[:] = [
        {"x": f[0] * W, "y": f[1] * H, "color": f[2], "life": 10}
        for f in pkt.get("fe", [])
    ]


def is_protected_p(p):
    return p["invuln"] > 0 or p["shield_timer"] > 0.0 or p["ability_active"] > 0.0


def _reset_player_stats(p):
    lvl = get_player_lvl(p)
    p["cur_w"] = 0
    p["coins"] = 25 if boss_rush_mode else 0
    p["max_hp"] = lvl["base_hp"]
    p["hp"] = lvl["base_hp"]
    p["invuln"] = 0
    p["reloading"] = False
    p["reload_prog"] = 0.0
    p["jump_y"] = 0.0
    p["jump_vy"] = 0.0
    p["jump_power"] = 15.5
    p["jumps_left"] = lvl["max_jumps"]
    p["armor_lvl"] = 0
    p["ability_active"] = 0.0
    p["ability_cd"] = 0.0
    p["shield_timer"] = 0.0
    p["x2_timer"] = 0.0
    p["combo"] = 0
    p["combo_timer"] = 0.0
    p["pet"] = False
    p["pet_cd"] = 0.0
    p["recoil"] = 0.0
    p["flash_timer"] = 0
    p["down_timer"] = 0.0
    if room_mode == "duel" and net_mode != "solo":
        p["aim_angle"] = (math.pi + 0.18) if p.get("team", 0) == 1 else -0.18
        p["scarf"] = "#2A9D8F" if p.get("team", 0) == 0 else "#E63946"
    else:
        p["aim_angle"] = -0.35
        p["scarf"] = PLAYER_COLORS[p["id"] % len(PLAYER_COLORS)]
    for i, w in enumerate(WEAPONS):
        p["weapons"][i]["unlocked"] = (i == 0)
        p["weapons"][i]["ammo"] = w["max_ammo"]
        p["weapons"][i]["cd_left"] = 0.0
    for k, base_cost in [("hp", 5), ("jump", 6), ("armor", 10)]:
        p["ele_upg"][k]["lvl"] = 0
        p["ele_upg"][k]["cost"] = base_cost


def spawn_boss():
    global boss, boss_index, kills_since_boss, boss_banner, boss_banner_timer
    blist = ALL_BOSSES_RUSH if boss_rush_mode else LEVEL_BOSSES[cur_level]
    bdef = blist[boss_index % len(blist)]
    tier = boss_index // len(blist) + 1
    boss_index += 1
    kills_since_boss = 0

    max_bhp = bdef["hp"] + (tier - 1) * bdef["hp_step"]
    boss = {
        "kind": bdef["kind"],
        "mode": bdef["mode"],
        "name": bdef["name"],
        "proj": bdef["proj"],
        "reward": bdef["reward"],
        "fx_col": bdef["fx_col"],
        "x": 1.15,
        "y": 0.36 if bdef["mode"] == "air" else 0.0,
        "hp": max_bhp,
        "max_hp": max_bhp,
        "tier": tier,
        "phase": 0.0,
        "attack_cd": 50 if bdef["mode"] == "air" else 55,
        "hit_flash": 0,
        "state": "enter",
        "state_timer": 0,
        "attacks_done": 0,
        "burst_left": 0,
        "burst_cd": 0,
        "charge_hit": False,
    }
    boss_banner = f"БОСС {boss_index}: {boss['name']}!" if boss_rush_mode else f"БОСС: {boss['name']}!"
    boss_banner_timer = 75
    play_sfx("boss")
    trigger_vibrate(60)


def reset_game(keep_players=False):
    global score, game_over, paused, shop_open, obstacle_cd, t, can_resume, duel_winner, new_record_flag
    global kills_since_boss, boss_index, boss, boss_banner, boss_banner_timer, shield_spawn_cd

    lvl = LEVELS[cur_level]
    score = 0
    new_record_flag = False
    game_over = False
    paused = False
    shop_open = False
    can_resume = True
    duel_winner = -1
    obstacle_cd = 60
    t = 0.0
    shield_spawn_cd = 240

    kills_since_boss = 0
    boss_index = 0
    boss = None
    boss_banner = ""
    boss_banner_timer = 0

    if not keep_players:
        players[:] = [make_player(0, True)]
    for p in players:
        _reset_player_stats(p)

    birds[:] = [make_bird(random.uniform(0.2, 1.1)) for _ in range(5)]
    obstacles[:] = [] if (room_mode == "duel" and net_mode != "solo") else [make_obstacle(1.3)]
    for g in grass_tufts:
        g["color"] = random.choice(lvl["tuft_colors"])
    projectiles.clear()
    boss_projectiles.clear()
    shield_targets.clear()
    feathers.clear()
    dust_particles.clear()
    floating_texts.clear()
    explosions.clear()


def select_level(level_id):
    global cur_level, menu_open, screen_mode, can_resume, boss_rush_mode
    if level_id in LEVELS:
        if net_mode != "solo":
            lan_stop()
        boss_rush_mode = False
        cur_level = level_id
        menu_open = False
        screen_mode = "playing"
        reset_game(keep_players=False)


def start_boss_rush():
    global cur_level, menu_open, screen_mode, can_resume, boss_rush_mode
    if net_mode != "solo":
        lan_stop()
    boss_rush_mode = True
    cur_level = "savanna"
    menu_open = False
    screen_mode = "playing"
    reset_game(keep_players=False)
    spawn_boss()


def lan_start_coop_game(reset_duel=False):
    global menu_open, screen_mode, can_resume, duel_score
    if net_mode != "host":
        return
    if reset_duel:
        duel_score = [0, 0]
    menu_open = False
    screen_mode = "playing"
    can_resume = True
    reset_game(keep_players=True)
    _host_send_all({"type": "start", "level": cur_level, "rm": room_mode, "ds": list(duel_score)})


def in_box(x, y, box):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def start_reload_p(p):
    w_def = WEAPONS[p["cur_w"]]
    wp = p["weapons"][p["cur_w"]]
    if not p["reloading"] and wp["ammo"] < w_def["max_ammo"]:
        p["reloading"] = True
        p["reload_prog"] = 0.0


def start_reload():
    if net_mode == "client":
        lan_send_client({"type": "reload"})
    else:
        start_reload_p(get_local_player())


def cycle_weapon_p(p):
    unlocked = [i for i, w in enumerate(p["weapons"]) if w["unlocked"]]
    if len(unlocked) <= 1:
        return
    idx = unlocked.index(p["cur_w"])
    p["cur_w"] = unlocked[(idx + 1) % len(unlocked)]
    p["reloading"] = False
    p["reload_prog"] = 0.0


def cycle_weapon():
    if net_mode == "client":
        lan_send_client({"type": "cycle"})
    else:
        cycle_weapon_p(get_local_player())


def select_weapon_p(p, index):
    if 0 <= index < len(WEAPONS) and p["weapons"][index]["unlocked"] and p["cur_w"] != index:
        p["cur_w"] = index
        p["reloading"] = False
        p["reload_prog"] = 0.0


def select_weapon(index):
    if net_mode == "client":
        lan_send_client({"type": "select_w", "idx": index})
    else:
        select_weapon_p(get_local_player(), index)


def kill_boss_if_dead(bx, by):
    global boss, score
    if boss is None or boss["hp"] > 0:
        return
    reward = boss["reward"] * boss["tier"]
    score += reward
    for p in players:
        p["coins"] += reward
    floating_texts.append({"x": bx, "y": by - 20 * current_sc, "text": f"БОСС ПОВЕРЖЕН! +${reward}", "color": "#FFD700", "life": 35})
    for _ in range(20):
        ang = random.uniform(0, 6.28)
        spd = random.uniform(2.5, 7.0) * current_sc
        feathers.append({
            "x": bx, "y": by,
            "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 2 * current_sc,
            "color": boss["fx_col"],
            "life": 28,
        })
    boss = None
    boss_projectiles.clear()
    if net_mode != "client":
        progress_data["bosses_killed"] += 1
        record_score_progress()
        trigger_vibrate(55)


def _player_slot_pos(p):
    idx = 0
    for i, pl in enumerate(players):
        if pl is p:
            idx = i
            break
    return get_elephant_slot(idx, len(players), win_w, win_h, current_sc, p=p)


def do_jump_p(p):
    if menu_open or game_over or p["hp"] <= 0:
        return
    if net_mode == "solo" and (paused or shop_open):
        return
    if p["jumps_left"] > 0:
        is_air_jump = (p["jump_y"] > 0.0)
        p["jump_vy"] = p["jump_power"] * (0.92 if is_air_jump else 1.0)
        p["jumps_left"] -= 1
        play_sfx("jump")
        if is_air_jump:
            ele_x, ground_y = _player_slot_pos(p)
            esc = current_sc * get_player_lvl(p)["scale"]
            mount_y = ground_y - 80 * esc - p["jump_y"] * current_sc
            for ox in (-16, 0, 16):
                dust_particles.append({"x": ele_x + ox * esc, "y": mount_y + 70 * esc, "r": 6 * current_sc, "life": 12})


def do_jump():
    if net_mode == "client":
        if not menu_open and not game_over:
            if get_local_player()["jumps_left"] > 0:
                play_sfx("jump")
            lan_send_client({"type": "jump"})
    else:
        do_jump_p(get_local_player())


def use_ability_p(p):
    global boss
    if menu_open or game_over or p["hp"] <= 0 or p["ability_cd"] > 0.0:
        return
    if net_mode == "solo" and (paused or shop_open):
        return

    lvl = get_player_lvl(p)
    animal = lvl["animal"]
    p["ability_cd"] = lvl["ability_cd"]
    p["ability_active"] = lvl["ability_dur"]
    play_sfx("roar")

    ele_x, ground_y = _player_slot_pos(p)
    horizon_y = win_h / 2 + 25 * current_sc
    esc = current_sc * lvl["scale"]
    mount_cy = ground_y - 80 * esc

    if animal == "indian":
        floating_texts.append({"x": ele_x, "y": mount_cy - 65 * esc, "text": "СПРЯТАЛСЯ 5с!", "color": "#FFD166", "life": 28})
    elif animal == "mammoth":
        boss_projectiles.clear()
        trigger_shake(10, 6.0)
        explosions.append({"x": ele_x + 25 * esc, "y": mount_cy, "r": 18 * current_sc, "max_r": 130 * current_sc, "color": "#90E0EF", "life": 14})
        if room_mode == "duel" and net_mode != "solo":
            projectiles[:] = [pr for pr in projectiles if pr.get("team") == p.get("team")]
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 10, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        for obs in obstacles:
            obs["broken"] = True
        for _ in range(14):
            ang = random.uniform(0, 6.28)
            spd = random.uniform(2.0, 6.0) * current_sc
            feathers.append({"x": ele_x + 30 * esc, "y": mount_cy, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "color": "#90E0EF", "life": 16})
        floating_texts.append({"x": ele_x + 20 * esc, "y": mount_cy - 65 * esc, "text": "РЁВ МАМОНТА!", "color": "#90E0EF", "life": 28})
        if boss is not None:
            boss["hp"] -= 5
            boss["hit_flash"] = 6
            bx = boss["x"] * win_w
            by = boss["y"] * horizon_y if boss["mode"] == "air" else win_h / 2 + 80 * current_sc - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-5", "color": "#90E0EF", "life": 20})
            kill_boss_if_dead(bx, by)
    else:
        boss_projectiles.clear()
        if room_mode == "duel" and net_mode != "solo":
            projectiles[:] = [pr for pr in projectiles if pr.get("team") == p.get("team")]
        for obs in obstacles:
            obs["broken"] = True
        for _ in range(14):
            ang = random.uniform(0, 6.28)
            spd = random.uniform(2.0, 6.0) * current_sc
            feathers.append({"x": ele_x, "y": mount_cy, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "color": "#F4A261", "life": 16})
        floating_texts.append({"x": ele_x, "y": mount_cy - 65 * esc, "text": "ВИХРЬ САВАННЫ!", "color": "#F4A261", "life": 28})


def use_ability():
    if net_mode == "client":
        if not menu_open and not game_over:
            if get_local_player()["ability_cd"] <= 0.0:
                play_sfx("roar")
            lan_send_client({"type": "ability"})
    else:
        use_ability_p(get_local_player())


def shoot_angle_p(p, angle):
    if p["hp"] <= 0:
        return
    w_def = WEAPONS[p["cur_w"]]
    wp = p["weapons"][p["cur_w"]]
    if p["reloading"] or wp["cd_left"] > 0.0:
        return
    if wp["ammo"] <= 0:
        start_reload_p(p)
        return

    p["aim_angle"] = angle
    spd = w_def["speed"] * current_sc
    muzzle = 30 * current_sc
    gx, gy = p["gun_x"], p["gun_y"]
    bx = gx + math.cos(angle) * muzzle
    by = gy + math.sin(angle) * muzzle

    for _ in range(w_def["pellets"]):
        sp = random.uniform(-w_def["spread"], w_def["spread"]) if w_def["pellets"] > 1 else 0.0
        ang = angle + sp
        projectiles.append({
            "x": bx, "y": by,
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd,
            "kind": w_def["id"],
            "grav": w_def["gravity"] * current_sc,
            "pierce": w_def["pierce"],
            "dmg": w_def["dmg"],
            "crit": (random.random() < 0.15),
            "hit_boss": False,
            "owner": p["id"],
            "team": p.get("team", 0),
            "age": 0,
            "ret": False,
            "spin": 0.0,
        })

    wp["ammo"] -= 1
    wp["cd_left"] = w_def["cooldown"]
    p["recoil"] = 9.0 if w_def["id"] in ("shotgun", "rocket") else 7.0
    play_sfx(w_def["id"])
    if w_def["id"] in ("rifle", "shotgun", "rocket"):
        p["flash_timer"] = 3
    if w_def["id"] == "shotgun":
        trigger_shake(5, 3.5)
    elif w_def["id"] == "rocket":
        trigger_shake(6, 4.5)

    if wp["ammo"] == 0:
        start_reload_p(p)


def shoot_at(tx, ty):
    p = get_local_player()
    dx = tx - p["gun_x"]
    dy = ty - p["gun_y"]
    if math.hypot(dx, dy) < 1:
        return
    ang = math.atan2(dy, dx)
    p["aim_angle"] = ang
    if net_mode == "client":
        if p["hp"] > 0 and not p["reloading"] and p["weapons"][p["cur_w"]]["cd_left"] <= 0.0:
            play_sfx(WEAPONS[p["cur_w"]]["id"])
            lan_send_client({"type": "shoot", "ang": round(ang, 4)})
    else:
        shoot_angle_p(p, ang)


def handle_shop_click_p(p, key):
    if key == "heal":
        if p["hp"] < p["max_hp"] and p["coins"] >= 6:
            p["coins"] -= 6
            p["hp"] = min(p["max_hp"], p["hp"] + 30)
            play_sfx("coin")
        return

    if key == "pet":
        if not p.get("pet") and p["coins"] >= 18:
            p["coins"] -= 18
            p["pet"] = True
            p["pet_cd"] = 0.6
            play_sfx("coin")
        return

    if key.startswith("w_"):
        w_idx = int(key.split("_")[1])
        if not (0 <= w_idx < len(WEAPONS)):
            return
        w_def = WEAPONS[w_idx]
        wp = p["weapons"][w_idx]
        if wp["unlocked"]:
            p["cur_w"] = w_idx
            p["reloading"] = False
            p["reload_prog"] = 0.0
        elif p["coins"] >= w_def["cost"]:
            p["coins"] -= w_def["cost"]
            wp["unlocked"] = True
            wp["ammo"] = w_def["max_ammo"]
            p["cur_w"] = w_idx
            p["reloading"] = False
            p["reload_prog"] = 0.0
            play_sfx("coin")
        return

    if key not in p["ele_upg"]:
        return
    it = p["ele_upg"][key]
    if it["lvl"] >= it["max"] or p["coins"] < it["cost"]:
        return
    p["coins"] -= it["cost"]
    it["lvl"] += 1
    it["cost"] = int(it["cost"] * 1.6) + 2
    play_sfx("coin")
    if key == "hp":
        p["max_hp"] += 25
        p["hp"] = min(p["max_hp"], p["hp"] + 40)
    elif key == "jump":
        p["jump_power"] += 2.2
    elif key == "armor":
        p["armor_lvl"] += 1


def handle_shop_click(key):
    if net_mode == "client":
        lan_send_client({"type": "buy", "key": key})
    else:
        handle_shop_click_p(get_local_player(), key)


def handle_pointer_move(px, py):
    global mouse_x, mouse_y, last_aim_send
    mouse_x, mouse_y = px, py
    p = get_local_player()
    if not menu_open and not shop_open and not game_over and (net_mode != "solo" or not paused):
        dx = mouse_x - p["gun_x"]
        dy = mouse_y - p["gun_y"]
        if math.hypot(dx, dy) >= 4:
            p["aim_angle"] = math.atan2(dy, dx)
            if net_mode == "client":
                now = time.monotonic()
                if now - last_aim_send >= 0.06:
                    last_aim_send = now
                    lan_send_client({"type": "aim", "ang": round(p["aim_angle"], 3)})


def _return_to_start_menu():
    global menu_open, screen_mode, paused, shop_open, game_over, can_resume
    lan_stop()
    paused = False
    shop_open = False
    game_over = False
    can_resume = False
    menu_open = True
    screen_mode = "start_menu"


def _open_menu_preserve_game():
    global menu_open, screen_mode, paused, shop_open, can_resume
    paused = False
    shop_open = False
    can_resume = not game_over
    menu_open = True
    screen_mode = "start_menu"


def resume_current_game():
    global menu_open, screen_mode, paused, shop_open, last_tick
    if not can_resume or game_over:
        return
    menu_open = False
    screen_mode = "playing"
    paused = False
    shop_open = False
    last_tick = time.monotonic()


def _cycle_local_duel_ele():
    with net_lock:
        lp = get_local_player()
        cur_el = lp.get("ele", "african")
        idx = ELE_ORDER.index(cur_el) if cur_el in ELE_ORDER else 0
        nxt = ELE_ORDER[(idx + 1) % len(ELE_ORDER)]
        lp["ele"] = nxt
        if net_mode == "host":
            _reset_player_stats(lp)
    if net_mode == "host":
        lan_broadcast_lobby()
    elif net_mode == "client":
        lan_send_client({"type": "set_ele", "ele": nxt})


def handle_pointer_down(px, py, button=1):
    global paused, shop_open, menu_open, game_over, mouse_x, mouse_y, screen_mode, ip_input, cur_level
    global pin_required, pin_input, pending_join_room, sound_enabled, music_enabled, lan_status
    mouse_x, mouse_y = px, py

    if button == 3:
        use_ability()
        return

    if button != 1:
        return

    if menu_open:
        if screen_mode == "start_menu":
            if "resume" in ui_boxes and in_box(px, py, ui_boxes["resume"]):
                resume_current_game()
            elif "solo" in ui_boxes and in_box(px, py, ui_boxes["solo"]):
                screen_mode = "level_select"
            elif "lan" in ui_boxes and in_box(px, py, ui_boxes["lan"]):
                screen_mode = "lan_menu"
            elif "profile" in ui_boxes and in_box(px, py, ui_boxes["profile"]):
                screen_mode = "profile"
            return
        elif screen_mode == "profile":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "start_menu"
                return
            for sid in SKIN_IDS:
                k = f"skin_{sid}"
                if k in ui_boxes and in_box(px, py, ui_boxes[k]):
                    equip_skin(sid)
                    return
            return
        elif screen_mode == "level_select":
            if "resume" in ui_boxes and in_box(px, py, ui_boxes["resume"]):
                resume_current_game()
                return
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "start_menu"
                return
            if "boss_rush" in ui_boxes and in_box(px, py, ui_boxes["boss_rush"]):
                start_boss_rush()
                return
            for lvl_id, box in menu_boxes.items():
                if in_box(px, py, box):
                    select_level(lvl_id)
                    return
            return
        elif screen_mode == "lan_menu":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "start_menu"
            elif "host" in ui_boxes and in_box(px, py, ui_boxes["host"]):
                screen_mode = "lan_host_mode"
            elif "join" in ui_boxes and in_box(px, py, ui_boxes["join"]):
                screen_mode = "lan_join"
                lan_start_discovery()
            return
        elif screen_mode == "lan_host_mode":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "lan_menu"
            elif "mode_coop" in ui_boxes and in_box(px, py, ui_boxes["mode_coop"]):
                lan_start_host("coop")
            elif "mode_duel" in ui_boxes and in_box(px, py, ui_boxes["mode_duel"]):
                lan_start_host("duel")
            return
        elif screen_mode == "lan_host_lobby":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                lan_stop()
                screen_mode = "lan_host_mode"
                return
            if "toggle_pin" in ui_boxes and in_box(px, py, ui_boxes["toggle_pin"]):
                pin_required = not pin_required
                return
            if "my_ele" in ui_boxes and in_box(px, py, ui_boxes["my_ele"]):
                _cycle_local_duel_ele()
                return
            if "start" in ui_boxes and in_box(px, py, ui_boxes["start"]):
                lan_start_coop_game(reset_duel=True)
                return
            for lid in LEVEL_ORDER:
                k = f"lvl_{lid}"
                if k in ui_boxes and in_box(px, py, ui_boxes[k]):
                    cur_level = lid
                    if room_mode == "coop":
                        with net_lock:
                            for pl in players:
                                pl["ele"] = LEVELS[lid]["animal"]
                    lan_broadcast_lobby()
                    return
            for k, box in ui_boxes.items():
                if k.startswith("team_") and in_box(px, py, box):
                    t_pid = int(k[5:])
                    with net_lock:
                        for pl in players:
                            if pl["id"] == t_pid:
                                pl["team"] = 1 - pl.get("team", 0)
                                break
                    lan_broadcast_lobby()
                    return
            return
        elif screen_mode == "lan_join":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                lan_stop()
                screen_mode = "lan_menu"
                return
            for k, box in ui_boxes.items():
                if k.startswith("room_") and in_box(px, py, box):
                    rip = k[5:]
                    with net_lock:
                        rm = dict(lan_rooms[rip]) if rip in lan_rooms else None
                    if rm:
                        if rm.get("pin"):
                            pending_join_room = rm
                            pin_input = ""
                            lan_status = ""
                            screen_mode = "lan_pin"
                        else:
                            lan_connect(rm["ip"], rm["port"])
                    return
            for ch in "0123456789.":
                kb = f"ip_{ch}"
                if kb in ui_boxes and in_box(px, py, ui_boxes[kb]):
                    if len(ip_input) < 15:
                        ip_input += ch
                    return
            if "ip_del" in ui_boxes and in_box(px, py, ui_boxes["ip_del"]):
                ip_input = ip_input[:-1]
                return
            if "connect" in ui_boxes and in_box(px, py, ui_boxes["connect"]):
                lan_connect(ip_input, TCP_PORT)
                return
            return
        elif screen_mode == "lan_pin":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                pending_join_room = None
                pin_input = ""
                lan_status = ""
                screen_mode = "lan_join"
                lan_start_discovery()
                return
            for ch in "0123456789":
                kb = f"pin_{ch}"
                if kb in ui_boxes and in_box(px, py, ui_boxes[kb]):
                    if len(pin_input) < 4:
                        pin_input += ch
                    return
            if "pin_clear" in ui_boxes and in_box(px, py, ui_boxes["pin_clear"]):
                pin_input = ""
                return
            if "pin_del" in ui_boxes and in_box(px, py, ui_boxes["pin_del"]):
                pin_input = pin_input[:-1]
                return
            if "pin_connect" in ui_boxes and in_box(px, py, ui_boxes["pin_connect"]):
                if pending_join_room:
                    lan_connect(pending_join_room["ip"], pending_join_room["port"], pin=pin_input)
                return
            return
        elif screen_mode == "lan_client_lobby":
            if "my_ele" in ui_boxes and in_box(px, py, ui_boxes["my_ele"]):
                _cycle_local_duel_ele()
                return
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                lan_stop()
                screen_mode = "lan_join"
                lan_start_discovery()
            return
        return

    if game_over:
        if in_box(px, py, restart_btn_box):
            if net_mode == "host":
                lan_start_coop_game(reset_duel=(room_mode == "duel" and max(duel_score) >= duel_target_wins))
            elif net_mode == "solo":
                reset_game()
        elif in_box(px, py, go_menu_btn_box):
            _return_to_start_menu()
        return

    if shop_open:
        if in_box(px, py, shop_close_box) or in_box(px, py, shop_btn_box):
            shop_open = False
            return
        for key, box in shop_boxes.items():
            if in_box(px, py, box):
                handle_shop_click(key)
                return
        return

    if in_box(px, py, sound_btn_box):
        sound_enabled = not sound_enabled
        return

    if in_box(px, py, music_btn_box):
        music_enabled = not music_enabled
        update_music()
        return

    if in_box(px, py, menu_btn_box):
        _open_menu_preserve_game()
        return

    if in_box(px, py, shop_btn_box):
        shop_open = True
        return

    if in_box(px, py, pause_btn_box):
        paused = not paused
        return

    if paused:
        if in_box(px, py, pause_menu_btn_box):
            _open_menu_preserve_game()
        else:
            paused = False
        return

    if in_box(px, py, jump_btn_box):
        do_jump()
        return

    if in_box(px, py, switch_btn_box):
        cycle_weapon()
        return

    if in_box(px, py, reload_btn_box):
        start_reload()
        return

    if in_box(px, py, ability_btn_box):
        use_ability()
        return

    shoot_at(px, py)


def handle_key_down(key):
    global paused, shop_open, menu_open, game_over, screen_mode, ip_input, cur_level
    global pin_input, pending_join_room, lan_status

    if menu_open:
        if screen_mode == "start_menu":
            if key == "escape" and can_resume and not game_over:
                resume_current_game()
                return True
            if key in ("1", "enter", "numpadenter"):
                screen_mode = "level_select"
                return True
            elif key == "2":
                screen_mode = "lan_menu"
                return True
            elif key == "3":
                screen_mode = "profile"
                return True
            return False
        elif screen_mode == "profile":
            if key == "escape":
                screen_mode = "start_menu"
                return True
            return False
        elif screen_mode == "level_select":
            if key == "escape":
                screen_mode = "start_menu"
                return True
            if key == "1":
                select_level(LEVEL_ORDER[0])
                return True
            elif key == "2":
                select_level(LEVEL_ORDER[1])
                return True
            elif key == "3":
                select_level(LEVEL_ORDER[2])
                return True
            elif key == "4":
                start_boss_rush()
                return True
            return False
        elif screen_mode == "lan_menu":
            if key == "escape":
                screen_mode = "start_menu"
                return True
            elif key == "1":
                screen_mode = "lan_host_mode"
                return True
            elif key == "2":
                screen_mode = "lan_join"
                lan_start_discovery()
                return True
            return False
        elif screen_mode == "lan_host_mode":
            if key == "escape":
                screen_mode = "lan_menu"
                return True
            elif key == "1":
                lan_start_host("coop")
                return True
            elif key == "2":
                lan_start_host("duel")
                return True
            return False
        elif screen_mode == "lan_host_lobby":
            if key == "escape":
                lan_stop()
                screen_mode = "lan_host_mode"
                return True
            elif key in ("enter", "numpadenter", "spacebar"):
                lan_start_coop_game(reset_duel=True)
                return True
            elif key in ("1", "2", "3"):
                cur_level = LEVEL_ORDER[int(key) - 1]
                if room_mode == "coop":
                    with net_lock:
                        for pl in players:
                            pl["ele"] = LEVELS[cur_level]["animal"]
                lan_broadcast_lobby()
                return True
            return False
        elif screen_mode == "lan_join":
            if key == "escape":
                lan_stop()
                screen_mode = "lan_menu"
                return True
            elif key == "backspace":
                ip_input = ip_input[:-1]
                return True
            elif key in ("enter", "numpadenter"):
                lan_connect(ip_input, TCP_PORT)
                return True
            elif len(key) == 1 and key in "0123456789.":
                if len(ip_input) < 15:
                    ip_input += key
                return True
            return False
        elif screen_mode == "lan_pin":
            if key == "escape":
                pending_join_room = None
                pin_input = ""
                lan_status = ""
                screen_mode = "lan_join"
                lan_start_discovery()
                return True
            elif key == "backspace":
                pin_input = pin_input[:-1]
                return True
            elif key in ("enter", "numpadenter"):
                if pending_join_room:
                    lan_connect(pending_join_room["ip"], pending_join_room["port"], pin=pin_input)
                return True
            elif len(key) == 1 and key in "0123456789":
                if len(pin_input) < 4:
                    pin_input += key
                return True
            return False
        elif screen_mode == "lan_client_lobby":
            if key == "escape":
                lan_stop()
                screen_mode = "lan_join"
                lan_start_discovery()
                return True
            return False
        return False

    if game_over:
        if key in ("enter", "numpadenter", "spacebar"):
            if net_mode == "host":
                lan_start_coop_game(reset_duel=(room_mode == "duel" and max(duel_score) >= duel_target_wins))
            elif net_mode == "solo":
                reset_game()
            return True
        elif key == "escape":
            _return_to_start_menu()
            return True
        return False

    if key == "escape":
        if shop_open:
            shop_open = False
        else:
            paused = not paused
        return True

    if key in ("b", "m", "e"):
        if not paused:
            shop_open = not shop_open
        return True

    if key == "p":
        if not shop_open:
            paused = not paused
        return True

    if shop_open or (net_mode == "solo" and paused):
        return False

    if key in ("spacebar", "w", "up"):
        do_jump()
        return True
    elif key == "f":
        use_ability()
        return True
    elif key == "r":
        start_reload()
        return True
    elif key in ("q", "tab"):
        cycle_weapon()
        return True
    elif key == "1":
        select_weapon(0)
        return True
    elif key == "2":
        select_weapon(1)
        return True
    elif key == "3":
        select_weapon(2)
        return True
    elif key == "4":
        select_weapon(3)
        return True
    elif key == "5":
        select_weapon(4)
        return True
    elif key == "6":
        select_weapon(5)
        return True
    return False


# === ПРИМИТИВЫ РИСОВАНИЯ KIVY ===
def _pt_in_tri(p, a, b, c):
    px, py = p
    ax, ay = a
    bx, by = b
    cx, cy = c
    d1 = (px - bx) * (ay - by) - (ax - bx) * (py - by)
    d2 = (px - cx) * (by - cy) - (bx - cx) * (py - cy)
    d3 = (px - ax) * (cy - ay) - (cx - ax) * (py - ay)
    has_neg = (d1 < -1e-6) or (d2 < -1e-6) or (d3 < -1e-6)
    has_pos = (d1 > 1e-6) or (d2 > 1e-6) or (d3 > 1e-6)
    return not (has_neg and has_pos)


def _triangulate_poly(pts):
    n = len(pts)
    if n < 3:
        return []
    if n == 3:
        return [pts]
    v = list(pts)
    if len(v) > 3 and abs(v[0][0] - v[-1][0]) < 1e-6 and abs(v[0][1] - v[-1][1]) < 1e-6:
        v.pop()
    if len(v) < 3:
        return []
    area2 = 0.0
    for i in range(len(v)):
        x1, y1 = v[i]
        x2, y2 = v[(i + 1) % len(v)]
        area2 += x1 * y2 - x2 * y1
    if area2 < 0:
        v.reverse()
    tris = []
    guard = len(v) * len(v) + 10
    i = 0
    while len(v) > 3 and guard > 0:
        guard -= 1
        m = len(v)
        a = v[(i - 1) % m]
        b = v[i % m]
        c = v[(i + 1) % m]
        cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if cross > 1e-6:
            ear = True
            for j in range(m):
                if j in ((i - 1) % m, i % m, (i + 1) % m):
                    continue
                if _pt_in_tri(v[j], a, b, c):
                    ear = False
                    break
            if ear:
                tris.append((a, b, c))
                v.pop(i % m)
                i = i % max(1, len(v))
                continue
        i = (i + 1) % m
    if len(v) == 3:
        tris.append((v[0], v[1], v[2]))
    elif len(v) > 3:
        for k in range(1, len(v) - 1):
            tris.append((v[0], v[k], v[k + 1]))
    return tris


_cam_dx = 0.0
_cam_dy = 0.0


def draw_text(surf, x, y, text, px_size, color, anchor="center", bold=True):
    s = str(text)
    sz = max(9, int(abs(px_size)))
    key = (s, sz, bold)
    entry = _text_cache.get(key)
    if entry is None:
        if len(_text_cache) > 500:
            _text_cache.clear()
        lbl = CoreLabel(text=s, font_size=sz, bold=bold, color=(1, 1, 1, 1))
        lbl.refresh()
        tex = lbl.texture
        entry = (tex, tex.size[0], tex.size[1])
        _text_cache[key] = entry
    tex, tw, th = entry
    H = surf["h"]
    rx = (x + _cam_dx) if anchor == "w" else (x + _cam_dx - tw / 2.0)
    ry = H - (y + _cam_dy) - th / 2.0
    Color(*C(color))
    Rectangle(texture=tex, pos=(rx, ry), size=(tw, th))


def draw_rect(surf, x, y, w, h, fill=None, outline=None, width=1.5):
    if w <= 0 or h <= 0:
        return
    H = surf["h"]
    rx = x + _cam_dx
    ky_bot = H - (y + _cam_dy + h)
    if fill is not None:
        Color(*C(fill))
        Rectangle(pos=(rx, ky_bot), size=(w, h))
    if outline is not None:
        Color(*C(outline))
        Line(rectangle=(rx, ky_bot, w, h), width=max(0.8, width * 0.55))


def draw_line_seg(surf, x1, y1, x2, y2, width, color):
    H = surf["h"]
    Color(*C(color))
    Line(points=[x1 + _cam_dx, H - (y1 + _cam_dy), x2 + _cam_dx, H - (y2 + _cam_dy)], width=max(0.8, width * 0.55), cap="round")


def draw_rounded_rect(surf, x1, y1, x2, y2, r, fill=None, outline=None, width=2):
    H = surf["h"]
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    rad = max(0.0, min(float(r), w / 2.0, h / 2.0))
    rx = x1 + _cam_dx
    ky_bot = H - (y2 + _cam_dy)
    if fill is not None:
        Color(*C(fill))
        RoundedRectangle(pos=(rx, ky_bot), size=(w, h), radius=[rad])
    if outline is not None:
        Color(*C(outline))
        Line(rounded_rectangle=(rx, ky_bot, w, h, rad), width=max(0.8, width * 0.55))


def draw_oval(surf, x1, y1, x2, y2, fill=None, outline=None, width=1.5):
    if x1 > x2:
        x1, x2 = x2, x1
    if y1 > y2:
        y1, y2 = y2, y1
    H = surf["h"]
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    rx = x1 + _cam_dx
    ky_bot = H - (y2 + _cam_dy)
    if fill is not None:
        Color(*C(fill))
        Ellipse(pos=(rx, ky_bot), size=(w, h))
    if outline is not None:
        Color(*C(outline))
        Line(ellipse=(rx, ky_bot, w, h), width=max(0.8, width * 0.55))


def draw_dashed_oval(surf, x1, y1, x2, y2, color, width=2, segments=20):
    if x1 > x2:
        x1, x2 = x2, x1
    if y1 > y2:
        y1, y2 = y2, y1
    H = surf["h"]
    cx_e = (x1 + x2) / 2.0 + _cam_dx
    cy_e = (y1 + y2) / 2.0 + _cam_dy
    rx = max(1.0, (x2 - x1) / 2.0)
    ry = max(1.0, (y2 - y1) / 2.0)
    Color(*C(color))
    lw = max(0.8, width * 0.55)
    for i in range(0, segments, 2):
        a1 = 2 * math.pi * i / segments
        a2 = 2 * math.pi * (i + 1) / segments
        p1x, p1y = cx_e + rx * math.cos(a1), cy_e + ry * math.sin(a1)
        p2x, p2y = cx_e + rx * math.cos(a2), cy_e + ry * math.sin(a2)
        Line(points=[p1x, H - p1y, p2x, H - p2y], width=lw)


def draw_arc_shape(surf, x1, y1, x2, y2, start_deg, extent_deg, fill=None, outline=None, width=2, stroke_only=False):
    if x1 > x2:
        x1, x2 = x2, x1
        start_deg = 180.0 - (start_deg + extent_deg)
    if y1 > y2:
        y1, y2 = y2, y1
    H = surf["h"]
    cx_e = (x1 + x2) / 2.0 + _cam_dx
    cy_e = (y1 + y2) / 2.0 + _cam_dy
    rx = max(1.0, (x2 - x1) / 2.0)
    ry = max(1.0, (y2 - y1) / 2.0)
    steps = max(10, int(abs(extent_deg) / 8))
    kpts = []
    flat = []
    for i in range(steps + 1):
        ang = math.radians(start_deg + extent_deg * i / steps)
        px = cx_e + rx * math.cos(ang)
        py = H - (cy_e - ry * math.sin(ang))
        kpts.append((px, py))
        flat.extend((px, py))
    lw = max(0.8, width * 0.55)
    if stroke_only:
        if outline is not None and len(kpts) >= 2:
            Color(*C(outline))
            Line(points=flat, close=False, width=lw, cap="round", joint="round")
        return
    if fill is not None and len(kpts) >= 3:
        Color(*C(fill))
        p0 = kpts[0]
        for i in range(1, len(kpts) - 1):
            p1, p2 = kpts[i], kpts[i + 1]
            Triangle(points=[p0[0], p0[1], p1[0], p1[1], p2[0], p2[1]])
    if outline is not None and len(kpts) >= 2:
        Color(*C(outline))
        Line(points=flat, close=True, width=lw, joint="round")


def draw_smooth_line(surf, pts, width, color):
    if len(pts) < 2:
        return
    H = surf["h"]
    flat = []
    for p in pts:
        flat.extend((p[0] + _cam_dx, H - (p[1] + _cam_dy)))
    Color(*C(color))
    Line(points=flat, width=max(0.8, width * 0.5), cap="round", joint="round")


def draw_poly(surf, pts, fill=None, outline=None, width=1.5):
    if len(pts) < 2:
        return
    H = surf["h"]
    kpts = [(p[0] + _cam_dx, H - (p[1] + _cam_dy)) for p in pts]
    if fill is not None and len(kpts) >= 3:
        Color(*C(fill))
        if len(kpts) == 3:
            Triangle(points=[kpts[0][0], kpts[0][1], kpts[1][0], kpts[1][1], kpts[2][0], kpts[2][1]])
        elif len(kpts) == 4:
            Quad(points=[kpts[0][0], kpts[0][1], kpts[1][0], kpts[1][1], kpts[2][0], kpts[2][1], kpts[3][0], kpts[3][1]])
        else:
            for a, b, c in _triangulate_poly(kpts):
                Triangle(points=[a[0], a[1], b[0], b[1], c[0], c[1]])
    if outline is not None:
        flat = []
        for x, y in kpts:
            flat.extend((x, y))
        Color(*C(outline))
        Line(points=flat, close=True, width=max(0.8, width * 0.55), joint="round")


def _get_day_blend():
    # Returns (night_ratio 0..1, dusk_ratio 0..1)
    if menu_open:
        return 0.0, 0.0
    ang = (t * 0.015) % (2 * math.pi)
    c = math.cos(ang)  # +1 noon, -1 midnight
    night = max(0.0, -c)
    dusk = max(0.0, 1.0 - abs(c) * 2.2)
    return night, dusk


def _lerp_hex(c1, c2, f):
    f = max(0.0, min(1.0, f))
    a = C(c1)
    b = C(c2)
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, 1.0)


# === ОТРИСОВКА МИРА И ПЕРСОНАЖЕЙ ===
def draw_sky(surf, W, horizon_y):
    bands = LEVELS[cur_level]["sky_bands"]
    night, dusk = _get_day_blend()
    dusk_cols = ["#FF7B54", "#FFB26B", "#FFD56B", "#FFF1A8", "#FFE5B4"]
    night_cols = ["#0D1B2A", "#1B263B", "#263B52", "#354F6B", "#415A77"]
    bh = horizon_y / len(bands)
    for i, col in enumerate(bands):
        c_draw = col
        if dusk > 0.02:
            c_draw = _lerp_hex(c_draw, dusk_cols[min(i, len(dusk_cols) - 1)], dusk * 0.6)
        if night > 0.02:
            c_draw = _lerp_hex(c_draw, night_cols[min(i, len(night_cols) - 1)], night * 0.85)
        draw_rect(surf, 0, i * bh, W, bh + 3, fill=c_draw)
    if night > 0.25:
        for st in stars:
            if ((int(t * 2 + st["p"] * 3) + int(st["x"] * 10)) % 5) != 0:
                sx, sy, sr = st["x"] * W, st["y"] * horizon_y, st["r"]
                draw_oval(surf, sx - sr, sy - sr, sx + sr, sy + sr, fill="#FFF8E7")


def draw_cloud(surf, x, y, s, sc):
    r = 20 * s * sc
    col = LEVELS[cur_level]["cloud_color"]
    draw_oval(surf, x - r * 1.6, y - r * 0.5, x + r * 0.5, y + r * 0.6, fill=col)
    draw_oval(surf, x - r * 0.6, y - r * 0.9, x + r * 1.0, y + r * 0.6, fill=col)
    draw_oval(surf, x + r * 0.2, y - r * 0.5, x + r * 1.8, y + r * 0.6, fill=col)


def draw_background_hills(surf, W, horizon_y, sc):
    lvl = LEVELS[cur_level]
    if cur_level == "mountains":
        peaks = [
            (-0.05, 0.14, 0.34, 108, lvl["hill2"], True),
            (0.18, 0.36, 0.56, 132, lvl["hill1"], True),
            (0.45, 0.64, 0.85, 118, lvl["hill2"], True),
            (0.72, 0.90, 1.12, 138, lvl["hill1"], True),
        ]
        for x1f, xf, x2f, h, col, snow_cap in peaks:
            px, py = xf * W, horizon_y - h * sc
            draw_poly(surf, [(x1f * W, horizon_y + 10 * sc), (px, py), (x2f * W, horizon_y + 10 * sc)], fill=col)
            if snow_cap:
                draw_poly(
                    surf,
                    [
                        (px - (px - x1f * W) * 0.3, py + h * 0.3 * sc),
                        (px, py),
                        (px + (x2f * W - px) * 0.3, py + h * 0.3 * sc),
                        (px + (x2f * W - px) * 0.12, py + h * 0.24 * sc),
                        (px - (px - x1f * W) * 0.1, py + h * 0.25 * sc),
                    ],
                    fill="#EDF2F4",
                )
    else:
        draw_oval(surf, -W * 0.2, horizon_y - 45 * sc, W * 0.65, horizon_y + 90 * sc, fill=lvl["hill1"])
        draw_oval(surf, W * 0.35, horizon_y - 55 * sc, W * 1.25, horizon_y + 95 * sc, fill=lvl["hill2"])


def draw_tree(surf, x, base_y, s, sc):
    u = s * sc
    if cur_level == "savanna":
        draw_smooth_line(surf, [(x, base_y), (x - 3 * u, base_y - 38 * u)], max(2, 7 * u), "#5C3D24")
        draw_smooth_line(surf, [(x - 2 * u, base_y - 28 * u), (x - 28 * u, base_y - 58 * u)], max(1, 4.5 * u), "#5C3D24")
        draw_smooth_line(surf, [(x - 2 * u, base_y - 32 * u), (x + 26 * u, base_y - 56 * u)], max(1, 4.5 * u), "#5C3D24")
        draw_oval(surf, x - 52 * u, base_y - 70 * u, x + 52 * u, base_y - 48 * u, fill="#3F5220")
        draw_oval(surf, x - 40 * u, base_y - 76 * u, x + 40 * u, base_y - 54 * u, fill="#556B2F")
    else:
        snow = (cur_level == "winter")
        draw_smooth_line(surf, [(x, base_y + 2 * u), (x, base_y - 26 * u)], max(2, 6 * u), "#4A321F")
        tree_col = "#2A5C45" if snow else "#2D5A27"
        for y_bot, y_top, half_w in [(16, 46, 26), (34, 64, 21), (50, 78, 15)]:
            draw_poly(surf, [(x - half_w * u, base_y - y_bot * u), (x, base_y - y_top * u), (x + half_w * u, base_y - y_bot * u)], fill=tree_col)
            if snow:
                draw_poly(
                    surf,
                    [
                        (x - half_w * 0.55 * u, base_y - (y_bot + (y_top - y_bot) * 0.45) * u),
                        (x, base_y - y_top * u),
                        (x + half_w * 0.55 * u, base_y - (y_bot + (y_top - y_bot) * 0.45) * u),
                    ],
                    fill="#F1F8FC",
                )


def draw_obstacle(surf, ox, ground_y, obs, sc):
    if obs["broken"]:
        return
    k = obs["kind"]
    ow = max(1.5, 2 * sc)
    if k == "rock":
        draw_poly(
            surf,
            [
                (ox - 24 * sc, ground_y + 4 * sc), (ox - 18 * sc, ground_y - 26 * sc),
                (ox + 4 * sc, ground_y - 34 * sc), (ox + 22 * sc, ground_y - 16 * sc),
                (ox + 26 * sc, ground_y + 4 * sc),
            ],
            fill="#6C757D", outline="#343A40", width=ow,
        )
    elif k == "boulder":
        draw_poly(
            surf,
            [
                (ox - 28 * sc, ground_y + 4 * sc), (ox - 22 * sc, ground_y - 30 * sc),
                (ox - 2 * sc, ground_y - 40 * sc), (ox + 20 * sc, ground_y - 28 * sc),
                (ox + 28 * sc, ground_y + 4 * sc),
            ],
            fill="#5C677D", outline="#2B2D42", width=ow,
        )
        draw_poly(surf, [(ox - 10 * sc, ground_y - 34 * sc), (ox - 2 * sc, ground_y - 40 * sc), (ox + 9 * sc, ground_y - 32 * sc)], fill="#EDF2F4")
    elif k == "ice":
        draw_poly(
            surf,
            [
                (ox - 20 * sc, ground_y + 4 * sc), (ox - 10 * sc, ground_y - 36 * sc),
                (ox + 2 * sc, ground_y - 24 * sc), (ox + 10 * sc, ground_y - 42 * sc),
                (ox + 22 * sc, ground_y + 4 * sc),
            ],
            fill="#90E0EF", outline="#0077B6", width=ow,
        )
    elif k == "snowdrift":
        draw_arc_shape(surf, ox - 28 * sc, ground_y - 32 * sc, ox + 28 * sc, ground_y + 24 * sc, 0, 180, fill="#FFFFFF", outline="#8ECAE6", width=ow)
    elif k in ("log", "frozen_log"):
        draw_rect(surf, ox - 26 * sc, ground_y - 22 * sc, 52 * sc, 24 * sc, fill="#6F4E37", outline="#3E2723", width=ow)
        draw_oval(surf, ox + 18 * sc, ground_y - 22 * sc, ox + 30 * sc, ground_y + 2 * sc, fill="#A47148", outline="#3E2723", width=ow)
        if k == "frozen_log":
            draw_rect(surf, ox - 24 * sc, ground_y - 25 * sc, 48 * sc, 8 * sc, fill="#FFFFFF", outline="#90E0EF", width=1.0)
    elif k == "pine_stump":
        draw_rect(surf, ox - 16 * sc, ground_y - 26 * sc, 32 * sc, 29 * sc, fill="#5C4033", outline="#2F1B12", width=ow)
        draw_oval(surf, ox - 16 * sc, ground_y - 31 * sc, ox + 16 * sc, ground_y - 21 * sc, fill="#A47148", outline="#2F1B12", width=ow)
    else:
        draw_oval(surf, ox - 24 * sc, ground_y - 28 * sc, ox + 6 * sc, ground_y + 4 * sc, fill="#4A5D23", outline="#283618", width=ow)
        draw_oval(surf, ox - 6 * sc, ground_y - 34 * sc, ox + 24 * sc, ground_y + 4 * sc, fill="#606C38", outline="#283618", width=ow)


def draw_bird(surf, bx, by, b, sc):
    u = b["s"] * sc
    wing = math.sin(t * 2.2 + b["p"]) * 12 * u
    col = b["color"]
    draw_smooth_line(surf, [(bx - 16 * u, by - wing), (bx - 2 * u, by - 2 * u), (bx + 14 * u, by - wing * 0.85)], max(2, 3.8 * u), col)
    draw_oval(surf, bx - 10 * u, by - 5 * u, bx + 11 * u, by + 6 * u, fill=col, outline="#8C6D1F" if b["gold"] else None, width=1.2)
    draw_poly(surf, [(bx - 9 * u, by - 2 * u), (bx - 17 * u, by + 1 * u), (bx - 9 * u, by + 3 * u)], fill="#FF9F1C")
    night, _ = _get_day_blend()
    eye_c = "#FFD166" if (night > 0.45 or b["gold"]) else "#FFFFFF"
    draw_oval(surf, bx - 7 * u, by - 2.5 * u, bx - 4.5 * u, by, fill=eye_c)


def draw_shield_target(surf, sx, sy, sc, kind="shield"):
    r = 18 * sc
    if kind == "med":
        draw_oval(surf, sx - r * 1.25, sy - r * 1.25, sx + r * 1.25, sy + r * 1.25, fill="#2A9D8F", outline="#FFFFFF", width=max(1.5, 2 * sc))
        draw_rounded_rect(surf, sx - 11 * sc, sy - 11 * sc, sx + 11 * sc, sy + 11 * sc, 5 * sc, fill="#FFFFFF")
        draw_rect(surf, sx - 2.5 * sc, sy - 7 * sc, 5 * sc, 14 * sc, fill="#E63946")
        draw_rect(surf, sx - 7 * sc, sy - 2.5 * sc, 14 * sc, 5 * sc, fill="#E63946")
    elif kind == "bomb":
        draw_oval(surf, sx - r * 1.2, sy - r * 1.2, sx + r * 1.2, sy + r * 1.2, fill="#FF6B35", outline="#FFD166", width=max(1.5, 2 * sc))
        draw_oval(surf, sx - r * 0.85, sy - r * 0.85, sx + r * 0.85, sy + r * 0.85, fill="#222222", outline="#FFFFFF", width=1.4)
        draw_smooth_line(surf, [(sx + 4 * sc, sy - 14 * sc), (sx + 10 * sc, sy - 22 * sc)], max(1.5, 2 * sc), "#FFD166")
        draw_text(surf, sx, sy, "Б", max(9, int(11 * sc)), "#FF6B6B")
    elif kind == "x2":
        draw_oval(surf, sx - r * 1.22, sy - r * 1.22, sx + r * 1.22, sy + r * 1.22, fill="#FFB703", outline="#FFFFFF", width=max(1.5, 2 * sc))
        draw_oval(surf, sx - r * 0.88, sy - r * 0.88, sx + r * 0.88, sy + r * 0.88, fill="#D97706", outline="#FFF3B0", width=1.4)
        draw_text(surf, sx, sy, "x2", max(9, int(11 * sc)), "#FFFFFF")
    else:
        draw_oval(surf, sx - r * 1.25, sy - r * 1.25, sx + r * 1.25, sy + r * 1.25, fill="#4CC9F0", outline="#FFFFFF", width=max(1.5, 2 * sc))
        draw_poly(
            surf,
            [(sx - 10 * sc, sy - 9 * sc), (sx + 10 * sc, sy - 9 * sc), (sx + 10 * sc, sy + 2 * sc), (sx, sy + 12 * sc), (sx - 10 * sc, sy + 2 * sc)],
            fill="#1D3557", outline="#FFD166", width=max(1.5, 2 * sc),
        )
        draw_text(surf, sx, sy - 1 * sc, "Щ", max(9, int(11 * sc)), "#FFD166")


def draw_boss(surf, W, horizon_y, ground_y, sc):
    if boss is None:
        return

    flash = boss["hit_flash"] > 0
    ow = max(1.5, 2.2 * sc)
    k = boss["kind"]

    if k == "eagle":
        bx = boss["x"] * W
        by = boss["y"] * horizon_y
        u = 2.4 * sc
        wing = math.sin(boss["phase"] * 2.5) * 16 * u

        body_col = "#FF8FA3" if flash else "#5C3A21"
        wing_col = "#FFB3C1" if flash else "#3D2514"
        head_col = "#FFE5EC" if flash else "#FFF8E7"

        draw_poly(surf, [(bx + 14 * u, by - 2 * u), (bx + 28 * u, by - 9 * u), (bx + 28 * u, by + 8 * u), (bx + 14 * u, by + 4 * u)], fill="#FFF3B0", outline="#3D2514", width=ow)
        draw_smooth_line(surf, [(bx + 2 * u, by - 3 * u), (bx + 18 * u, by - wing * 0.95 - 10 * u)], max(3, 7 * u), wing_col)
        draw_oval(surf, bx - 16 * u, by - 9 * u, bx + 17 * u, by + 9 * u, fill=body_col, outline="#2A180D", width=ow)
        draw_smooth_line(surf, [(bx - 4 * u, by + 8 * u), (bx - 9 * u, by + 15 * u)], max(2, 2.2 * u), "#FF9F1C")
        draw_smooth_line(surf, [(bx + 2 * u, by + 8 * u), (bx - 3 * u, by + 15 * u)], max(2, 2.2 * u), "#FF9F1C")
        draw_oval(surf, bx - 21 * u, by - 12 * u, bx - 6 * u, by + 3 * u, fill=head_col, outline="#2A180D", width=ow)
        draw_poly(surf, [(bx - 13 * u, by - 11 * u), (bx - 7 * u, by - 18 * u), (bx - 5 * u, by - 10 * u)], fill="#FFD166", outline="#2A180D")
        draw_poly(surf, [(bx - 20 * u, by - 7 * u), (bx - 30 * u, by - 2 * u), (bx - 20 * u, by + 1 * u)], fill="#FFB703", outline="#2A180D", width=max(1, 1.4 * sc))
        draw_oval(surf, bx - 16 * u, by - 8 * u, bx - 12 * u, by - 4 * u, fill="#D62828", outline="#FFFFFF")
        draw_smooth_line(surf, [(bx - 2 * u, by - 1 * u), (bx + 14 * u, by - wing * 1.1)], max(3, 8 * u), body_col)
        if boss["state"] == "swoop_warn":
            draw_text(surf, bx, by - 26 * u, "ПИКЕ!", max(12, int(15 * sc)), "#FF4D6D")

    elif k == "snow_owl":
        bx = boss["x"] * W
        by = boss["y"] * horizon_y
        u = 2.4 * sc
        wing = math.sin(boss["phase"] * 2.4) * 16 * u

        body_col = "#FF8FA3" if flash else "#F1F8FC"
        wing_col = "#FFB3C1" if flash else "#B8D0E6"
        line_col = "#3D5A80"

        draw_poly(surf, [(bx + 14 * u, by - 3 * u), (bx + 26 * u, by - 8 * u), (bx + 26 * u, by + 7 * u), (bx + 14 * u, by + 4 * u)], fill=wing_col, outline=line_col, width=ow)
        draw_smooth_line(surf, [(bx + 2 * u, by - 2 * u), (bx + 18 * u, by - wing * 0.9 - 10 * u)], max(3, 7 * u), wing_col)
        draw_oval(surf, bx - 16 * u, by - 10 * u, bx + 16 * u, by + 10 * u, fill=body_col, outline=line_col, width=ow)
        for sx, sy in [(-4, -2), (3, 1), (8, -3), (-1, 4)]:
            draw_oval(surf, bx + sx * u, by + sy * u, bx + (sx + 3) * u, by + (sy + 2) * u, fill="#89A8C9")
        draw_oval(surf, bx - 20 * u, by - 13 * u, bx - 4 * u, by + 4 * u, fill=body_col, outline=line_col, width=ow)
        draw_poly(surf, [(bx - 16 * u, by - 11 * u), (bx - 13 * u, by - 18 * u), (bx - 10 * u, by - 11 * u)], fill="#90E0EF", outline=line_col)
        draw_poly(surf, [(bx - 9 * u, by - 11 * u), (bx - 5 * u, by - 17 * u), (bx - 4 * u, by - 10 * u)], fill="#90E0EF", outline=line_col)
        draw_poly(surf, [(bx - 19 * u, by - 5 * u), (bx - 26 * u, by - 1 * u), (bx - 19 * u, by + 2 * u)], fill="#2B2D42")
        draw_oval(surf, bx - 17 * u, by - 9 * u, bx - 12 * u, by - 4 * u, fill="#FFD60A", outline=line_col, width=1.4)
        draw_oval(surf, bx - 15.5 * u, by - 7.5 * u, bx - 13.5 * u, by - 5.5 * u, fill="#111111")
        draw_smooth_line(surf, [(bx - 2 * u, by), (bx + 14 * u, by - wing * 1.1)], max(3, 8 * u), body_col)

    elif k == "condor":
        bx = boss["x"] * W
        by = boss["y"] * horizon_y
        u = 2.5 * sc
        wing = math.sin(boss["phase"] * 2.2) * 17 * u

        body_col = "#FF8FA3" if flash else "#2B2D42"
        wing_col = "#FFB3C1" if flash else "#1A1B26"

        draw_poly(surf, [(bx + 14 * u, by - 2 * u), (bx + 29 * u, by - 8 * u), (bx + 29 * u, by + 7 * u), (bx + 14 * u, by + 4 * u)], fill="#495057", outline="#111111", width=ow)
        draw_smooth_line(surf, [(bx + 2 * u, by - 3 * u), (bx + 20 * u, by - wing * 0.9 - 11 * u)], max(3, 7 * u), wing_col)
        draw_oval(surf, bx - 16 * u, by - 9 * u, bx + 18 * u, by + 9 * u, fill=body_col, outline="#111111", width=ow)
        draw_oval(surf, bx - 11 * u, by - 9 * u, bx - 2 * u, by + 6 * u, fill="#F8F9FA", outline="#2B2D42", width=1.4)
        draw_oval(surf, bx - 22 * u, by - 11 * u, bx - 8 * u, by + 2 * u, fill="#6C757D" if not flash else "#FFB3C1", outline="#111111", width=ow)
        draw_oval(surf, bx - 18 * u, by - 15 * u, bx - 11 * u, by - 9 * u, fill="#E63946")
        draw_poly(surf, [(bx - 21 * u, by - 7 * u), (bx - 31 * u, by - 1 * u), (bx - 21 * u, by + 2 * u)], fill="#E9C46A", outline="#111111", width=1.4)
        draw_oval(surf, bx - 17 * u, by - 7 * u, bx - 14 * u, by - 4 * u, fill="#FFBE0B")
        draw_smooth_line(surf, [(bx - 2 * u, by), (bx + 16 * u, by - wing * 1.15)], max(3, 8 * u), body_col)

    elif k == "hippo":
        hx = boss["x"] * W
        stomp_hop = math.sin((22 - boss["state_timer"]) / 22 * math.pi) * 26 * sc if boss["state"] == "stomp" else 0.0
        hy = ground_y - 34 * sc - stomp_hop
        warn = (boss["state"] == "warn")
        body_col = "#FF8FA3" if flash else ("#B5334A" if warn else "#6D597A")
        dark_col = "#C94C64" if flash else ("#801F32" if warn else "#4A3B54")
        snout_col = "#FFB3C1" if flash else ("#C94C64" if warn else "#8A7099")

        draw_oval(surf, hx - 62 * sc, ground_y - 6 * sc, hx + 62 * sc, ground_y + 12 * sc, fill=LEVELS[cur_level]["shadow_color"])
        step = math.sin(boss["phase"] * 2.2) * 10 * sc
        for lx, off in [(-36, step), (-14, -step), (16, step), (38, -step)]:
            ry1 = hy + 10 * sc + min(0.0, off * 0.4)
            ry2 = ground_y + 4 * sc + min(0.0, off * 0.4)
            draw_rect(surf, hx + lx * sc - 9 * sc, ry1, 18 * sc, max(1.0, ry2 - ry1), fill=dark_col, outline="#2B1E2E", width=ow)
        draw_smooth_line(surf, [(hx + 52 * sc, hy - 4 * sc), (hx + 66 * sc, hy + 8 * sc)], max(2, 4 * sc), "#2B1E2E")
        draw_oval(surf, hx - 54 * sc, hy - 34 * sc, hx + 56 * sc, hy + 26 * sc, fill=body_col, outline="#2B1E2E", width=ow)
        draw_oval(surf, hx - 74 * sc, hy - 30 * sc, hx - 18 * sc, hy + 18 * sc, fill=body_col, outline="#2B1E2E", width=ow)
        draw_oval(surf, hx - 86 * sc, hy - 14 * sc, hx - 40 * sc, hy + 20 * sc, fill=snout_col, outline="#2B1E2E", width=ow)
        draw_poly(surf, [(hx - 76 * sc, hy + 2 * sc), (hx - 72 * sc, hy - 12 * sc), (hx - 66 * sc, hy + 2 * sc)], fill="#FFFCE6", outline="#2B1E2E")
        draw_poly(surf, [(hx - 62 * sc, hy + 4 * sc), (hx - 58 * sc, hy - 8 * sc), (hx - 52 * sc, hy + 4 * sc)], fill="#FFFCE6", outline="#2B1E2E")
        draw_oval(surf, hx - 40 * sc, hy - 36 * sc, hx - 28 * sc, hy - 22 * sc, fill=dark_col, outline="#2B1E2E", width=ow)
        draw_oval(surf, hx - 58 * sc, hy - 22 * sc, hx - 48 * sc, hy - 12 * sc, fill="#FFBE0B", outline="#2B1E2E", width=1.5)
        draw_oval(surf, hx - 56 * sc, hy - 19 * sc, hx - 51 * sc, hy - 14 * sc, fill="#D62828")
        if warn:
            draw_text(surf, hx - 10 * sc, hy - 48 * sc, "РЫВОК!", max(12, int(15 * sc)), "#FF4D6D")
        elif boss["state"] == "stomp":
            draw_text(surf, hx - 10 * sc, hy - 48 * sc, "ТОПОТ!", max(12, int(15 * sc)), "#FFD166")

    elif k == "yeti":
        hx = boss["x"] * W
        hy = ground_y - 46 * sc
        warn = (boss["state"] == "warn")
        fur_col = "#FF8FA3" if flash else ("#E63946" if warn else "#F1F8FC")
        shade_col = "#FFB3C1" if flash else ("#A81D2B" if warn else "#B8D0E6")
        face_col = "#FFB3C1" if flash else "#7492B0"

        draw_oval(surf, hx - 56 * sc, ground_y - 6 * sc, hx + 56 * sc, ground_y + 12 * sc, fill=LEVELS[cur_level]["shadow_color"])
        step = math.sin(boss["phase"] * 2.0) * 11 * sc
        for lx, off in [(-22, step), (18, -step)]:
            ry1 = hy + 12 * sc + min(0.0, off * 0.4)
            ry2 = ground_y + 4 * sc + min(0.0, off * 0.4)
            draw_rect(surf, hx + lx * sc - 12 * sc, ry1, 24 * sc, max(1.0, ry2 - ry1), fill=shade_col, outline="#3D5A80", width=ow)
        draw_oval(surf, hx - 46 * sc, hy - 40 * sc, hx + 46 * sc, hy + 24 * sc, fill=fur_col, outline="#3D5A80", width=ow)
        arm_ang = math.sin(boss["phase"] * 2.2) * 10 * sc
        draw_smooth_line(surf, [(hx - 24 * sc, hy - 18 * sc), (hx - 50 * sc, hy + 8 * sc + arm_ang)], max(4, 18 * sc), shade_col)
        draw_smooth_line(surf, [(hx - 24 * sc, hy - 18 * sc), (hx - 48 * sc, hy + 6 * sc + arm_ang)], max(3, 13 * sc), fur_col)
        draw_oval(surf, hx - 34 * sc, hy - 66 * sc, hx + 22 * sc, hy - 16 * sc, fill=fur_col, outline="#3D5A80", width=ow)
        draw_oval(surf, hx - 30 * sc, hy - 54 * sc, hx + 4 * sc, hy - 22 * sc, fill=face_col, outline="#3D5A80", width=1.5)
        draw_poly(surf, [(hx - 14 * sc, hy - 62 * sc), (hx - 20 * sc, hy - 78 * sc), (hx - 4 * sc, hy - 64 * sc)], fill="#90E0EF", outline="#3D5A80")
        draw_oval(surf, hx - 26 * sc, hy - 48 * sc, hx - 16 * sc, hy - 40 * sc, fill="#00F5D4", outline="#1D3557", width=1.4)
        draw_poly(surf, [(hx - 26 * sc, hy - 26 * sc), (hx - 22 * sc, hy - 34 * sc), (hx - 17 * sc, hy - 26 * sc)], fill="#FFFFFF")
        draw_poly(surf, [(hx - 12 * sc, hy - 26 * sc), (hx - 8 * sc, hy - 34 * sc), (hx - 3 * sc, hy - 26 * sc)], fill="#FFFFFF")
        if warn:
            draw_text(surf, hx - 6 * sc, hy - 86 * sc, "РЫВОК!", max(12, int(15 * sc)), "#FF4D6D")

    elif k == "wyvern":
        bx = boss["x"] * W
        by = boss["y"] * horizon_y
        u = 2.45 * sc
        wing = math.sin(boss["phase"] * 2.3) * 18 * u

        body_col = "#FF8FA3" if flash else "#4A202A"
        wing_col = "#FFB3C1" if flash else "#D94E28"
        line_col = "#1A0D10"

        # Хвост с жалом
        draw_smooth_line(surf, [(bx + 14 * u, by + 2 * u), (bx + 28 * u, by + 6 * u), (bx + 36 * u, by - 4 * u)], max(3, 5 * u), body_col)
        draw_poly(surf, [(bx + 33 * u, by - 8 * u), (bx + 42 * u, by - 6 * u), (bx + 36 * u, by + 1 * u)], fill="#FF9F1C", outline=line_col)
        # Дальнее крыло
        draw_poly(surf, [(bx - 2 * u, by - 4 * u), (bx + 18 * u, by - wing - 14 * u), (bx + 22 * u, by - wing * 0.4)], fill=wing_col, outline=line_col, width=ow)
        # Тело и шипы
        draw_oval(surf, bx - 16 * u, by - 9 * u, bx + 17 * u, by + 10 * u, fill=body_col, outline=line_col, width=ow)
        for sx in (-6, 2, 9):
            draw_poly(surf, [(bx + sx * u, by - 8 * u), (bx + (sx + 3) * u, by - 14 * u), (bx + (sx + 5) * u, by - 8 * u)], fill="#FF9F1C", outline=line_col)
        # Голова, рога, пасть, глаз
        draw_oval(surf, bx - 24 * u, by - 13 * u, bx - 7 * u, by + 3 * u, fill=body_col, outline=line_col, width=ow)
        draw_poly(surf, [(bx - 13 * u, by - 11 * u), (bx - 4 * u, by - 20 * u), (bx - 8 * u, by - 9 * u)], fill="#FFD166", outline=line_col)
        draw_poly(surf, [(bx - 21 * u, by - 6 * u), (bx - 32 * u, by - 3 * u), (bx - 22 * u, by + 2 * u)], fill="#7B241C", outline=line_col, width=1.4)
        draw_oval(surf, bx - 19 * u, by - 9 * u, bx - 14 * u, by - 4 * u, fill="#FFBE0B", outline="#FFFFFF")
        # Переднее крыло
        draw_poly(surf, [(bx - 4 * u, by), (bx + 14 * u, by - wing * 1.15 - 6 * u), (bx + 16 * u, by - wing * 0.3 + 4 * u)], fill=body_col, outline=line_col, width=ow)
        if boss["state"] == "swoop_warn":
            draw_text(surf, bx, by - 26 * u, "ПИКЕ!", max(12, int(15 * sc)), "#FF4D6D")

    elif k == "rhino":
        hx = boss["x"] * W
        hy = ground_y - 34 * sc
        warn = (boss["state"] == "warn")
        body_col = "#FF8FA3" if flash else ("#B5334A" if warn else "#6C757D")
        plate_col = "#FFB3C1" if flash else ("#801F32" if warn else "#495057")

        draw_oval(surf, hx - 66 * sc, ground_y - 6 * sc, hx + 66 * sc, ground_y + 12 * sc, fill=LEVELS[cur_level]["shadow_color"])
        step = math.sin(boss["phase"] * 2.3) * 10 * sc
        for lx, off in [(-38, step), (-14, -step), (18, step), (40, -step)]:
            ry1 = hy + 10 * sc + min(0.0, off * 0.4)
            ry2 = ground_y + 4 * sc + min(0.0, off * 0.4)
            draw_rect(surf, hx + lx * sc - 9 * sc, ry1, 18 * sc, max(1.0, ry2 - ry1), fill=plate_col, outline="#212529", width=ow)
        # Хвост
        draw_smooth_line(surf, [(hx + 54 * sc, hy - 4 * sc), (hx + 68 * sc, hy + 10 * sc)], max(2, 4 * sc), "#212529")
        # Бронированное тело
        draw_oval(surf, hx - 56 * sc, hy - 36 * sc, hx + 58 * sc, hy + 24 * sc, fill=body_col, outline="#212529", width=ow)
        draw_arc_shape(surf, hx - 22 * sc, hy - 36 * sc, hx + 24 * sc, hy + 20 * sc, 200, 140, outline="#212529", width=ow, stroke_only=True)
        # Голова и два рога
        draw_oval(surf, hx - 82 * sc, hy - 26 * sc, hx - 26 * sc, hy + 18 * sc, fill=body_col, outline="#212529", width=ow)
        draw_poly(surf, [(hx - 48 * sc, hy - 24 * sc), (hx - 42 * sc, hy - 38 * sc), (hx - 35 * sc, hy - 24 * sc)], fill=plate_col, outline="#212529")
        # Большой и малый рог
        draw_poly(surf, [(hx - 80 * sc, hy - 4 * sc), (hx - 104 * sc, hy - 34 * sc), (hx - 66 * sc, hy - 14 * sc)], fill="#FFFCE6", outline="#343A40", width=ow)
        draw_poly(surf, [(hx - 64 * sc, hy - 10 * sc), (hx - 74 * sc, hy - 28 * sc), (hx - 54 * sc, hy - 15 * sc)], fill="#EAE2B7", outline="#343A40", width=1.4)
        # Глаз
        draw_oval(surf, hx - 60 * sc, hy - 16 * sc, hx - 50 * sc, hy - 7 * sc, fill="#FFBE0B", outline="#111111", width=1.4)
        draw_oval(surf, hx - 58 * sc, hy - 14 * sc, hx - 53 * sc, hy - 9 * sc, fill="#D62828")
        if warn:
            draw_text(surf, hx - 14 * sc, hy - 50 * sc, "ТАРАН!", max(12, int(15 * sc)), "#FF4D6D")

    elif k == "polar_bear":
        hx = boss["x"] * W
        hy = ground_y - 38 * sc
        warn = (boss["state"] == "warn")
        fur_col = "#FF8FA3" if flash else ("#E63946" if warn else "#F8F9FA")
        shade_col = "#FFB3C1" if flash else ("#A81D2B" if warn else "#C8DCEB")
        line_col = "#1D3557"

        draw_oval(surf, hx - 64 * sc, ground_y - 6 * sc, hx + 64 * sc, ground_y + 12 * sc, fill=LEVELS[cur_level]["shadow_color"])
        step = math.sin(boss["phase"] * 2.1) * 11 * sc
        for lx, off in [(-36, step), (-14, -step), (18, step), (40, -step)]:
            ry1 = hy + 10 * sc + min(0.0, off * 0.4)
            ry2 = ground_y + 4 * sc + min(0.0, off * 0.4)
            draw_rect(surf, hx + lx * sc - 10 * sc, ry1, 20 * sc, max(1.0, ry2 - ry1), fill=shade_col, outline=line_col, width=ow)
        # Ледяные шипы на спине
        for sx, h_sp in [(-24, 20), (-2, 26), (20, 18)]:
            draw_poly(surf, [(hx + (sx - 10) * sc, hy - 28 * sc), (hx + sx * sc, hy - (28 + h_sp) * sc), (hx + (sx + 10) * sc, hy - 28 * sc)], fill="#4CC9F0", outline="#1D3557", width=1.4)
        # Туловище и голова
        draw_oval(surf, hx - 54 * sc, hy - 34 * sc, hx + 56 * sc, hy + 24 * sc, fill=fur_col, outline=line_col, width=ow)
        draw_oval(surf, hx - 78 * sc, hy - 36 * sc, hx - 26 * sc, hy + 10 * sc, fill=fur_col, outline=line_col, width=ow)
        draw_oval(surf, hx - 50 * sc, hy - 42 * sc, hx - 36 * sc, hy - 28 * sc, fill=shade_col, outline=line_col, width=1.4)
        draw_oval(surf, hx - 86 * sc, hy - 18 * sc, hx - 56 * sc, hy + 6 * sc, fill=shade_col, outline=line_col, width=1.4)
        draw_oval(surf, hx - 86 * sc, hy - 15 * sc, hx - 76 * sc, hy - 6 * sc, fill="#1D3557")
        draw_oval(surf, hx - 62 * sc, hy - 26 * sc, hx - 53 * sc, hy - 18 * sc, fill="#00F5D4", outline="#1D3557", width=1.3)
        if warn:
            draw_text(surf, hx - 12 * sc, hy - 58 * sc, "РЫВОК!", max(12, int(15 * sc)), "#FF4D6D")

    else:
        hx = boss["x"] * W
        pounce = math.sin((0.78 - boss["x"]) / 0.64 * math.pi) * 26 * sc if boss["state"] == "charge" else 0.0
        hy = ground_y - 28 * sc - pounce
        warn = (boss["state"] == "warn")
        fur_col = "#FF8FA3" if flash else ("#E63946" if warn else "#E5E5E5")
        dark_col = "#FFB3C1" if flash else ("#A81D2B" if warn else "#B8B8C2")
        spot_col = "#495057"

        draw_oval(surf, hx - 54 * sc, ground_y - 6 * sc, hx + 54 * sc, ground_y + 10 * sc, fill=LEVELS[cur_level]["shadow_color"])
        tw = math.sin(boss["phase"] * 2) * 10 * sc
        draw_smooth_line(surf, [(hx + 44 * sc, hy - 6 * sc), (hx + 76 * sc, hy - 18 * sc + tw), (hx + 96 * sc, hy - 32 * sc + tw)], max(3, 11 * sc), fur_col)
        step = math.sin(boss["phase"] * 2.6) * 12 * sc
        for lx, off in [(-34, step), (-16, -step), (20, step), (36, -step)]:
            draw_smooth_line(surf, [(hx + lx * sc, hy + 8 * sc), (hx + (lx - off * 0.4) * sc, ground_y - pounce * 0.5)], max(3, 11 * sc), dark_col)
        draw_oval(surf, hx - 48 * sc, hy - 22 * sc, hx + 50 * sc, hy + 18 * sc, fill=fur_col, outline="#343A40", width=ow)
        for sx, sy in [(-24, -8), (-4, 2), (16, -9), (30, 3), (4, -10)]:
            draw_oval(surf, hx + sx * sc, hy + sy * sc, hx + (sx + 8) * sc, hy + (sy + 7) * sc, fill=spot_col)
        draw_oval(surf, hx - 68 * sc, hy - 32 * sc, hx - 24 * sc, hy + 8 * sc, fill=fur_col, outline="#343A40", width=ow)
        draw_poly(surf, [(hx - 46 * sc, hy - 28 * sc), (hx - 40 * sc, hy - 40 * sc), (hx - 33 * sc, hy - 28 * sc)], fill=dark_col, outline="#343A40")
        draw_oval(surf, hx - 74 * sc, hy - 14 * sc, hx - 50 * sc, hy + 6 * sc, fill=dark_col, outline="#343A40", width=1.5)
        draw_oval(surf, hx - 60 * sc, hy - 24 * sc, hx - 51 * sc, hy - 16 * sc, fill="#FFD60A", outline="#111111", width=1.3)
        draw_oval(surf, hx - 58 * sc, hy - 22 * sc, hx - 54 * sc, hy - 18 * sc, fill="#111111")
        if warn:
            draw_text(surf, hx - 14 * sc, hy - 48 * sc, "ПРЫЖОК!", max(12, int(15 * sc)), "#FF4D6D")


def draw_boss_projectiles(surf, sc):
    for bp in boss_projectiles:
        x, y = bp["x"], bp["y"]
        pk = bp["kind"]
        if pk in ("feather", "stone_feather", "icicle"):
            ang = math.atan2(bp["vy"], bp["vx"])
            ca, sa = math.cos(ang), math.sin(ang)
            px, py = -sa * 5 * sc, ca * 5 * sc
            if pk == "icicle":
                fill_c, out_c = "#90E0EF", "#FFFFFF"
            elif pk == "stone_feather":
                fill_c, out_c = "#495057", "#E9ECEF"
            else:
                fill_c, out_c = "#FF6B35", "#FFD166"
            draw_poly(
                surf,
                [(x + ca * 15 * sc, y + sa * 15 * sc), (x - ca * 10 * sc + px, y - sa * 10 * sc + py), (x - ca * 10 * sc - px, y - sa * 10 * sc - py)],
                fill=fill_c, outline=out_c, width=1.5,
            )
        elif pk == "snowball":
            r = 14 * sc
            draw_oval(surf, x - r, y - r, x + r, y + r, fill="#FFFFFF", outline="#89A8C9", width=max(1.5, 2 * sc))
            draw_oval(surf, x - r * 0.4, y - r * 0.4, x + r * 0.2, y + r * 0.2, fill="#DCEBF7")
        elif pk == "rock_shot":
            r = 12 * sc
            draw_poly(
                surf,
                [(x - r, y + r * 0.4), (x - r * 0.7, y - r * 0.8), (x + r * 0.3, y - r), (x + r, y - r * 0.2), (x + r * 0.6, y + r * 0.8)],
                fill="#6C757D", outline="#2B2D42", width=max(1.5, 2 * sc),
            )
        elif pk == "sky_rock":
            r = 16 * sc
            draw_poly(
                surf,
                [(x - r, y + r * 0.4), (x - r * 0.6, y - r * 0.9), (x + r * 0.4, y - r), (x + r, y - r * 0.1), (x + r * 0.5, y + r * 0.9)],
                fill="#495057", outline="#E9C46A", width=max(1.5, 2 * sc),
            )
        elif pk == "shockwave":
            draw_arc_shape(surf, x - 24 * sc, y - 26 * sc, x + 22 * sc, y + 22 * sc, 30, 130, fill="#D4A338", outline="#FFF3B0", width=max(2, 2.5 * sc))
            draw_arc_shape(surf, x - 14 * sc, y - 16 * sc, x + 16 * sc, y + 16 * sc, 30, 130, fill="#E8C67D")
        elif pk == "fireball":
            r = 13 * sc
            draw_oval(surf, x - r * 1.2, y - r * 1.2, x + r * 1.2, y + r * 1.2, fill="#FF6B35", outline="#FFD166", width=max(1.5, 2 * sc))
            draw_oval(surf, x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55, fill="#FFF3B0")
        elif pk == "ice_shard":
            ang = math.atan2(bp["vy"], bp["vx"])
            ca, sa = math.cos(ang), math.sin(ang)
            px, py = -sa * 6 * sc, ca * 6 * sc
            draw_poly(
                surf,
                [(x + ca * 17 * sc, y + sa * 17 * sc), (x - ca * 12 * sc + px, y - sa * 12 * sc + py), (x - ca * 16 * sc, y - sa * 16 * sc), (x - ca * 12 * sc - px, y - sa * 12 * sc - py)],
                fill="#4CC9F0", outline="#FFFFFF", width=1.6,
            )
        elif pk == "horn_rock":
            r = 14 * sc
            draw_poly(
                surf,
                [(x - r, y + r * 0.5), (x - r * 0.6, y - r), (x + r * 0.4, y - r * 0.9), (x + r, y - r * 0.1), (x + r * 0.7, y + r * 0.8)],
                fill="#8D6E63", outline="#3E2723", width=max(1.5, 2 * sc),
            )
        else:
            r = 12 * sc
            draw_oval(surf, x - r, y - r, x + r, y + r, fill="#5C4033", outline="#2B1E16", width=max(1.5, 2 * sc))
            draw_oval(surf, x - r * 0.4, y - r * 0.4, x + r * 0.2, y + r * 0.2, fill="#8D6E63")


def draw_leg(surf, hx, hy, phase, color, sc, p_jump_y=0.0, dir_f=1):
    if p_jump_y > 2:
        ang1, ang2 = 0.45, -0.35
    else:
        ang1 = math.sin(phase) * 0.55
        ang2 = ang1 - max(0.0, -math.cos(phase)) * 0.75
    kx, ky = hx + math.sin(ang1) * 30 * sc * dir_f, hy + math.cos(ang1) * 30 * sc
    fx, fy = kx + math.sin(ang2) * 28 * sc * dir_f, ky + math.cos(ang2) * 28 * sc
    draw_smooth_line(surf, [(hx, hy), (kx, ky), (fx, fy)], 25 * sc, "#4A4238")
    draw_smooth_line(surf, [(hx, hy), (kx, ky), (fx, fy)], 20 * sc, color)
    return fx, fy


def draw_rider(surf, rx, ry, sc, p, dir_f=1):
    ow = max(1.2, 2 * sc)
    aim = p["aim_angle"]
    skin = p.get("skin", "default")
    scarf = "#00F5D4" if skin == "neon" else p.get("scarf", "#C0392B")

    draw_arc_shape(surf, rx - 28 * sc * dir_f, ry - 6 * sc, rx + 28 * sc * dir_f, ry + 26 * sc, 0, 180, fill=scarf, outline="#00BBF9" if skin == "neon" else "#3D2B1F", width=ow)
    draw_smooth_line(surf, [(rx - 2 * sc * dir_f, ry + 2 * sc), (rx + 6 * sc * dir_f, ry + 16 * sc), (rx + 1 * sc * dir_f, ry + 28 * sc)], 9 * sc, "#3D5A80")
    draw_oval(surf, rx - 4 * sc * dir_f, ry + 24 * sc, rx + 9 * sc * dir_f, ry + 33 * sc, fill="#4A2E1B")
    draw_poly(surf, [(rx - 11 * sc * dir_f, ry + 4 * sc), (rx + 10 * sc * dir_f, ry + 4 * sc), (rx + 8 * sc * dir_f, ry - 26 * sc), (rx - 10 * sc * dir_f, ry - 26 * sc)], fill="#E0C097", outline="#5C4033", width=ow)
    draw_oval(surf, rx - 9 * sc * dir_f, ry - 45 * sc, rx + 11 * sc * dir_f, ry - 25 * sc, fill="#F5CBA7", outline="#5C4033", width=ow)
    eye_dx = 4 * sc if math.cos(aim) >= 0 else -4 * sc
    if skin == "shades":
        draw_rect(surf, rx + eye_dx - 7 * sc, ry - 39 * sc, 14 * sc, 5 * sc, fill="#111111", outline="#4CC9F0", width=1.0)
    else:
        draw_oval(surf, rx + eye_dx - 1.5 * sc, ry - 37 * sc, rx + eye_dx + 1.5 * sc, ry - 34 * sc, fill="#222222")

    if skin == "pirate":
        draw_poly(surf, [(rx - 16 * sc * dir_f, ry - 41 * sc), (rx + 18 * sc * dir_f, ry - 41 * sc), (rx + 1 * sc * dir_f, ry - 60 * sc)], fill="#1B1B1E", outline="#FFD166", width=ow)
        draw_oval(surf, rx - 2 * sc, ry - 52 * sc, rx + 4 * sc, ry - 46 * sc, fill="#FFFFFF")
    elif skin == "crown":
        draw_poly(surf, [(rx - 10 * sc * dir_f, ry - 42 * sc), (rx - 12 * sc * dir_f, ry - 56 * sc), (rx - 4 * sc * dir_f, ry - 48 * sc), (rx + 1 * sc * dir_f, ry - 58 * sc), (rx + 6 * sc * dir_f, ry - 48 * sc), (rx + 13 * sc * dir_f, ry - 56 * sc), (rx + 11 * sc * dir_f, ry - 42 * sc)], fill="#FFD700", outline="#B45309", width=ow)
    else:
        draw_oval(surf, rx - 17 * sc * dir_f, ry - 46 * sc, rx + 19 * sc * dir_f, ry - 39 * sc, fill="#C29B61", outline="#5C4033", width=ow)
        draw_arc_shape(surf, rx - 10 * sc * dir_f, ry - 56 * sc, rx + 12 * sc * dir_f, ry - 36 * sc, 0, 180, fill="#D4AE72", outline="#5C4033", width=ow)

    gx = rx + 2 * sc * dir_f
    gy = ry - 18 * sc
    p["gun_x"] = gx
    p["gun_y"] = gy

    ca, sa = math.cos(aim), math.sin(aim)
    sh = -p["recoil"] * sc
    wid = WEAPONS[p["cur_w"]]["id"]

    hx, hy = gx + ca * (11 * sc + sh), gy + sa * (11 * sc + sh)
    draw_smooth_line(surf, [(gx, gy), (hx, hy)], 6 * sc, "#D4B083")

    if wid == "spear":
        x1, y1 = gx + ca * (-20 * sc + sh), gy + sa * (-20 * sc + sh)
        x2, y2 = gx + ca * (34 * sc + sh), gy + sa * (34 * sc + sh)
        tx, ty = gx + ca * (44 * sc + sh), gy + sa * (44 * sc + sh)
        draw_smooth_line(surf, [(x1, y1), (x2, y2)], max(2, 4 * sc), "#8D5524")
        px, py = -sa * 4 * sc, ca * 4 * sc
        draw_poly(surf, [(x2 + px, y2 + py), (tx, ty), (x2 - px, y2 - py)], fill="#CED4DA", outline="#343A40")
    elif wid == "bow":
        px, py = -sa * 16 * sc, ca * 16 * sc
        cx_b, cy_b = gx + ca * (16 * sc + sh), gy + sa * (16 * sc + sh)
        tip1x, tip1y = gx + ca * (8 * sc + sh) + px, gy + sa * (8 * sc + sh) + py
        tip2x, tip2y = gx + ca * (8 * sc + sh) - px, gy + sa * (8 * sc + sh) - py
        draw_smooth_line(surf, [(tip1x, tip1y), (cx_b, cy_b), (tip2x, tip2y)], max(2, 3.5 * sc), "#8D5524")
        draw_line_seg(surf, tip1x, tip1y, tip2x, tip2y, max(1.0, 1.5 * sc), "#FFF8E7")
        wp = p["weapons"][p["cur_w"]]
        if wp["cd_left"] <= 0.0 and not p["reloading"] and wp["ammo"] > 0:
            ax1, ay1 = gx + ca * (6 * sc + sh), gy + sa * (6 * sc + sh)
            ax2, ay2 = gx + ca * (28 * sc + sh), gy + sa * (28 * sc + sh)
            atx, aty = gx + ca * (34 * sc + sh), gy + sa * (34 * sc + sh)
            apx, apy = -sa * 3 * sc, ca * 3 * sc
            draw_line_seg(surf, ax1, ay1, ax2, ay2, max(2.0, 2.2 * sc), "#D4A373")
            draw_poly(surf, [(ax2 + apx, ay2 + apy), (atx, aty), (ax2 - apx, ay2 - apy)], fill="#E2E8F0", outline="#343A40")
            draw_line_seg(surf, ax1, ay1, ax1 - ca * 4 * sc + apx, ay1 - sa * 4 * sc + apy, max(2.0, 2.0 * sc), "#E63946")
            draw_line_seg(surf, ax1, ay1, ax1 - ca * 4 * sc - apx, ay1 - sa * 4 * sc - apy, max(2.0, 2.0 * sc), "#E63946")
    elif wid == "boomerang":
        px, py = -sa * 12 * sc, ca * 12 * sc
        cx_b, cy_b = gx + ca * (20 * sc + sh), gy + sa * (20 * sc + sh)
        b1x, b1y = gx + ca * (8 * sc + sh) + px, gy + sa * (8 * sc + sh) + py
        b2x, b2y = gx + ca * (8 * sc + sh) - px, gy + sa * (8 * sc + sh) - py
        draw_smooth_line(surf, [(b1x, b1y), (cx_b, cy_b), (b2x, b2y)], max(2.5, 4.5 * sc), "#E9C46A")
    elif wid == "rocket":
        bx1, by1 = gx + ca * (-10 * sc + sh), gy + sa * (-10 * sc + sh)
        gx2, gy2 = gx + ca * (34 * sc + sh), gy + sa * (34 * sc + sh)
        draw_smooth_line(surf, [(bx1, by1), (gx2, gy2)], max(4, 9 * sc), "#3A5A40")
        draw_oval(surf, gx2 - 4 * sc, gy2 - 4 * sc, gx2 + 4 * sc, gy2 + 4 * sc, fill="#E63946", outline="#FFD166")
        if p["flash_timer"] > 0:
            r = (9 + p["flash_timer"] * 2.5) * sc
            draw_oval(surf, gx2 - r, gy2 - r, gx2 + r, gy2 + r, fill="#FF9F1C", outline="#FFF275", width=max(1, 2 * sc))
    else:
        bx1, by1 = gx + ca * (-8 * sc + sh), gy + sa * (-8 * sc + sh)
        bx2, by2 = gx + ca * (14 * sc + sh), gy + sa * (14 * sc + sh)
        length = 38 if wid == "rifle" else 30
        gx2, gy2 = gx + ca * (length * sc + sh), gy + sa * (length * sc + sh)
        draw_smooth_line(surf, [(bx1, by1), (bx2, by2)], max(3, 6 * sc), "#6E472B")
        draw_smooth_line(surf, [(bx2, by2), (gx2, gy2)], max(2, (4 if wid == "rifle" else 7) * sc), "#2B2D42")
        if p["flash_timer"] > 0:
            r = (7 + p["flash_timer"] * 2) * sc
            draw_oval(surf, gx2 - r, gy2 - r, gx2 + r, gy2 + r, fill="#FFF275", outline="#FF9F1C", width=max(1, 2 * sc))


def draw_elephant(surf, cx, ground_y, phase, sc, p=None, show_label=False, facing=1):
    if p is None:
        p = get_local_player()
    d = -1 if facing < 0 else 1
    env_lvl = LEVELS[cur_level]
    lvl = get_player_lvl(p)
    animal = lvl["animal"]
    esc = sc * lvl["scale"]
    de = esc * d
    mount_cy = ground_y - 80 * esc

    jy = p["jump_y"]
    bob = 0 if jy > 0 else math.sin(phase * 2) * 6 * esc
    y = mount_cy + bob - jy * sc
    ow = max(1.5, 2.5 * esc)

    shadow_scale = max(0.4, 1.0 - jy * 0.004)
    draw_oval(surf, cx - 76 * esc * shadow_scale, ground_y - 8 * esc, cx + 82 * esc * shadow_scale, ground_y + 12 * esc, fill=env_lvl["shadow_color"])

    is_down = (p["hp"] <= 0)
    hurt = is_down or (p["invuln"] > 0 and (p["invuln"] // 3) % 2 == 0)
    skin = p.get("skin", "default")
    if skin == "gold" and not hurt:
        body_c = "#F4A261"
        head_c = "#FFD166"
        dark_c = "#D97706"
        ear_c = "#FFB703"
        line_c = "#92400E"
    elif animal == "mammoth":
        body_c = "#E76F51" if hurt else "#6B4423"
        head_c = "#E76F51" if hurt else "#7D522D"
        dark_c = "#B54830" if hurt else "#4E3017"
        ear_c = "#5C3A1E"
        line_c = "#36200F"
    elif animal == "indian":
        body_c = "#E76F51" if hurt else "#A6A29E"
        head_c = "#E76F51" if hurt else "#B3AFAA"
        dark_c = "#B54830" if hurt else "#827E7A"
        ear_c = "#918D89"
        line_c = "#4A4238"
    else:
        body_c = "#E76F51" if hurt else "#968D83"
        head_c = "#E76F51" if hurt else "#A1978C"
        dark_c = "#B54830" if hurt else "#756D65"
        ear_c = "#877E75"
        line_c = "#4A4238"

    draw_leg(surf, cx - 46 * de, y + 20 * esc, phase + math.pi, dark_c, esc, jy, d)
    draw_leg(surf, cx + 40 * de, y + 20 * esc, phase + 0.7, dark_c, esc, jy, d)

    tail_wave = math.sin(phase * 2) * 7 * esc
    tx, ty = cx - 104 * de, y + 8 * esc + tail_wave
    draw_smooth_line(surf, [(cx - 72 * de, y - 6 * esc), (cx - 90 * de, y + 4 * esc), (tx, ty)], max(2, 5 * esc), line_c)
    draw_oval(surf, tx - 6 * esc, ty - 4 * esc, tx + 4 * esc, ty + 6 * esc, fill=dark_c)

    draw_oval(surf, cx - 80 * de, y - 48 * esc, cx + 74 * de, y + 42 * esc, fill=body_c, outline=line_c, width=ow)

    if animal == "mammoth":
        for fx_off in (-55, -30, -5, 20, 42):
            draw_poly(surf, [(cx + (fx_off - 14) * de, y + 26 * esc), (cx + fx_off * de, y + 48 * esc), (cx + (fx_off + 14) * de, y + 26 * esc)], fill=dark_c)

    ar = p["armor_lvl"]
    if animal == "indian" and ar == 0:
        draw_arc_shape(surf, cx - 56 * de, y - 46 * esc, cx + 44 * de, y + 18 * esc, 12, 156, fill="#D62828", outline="#FFD166", width=max(1.5, 2.2 * esc))

    if ar > 0:
        a_col = "#A8DADC" if ar == 1 else ("#FFD166" if ar == 2 else "#FF4D6D")
        draw_arc_shape(surf, cx - 58 * de, y - 46 * esc, cx + 48 * de, y + 24 * esc, 10, 160, fill=a_col, outline=line_c, width=ow)

    draw_rider(surf, cx - 6 * de, y - 46 * esc, sc, p, d)

    f_back = draw_leg(surf, cx - 50 * de, y + 22 * esc, phase, body_c, esc, jy, d)
    f_front = draw_leg(surf, cx + 36 * de, y + 22 * esc, phase + math.pi + 0.7, body_c, esc, jy, d)

    draw_oval(surf, cx + 36 * de, y - 60 * esc, cx + 110 * de, y + 10 * esc, fill=head_c, outline=line_c, width=ow)
    if animal == "mammoth":
        draw_oval(surf, cx + 42 * de, y - 74 * esc, cx + 96 * de, y - 34 * esc, fill=head_c, outline=line_c, width=ow)
    elif animal == "indian":
        draw_oval(surf, cx + 48 * de, y - 66 * esc, cx + 94 * de, y - 38 * esc, fill=head_c, outline=line_c, width=ow)

    tusk_col = "#FFD700" if ar >= 3 else "#FFFCE6"
    if animal == "mammoth":
        tusk_pts = [
            (cx + 92 * de, y - 6 * esc), (cx + 132 * de, y + 6 * esc),
            (cx + 162 * de, y - 16 * esc), (cx + 158 * de, y - 46 * esc),
            (cx + 148 * de, y - 18 * esc), (cx + 124 * de, y - 4 * esc),
            (cx + 90 * de, y - 14 * esc),
        ]
        draw_poly(surf, tusk_pts, fill=tusk_col, outline="#8C826B", width=max(1, 1.8 * esc))
    elif animal == "indian":
        draw_poly(surf, [(cx + 94 * de, y - 5 * esc), (cx + 120 * de, y - 4 * esc), (cx + 112 * de, y + 4 * esc), (cx + 92 * de, y + 3 * esc)], fill=tusk_col, outline="#8C826B", width=max(1, 1.3 * esc))
    else:
        draw_poly(surf, [(cx + 94 * de, y - 6 * esc), (cx + 138 * de, y - 8 * esc), (cx + 124 * de, y + 6 * esc), (cx + 92 * de, y + 5 * esc)], fill=tusk_col, outline="#8C826B", width=max(1, 1.5 * esc))

    tb = math.sin(phase * 2) * 5 * esc
    trunk_pts = [(cx + 100 * de, y - 18 * esc), (cx + 124 * de, y - 8 * esc + tb), (cx + 146 * de, y - 24 * esc + tb * 1.3), (cx + 156 * de, y - 48 * esc + tb * 1.6)]
    draw_smooth_line(surf, trunk_pts, 21 * esc, line_c)
    draw_smooth_line(surf, trunk_pts, 16 * esc, head_c)

    ear_flap = math.sin(phase * 2) * 5 * esc
    if animal == "african":
        draw_oval(surf, cx + (14 * esc - ear_flap) * d, y - 60 * esc, cx + 70 * de, y + 12 * esc, fill=ear_c, outline=line_c, width=ow)
    else:
        draw_oval(surf, cx + (30 * esc - ear_flap * 0.5) * d, y - 48 * esc, cx + 62 * de, y - 2 * esc, fill=ear_c, outline=line_c, width=ow)

    draw_oval(surf, cx + 80 * de, y - 36 * esc, cx + 92 * de, y - 24 * esc, fill="#FFFFFF", outline=line_c, width=max(1, 1.5 * esc))
    draw_oval(surf, cx + 85 * de, y - 33 * esc, cx + 91 * de, y - 27 * esc, fill="#000000")
    draw_arc_shape(surf, cx + 80 * de, y - 18 * esc, cx + 102 * de, y - 2 * esc, 200, 130, outline=line_c, width=max(1.5, 2 * esc), stroke_only=True)

    aa = p["ability_active"]
    sh_t = p["shield_timer"]
    if aa > 0.0 and animal == "indian":
        draw_dashed_oval(surf, cx - 102 * esc, y - 76 * esc, cx + 126 * esc, y + 66 * esc, "#FFD166", width=max(2, 2.5 * sc))
        draw_text(surf, cx, y - 84 * esc, f"СПРЯТАН {aa:.1f}с", max(10, int(12 * sc)), "#FFD166")

    if sh_t > 0.0 or (aa > 0.0 and animal == "african"):
        sh_col = "#F4A261" if (aa > 0.0 and animal == "african" and sh_t <= 0.0) else "#4CC9F0"
        draw_oval(surf, cx - 105 * esc, y - 80 * esc, cx + 132 * esc, y + 72 * esc, outline=sh_col, width=max(2.5, 3.2 * sc))

    if p.get("pet") and not is_down:
        px_p = cx - 38 * de
        py_p = y - 98 * esc + math.sin(phase * 3) * 6 * sc
        pw_f = math.sin(phase * 5) * 9 * sc
        draw_smooth_line(surf, [(px_p - 12 * sc, py_p - pw_f), (px_p, py_p), (px_p + 12 * sc, py_p - pw_f)], max(2, 3 * sc), "#2A9D8F")
        draw_oval(surf, px_p - 7 * sc, py_p - 5 * sc, px_p + 7 * sc, py_p + 5 * sc, fill="#7AE582", outline="#1B4332", width=1.4)
        draw_oval(surf, px_p + 2 * d * sc, py_p - 3 * sc, px_p + 5 * d * sc, py_p, fill="#FFD166")

    if show_label:
        tm_tag = (" [А]" if p.get("team", 0) == 0 else " [Б]") if (room_mode == "duel" and net_mode != "solo") else ""
        lbl_txt = f"{p['name']}{tm_tag} ({p['down_timer']:.0f}с)" if (is_down and room_mode != "duel") else (f"{p['name']}{tm_tag}" if not is_down else f"{p['name']} ✖")
        lbl_col = "#FF6B6B" if is_down else ("#7AE582" if p["id"] == local_pid else "#FFD166")
        draw_text(surf, cx - 4 * de, y - 102 * esc, lbl_txt, max(10, int(11 * sc)), lbl_col)

    if net_mode != "client" and not menu_open and not (net_mode == "solo" and (paused or shop_open)) and not game_over and jy == 0 and random.random() < 0.35:
        fx, fy = random.choice([f_back, f_front])
        if fy > ground_y - 16 * esc:
            dust_particles.append({"x": fx - 8 * esc, "y": fy + 4 * esc, "r": random.uniform(4, 9) * esc, "life": 14})


def draw_shop(surf, W, H, sc):
    global shop_close_box, shop_boxes
    shop_boxes = {}
    p = get_local_player()

    pw = min(W - 22 * sc, 410 * sc)
    ph = min(H - 36 * sc, 405 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 16 * sc, fill="#241812", outline="#E9C46A", width=2.5)

    f_title = max(14, int(17 * sc))
    f_sec = max(10, int(11 * sc))
    f_item = max(8.5, int(9.5 * sc))
    f_sub = max(7.5, int(8.2 * sc))

    draw_text(surf, x1 + 16 * sc, y1 + 20 * sc, f"МАГАЗИН   ${p['coins']}", f_title, "#FFD166", anchor="w")

    cx1, cy1, cx2, cy2 = x2 - 38 * sc, y1 + 8 * sc, x2 - 10 * sc, y1 + 34 * sc
    shop_close_box = (cx1, cy1, cx2, cy2)
    draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 8 * sc, fill="#D62828", outline="#FFFFFF", width=1.5)
    draw_text(surf, (cx1 + cx2) / 2, (cy1 + cy2) / 2, "X", f_sec, "#FFFFFF")

    col_w = (pw - 30 * sc) / 2
    left_x = x1 + 10 * sc
    right_x = x1 + 20 * sc + col_w
    top_y = y1 + 42 * sc

    draw_text(surf, left_x + col_w / 2, top_y, "ОРУЖИЕ", f_sec, "#4CC9F0")
    draw_text(surf, right_x + col_w / 2, top_y, "СЛОН И ЛЕЧЕНИЕ", f_sec, "#7AE582")

    w_descs = {1: "Стрела (2с)", 2: "Прямой бой", 3: "4 дробины", 4: "Возвращается!", 5: "Взрыв!"}
    btn_h_l = (ph - 70 * sc) / 5 - 5 * sc
    for idx, w_i in enumerate([1, 2, 3, 4, 5]):
        w_def = WEAPONS[w_i]
        wp = p["weapons"][w_i]
        iy1 = top_y + 14 * sc + idx * (btn_h_l + 5 * sc)
        iy2 = iy1 + btn_h_l
        shop_boxes[f"w_{w_i}"] = (left_x, iy1, left_x + col_w, iy2)

        is_eq = (p["cur_w"] == w_i)
        can_buy = (not wp["unlocked"]) and (p["coins"] >= w_def["cost"])
        out_c = "#7AE582" if is_eq else ("#FFD166" if (wp["unlocked"] or can_buy) else "#543D2E")
        draw_rounded_rect(surf, left_x, iy1, left_x + col_w, iy2, 8 * sc, fill="#3A2A20" if (wp["unlocked"] or can_buy) else "#2B201A", outline=out_c, width=1.6)

        draw_text(surf, left_x + 8 * sc, iy1 + btn_h_l * 0.30, w_def["name"], f_item, "#FFF8E7", anchor="w")
        draw_text(surf, left_x + 8 * sc, iy1 + btn_h_l * 0.72, w_descs.get(w_i, ""), f_sub, "#D8C3A5", anchor="w")

        st_txt = "В РУКАХ" if is_eq else ("ВЗЯТЬ" if wp["unlocked"] else f"${w_def['cost']}")
        st_col = "#7AE582" if is_eq else ("#4CC9F0" if wp["unlocked"] else ("#FFD166" if can_buy else "#FF6B6B"))
        draw_text(surf, left_x + col_w - 8 * sc, iy1 + btn_h_l * 0.50, st_txt, f_item, st_col)

    btn_h_r = (ph - 70 * sc) / 5 - 5 * sc
    ele_items = [
        ("hp", "Макс HP +25", f"HP: {p['hp']}/{p['max_hp']}"),
        ("jump", "Прыжок выше", "Выше прыгает"),
        ("armor", "Броня/Бивни", "3ур: таран!"),
    ]
    for idx, (key, title, desc) in enumerate(ele_items):
        iy1 = top_y + 14 * sc + idx * (btn_h_r + 5 * sc)
        iy2 = iy1 + btn_h_r
        shop_boxes[key] = (right_x, iy1, right_x + col_w, iy2)

        it = p["ele_upg"][key]
        is_max = it["lvl"] >= it["max"]
        can_buy = (not is_max) and (p["coins"] >= it["cost"])
        out_c = "#7AE582" if is_max else ("#FFD166" if can_buy else "#543D2E")
        draw_rounded_rect(surf, right_x, iy1, right_x + col_w, iy2, 8 * sc, fill="#3A2A20" if can_buy else "#2B201A", outline=out_c, width=1.6)

        draw_text(surf, right_x + 8 * sc, iy1 + btn_h_r * 0.30, title, f_item, "#FFF8E7", anchor="w")
        draw_text(surf, right_x + 8 * sc, iy1 + btn_h_r * 0.72, desc, f_sub, "#D8C3A5", anchor="w")
        p_txt = "МАКС" if is_max else f"${it['cost']} ({it['lvl']}/{it['max']})"
        p_col = "#7AE582" if is_max else ("#FFD166" if can_buy else "#FF6B6B")
        draw_text(surf, right_x + col_w - 8 * sc, iy1 + btn_h_r * 0.50, p_txt, f_item, p_col)

    # 4-я карточка справа: Лечение +30 HP
    hy1 = top_y + 14 * sc + 3 * (btn_h_r + 5 * sc)
    hy2 = hy1 + btn_h_r
    shop_boxes["heal"] = (right_x, hy1, right_x + col_w, hy2)
    need_heal = (p["hp"] < p["max_hp"])
    can_heal = need_heal and (p["coins"] >= 6)
    h_out = "#7AE582" if can_heal else ("#543D2E" if need_heal else "#4CC9F0")
    draw_rounded_rect(surf, right_x, hy1, right_x + col_w, hy2, 8 * sc, fill="#1E3A2F" if can_heal else "#2B201A", outline=h_out, width=1.6)
    draw_text(surf, right_x + 8 * sc, hy1 + btn_h_r * 0.30, "Лечение +30 HP", f_item, "#7AE582", anchor="w")
    draw_text(surf, right_x + 8 * sc, hy1 + btn_h_r * 0.72, f"HP: {p['hp']}/{p['max_hp']}", f_sub, "#D8C3A5", anchor="w")
    ht_txt = "ПОЛНОЕ" if not need_heal else "$6"
    ht_col = "#4CC9F0" if not need_heal else ("#FFD166" if can_heal else "#FF6B6B")
    draw_text(surf, right_x + col_w - 8 * sc, hy1 + btn_h_r * 0.50, ht_txt, f_item, ht_col)

    # 5-я карточка справа: Питомец-орлёнок
    py1 = top_y + 14 * sc + 4 * (btn_h_r + 5 * sc)
    py2 = py1 + btn_h_r
    shop_boxes["pet"] = (right_x, py1, right_x + col_w, py2)
    has_pet = bool(p.get("pet"))
    can_pet = (not has_pet) and (p["coins"] >= 18)
    p_out = "#7AE582" if has_pet else ("#FFD166" if can_pet else "#543D2E")
    draw_rounded_rect(surf, right_x, py1, right_x + col_w, py2, 8 * sc, fill="#1E3A2F" if has_pet else "#2B201A", outline=p_out, width=1.6)
    draw_text(surf, right_x + 8 * sc, py1 + btn_h_r * 0.30, "Питомец-орлёнок", f_item, "#7AE582", anchor="w")
    draw_text(surf, right_x + 8 * sc, py1 + btn_h_r * 0.72, "Стреляет сам!", f_sub, "#D8C3A5", anchor="w")
    pt_txt = "ЛЕТИТ" if has_pet else "$18"
    pt_col = "#7AE582" if has_pet else ("#FFD166" if can_pet else "#FF6B6B")
    draw_text(surf, right_x + col_w - 8 * sc, py1 + btn_h_r * 0.50, pt_txt, f_item, pt_col)


def _draw_back_btn(surf, x1, y1, sc, label="НАЗАД"):
    bw, bh = 86 * sc, 28 * sc
    box = (x1 + 14 * sc, y1 + 14 * sc, x1 + 14 * sc + bw, y1 + 14 * sc + bh)
    ui_boxes["back"] = box
    draw_rounded_rect(surf, box[0], box[1], box[2], box[3], 8 * sc, fill="#3D2B1F", outline="#D8C3A5", width=1.5)
    draw_text(surf, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, label, max(10, int(11 * sc)), "#FFF8E7")


def draw_start_menu(surf, W, H, sc):
    has_res = (can_resume and not game_over)
    pw = min(W - 30 * sc, 455 * sc)
    ph = min(H - 28 * sc, (380 if has_res else 332) * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 20 * sc, fill="#241812", outline="#E9C46A", width=3)
    draw_text(surf, W / 2, y1 + 30 * sc, "СЛОН В САВАННЕ 2D", max(18, int(22 * sc)), "#FFD166")
    best_all = max(progress_data["best_scores"].values() or [0])
    draw_text(surf, W / 2, y1 + 54 * sc, f"Лучший счёт: {best_all}  •  Боссов: {progress_data['bosses_killed']}", max(9.5, int(11 * sc)), "#D8C3A5")

    bw = pw - 44 * sc
    bx1, bx2 = W / 2 - bw / 2, W / 2 + bw / 2
    cur_y = y1 + 74 * sc
    if has_res:
        bh_r = 56 * sc
        r_y1, r_y2 = cur_y, cur_y + bh_r
        ui_boxes["resume"] = (bx1, r_y1, bx2, r_y2)
        draw_rounded_rect(surf, bx1, r_y1, bx2, r_y2, 14 * sc, fill="#D97706", outline="#FFF3B0", width=2.2)
        draw_text(surf, W / 2, r_y1 + bh_r * 0.36, "ВЕРНУТЬСЯ В ИГРУ", max(13.5, int(15.5 * sc)), "#FFFFFF")
        lvl_t = "Boss Rush" if boss_rush_mode else LEVELS.get(cur_level, {}).get("title", "Саванна")
        sub_t = f"{lvl_t} • Счёт: {score}" if net_mode == "solo" else f"{lvl_t} (Сеть) • Счёт: {score}"
        draw_text(surf, W / 2, r_y1 + bh_r * 0.72, sub_t, max(9, int(10 * sc)), "#FFF8E7")
        cur_y = r_y2 + 10 * sc
        bh = 56 * sc
        gap = 10 * sc
    else:
        cur_y = y1 + 78 * sc
        bh = 66 * sc
        gap = 12 * sc

    s_y1, s_y2 = cur_y, cur_y + bh
    ui_boxes["solo"] = (bx1, s_y1, bx2, s_y2)
    draw_rounded_rect(surf, bx1, s_y1, bx2, s_y2, 14 * sc, fill="#2A9D8F", outline="#FFFFFF", width=2)
    draw_text(surf, W / 2, s_y1 + bh * 0.36, "1. ОДИНОЧНАЯ ИГРА", max(13.5, int(15.5 * sc)), "#FFFFFF")
    draw_text(surf, W / 2, s_y1 + bh * 0.72, "3 карты • Boss Rush • Прокачка", max(9, int(10 * sc)), "#E0FBFC")

    l_y1, l_y2 = s_y2 + gap, s_y2 + gap + bh
    ui_boxes["lan"] = (bx1, l_y1, bx2, l_y2)
    draw_rounded_rect(surf, bx1, l_y1, bx2, l_y2, 14 * sc, fill="#1D3557", outline="#FFD166", width=2)
    draw_text(surf, W / 2, l_y1 + bh * 0.36, "2. ИГРА С ДРУЗЬЯМИ (Wi-Fi)", max(13.5, int(15.5 * sc)), "#FFD166")
    draw_text(surf, W / 2, l_y1 + bh * 0.72, "Кооператив и Дуэль • До 4 игроков", max(9, int(10 * sc)), "#A8DADC")

    p_y1, p_y2 = l_y2 + gap, y2 - 14 * sc
    ui_boxes["profile"] = (bx1, p_y1, bx2, p_y2)
    cur_sk = next((s["name"] for s in SKINS if s["id"] == progress_data["equipped_skin"]), "Обычный")
    draw_rounded_rect(surf, bx1, p_y1, bx2, p_y2, 12 * sc, fill="#3D2B1F", outline="#C77DFF", width=1.8)
    draw_text(surf, W / 2, (p_y1 + p_y2) / 2, f"3. РЕКОРДЫ, СКИНЫ ({cur_sk}) И ДОСТИЖЕНИЯ", max(10, int(11.5 * sc)), "#E0AAFF")


def draw_profile(surf, W, H, sc):
    pw = min(W - 22 * sc, 570 * sc)
    ph = min(H - 28 * sc, 375 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#C77DFF", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 24 * sc, y1 + 28 * sc, "РЕКОРДЫ И СКИНЫ", max(15, int(18 * sc)), "#E0AAFF")

    d = progress_data
    bs = d["best_scores"]
    stat_txt = (
        f"Саванна: {bs['savanna']}  |  Зима: {bs['winter']}  |  Горы: {bs['mountains']}  |  "
        f"Boss Rush: {bs['boss_rush']}  |  Птиц: {d['total_birds']}  |  Боссов: {d['bosses_killed']}  |  Дуэлей: {d['duel_wins']}"
    )
    draw_rounded_rect(surf, x1 + 14 * sc, y1 + 48 * sc, x2 - 14 * sc, y1 + 76 * sc, 8 * sc, fill="#2B1E16", outline="#543D2E", width=1.3)
    draw_text(surf, W / 2, y1 + 62 * sc, stat_txt, max(8.5, int(9.2 * sc)), "#FFD166")

    draw_text(surf, W / 2, y1 + 92 * sc, "ВЫБЕРИТЕ СКИН НАЕЗДНИКА И СЛОНА", max(10, int(11 * sc)), "#4CC9F0")
    gap = 8 * sc
    cw = (pw - 28 * sc - gap * 2) / 3
    ch = 68 * sc
    sy0 = y1 + 104 * sc
    for idx, sk in enumerate(SKINS):
        r, c = idx // 3, idx % 3
        cx1 = x1 + 14 * sc + c * (cw + gap)
        cy1 = sy0 + r * (ch + gap)
        cx2, cy2 = cx1 + cw, cy1 + ch
        sid = sk["id"]
        unlocked = (sid in d["unlocked_skins"])
        equipped = (d["equipped_skin"] == sid)
        ui_boxes[f"skin_{sid}"] = (cx1, cy1, cx2, cy2)
        out_c = "#7AE582" if equipped else (sk["col"] if unlocked else "#543D2E")
        draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 9 * sc, fill="#1E3A2F" if equipped else ("#2F2118" if unlocked else "#1B1410"), outline=out_c, width=2.2 if equipped else 1.4)
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 16 * sc, sk["name"], max(10, int(11.5 * sc)), sk["col"] if unlocked else "#7A6A58")
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 35 * sc, sk["desc"], max(8, int(8.8 * sc)), "#D8C3A5" if unlocked else "#66584B")
        st_lbl = "НАДЕТ" if equipped else ("ВЫБРАТЬ" if unlocked else sk["unlock_txt"])
        st_col = "#7AE582" if equipped else ("#FFD166" if unlocked else "#FF6B6B")
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 54 * sc, st_lbl, max(8.5, int(9.2 * sc)), st_col)

    ay1 = sy0 + 2 * (ch + gap) + 6 * sc
    draw_text(surf, W / 2, ay1, "ДОСТИЖЕНИЯ", max(10, int(11 * sc)), "#7AE582")
    ach_y = ay1 + 14 * sc
    aw = (pw - 28 * sc - 4 * (len(ACHIEVEMENTS) - 1) * sc) / len(ACHIEVEMENTS)
    for idx, ach in enumerate(ACHIEVEMENTS):
        ax1 = x1 + 14 * sc + idx * (aw + 4 * sc)
        ax2 = ax1 + aw
        done = (ach["id"] in d["achievements"])
        draw_rounded_rect(surf, ax1, ach_y, ax2, y2 - 14 * sc, 7 * sc, fill="#1E5128" if done else "#2B1E16", outline="#7AE582" if done else "#543D2E", width=1.4)
        draw_text(surf, (ax1 + ax2) / 2, ach_y + 18 * sc, f"[{'OK' if done else '...'}] {ach['name']}", max(8, int(8.8 * sc)), "#7AE582" if done else "#D8C3A5")
        draw_text(surf, (ax1 + ax2) / 2, ach_y + 38 * sc, ach["desc"], max(7.5, int(8.2 * sc)), "#FFF8E7" if done else "#7A6A58")


def draw_lan_menu(surf, W, H, sc):
    pw = min(W - 30 * sc, 460 * sc)
    ph = min(H - 50 * sc, 295 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#4CC9F0", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 24 * sc, y1 + 30 * sc, "ИГРА В ОДНОЙ СЕТИ", max(15, int(18 * sc)), "#4CC9F0")
    draw_text(surf, W / 2, y1 + 60 * sc, "Подключитесь к одному Wi-Fi или раздайте точку доступа", max(9, int(10 * sc)), "#D8C3A5")

    bw = pw - 44 * sc
    bh = 74 * sc
    bx1, bx2 = W / 2 - bw / 2, W / 2 + bw / 2

    h_y1, h_y2 = y1 + 88 * sc, y1 + 88 * sc + bh
    ui_boxes["host"] = (bx1, h_y1, bx2, h_y2)
    draw_rounded_rect(surf, bx1, h_y1, bx2, h_y2, 14 * sc, fill="#2A9D8F", outline="#FFFFFF", width=2)
    draw_text(surf, W / 2, h_y1 + bh * 0.36, "1. СОЗДАТЬ КОМНАТУ", max(14, int(16 * sc)), "#FFFFFF")
    draw_text(surf, W / 2, h_y1 + bh * 0.72, "Друзья подключатся к вам", max(9, int(10 * sc)), "#E0FBFC")

    j_y1, j_y2 = h_y2 + 16 * sc, h_y2 + 16 * sc + bh
    ui_boxes["join"] = (bx1, j_y1, bx2, j_y2)
    draw_rounded_rect(surf, bx1, j_y1, bx2, j_y2, 14 * sc, fill="#3D5A80", outline="#FFD166", width=2)
    draw_text(surf, W / 2, j_y1 + bh * 0.36, "2. ПОДКЛЮЧИТЬСЯ К ДРУГУ", max(14, int(16 * sc)), "#FFD166")
    draw_text(surf, W / 2, j_y1 + bh * 0.72, "Автопоиск комнаты или ввод IP", max(9, int(10 * sc)), "#DCEBF7")
    if lan_status:
        draw_text(surf, W / 2, y2 - 14 * sc, lan_status, max(9, int(10 * sc)), "#FF6B6B")


def draw_lan_host_mode(surf, W, H, sc):
    pw = min(W - 30 * sc, 470 * sc)
    ph = min(H - 50 * sc, 295 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#7AE582", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 24 * sc, y1 + 30 * sc, "РЕЖИМ КОМНАТЫ", max(15, int(18 * sc)), "#7AE582")
    draw_text(surf, W / 2, y1 + 60 * sc, "Выберите, как будете играть с друзьями", max(9, int(10 * sc)), "#D8C3A5")

    bw = pw - 44 * sc
    bh = 76 * sc
    bx1, bx2 = W / 2 - bw / 2, W / 2 + bw / 2

    c_y1, c_y2 = y1 + 86 * sc, y1 + 86 * sc + bh
    ui_boxes["mode_coop"] = (bx1, c_y1, bx2, c_y2)
    draw_rounded_rect(surf, bx1, c_y1, bx2, c_y2, 14 * sc, fill="#2A9D8F", outline="#FFFFFF", width=2)
    draw_text(surf, W / 2, c_y1 + bh * 0.36, "1. ПРОСТО ИГРАТЬ И БЕГАТЬ", max(14, int(16 * sc)), "#FFFFFF")
    draw_text(surf, W / 2, c_y1 + bh * 0.72, "Вместе бежим по карте, бьём птиц и боссов", max(9, int(10 * sc)), "#E0FBFC")

    d_y1, d_y2 = c_y2 + 16 * sc, c_y2 + 16 * sc + bh
    ui_boxes["mode_duel"] = (bx1, d_y1, bx2, d_y2)
    draw_rounded_rect(surf, bx1, d_y1, bx2, d_y2, 14 * sc, fill="#9B2226", outline="#FFD166", width=2)
    draw_text(surf, W / 2, d_y1 + bh * 0.36, "2. ДУЭЛЬ (1 НА 1 ИЛИ 2 НА 2)", max(14, int(16 * sc)), "#FFD166")
    draw_text(surf, W / 2, d_y1 + bh * 0.72, "Команда А против Команды Б • Перестрелка слонов!", max(9, int(10 * sc)), "#FFE5EC")


def draw_lan_host_lobby(surf, W, H, sc):
    pw = min(W - 26 * sc, 540 * sc)
    ph = min(H - 36 * sc, 360 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    is_duel = (room_mode == "duel")
    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#FF6B6B" if is_duel else "#7AE582", width=2.8)
    _draw_back_btn(surf, x1, y1, sc, "ВЫЙТИ")
    title_txt = "ДУЭЛЬ 1х1 / 2х2" if is_duel else "КООПЕРАТИВ (БЕГ)"
    draw_text(surf, W / 2 + 24 * sc, y1 + 28 * sc, title_txt, max(15, int(18 * sc)), "#FFD166" if is_duel else "#7AE582")

    draw_rounded_rect(surf, x1 + 20 * sc, y1 + 52 * sc, x2 - 144 * sc, y1 + 86 * sc, 10 * sc, fill="#1D3557", outline="#4CC9F0", width=1.6)
    draw_text(surf, (x1 + 20 * sc + x2 - 144 * sc) / 2, y1 + 69 * sc, f"IP: {host_ip_str}  |  {len(players)}/4", max(11, int(13 * sc)), "#FFD166")

    pin_box = (x2 - 136 * sc, y1 + 52 * sc, x2 - 20 * sc, y1 + 86 * sc)
    ui_boxes["toggle_pin"] = pin_box
    pin_txt = f"PIN: {room_pin}" if pin_required else "PIN: ВЫКЛ"
    draw_rounded_rect(surf, pin_box[0], pin_box[1], pin_box[2], pin_box[3], 10 * sc, fill="#1E5128" if pin_required else "#3D2B1F", outline="#7AE582" if pin_required else "#8C6D1F", width=1.6)
    draw_text(surf, (pin_box[0] + pin_box[2]) / 2, y1 + 69 * sc, pin_txt, max(10, int(11.5 * sc)), "#FFFFFF")

    draw_text(surf, W / 2, y1 + 101 * sc, "Выберите карту:", max(10, int(11 * sc)), "#D8C3A5")
    gap = 8 * sc
    cw = (pw - 40 * sc - gap * 2) / 3
    ly1, ly2 = y1 + 112 * sc, y1 + 144 * sc
    for idx, lid in enumerate(LEVEL_ORDER):
        cx1 = x1 + 20 * sc + idx * (cw + gap)
        cx2 = cx1 + cw
        ui_boxes[f"lvl_{lid}"] = (cx1, ly1, cx2, ly2)
        is_sel = (cur_level == lid)
        draw_rounded_rect(surf, cx1, ly1, cx2, ly2, 9 * sc, fill=LEVELS[lid]["card_bg"], outline="#FFD166" if is_sel else "#543D2E", width=2.4 if is_sel else 1.4)
        draw_text(surf, (cx1 + cx2) / 2, (ly1 + ly2) / 2, f"{idx + 1}. {LEVELS[lid]['title']}", max(10, int(11 * sc)), "#FFD166" if is_sel else "#FFF8E7")

    draw_rounded_rect(surf, x1 + 20 * sc, ly2 + 10 * sc, x2 - 20 * sc, y2 - 62 * sc, 10 * sc, fill="#2B1E16", outline="#543D2E", width=1.4)
    with net_lock:
        plist = list(players)
    for idx, pl in enumerate(plist[:4]):
        py = ly2 + 27 * sc + idx * 24 * sc
        role_txt = " (Хост)" if pl["is_host"] else ""
        draw_text(surf, x1 + 32 * sc, py, f"{idx + 1}. {pl['name']}{role_txt}", max(10, int(11 * sc)), pl["scarf"], anchor="w")
        if is_duel:
            el_id = pl.get("ele", "african")
            el_name = ELE_NAMES.get(el_id, "Афр. слон")
            if pl["id"] == local_pid:
                eb = (x2 - 266 * sc, py - 10 * sc, x2 - 146 * sc, py + 10 * sc)
                ui_boxes["my_ele"] = eb
                draw_rounded_rect(surf, eb[0], eb[1], eb[2], eb[3], 6 * sc, fill="#3D2B1F", outline="#FFD166", width=1.3)
                draw_text(surf, (eb[0] + eb[2]) / 2, py, f"{el_name} ↻", max(8.5, int(9.5 * sc)), "#FFD166")
            else:
                draw_text(surf, x2 - 206 * sc, py, el_name, max(8.5, int(9.5 * sc)), "#D8C3A5")
            tm = pl.get("team", 0)
            tb1 = (x2 - 138 * sc, py - 10 * sc, x2 - 28 * sc, py + 10 * sc)
            ui_boxes[f"team_{pl['id']}"] = tb1
            draw_rounded_rect(surf, tb1[0], tb1[1], tb1[2], tb1[3], 6 * sc, fill="#1D3557" if tm == 0 else "#7B241C", outline="#4CC9F0" if tm == 0 else "#FF6B6B", width=1.3)
            draw_text(surf, (tb1[0] + tb1[2]) / 2, py, "Ком. А ⇄" if tm == 0 else "Ком. Б ⇄", max(9, int(9.5 * sc)), "#FFFFFF")

    sb1 = (x1 + 40 * sc, y2 - 50 * sc, x2 - 40 * sc, y2 - 12 * sc)
    ui_boxes["start"] = sb1
    draw_rounded_rect(surf, sb1[0], sb1[1], sb1[2], sb1[3], 12 * sc, fill="#2A9D8F", outline="#FFFFFF", width=2)
    draw_text(surf, W / 2, (sb1[1] + sb1[3]) / 2, "НАЧАТЬ ИГРУ [Enter]", max(13, int(15 * sc)), "#FFFFFF")


def draw_lan_join(surf, W, H, sc):
    pw = min(W - 22 * sc, 560 * sc)
    ph = min(H - 36 * sc, 360 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#FFD166", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 24 * sc, y1 + 28 * sc, "ПОИСК КОМНАТ В СЕТИ", max(14, int(17 * sc)), "#FFD166")

    col_w = (pw - 36 * sc) / 2
    lx = x1 + 14 * sc
    rx = lx + col_w + 8 * sc
    top = y1 + 56 * sc

    draw_text(surf, lx + col_w / 2, top, "НАЙДЕННЫЕ КОМНАТЫ", max(10, int(11 * sc)), "#4CC9F0")
    with net_lock:
        rooms = list(lan_rooms.values())
    if not rooms:
        draw_rounded_rect(surf, lx, top + 14 * sc, lx + col_w, top + 90 * sc, 10 * sc, fill="#2B1E16", outline="#543D2E", width=1.4)
        draw_text(surf, lx + col_w / 2, top + 44 * sc, "Поиск по Wi-Fi...", max(10, int(12 * sc)), "#D8C3A5")
        draw_text(surf, lx + col_w / 2, top + 66 * sc, "Или введите IP справа", max(9, int(10 * sc)), "#9E741E")
    else:
        for i, rm in enumerate(rooms[:4]):
            ry1 = top + 14 * sc + i * 48 * sc
            ry2 = ry1 + 42 * sc
            ui_boxes[f"room_{rm['ip']}"] = (lx, ry1, lx + col_w, ry2)
            has_pin = bool(rm.get("pin"))
            draw_rounded_rect(surf, lx, ry1, lx + col_w, ry2, 9 * sc, fill="#1D3557", outline="#FFD166" if has_pin else "#7AE582", width=1.8)
            lname = LEVELS.get(rm["level"], {}).get("title", "Саванна")
            rm_tag = "Дуэль" if rm.get("rm") == "duel" else "Кооп"
            pin_tag = " [PIN]" if has_pin else ""
            draw_text(surf, lx + 10 * sc, ry1 + 14 * sc, f"{lname} • {rm_tag} ({rm['count']}/4){pin_tag}", max(9.5, int(10.5 * sc)), "#FFD166", anchor="w")
            draw_text(surf, lx + 10 * sc, ry1 + 30 * sc, f"IP: {rm['ip']}  [ВОЙТИ]", max(9, int(10 * sc)), "#E0FBFC", anchor="w")

    # Правая колонка: ввод IP с экранной цифровой клавиатурой
    draw_text(surf, rx + col_w / 2, top, "ВВОД IP ВРУЧНУЮ", max(10, int(11 * sc)), "#7AE582")
    ip_box = (rx, top + 14 * sc, rx + col_w, top + 46 * sc)
    draw_rounded_rect(surf, ip_box[0], ip_box[1], ip_box[2], ip_box[3], 8 * sc, fill="#1A120D", outline="#E9C46A", width=1.5)
    disp_ip = ip_input if ip_input else "192.168..."
    draw_text(surf, rx + col_w / 2, top + 30 * sc, disp_ip, max(12, int(14 * sc)), "#FFFFFF" if ip_input else "#7A6A58")

    keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "0", "⌫"]
    kg = 5 * sc
    kw = (col_w - kg * 2) / 3
    kh = 34 * sc
    ky0 = top + 54 * sc
    for idx, k in enumerate(keys):
        r, c = idx // 3, idx % 3
        kx1 = rx + c * (kw + kg)
        ky1 = ky0 + r * (kh + kg)
        kx2, ky2 = kx1 + kw, ky1 + kh
        bname = "ip_del" if k == "⌫" else f"ip_{k}"
        ui_boxes[bname] = (kx1, ky1, kx2, ky2)
        draw_rounded_rect(surf, kx1, ky1, kx2, ky2, 7 * sc, fill="#3D2B1F", outline="#8C6D1F", width=1.2)
        draw_text(surf, (kx1 + kx2) / 2, (ky1 + ky2) / 2, k, max(11, int(13 * sc)), "#FFF8E7")

    cb = (rx, ky0 + 4 * (kh + kg) + 2 * sc, rx + col_w, y2 - 34 * sc)
    ui_boxes["connect"] = cb
    draw_rounded_rect(surf, cb[0], cb[1], cb[2], cb[3], 9 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.6)
    draw_text(surf, (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2, "ВОЙТИ ПО IP", max(11, int(13 * sc)), "#FFFFFF")

    if lan_status:
        draw_text(surf, W / 2, y2 - 18 * sc, lan_status, max(10, int(11 * sc)), "#FFD166")


def draw_lan_pin(surf, W, H, sc):
    pw = min(W - 30 * sc, 360 * sc)
    ph = min(H - 40 * sc, 350 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#FFD166", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 22 * sc, y1 + 28 * sc, "PIN-КОД КОМНАТЫ", max(14, int(17 * sc)), "#FFD166")
    rip = pending_join_room["ip"] if pending_join_room else ""
    draw_text(surf, W / 2, y1 + 52 * sc, f"Комната {rip}", max(10, int(11 * sc)), "#D8C3A5")

    pb = (x1 + 36 * sc, y1 + 66 * sc, x2 - 36 * sc, y1 + 100 * sc)
    draw_rounded_rect(surf, pb[0], pb[1], pb[2], pb[3], 9 * sc, fill="#1A120D", outline="#4CC9F0", width=1.8)
    disp = pin_input if pin_input else "4 цифры"
    draw_text(surf, W / 2, (pb[1] + pb[3]) / 2, disp, max(15, int(18 * sc)), "#FFFFFF" if pin_input else "#7A6A58")

    keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "⌫"]
    kg = 6 * sc
    kw = (pw - 72 * sc - kg * 2) / 3
    kh = 34 * sc
    ky0 = y1 + 112 * sc
    for idx, k in enumerate(keys):
        r, c = idx // 3, idx % 3
        kx1 = x1 + 36 * sc + c * (kw + kg)
        ky1 = ky0 + r * (kh + kg)
        kx2, ky2 = kx1 + kw, ky1 + kh
        bname = "pin_del" if k == "⌫" else ("pin_clear" if k == "C" else f"pin_{k}")
        ui_boxes[bname] = (kx1, ky1, kx2, ky2)
        draw_rounded_rect(surf, kx1, ky1, kx2, ky2, 7 * sc, fill="#3D2B1F", outline="#8C6D1F", width=1.2)
        draw_text(surf, (kx1 + kx2) / 2, (ky1 + ky2) / 2, k, max(12, int(14 * sc)), "#FFF8E7")

    cb = (x1 + 36 * sc, ky0 + 4 * (kh + kg) + 6 * sc, x2 - 36 * sc, y2 - 28 * sc)
    ui_boxes["pin_connect"] = cb
    draw_rounded_rect(surf, cb[0], cb[1], cb[2], cb[3], 9 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.6)
    draw_text(surf, W / 2, (cb[1] + cb[3]) / 2, "ВОЙТИ [Enter]", max(12, int(14 * sc)), "#FFFFFF")

    if lan_status:
        draw_text(surf, W / 2, y2 - 14 * sc, lan_status, max(10, int(11 * sc)), "#FFD166")


def draw_lan_client_lobby(surf, W, H, sc):
    pw = min(W - 30 * sc, 470 * sc)
    ph = min(H - 46 * sc, 315 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#4CC9F0", width=2.8)
    _draw_back_btn(surf, x1, y1, sc, "ВЫЙТИ")
    draw_text(surf, W / 2 + 24 * sc, y1 + 30 * sc, "ЛОББИ КОМНАТЫ", max(15, int(18 * sc)), "#4CC9F0")
    lname = LEVELS.get(cur_level, {}).get("title", "Саванна")
    rm_txt = "Дуэль 1х1 / 2х2" if room_mode == "duel" else "Кооператив"
    draw_text(surf, W / 2, y1 + 60 * sc, f"{lname} • {rm_txt}", max(12, int(14 * sc)), "#FFD166")

    draw_rounded_rect(surf, x1 + 24 * sc, y1 + 78 * sc, x2 - 24 * sc, y2 - 84 * sc, 10 * sc, fill="#2B1E16", outline="#543D2E", width=1.4)
    with net_lock:
        plist = list(players)
    for idx, pl in enumerate(plist[:4]):
        py = y1 + 98 * sc + idx * 24 * sc
        tm_lbl = ("  [Ком. А]" if pl.get("team", 0) == 0 else "  [Ком. Б]") if room_mode == "duel" else ""
        el_lbl = f" • {ELE_NAMES.get(pl.get('ele', 'african'), 'Афр. слон')}" if room_mode == "duel" else ""
        draw_text(surf, x1 + 36 * sc, py, f"{idx + 1}. {pl['name']}{tm_lbl}{el_lbl}", max(10, int(11.5 * sc)), pl["scarf"], anchor="w")

    if room_mode == "duel":
        lp = get_local_player()
        cur_el = ELE_NAMES.get(lp.get("ele", "african"), "Афр. слон")
        eb = (x1 + 36 * sc, y2 - 74 * sc, x2 - 36 * sc, y2 - 44 * sc)
        ui_boxes["my_ele"] = eb
        draw_rounded_rect(surf, eb[0], eb[1], eb[2], eb[3], 9 * sc, fill="#3D2B1F", outline="#FFD166", width=1.6)
        draw_text(surf, W / 2, (eb[1] + eb[3]) / 2, f"Свой слон: {cur_el}  [СМЕНИТЬ]", max(11, int(12.5 * sc)), "#FFD166")

    draw_text(surf, W / 2, y2 - 24 * sc, "Ждём, пока хост запустит игру...", max(11, int(12 * sc)), "#7AE582")


def draw_menu(surf, W, H, sc):
    global menu_boxes, ui_boxes
    menu_boxes = {}
    ui_boxes = {}

    if screen_mode == "start_menu":
        draw_start_menu(surf, W, H, sc)
        return
    if screen_mode == "profile":
        draw_profile(surf, W, H, sc)
        return
    if screen_mode == "lan_menu":
        draw_lan_menu(surf, W, H, sc)
        return
    if screen_mode == "lan_host_mode":
        draw_lan_host_mode(surf, W, H, sc)
        return
    if screen_mode == "lan_host_lobby":
        draw_lan_host_lobby(surf, W, H, sc)
        return
    if screen_mode == "lan_join":
        draw_lan_join(surf, W, H, sc)
        return
    if screen_mode == "lan_pin":
        draw_lan_pin(surf, W, H, sc)
        return
    if screen_mode == "lan_client_lobby":
        draw_lan_client_lobby(surf, W, H, sc)
        return

    pw = min(W - 30 * sc, 560 * sc)
    ph = min(H - 50 * sc, 350 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#E9C46A", width=3)
    _draw_back_btn(surf, x1, y1, sc)
    if can_resume and not game_over:
        rbw, rbh = 96 * sc, 28 * sc
        rbox = (x2 - 14 * sc - rbw, y1 + 14 * sc, x2 - 14 * sc, y1 + 14 * sc + rbh)
        ui_boxes["resume"] = rbox
        draw_rounded_rect(surf, rbox[0], rbox[1], rbox[2], rbox[3], 8 * sc, fill="#D97706", outline="#FFF3B0", width=1.6)
        draw_text(surf, (rbox[0] + rbox[2]) / 2, (rbox[1] + rbox[3]) / 2, "В ИГРУ", max(10, int(11 * sc)), "#FFFFFF")

    f_title = max(16, int(20 * sc))
    f_sub = max(10, int(12 * sc))
    f_card_t = max(13, int(15 * sc))
    f_card_s = max(9, int(10 * sc))
    f_btn = max(10, int(11 * sc))

    draw_text(surf, W / 2 + 24 * sc, y1 + 30 * sc, "ВЫБЕРИТЕ УРОВЕНЬ", f_title, "#FFD166")
    draw_text(surf, W / 2, y1 + 54 * sc, "Нажмите карточку или клавиши 1, 2, 3", f_sub, "#D8C3A5")

    gap = 12 * sc
    cw = (pw - 36 * sc - gap * 2) / 3
    cy1 = y1 + 78 * sc
    cy2 = y2 - 58 * sc
    ch = cy2 - cy1

    for idx, lvl_id in enumerate(LEVEL_ORDER):
        lvl = LEVELS[lvl_id]
        cx1 = x1 + 18 * sc + idx * (cw + gap)
        cx2 = cx1 + cw
        menu_boxes[lvl_id] = (cx1, cy1, cx2, cy2)

        is_cur = (cur_level == lvl_id and not boss_rush_mode)
        draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 14 * sc, fill=lvl["card_bg"], outline="#FFD166" if is_cur else lvl["card_accent"], width=2.6 if is_cur else 1.8)
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 20 * sc, f"{idx + 1}. {lvl['title'].upper()}", f_card_t, lvl["card_accent"])

        icon_cx = (cx1 + cx2) / 2
        icon_cy = cy1 + ch * 0.37
        ms = sc * 0.32 * lvl["scale"]
        col = "#6B4423" if lvl_id == "winter" else ("#A6A29E" if lvl_id == "mountains" else "#968D83")
        draw_oval(surf, icon_cx - 46 * ms, icon_cy - 28 * ms, icon_cx + 34 * ms, icon_cy + 22 * ms, fill=col, outline="#241812", width=1.5)
        draw_oval(surf, icon_cx + 16 * ms, icon_cy - 34 * ms, icon_cx + 56 * ms, icon_cy + 4 * ms, fill=col, outline="#241812", width=1.5)
        draw_rect(surf, icon_cx - 34 * ms, icon_cy + 14 * ms, max(2.0, 16 * ms), max(2.0, 22 * ms), fill=col)
        draw_rect(surf, icon_cx + 10 * ms, icon_cy + 14 * ms, max(2.0, 16 * ms), max(2.0, 22 * ms), fill=col)
        if lvl_id == "winter":
            draw_arc_shape(surf, icon_cx + 36 * ms, icon_cy - 22 * ms, icon_cx + 76 * ms, icon_cy + 8 * ms, 230, 130, outline="#FFFCE6", width=max(2, 4 * ms), stroke_only=True)
        elif lvl_id == "mountains":
            draw_arc_shape(surf, icon_cx - 30 * ms, icon_cy - 26 * ms, icon_cx + 20 * ms, icon_cy + 8 * ms, 10, 160, fill="#D62828", outline="#FFD166", width=1.2)

        best_lvl = progress_data["best_scores"].get(lvl_id, 0)
        draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.59, lvl["animal_name"], f_card_s, "#FFF8E7")
        draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.69, f"Рекорд: {best_lvl} • {lvl['trait_label']}", max(8, int(9 * sc)), "#FFD166")

        bx1, by1 = cx1 + 14 * sc, cy2 - 34 * sc
        bx2, by2 = cx2 - 14 * sc, cy2 - 8 * sc
        draw_rounded_rect(surf, bx1, by1, bx2, by2, 8 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.2)
        draw_text(surf, (bx1 + bx2) / 2, (by1 + by2) / 2, "ИГРАТЬ", f_btn, "#FFFFFF")

    br_box = (x1 + 18 * sc, y2 - 48 * sc, x2 - 18 * sc, y2 - 14 * sc)
    ui_boxes["boss_rush"] = br_box
    br_best = progress_data["best_scores"].get("boss_rush", 0)
    draw_rounded_rect(surf, br_box[0], br_box[1], br_box[2], br_box[3], 10 * sc, fill="#7B241C", outline="#FF6B6B", width=1.8)
    draw_text(surf, W / 2, (br_box[1] + br_box[3]) / 2, f"4. BOSS RUSH — ВСЕ 9 БОССОВ ПОДРЯД ($25 старт • Рекорд: {br_best})", max(10, int(11 * sc)), "#FFD166")


def draw_hud(surf, W, H, sc):
    global pause_btn_box, shop_btn_box, menu_btn_box, jump_btn_box, switch_btn_box, reload_btn_box
    global ability_btn_box, restart_btn_box, go_menu_btn_box, pause_menu_btn_box, sound_btn_box, music_btn_box

    if menu_open:
        draw_menu(surf, W, H, sc)
        return

    p = get_local_player()
    pad = 10 * sc
    top_h = 44 * sc
    card_bg = "#2B1E16"
    card_border = "#E9C46A"
    bw = max(1.5, 1.8 * sc)

    f_lbl = max(9, int(9 * sc))
    f_val = max(12, int(14 * sc))
    f_btn = max(10, int(11 * sc))
    f_jump = max(13, int(15 * sc))
    f_hint = max(8, int(8 * sc))

    # Верх: HP + Щит + Друзья (в коопе)
    hp_w = 120 * sc
    draw_rounded_rect(surf, pad, pad, pad + hp_w, pad + top_h, 10 * sc, fill=card_bg, outline=card_border, width=bw)
    draw_text(surf, pad + 8 * sc, pad + 11 * sc, f"HP {p['hp']}/{p['max_hp']}", f_lbl, "#FFF8E7", anchor="w")
    draw_rect(surf, pad + 8 * sc, pad + 23 * sc, max(1.0, hp_w - 16 * sc), max(1.0, 12 * sc), fill="#4A3528")
    hp_r = max(0.0, p["hp"] / max(1, p["max_hp"]))
    draw_rect(surf, pad + 8 * sc, pad + 23 * sc, (hp_w - 16 * sc) * hp_r, max(1.0, 12 * sc), fill="#7AE582" if hp_r > 0.4 else "#FF6B6B")
    sub_y = pad + top_h + 5 * sc
    if p["shield_timer"] > 0.0:
        draw_rounded_rect(surf, pad, sub_y, pad + hp_w, sub_y + 18 * sc, 6 * sc, fill="#1D3557", outline="#4CC9F0", width=1.4)
        draw_text(surf, pad + hp_w / 2, sub_y + 9 * sc, f"ЩИТ: {p['shield_timer']:.1f}с", f_hint, "#90E0EF")
        sub_y += 22 * sc
    if p.get("x2_timer", 0.0) > 0.0:
        draw_rounded_rect(surf, pad, sub_y, pad + hp_w, sub_y + 18 * sc, 6 * sc, fill="#78350F", outline="#FFD166", width=1.4)
        draw_text(surf, pad + hp_w / 2, sub_y + 9 * sc, f"x2 МОНЕТЫ: {p['x2_timer']:.1f}с", f_hint, "#FFD166")
        sub_y += 22 * sc
    if p.get("combo", 0) >= 3:
        cmult = 1 + min(3, p["combo"] // 3)
        draw_rounded_rect(surf, pad, sub_y, pad + hp_w, sub_y + 18 * sc, 6 * sc, fill="#581C87", outline="#E0AAFF", width=1.4)
        draw_text(surf, pad + hp_w / 2, sub_y + 9 * sc, f"КОМБО {p['combo']} (x{cmult})", f_hint, "#E0AAFF")
        sub_y += 22 * sc
    if len(players) > 1:
        for mate in players:
            if mate["id"] == p["id"]:
                continue
            draw_rounded_rect(surf, pad, sub_y, pad + hp_w, sub_y + 17 * sc, 6 * sc, fill=card_bg, outline=mate["scarf"], width=1.2)
            m_txt = f"{mate['name']}: {mate['hp']}" if mate["hp"] > 0 else f"{mate['name']}: {mate['down_timer']:.0f}с"
            draw_text(surf, pad + hp_w / 2, sub_y + 8.5 * sc, m_txt, f_hint, "#FFF8E7" if mate["hp"] > 0 else "#FF6B6B")
            sub_y += 20 * sc

    # Верх центр: Монеты и Счёт + Босс
    mid_w = 132 * sc
    mx1 = W / 2 - mid_w / 2
    draw_rounded_rect(surf, mx1, pad, mx1 + mid_w, pad + top_h, 10 * sc, fill=card_bg, outline=card_border, width=bw)
    draw_text(surf, W / 2, pad + 14 * sc, f"${p['coins']}", f_val, "#FFD166")
    draw_text(surf, W / 2, pad + 32 * sc, f"Счёт: {score}", f_lbl, "#D8C3A5")

    if room_mode == "duel" and net_mode != "solo":
        hp_a = sum(max(0, pl["hp"]) for pl in players if pl.get("team", 0) == 0)
        hp_b = sum(max(0, pl["hp"]) for pl in players if pl.get("team", 0) == 1)
        pw_bar = min(W - 40 * sc, 236 * sc)
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 19 * sc, 6 * sc, fill=card_bg, outline="#FFD166", width=1.3)
        draw_text(surf, W / 2, py_b1 + 9.5 * sc, f"ДУЭЛЬ {duel_score[0]}:{duel_score[1]} | А ({hp_a}) vs Б ({hp_b})", f_hint, "#FFD166")
    elif boss is not None:
        bw_bar = min(W - 40 * sc, 280 * sc)
        bx1, by1_b = W / 2 - bw_bar / 2, pad + top_h + 6 * sc
        bx2, by2_b = W / 2 + bw_bar / 2, by1_b + 24 * sc
        draw_rounded_rect(surf, bx1, by1_b, bx2, by2_b, 8 * sc, fill=card_bg, outline="#FF4D6D", width=bw)
        ratio = max(0.0, boss["hp"] / max(1, boss["max_hp"]))
        draw_rect(surf, bx1 + 6 * sc, by1_b + 13 * sc, max(1.0, bw_bar - 12 * sc), max(1.0, 7 * sc), fill="#4A202A")
        draw_rect(surf, bx1 + 6 * sc, by1_b + 13 * sc, (bw_bar - 12 * sc) * ratio, max(1.0, 7 * sc), fill="#FF4D6D")
        draw_text(surf, W / 2, by1_b + 7 * sc, f"{boss['name']}  ({boss['hp']}/{boss['max_hp']})", f_hint, "#FFE5EC")
    else:
        blist = ALL_BOSSES_RUSH if boss_rush_mode else LEVEL_BOSSES[cur_level]
        next_name = blist[boss_index % len(blist)]["short"]
        pw_bar = 166 * sc
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 17 * sc, 6 * sc, fill=card_bg, outline="#FF6B6B" if boss_rush_mode else "#8C6D1F", width=1.2)
        b_lbl = f"BOSS RUSH: {next_name}" if boss_rush_mode else f"Босс ({next_name}): {kills_since_boss}/30"
        draw_text(surf, W / 2, py_b1 + 8.5 * sc, b_lbl, f_hint, "#FFD166")

    # Верх право: Пауза, Магазин, Меню + Звук
    px2 = W - pad
    px1 = px2 - top_h
    pause_btn_box = (px1, pad, px2, pad + top_h)
    draw_rounded_rect(surf, px1, pad, px2, pad + top_h, 10 * sc, fill=card_bg, outline=card_border, width=bw)
    draw_text(surf, (px1 + px2) / 2, pad + top_h / 2 - 4 * sc, ">" if paused else "II", f_val, "#FFF8E7")
    draw_text(surf, (px1 + px2) / 2, pad + top_h - 8 * sc, "[P]", f_hint, "#D8C3A5")

    sb_x1 = px1 - 24 * sc
    sb_y1 = pad + top_h + 5 * sc
    sb_y2 = sb_y1 + 20 * sc
    sound_btn_box = (sb_x1, sb_y1, px2, sb_y2)
    draw_rounded_rect(surf, sb_x1, sb_y1, px2, sb_y2, 6 * sc, fill="#1E5128" if sound_enabled else "#3D2B1F", outline="#7AE582" if sound_enabled else "#8C6D1F", width=1.2)
    draw_text(surf, (sb_x1 + px2) / 2, (sb_y1 + sb_y2) / 2, "ЗВУК ВКЛ" if sound_enabled else "ЗВУК ВЫКЛ", f_hint, "#FFF8E7")

    mb_y1 = sb_y2 + 4 * sc
    mb_y2 = mb_y1 + 20 * sc
    music_btn_box = (sb_x1, mb_y1, px2, mb_y2)
    draw_rounded_rect(surf, sb_x1, mb_y1, px2, mb_y2, 6 * sc, fill="#1D3557" if music_enabled else "#3D2B1F", outline="#4CC9F0" if music_enabled else "#8C6D1F", width=1.2)
    draw_text(surf, (sb_x1 + px2) / 2, (mb_y1 + mb_y2) / 2, "МУЗ ВКЛ" if music_enabled else "МУЗ ВЫКЛ", f_hint, "#FFF8E7")

    sw = 86 * sc
    sx2 = px1 - 6 * sc
    sx1 = sx2 - sw
    shop_btn_box = (sx1, pad, sx2, pad + top_h)
    draw_rounded_rect(surf, sx1, pad, sx2, pad + top_h, 10 * sc, fill="#D94E28" if shop_open else card_bg, outline="#FFD166", width=bw)
    draw_text(surf, (sx1 + sx2) / 2, pad + top_h / 2 - 4 * sc, "МАГАЗИН", f_btn, "#FFD166")
    draw_text(surf, (sx1 + sx2) / 2, pad + top_h - 8 * sc, "[B / E]", f_hint, "#FFF8E7")

    mw = 66 * sc
    mx_b2 = sx1 - 6 * sc
    mx_b1 = mx_b2 - mw
    menu_btn_box = (mx_b1, pad, mx_b2, pad + top_h)
    draw_rounded_rect(surf, mx_b1, pad, mx_b2, pad + top_h, 10 * sc, fill=card_bg, outline="#4CC9F0", width=bw)
    draw_text(surf, (mx_b1 + mx_b2) / 2, pad + top_h / 2 - 4 * sc, "МЕНЮ", f_btn, "#4CC9F0")
    draw_text(surf, (mx_b1 + mx_b2) / 2, pad + top_h - 8 * sc, LEVELS[cur_level]["title"], f_hint, "#D8C3A5")

    # Нижняя панель управления
    bh = 48 * sc
    jh = 54 * sc
    by2 = H - pad
    by1 = by2 - bh
    jy1 = by2 - jh
    gap = 8 * sc
    panel_w = min(W - pad * 2, 580 * sc)
    start_x = W / 2 - panel_w / 2
    avail_w = panel_w - gap * 3

    jw = avail_w * 0.30
    ww = avail_w * 0.21
    rw = avail_w * 0.24
    aw = avail_w * 0.25

    plvl = get_player_lvl(p)
    jx1 = start_x
    jx2 = jx1 + jw
    jump_btn_box = (jx1, jy1, jx2, by2)
    draw_rounded_rect(surf, jx1, jy1, jx2, by2, 14 * sc, fill="#2A9D8F" if p["jumps_left"] > 0 else "#1D6F65", outline=card_border, width=bw * 1.2)
    j_txt = "ПРЫЖОК x2" if plvl["max_jumps"] == 2 else "ПРЫЖОК"
    draw_text(surf, (jx1 + jx2) / 2, jy1 + jh * 0.38, j_txt, f_jump, "#FFFFFF")
    draw_text(surf, (jx1 + jx2) / 2, jy1 + jh * 0.74, "[SPACE / W]", f_hint, "#E0FBFC")

    w_def = WEAPONS[p["cur_w"]]
    wp = p["weapons"][p["cur_w"]]
    wx1 = jx2 + gap
    wx2 = wx1 + ww
    switch_btn_box = (wx1, by1, wx2, by2)
    draw_rounded_rect(surf, wx1, by1, wx2, by2, 12 * sc, fill="#3D2B1F", outline="#4CC9F0", width=bw)
    draw_text(surf, (wx1 + wx2) / 2, by1 + 16 * sc, w_def["short"], f_btn, "#4CC9F0")
    draw_text(surf, (wx1 + wx2) / 2, by1 + 34 * sc, "[Q / 1-6]", f_hint, "#D8C3A5")

    rx1 = wx2 + gap
    rx2 = rx1 + rw
    reload_btn_box = (rx1, by1, rx2, by2)
    draw_rounded_rect(surf, rx1, by1, rx2, by2, 12 * sc, fill=card_bg, outline=card_border, width=bw)
    if p["reloading"]:
        draw_text(surf, (rx1 + rx2) / 2, by1 + 14 * sc, "ЗАРЯД...", f_lbl, "#FFD166")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, max(1.0, rw - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, (rw - 20 * sc) * p["reload_prog"], max(1.0, 10 * sc), fill="#FFD166")
    elif wp["cd_left"] > 0.0 and w_def["cooldown"] > 0.0:
        cd_ratio = max(0.0, min(1.0, 1.0 - wp["cd_left"] / w_def["cooldown"]))
        draw_text(surf, (rx1 + rx2) / 2, by1 + 14 * sc, f"КД {wp['cd_left']:.1f}с", f_lbl, "#FFD166")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, max(1.0, rw - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, (rw - 20 * sc) * cd_ratio, max(1.0, 10 * sc), fill="#4CC9F0")
    else:
        draw_text(surf, (rx1 + rx2) / 2, by1 + 17 * sc, f"{wp['ammo']}/{w_def['max_ammo']}", f_val, "#FFF8E7" if wp["ammo"] > 1 else "#FF6B6B")
        draw_text(surf, (rx1 + rx2) / 2, by1 + 35 * sc, "[R] ПЕРЕЗАРЯД.", f_hint, "#D8C3A5")

    lvl = plvl
    ax1 = rx2 + gap
    ax2 = ax1 + aw
    ability_btn_box = (ax1, by1, ax2, by2)
    ab_ready = (p["ability_cd"] <= 0.0)
    ab_fill = "#7B2CBF" if ab_ready else card_bg
    ab_out = "#7AE582" if p["ability_active"] > 0.0 else ("#FFD166" if ab_ready else "#5C4033")
    draw_rounded_rect(surf, ax1, by1, ax2, by2, 12 * sc, fill=ab_fill, outline=ab_out, width=bw)
    if p["ability_active"] > 0.0:
        draw_text(surf, (ax1 + ax2) / 2, by1 + 16 * sc, f"АКТ {p['ability_active']:.1f}с", f_btn, "#7AE582")
        draw_text(surf, (ax1 + ax2) / 2, by1 + 34 * sc, lvl["ability_name"], f_hint, "#FFF8E7")
    elif not ab_ready:
        ab_ratio = max(0.0, min(1.0, 1.0 - p["ability_cd"] / lvl["ability_cd"]))
        draw_text(surf, (ax1 + ax2) / 2, by1 + 14 * sc, f"КД {p['ability_cd']:.1f}с", f_lbl, "#FFD166")
        draw_rect(surf, ax1 + 10 * sc, by1 + 27 * sc, max(1.0, aw - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, ax1 + 10 * sc, by1 + 27 * sc, (aw - 20 * sc) * ab_ratio, max(1.0, 10 * sc), fill="#C77DFF")
    else:
        draw_text(surf, (ax1 + ax2) / 2, by1 + 16 * sc, lvl["ability_name"], f_btn, "#FFD166")
        draw_text(surf, (ax1 + ax2) / 2, by1 + 34 * sc, "[ПКМ / F]", f_hint, "#FFF8E7")

    if boss_banner_timer > 0 and not shop_open and not paused and not game_over:
        draw_rounded_rect(surf, W / 2 - 160 * sc, H * 0.25 - 22 * sc, W / 2 + 160 * sc, H * 0.25 + 22 * sc, 12 * sc, fill=card_bg, outline="#FF4D6D", width=2.2)
        draw_text(surf, W / 2, H * 0.25, boss_banner, max(14, int(17 * sc)), "#FFD166")

    if shop_open:
        draw_shop(surf, W, H, sc)

    if paused and not shop_open:
        draw_rounded_rect(surf, W / 2 - 135 * sc, H / 2 - 62 * sc, W / 2 + 135 * sc, H / 2 + 62 * sc, 14 * sc, fill=card_bg, outline=card_border, width=2.5)
        draw_text(surf, W / 2, H / 2 - 28 * sc, "ПАУЗА", max(16, int(20 * sc)), "#FFD166")
        draw_text(surf, W / 2, H / 2 - 2 * sc, "Нажмите или P / Esc", f_lbl, "#FFF8E7")
        pmx1, pmy1, pmx2, pmy2 = W / 2 - 75 * sc, H / 2 + 16 * sc, W / 2 + 75 * sc, H / 2 + 48 * sc
        pause_menu_btn_box = (pmx1, pmy1, pmx2, pmy2)
        draw_rounded_rect(surf, pmx1, pmy1, pmx2, pmy2, 9 * sc, fill="#3D5A80", outline="#FFFFFF", width=1.4)
        draw_text(surf, W / 2, (pmy1 + pmy2) / 2, "В МЕНЮ", f_btn, "#FFFFFF")

    if game_over:
        is_duel_end = (room_mode == "duel" and duel_winner in (0, 1))
        match_over = is_duel_end and (max(duel_score) >= duel_target_wins)
        draw_rounded_rect(surf, W / 2 - 156 * sc, H / 2 - 78 * sc, W / 2 + 156 * sc, H / 2 + 78 * sc, 16 * sc, fill=card_bg, outline="#FFD166" if is_duel_end else "#FF6B6B", width=2.5)
        if is_duel_end:
            if match_over:
                w_title = "ЧЕМПИОН: КОМАНДА А!" if duel_winner == 0 else "ЧЕМПИОН: КОМАНДА Б!"
            else:
                w_title = "РАУНД: КОМАНДА А!" if duel_winner == 0 else "РАУНД: КОМАНДА Б!"
            my_win = (p.get("team", 0) == duel_winner)
            sub_res = "ПОБЕДА!" if my_win else "ПОРАЖЕНИЕ"
            draw_text(surf, W / 2, H / 2 - 44 * sc, w_title, max(14, int(18 * sc)), "#7AE582" if my_win else "#FF6B6B")
            draw_text(surf, W / 2, H / 2 - 12 * sc, f"Счёт {duel_score[0]}:{duel_score[1]} • {sub_res} • ${p['coins']}", f_btn, "#FFF8E7")
        else:
            rec_key = "boss_rush" if boss_rush_mode else cur_level
            best_v = progress_data["best_scores"].get(rec_key, score)
            title_go = ("НОВЫЙ РЕКОРД!" if new_record_flag else ("СЛОН УСТАЛ!" if len(players) == 1 else "КОМАНДА УСТАЛА!"))
            draw_text(surf, W / 2, H / 2 - 44 * sc, title_go, max(16, int(20 * sc)), "#FFD700" if new_record_flag else "#FF6B6B")
            draw_text(surf, W / 2, H / 2 - 12 * sc, f"Счёт: {score} (Рекорд: {best_v}) | ${p['coins']}", f_btn, "#FFF8E7")
        if net_mode == "client":
            restart_btn_box = (0, 0, 0, 0)
            draw_text(surf, W / 2, H / 2 + 12 * sc, "Ждём рестарт от хоста...", f_lbl, "#D8C3A5")
            gmx1, gmy1, gmx2, gmy2 = W / 2 - 70 * sc, H / 2 + 28 * sc, W / 2 + 70 * sc, H / 2 + 60 * sc
            go_menu_btn_box = (gmx1, gmy1, gmx2, gmy2)
            draw_rounded_rect(surf, gmx1, gmy1, gmx2, gmy2, 10 * sc, fill="#3D5A80", outline="#FFFFFF", width=1.5)
            draw_text(surf, W / 2, (gmy1 + gmy2) / 2, "В МЕНЮ", f_btn, "#FFFFFF")
        else:
            rx1, ry1, rx2, ry2 = W / 2 - 138 * sc, H / 2 + 18 * sc, W / 2 + 22 * sc, H / 2 + 54 * sc
            restart_btn_box = (rx1, ry1, rx2, ry2)
            r_lbl = "НОВЫЙ МАТЧ [Enter]" if match_over else ("СЛЕД. РАУНД [Enter]" if is_duel_end else "ЗАНОВО [Enter]")
            draw_rounded_rect(surf, rx1, ry1, rx2, ry2, 10 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.5)
            draw_text(surf, (rx1 + rx2) / 2, (ry1 + ry2) / 2, r_lbl, max(9.5, int(10.5 * sc)), "#FFFFFF")

            gmx1, gmy1, gmx2, gmy2 = W / 2 + 30 * sc, H / 2 + 18 * sc, W / 2 + 138 * sc, H / 2 + 54 * sc
            go_menu_btn_box = (gmx1, gmy1, gmx2, gmy2)
            draw_rounded_rect(surf, gmx1, gmy1, gmx2, gmy2, 10 * sc, fill="#3D5A80", outline="#FFFFFF", width=1.5)
            draw_text(surf, (gmx1 + gmx2) / 2, (gmy1 + gmy2) / 2, "В МЕНЮ", f_btn, "#FFFFFF")


def _damage_player(p, dmg, ele_x, y_msg, sc, esc, inv_frames=25):
    global game_over, duel_winner, duel_score
    if p["hp"] <= 0 or is_protected_p(p):
        return
    p["hp"] = max(0, p["hp"] - dmg)
    p["invuln"] = inv_frames
    p["combo"] = 0
    p["combo_timer"] = 0.0
    play_sfx("hit")
    trigger_vibrate(45)
    floating_texts.append({"x": ele_x, "y": y_msg, "text": f"-{dmg} HP", "color": "#FF6B6B", "life": 22})
    if p["hp"] <= 0:
        if room_mode == "duel" and net_mode != "solo":
            has_a = any(pl.get("team", 0) == 0 for pl in players)
            has_b = any(pl.get("team", 0) == 1 for pl in players)
            alive_a = any(pl.get("team", 0) == 0 and pl["hp"] > 0 for pl in players)
            alive_b = any(pl.get("team", 0) == 1 and pl["hp"] > 0 for pl in players)
            if has_a and has_b:
                if not alive_a:
                    duel_winner = 1
                    duel_score[1] += 1
                    game_over = True
                elif not alive_b:
                    duel_winner = 0
                    duel_score[0] += 1
                    game_over = True
                if game_over and net_mode != "client":
                    lp = get_local_player()
                    if lp.get("team", 0) == duel_winner:
                        progress_data["duel_wins"] += 1
                        save_progress()
                        check_progress_unlocks(announce=True)
            elif not alive_a and not alive_b:
                game_over = True
        elif len(players) > 1 and any(pl["hp"] > 0 for pl in players):
            p["down_timer"] = 8.0
            floating_texts.append({"x": ele_x, "y": y_msg - 20 * sc, "text": "НОКАУТ 8с!", "color": "#FFD166", "life": 26})
        else:
            game_over = True


def _step_bg(dt_scroll=True):
    for c in clouds:
        c["x"] -= c["v"]
        if c["x"] < -0.2:
            c["x"] = 1.2
    if cur_level == "winter":
        for sf in snowflakes:
            sf["x"] += sf["vx"]
            sf["y"] += sf["vy"]
            if sf["y"] > 1.02:
                sf["y"] = -0.02
                sf["x"] = random.uniform(0.0, 1.0)
            if sf["x"] < -0.02:
                sf["x"] = 1.02
    if not dt_scroll:
        return
    for ac in acacias:
        ac["x"] -= 0.0028
        if ac["x"] < -0.2:
            ac["x"] = 1.2
    for g in grass_tufts:
        g["x"] -= 0.006 + g["y"] * 0.007
        if g["x"] < -0.05:
            g["x"] = 1.05
            g["y"] = random.uniform(0.05, 0.95)


def _kill_bird_hit(b, owner_p, bx, by, sc, is_duel):
    global score, kills_since_boss
    owner_p["combo"] = min(10, owner_p.get("combo", 0) + 1)
    owner_p["combo_timer"] = 3.2
    combo_mult = 1 + min(3, owner_p["combo"] // 3)
    mult = (2 if owner_p.get("x2_timer", 0.0) > 0.0 else 1) * combo_mult
    reward = (5 if b["gold"] else 1) * mult
    score += reward
    owner_p["coins"] += reward
    play_sfx("coin")
    if boss is None and not boss_rush_mode:
        kills_since_boss += 1
    lbl = f"+${reward} x{combo_mult}!" if combo_mult > 1 else f"+${reward}"
    floating_texts.append({"x": bx, "y": by - 10 * sc, "text": lbl, "color": "#FFD700" if (b["gold"] or combo_mult > 1) else "#FFFFFF", "life": 20})
    for _ in range(8):
        ang = random.uniform(0, 6.28)
        spd = random.uniform(2, 5.5) * sc
        feathers.append({"x": bx, "y": by, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 2 * sc, "color": b["color"], "life": 20})
    b.update(make_bird())
    if net_mode != "client":
        progress_data["total_birds"] += 1
        record_score_progress()
    if not is_duel and boss is None and (boss_rush_mode or kills_since_boss >= 30):
        spawn_boss()


def _explode_area(rx, ry, dmg, owner_p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc, crit=False):
    trigger_shake(10, 6.5)
    trigger_vibrate(55)
    play_sfx("boom")
    explosions.append({"x": rx, "y": ry, "r": 14 * sc, "max_r": 95 * sc, "color": "#FF6B35", "life": 14})
    rad = 95 * sc
    final_dmg = dmg * 2 if crit else dmg
    for _ in range(12):
        ang = random.uniform(0, 6.28)
        spd = random.uniform(2.5, 6.5) * sc
        feathers.append({"x": rx, "y": ry, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 1.5 * sc, "color": random.choice(["#FF6B35", "#FFD166"]), "life": 18})
    for b in birds:
        bx, by = b["x"] * W, b["y"] * horizon_y
        if math.hypot(rx - bx, ry - by) < rad + 18 * b["s"] * sc:
            _kill_bird_hit(b, owner_p, bx, by, sc, is_duel)
    if boss is not None:
        if boss["mode"] == "air":
            bbx, bby = boss["x"] * W, boss["y"] * horizon_y
        else:
            bbx, bby = boss["x"] * W - 15 * sc, ground_y - 34 * sc
        if math.hypot(rx - bbx, ry - bby) < rad + 45 * sc:
            boss["hp"] -= final_dmg
            boss["hit_flash"] = 6
            txt_dmg = f"КРИТ! -{final_dmg}" if crit else f"-{final_dmg}"
            floating_texts.append({"x": bbx, "y": bby - 18 * sc, "text": txt_dmg, "color": "#FFD700" if crit else "#FF6B35", "life": 20})
            kill_boss_if_dead(bbx, bby)
    if is_duel:
        for idx_t, tgt in enumerate(active_players):
            if tgt["hp"] <= 0 or tgt.get("team", 0) == owner_p.get("team", 0):
                continue
            tex, tegy = get_elephant_slot(idx_t, n_pl, W, H, sc, p=tgt)
            t_esc = sc * get_player_lvl(tgt)["scale"]
            t_cy = (tegy - 80 * t_esc) - tgt["jump_y"] * sc
            if math.hypot(rx - tex, ry - t_cy) < rad + 36 * t_esc:
                _damage_player(tgt, final_dmg * 4, tex, t_cy - 50 * t_esc, sc, t_esc, 15)


def step_game(W, H):
    global t, score, game_over, current_sc, obstacle_cd, shake_timer, shake_mag
    global kills_since_boss, boss, boss_banner_timer, last_tick, shield_spawn_cd

    update_music()
    now = time.monotonic()
    dt = min(0.1, max(0.0, now - last_tick))
    last_tick = now

    cx, cy = W / 2, H / 2
    sc = min(W / 360, H / 460)
    current_sc = sc
    lvl = LEVELS[cur_level]
    esc = sc * lvl["scale"]
    horizon_y = cy + 25 * sc
    ground_y = cy + 80 * sc
    mount_cy = ground_y - 80 * esc

    if shake_timer > 0:
        shake_timer -= 1
        if shake_timer <= 0:
            shake_mag = 0.0

    for ex in explosions[:]:
        ex["r"] += (ex["max_r"] - ex["r"]) * 0.28
        ex["life"] -= 1
        if ex["life"] <= 0:
            explosions.remove(ex)

    if menu_open:
        t += 0.14
        _step_bg(dt_scroll=False)
        return

    if net_mode == "client":
        apply_net_state(W, H, sc)
        if not game_over:
            _step_bg(dt_scroll=True)
        n_pl = len(players)
        for idx, p in enumerate(players):
            ex, egy = get_elephant_slot(idx, n_pl, W, H, sc, p=p)
            pesc = sc * get_player_lvl(p)["scale"]
            d_f = -1 if (room_mode == "duel" and p.get("team", 0) == 1) else 1
            bob = 0 if p["jump_y"] > 0 else math.sin(t * 2) * 6 * pesc
            ey = egy - 80 * pesc + bob - p["jump_y"] * sc
            rx = ex - 6 * pesc * d_f
            ry = ey - 46 * pesc
            p["gun_x"] = rx + 2 * sc * d_f
            p["gun_y"] = ry - 18 * sc
        return

    if net_mode == "solo" and (paused or shop_open):
        return
    if game_over:
        if net_mode == "host":
            lan_broadcast_state(W, H, sc)
        return

    t += 0.22
    if boss_banner_timer > 0:
        boss_banner_timer -= 1

    with net_lock:
        active_players = list(players)

    n_pl = len(active_players)
    for idx, p in enumerate(active_players):
        plvl = get_player_lvl(p)
        pesc = sc * plvl["scale"]
        for wp in p["weapons"]:
            if wp["cd_left"] > 0.0:
                wp["cd_left"] = max(0.0, wp["cd_left"] - dt)
        if p["ability_active"] > 0.0:
            p["ability_active"] = max(0.0, p["ability_active"] - dt)
        if p["ability_cd"] > 0.0:
            p["ability_cd"] = max(0.0, p["ability_cd"] - dt)
        if p["shield_timer"] > 0.0:
            p["shield_timer"] = max(0.0, p["shield_timer"] - dt)
        if p.get("x2_timer", 0.0) > 0.0:
            p["x2_timer"] = max(0.0, p["x2_timer"] - dt)
        if p.get("combo_timer", 0.0) > 0.0:
            p["combo_timer"] = max(0.0, p["combo_timer"] - dt)
            if p["combo_timer"] <= 0.0:
                p["combo"] = 0
        if p.get("pet") and p["hp"] > 0:
            p["pet_cd"] = max(0.0, p.get("pet_cd", 0.0) - dt)
        if p["invuln"] > 0:
            p["invuln"] -= 1
        p["recoil"] = max(0.0, p["recoil"] - 0.8)
        if p["flash_timer"] > 0:
            p["flash_timer"] -= 1

        if p["hp"] <= 0 and n_pl > 1 and not (room_mode == "duel" and net_mode != "solo"):
            p["down_timer"] = max(0.0, p["down_timer"] - dt)
            if p["down_timer"] <= 0.0:
                p["hp"] = max(1, p["max_hp"] // 2)
                p["invuln"] = 45

        if p["jump_y"] > 0 or p["jump_vy"] > 0:
            p["jump_y"] += p["jump_vy"]
            p["jump_vy"] -= 1.05
            if p["jump_y"] <= 0:
                p["jump_y"] = 0.0
                p["jump_vy"] = 0.0
                p["jumps_left"] = plvl["max_jumps"]

        if p["reloading"]:
            w_def = WEAPONS[p["cur_w"]]
            wp = p["weapons"][p["cur_w"]]
            p["reload_prog"] += w_def["reload_spd"]
            if p["reload_prog"] >= 1.0:
                wp["ammo"] = w_def["max_ammo"]
                p["reloading"] = False
                p["reload_prog"] = 0.0

        ex, egy = get_elephant_slot(idx, n_pl, W, H, sc, p=p)
        d_f = -1 if (room_mode == "duel" and net_mode != "solo" and p.get("team", 0) == 1) else 1
        bob = 0 if p["jump_y"] > 0 else math.sin(t * 2) * 6 * pesc
        ey = egy - 80 * pesc + bob - p["jump_y"] * sc
        p["gun_x"] = (ex - 6 * pesc * d_f) + 2 * sc * d_f
        p["gun_y"] = (ey - 46 * pesc) - 18 * sc

        if p.get("pet") and p["hp"] > 0 and p.get("pet_cd", 0.0) <= 0.0:
            p["pet_cd"] = 2.2
            px_pet = ex - 38 * pesc * d_f
            py_pet = ey - 98 * pesc
            tx_t, ty_t = None, None
            if boss is not None:
                tx_t = boss["x"] * W
                ty_t = boss["y"] * horizon_y if boss["mode"] == "air" else ground_y - 34 * sc
            elif room_mode == "duel" and net_mode != "solo":
                for idx_e, en in enumerate(active_players):
                    if en["hp"] > 0 and en.get("team", 0) != p.get("team", 0):
                        tx_t, egy_e = get_elephant_slot(idx_e, n_pl, W, H, sc, p=en)
                        ty_t = egy_e - 80 * sc * get_player_lvl(en)["scale"]
                        break
            elif birds:
                nb = min(birds, key=lambda b: abs(b["x"] * W - px_pet))
                tx_t, ty_t = nb["x"] * W, nb["y"] * horizon_y
            if tx_t is not None:
                pang = math.atan2(ty_t - py_pet, tx_t - px_pet)
                pspd = 20.0 * sc
                projectiles.append({
                    "x": px_pet, "y": py_pet,
                    "vx": math.cos(pang) * pspd, "vy": math.sin(pang) * pspd,
                    "kind": "rifle", "grav": 0.0, "pierce": False, "dmg": 2,
                    "crit": (random.random() < 0.15), "hit_boss": False,
                    "owner": p["id"], "team": p.get("team", 0), "age": 0, "ret": False, "spin": 0.0,
                })

    _step_bg(dt_scroll=True)

    is_duel = (room_mode == "duel" and net_mode != "solo")
    if boss_rush_mode and not is_duel and boss is None:
        spawn_boss()
    if not is_duel and not (boss and boss["mode"] == "ground"):
        obstacle_cd -= 1
        if obstacle_cd <= 0:
            obstacles.append(make_obstacle(1.15))
            obstacle_cd = random.randint(75, 130)

    obs_hit_range = 52 * sc * (0.85 + 0.15 * lvl["scale"])
    for obs in obstacles[:]:
        obs["x"] -= 0.011
        if obs["x"] < -0.15:
            obstacles.remove(obs)
            continue
        ox = obs["x"] * W
        if not obs["hit"] and not obs["broken"]:
            for idx, p in enumerate(active_players):
                if p["hp"] <= 0:
                    continue
                ex, egy = get_elephant_slot(idx, n_pl, W, H, sc)
                if abs(ox - (ex + 20 * esc)) < obs_hit_range and p["jump_y"] < 36:
                    if p["armor_lvl"] >= 3:
                        obs["broken"] = True
                        floating_texts.append({"x": ox, "y": egy - 30 * sc, "text": "ТАРАН!", "color": "#FFD700", "life": 20})
                    else:
                        obs["hit"] = True
                        dmg = max(8, 25 - p["armor_lvl"] * 7)
                        _damage_player(p, dmg, ex, egy - 130 * esc, sc, esc, 25)
                    break

    for b in birds:
        b["x"] -= b["v"]
        if b["x"] < -0.1:
            b.update(make_bird())

    shield_spawn_cd -= 1
    if shield_spawn_cd <= 0:
        shield_targets.append(make_shield_target())
        shield_spawn_cd = random.randint(260, 400)
    for st in shield_targets[:]:
        st["x"] -= st["v"]
        if st["x"] < -0.1:
            shield_targets.remove(st)

    # Целевой игрок для наводки босса (ближайший живой)
    alive_list = [(i, p) for i, p in enumerate(active_players) if p["hp"] > 0]
    tgt_idx, tgt_p = alive_list[0] if alive_list else (0, active_players[0])
    ele_x, ele_gy = get_elephant_slot(tgt_idx, n_pl, W, H, sc)
    tgt_mount_cy = ele_gy - 80 * esc

    # === ЛОГИКА БОССА ===
    if boss is not None:
        boss["phase"] += 0.14
        if boss["hit_flash"] > 0:
            boss["hit_flash"] -= 1

        if boss["mode"] == "air":
            if boss["state"] == "enter":
                boss["x"] -= 0.008
                boss["y"] = 0.36 + math.sin(boss["phase"] * 1.1) * 0.12
                if boss["x"] <= 0.78:
                    boss["x"] = 0.78
                    boss["state"] = "hover"
            elif boss["state"] == "swoop_warn":
                boss["state_timer"] -= 1
                boss["y"] = max(0.18, boss["y"] - 0.006)
                if boss["state_timer"] <= 0:
                    boss["state"] = "swoop"
            elif boss["state"] == "swoop":
                boss["x"] -= 0.023
                low_y = (ground_y - 28 * sc) / max(1.0, horizon_y)
                boss["y"] += (low_y - boss["y"]) * 0.2
                bx = boss["x"] * W
                if not boss["charge_hit"]:
                    for idx, p in enumerate(active_players):
                        if p["hp"] <= 0:
                            continue
                        ex, egy = get_elephant_slot(idx, n_pl, W, H, sc)
                        if abs(bx - (ex + 15 * esc)) < 58 * sc and p["jump_y"] < 40:
                            boss["charge_hit"] = True
                            dmg = max(10, 24 - p["armor_lvl"] * 5)
                            _damage_player(p, dmg, ex, egy - 135 * esc, sc, esc, 28)
                            break
                if boss["x"] <= 0.10:
                    boss["state"] = "return"
            elif boss["state"] == "return":
                boss["x"] += 0.015
                boss["y"] += (0.36 - boss["y"]) * 0.1
                if boss["x"] >= 0.78:
                    boss["x"] = 0.78
                    boss["state"] = "hover"
                    boss["attack_cd"] = 42
            elif boss["state"] == "barrage":
                boss["x"] = 0.78 + math.sin(boss["phase"] * 0.9) * 0.04
                boss["y"] = 0.30 + math.sin(boss["phase"] * 1.4) * 0.08
                boss["burst_cd"] -= 1
                if boss["burst_cd"] <= 0 and boss["burst_left"] > 0:
                    bx, by = boss["x"] * W, boss["y"] * horizon_y
                    tx, ty = ele_x + 15 * sc, ele_gy - 28 * sc
                    ang = math.atan2(ty - by, tx - bx)
                    spd = (11.5 + boss["tier"] * 0.8) * sc
                    boss_projectiles.append({
                        "x": bx - 20 * sc, "y": by,
                        "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd,
                        "kind": "icicle", "grav": 0.0, "bounce": False,
                    })
                    boss["burst_left"] -= 1
                    boss["burst_cd"] = 9
                    if boss["burst_left"] <= 0:
                        boss["state"] = "hover"
                        boss["attack_cd"] = max(38, 56 - boss["tier"] * 4)
            else:
                boss["x"] = 0.78 + math.sin(boss["phase"] * 0.65) * 0.06
                boss["y"] = 0.36 + math.sin(boss["phase"] * 1.1) * 0.14
                boss["attack_cd"] -= 1
                if boss["attack_cd"] <= 0:
                    bx, by = boss["x"] * W, boss["y"] * horizon_y
                    if boss["kind"] in ("eagle", "wyvern") and boss["attacks_done"] >= 2:
                        boss["state"] = "swoop_warn"
                        boss["state_timer"] = 24
                        boss["attacks_done"] = 0
                        boss["charge_hit"] = False
                    elif boss["kind"] == "wyvern" and boss["attacks_done"] == 1:
                        floating_texts.append({"x": bx, "y": by - 28 * sc, "text": "ОГНЕПАД!", "color": "#FF6B35", "life": 24})
                        for off_t in (-45 * sc, 45 * sc, 135 * sc):
                            tx = ele_x + off_t
                            flight_t = 34.0
                            grav = 0.34 * sc
                            vx = (tx - bx) / flight_t
                            vy = ((ground_y - 16 * sc - by) - 0.5 * grav * flight_t * flight_t) / flight_t
                            boss_projectiles.append({
                                "x": bx - 16 * sc, "y": by,
                                "vx": vx, "vy": vy,
                                "kind": "fireball", "grav": grav, "bounce": False,
                            })
                        boss["attacks_done"] += 1
                        boss["attack_cd"] = max(44, 62 - boss["tier"] * 4)
                    elif boss["kind"] == "snow_owl" and boss["attacks_done"] >= 2:
                        boss["state"] = "barrage"
                        boss["burst_left"] = 4
                        boss["burst_cd"] = 0
                        boss["attacks_done"] = 0
                        floating_texts.append({"x": bx, "y": by - 28 * sc, "text": "ШКВАЛ!", "color": "#90E0EF", "life": 24})
                    elif boss["kind"] == "condor" and boss["attacks_done"] % 2 == 1:
                        floating_texts.append({"x": bx, "y": by - 28 * sc, "text": "КАМНЕПАД!", "color": "#E9C46A", "life": 24})
                        tx = ele_x + 155 * sc
                        flight_t = 34.0
                        grav = 0.36 * sc
                        vx = (tx - bx) / flight_t
                        vy = ((ground_y - 16 * sc - by) - 0.5 * grav * flight_t * flight_t) / flight_t
                        boss_projectiles.append({
                            "x": bx - 16 * sc, "y": by,
                            "vx": vx, "vy": vy,
                            "kind": "sky_rock", "grav": grav, "bounce": False,
                        })
                        boss["attacks_done"] += 1
                        boss["attack_cd"] = max(42, 60 - boss["tier"] * 4)
                    else:
                        tx, ty = ele_x + 15 * sc, tgt_mount_cy - 8 * sc
                        ang = math.atan2(ty - by, tx - bx)
                        spd = (11.0 if boss["kind"] in ("condor", "wyvern") else 9.5 + boss["tier"] * 0.8) * sc
                        offsets = (-0.14, 0.0, 0.14) if boss["kind"] in ("snow_owl", "wyvern") else (-0.08, 0.06)
                        for offset in offsets:
                            a = ang + offset
                            boss_projectiles.append({
                                "x": bx - 20 * sc, "y": by,
                                "vx": math.cos(a) * spd, "vy": math.sin(a) * spd,
                                "kind": boss["proj"], "grav": 0.0, "bounce": False,
                            })
                        boss["attacks_done"] += 1
                        boss["attack_cd"] = max(36, 56 - boss["tier"] * 5)
        else:
            if boss["state"] == "enter":
                boss["x"] -= 0.008
                if boss["x"] <= 0.78:
                    boss["x"] = 0.78
                    boss["state"] = "idle"
                    boss["attack_cd"] = 45
            elif boss["state"] == "stomp":
                boss["state_timer"] -= 1
                if boss["state_timer"] <= 0:
                    trigger_shake(8, 5.0)
                    boss_projectiles.append({
                        "x": boss["x"] * W - 55 * sc, "y": ground_y - 14 * sc,
                        "vx": -(10.8 + boss["tier"] * 0.8) * sc, "vy": 0.0,
                        "kind": "shockwave", "grav": 0.0, "bounce": False,
                    })
                    for _ in range(8):
                        dust_particles.append({"x": boss["x"] * W - 20 * sc, "y": ground_y, "r": random.uniform(6, 12) * sc, "life": 15})
                    boss["state"] = "idle"
                    boss["attack_cd"] = max(36, 52 - boss["tier"] * 4)
            elif boss["state"] == "burst":
                boss["burst_cd"] -= 1
                if boss["burst_cd"] <= 0 and boss["burst_left"] > 0:
                    bx = boss["x"] * W - 64 * sc
                    by = ground_y - 16 * sc
                    spd = (10.8 + boss["tier"] * 0.8) * sc
                    boss_projectiles.append({
                        "x": bx, "y": by,
                        "vx": -spd, "vy": 0.0,
                        "kind": "rock_shot", "grav": 0.0, "bounce": False,
                    })
                    boss["burst_left"] -= 1
                    boss["burst_cd"] = 11
                    if boss["burst_left"] <= 0:
                        boss["state"] = "idle"
                        boss["attack_cd"] = max(34, 48 - boss["tier"] * 4)
            elif boss["state"] == "idle":
                boss["attack_cd"] -= 1
                if boss["attack_cd"] <= 0:
                    if boss["attacks_done"] >= 2:
                        boss["state"] = "warn"
                        boss["state_timer"] = 26
                        boss["attacks_done"] = 0
                        boss["charge_hit"] = False
                    elif boss["kind"] == "hippo" and boss["attacks_done"] == 1:
                        boss["state"] = "stomp"
                        boss["state_timer"] = 22
                        boss["attacks_done"] += 1
                    elif boss["kind"] == "rhino" and boss["attacks_done"] == 1:
                        bx = boss["x"] * W - 68 * sc
                        by = ground_y - 24 * sc
                        floating_texts.append({"x": bx, "y": by - 36 * sc, "text": "РОГ!", "color": "#FFD166", "life": 22})
                        for svx, svy in [(-7.5, -10.5), (-9.8, -8.5), (-12.2, -6.5)]:
                            boss_projectiles.append({
                                "x": bx, "y": by,
                                "vx": (svx - boss["tier"] * 0.4) * sc,
                                "vy": svy * sc,
                                "kind": "horn_rock", "grav": 0.42 * sc, "bounce": False,
                            })
                        boss["attacks_done"] += 1
                        boss["attack_cd"] = max(40, 56 - boss["tier"] * 4)
                    elif boss["kind"] == "polar_bear" and boss["attacks_done"] == 1:
                        bx = boss["x"] * W - 64 * sc
                        by = ground_y - 24 * sc
                        floating_texts.append({"x": bx, "y": by - 40 * sc, "text": "БУРАН!", "color": "#4CC9F0", "life": 22})
                        spd = (10.2 + boss["tier"] * 0.7) * sc
                        for vy_off in (0.0, -2.5 * sc, -4.8 * sc):
                            boss_projectiles.append({
                                "x": bx, "y": by,
                                "vx": -spd, "vy": vy_off,
                                "kind": "ice_shard", "grav": 0.0, "bounce": False,
                            })
                        boss["attacks_done"] += 1
                        boss["attack_cd"] = max(38, 54 - boss["tier"] * 4)
                    elif boss["kind"] == "leopard":
                        boss["state"] = "burst"
                        boss["burst_left"] = 2
                        boss["burst_cd"] = 0
                        boss["attacks_done"] += 1
                    elif boss["kind"] == "yeti":
                        bx = boss["x"] * W - 62 * sc
                        by = ground_y - 24 * sc
                        boss_projectiles.append({
                            "x": bx, "y": by,
                            "vx": -(8.4 + boss["tier"] * 0.6) * sc,
                            "vy": -9.5 * sc,
                            "kind": "snowball", "grav": 0.52 * sc, "bounce": True,
                        })
                        boss["attacks_done"] += 1
                        boss["attack_cd"] = max(38, 54 - boss["tier"] * 4)
                    else:
                        bx = boss["x"] * W - 64 * sc
                        by = ground_y - 16 * sc
                        spd = (9.0 + boss["tier"] * 0.8) * sc
                        boss_projectiles.append({
                            "x": bx, "y": by,
                            "vx": -spd, "vy": 0.0,
                            "kind": boss["proj"], "grav": 0.0, "bounce": False,
                        })
                        boss["attacks_done"] += 1
                        boss["attack_cd"] = max(35, 52 - boss["tier"] * 4)
            elif boss["state"] == "warn":
                boss["state_timer"] -= 1
                if boss["state_timer"] <= 0:
                    boss["state"] = "charge"
                    if boss["kind"] == "rhino":
                        trigger_shake(6, 4.0)
            elif boss["state"] == "charge":
                charge_spd = 0.028 if boss["kind"] == "leopard" else (0.027 if boss["kind"] == "rhino" else (0.025 if boss["kind"] == "polar_bear" else 0.022))
                boss["x"] -= charge_spd
                if random.random() < 0.6:
                    dust_particles.append({"x": boss["x"] * W + 30 * sc, "y": ground_y, "r": random.uniform(5, 11) * sc, "life": 12})
                hx = boss["x"] * W
                if not boss["charge_hit"]:
                    for idx, p in enumerate(active_players):
                        if p["hp"] <= 0:
                            continue
                        ex, egy = get_elephant_slot(idx, n_pl, W, H, sc)
                        if abs(hx - (ex + 15 * esc)) < 68 * sc and p["jump_y"] < 42:
                            boss["charge_hit"] = True
                            dmg = max(10, 28 - p["armor_lvl"] * 5)
                            _damage_player(p, dmg, ex, egy - 135 * esc, sc, esc, 28)
                            break
                if boss["x"] <= 0.14:
                    boss["state"] = "retreat"
            elif boss["state"] == "retreat":
                boss["x"] += 0.015
                if boss["x"] >= 0.78:
                    boss["x"] = 0.78
                    boss["state"] = "idle"
                    boss["attack_cd"] = 45

    # Снаряды босса
    for bp in boss_projectiles[:]:
        bp["x"] += bp["vx"]
        bp["y"] += bp["vy"]
        bp["vy"] += bp.get("grav", 0.0)

        if bp.get("bounce") and bp["y"] >= ground_y - 14 * sc and bp["vy"] > 0:
            bp["y"] = ground_y - 14 * sc
            bp["vy"] = -9.2 * sc
            dust_particles.append({"x": bp["x"], "y": ground_y, "r": 6 * sc, "life": 10})

        if bp["kind"] == "sky_rock" and bp["y"] >= ground_y - 14 * sc:
            ix = bp["x"]
            boss_projectiles.remove(bp)
            for _ in range(6):
                dust_particles.append({"x": ix, "y": ground_y, "r": random.uniform(5, 10) * sc, "life": 14})
            boss_projectiles.append({"x": ix - 10 * sc, "y": ground_y - 14 * sc, "vx": -9.5 * sc, "vy": 0.0, "kind": "rock_shot", "grav": 0.0, "bounce": False})
            boss_projectiles.append({"x": ix + 24 * sc, "y": ground_y - 14 * sc, "vx": -7.5 * sc, "vy": 0.0, "kind": "rock_shot", "grav": 0.0, "bounce": False})
            continue

        if bp["x"] < -40 or bp["x"] > W + 40 or bp["y"] < -60 or bp["y"] > H + 40:
            boss_projectiles.remove(bp)
            continue
        is_ground_proj = bp["kind"] in ("boulder", "snowball", "rock_shot", "shockwave", "horn_rock", "ice_shard")
        for idx, p in enumerate(active_players):
            if p["hp"] <= 0:
                continue
            ex, egy = get_elephant_slot(idx, n_pl, W, H, sc)
            e_hit_y = (egy - 80 * esc) - p["jump_y"] * sc
            hit_ele = (
                abs(bp["x"] - (ex + 10 * esc)) < 48 * esc
                and abs(bp["y"] - e_hit_y) < (34 * esc if is_ground_proj else 42 * esc)
            )
            if hit_ele:
                boss_projectiles.remove(bp)
                dmg = max(8, 20 - p["armor_lvl"] * 4)
                _damage_player(p, dmg, ex, e_hit_y - 45 * sc, sc, esc, 25)
                break

    # Снаряды игрока
    p_by_id = {p["id"]: p for p in active_players}
    for pr in projectiles[:]:
        owner_p = p_by_id.get(pr.get("owner", 0), active_players[0])
        pr["age"] = pr.get("age", 0) + 1
        if pr["kind"] == "boomerang":
            pr["spin"] = pr.get("spin", 0.0) + 0.45
            if not pr.get("ret") and pr["age"] >= 26:
                pr["ret"] = True
                pr["hit_boss"] = False
            if pr.get("ret"):
                dx = owner_p["gun_x"] - pr["x"]
                dy = owner_p["gun_y"] - pr["y"]
                d = math.hypot(dx, dy)
                if d < 26 * sc or pr["age"] > 80:
                    projectiles.remove(pr)
                    continue
                spd_b = 17.5 * sc
                pr["vx"] = (dx / d) * spd_b
                pr["vy"] = (dy / d) * spd_b
        elif pr["kind"] == "rocket" and random.random() < 0.7:
            dust_particles.append({"x": pr["x"], "y": pr["y"], "r": 4 * sc, "life": 9})

        pr["x"] += pr["vx"]
        pr["y"] += pr["vy"]
        pr["vy"] += pr["grav"]

        if pr["kind"] == "rocket" and pr["y"] >= ground_y:
            _explode_area(pr["x"], ground_y, pr["dmg"], owner_p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc, crit=pr.get("crit", False))
            if pr in projectiles:
                projectiles.remove(pr)
            continue

        if pr["x"] < -60 or pr["x"] > W + 60 or pr["y"] < -60 or pr["y"] > H + 60:
            projectiles.remove(pr)
            continue

        hit = False
        for b in birds:
            bx, by = b["x"] * W, b["y"] * horizon_y
            if math.hypot(pr["x"] - bx, pr["y"] - by) < 24 * b["s"] * sc:
                if pr["kind"] == "rocket":
                    _explode_area(pr["x"], pr["y"], pr["dmg"], owner_p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc, crit=pr.get("crit", False))
                    hit = True
                    break
                _kill_bird_hit(b, owner_p, bx, by, sc, is_duel)
                if not pr["pierce"]:
                    hit = True
                    break

        if not hit and is_duel:
            for idx_t, tgt in enumerate(active_players):
                if tgt["hp"] <= 0 or tgt.get("team", 0) == pr.get("team", 0):
                    continue
                tex, tegy = get_elephant_slot(idx_t, n_pl, W, H, sc, p=tgt)
                t_esc = sc * get_player_lvl(tgt)["scale"]
                t_cy = (tegy - 80 * t_esc) - tgt["jump_y"] * sc
                if abs(pr["x"] - tex) < 50 * t_esc and abs(pr["y"] - t_cy) < 52 * t_esc:
                    if pr["kind"] == "rocket":
                        _explode_area(pr["x"], pr["y"], pr["dmg"], owner_p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc, crit=pr.get("crit", False))
                    else:
                        is_crit = pr.get("crit", False)
                        dmg_pvp = pr["dmg"] * (10 if is_crit else 5)
                        if is_crit:
                            floating_texts.append({"x": tex, "y": t_cy - 70 * t_esc, "text": "КРИТ!", "color": "#FFD700", "life": 18})
                        _damage_player(tgt, dmg_pvp, tex, t_cy - 50 * t_esc, sc, t_esc, 12)
                    hit = True
                    break

        if not hit:
            for st in shield_targets[:]:
                sx = st["x"] * W
                sy = st["y"] * horizon_y + math.sin(t * 1.4 + st["p"]) * 8 * sc
                if math.hypot(pr["x"] - sx, pr["y"] - sy) < 26 * sc:
                    tkind = st.get("kind", "shield")
                    shield_targets.remove(st)
                    if tkind == "med":
                        heal = min(25, owner_p["max_hp"] - owner_p["hp"])
                        owner_p["hp"] += heal
                        msg_t, msg_c = f"+{heal} HP!" if heal > 0 else "ПОЛНОЕ HP!", "#7AE582"
                        play_sfx("coin")
                    elif tkind == "x2":
                        owner_p["x2_timer"] = 10.0
                        msg_t, msg_c = "x2 МОНЕТЫ 10с!", "#FFD166"
                        play_sfx("coin")
                    elif tkind == "bomb":
                        msg_t, msg_c = "БАБАХ!", "#FF6B35"
                        trigger_shake(12, 8.0)
                        play_sfx("boom")
                        explosions.append({"x": sx, "y": sy, "r": 20 * sc, "max_r": 160 * sc, "color": "#FF6B35", "life": 16})
                        for b in birds:
                            _kill_bird_hit(b, owner_p, b["x"] * W, b["y"] * horizon_y, sc, is_duel)
                        if boss is not None:
                            boss["hp"] -= 4
                            boss["hit_flash"] = 6
                            bx_b = boss["x"] * W
                            by_b = boss["y"] * horizon_y if boss["mode"] == "air" else ground_y - 34 * sc
                            kill_boss_if_dead(bx_b, by_b)
                    else:
                        owner_p["shield_timer"] = 5.0
                        msg_t, msg_c = "ЩИТ 5с!", "#4CC9F0"
                        play_sfx("coin")
                    floating_texts.append({"x": sx, "y": sy - 12 * sc, "text": msg_t, "color": msg_c, "life": 28})
                    for _ in range(10):
                        ang = random.uniform(0, 6.28)
                        spd = random.uniform(2, 5) * sc
                        feathers.append({"x": sx, "y": sy, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - sc, "color": msg_c, "life": 18})
                    if pr["kind"] == "rocket" or not pr["pierce"]:
                        hit = True
                    break

        if not hit and boss is not None and not pr["hit_boss"]:
            if boss["mode"] == "air":
                bbx, bby = boss["x"] * W, boss["y"] * horizon_y
                brad = 46 * sc
            else:
                bbx, bby = boss["x"] * W - 15 * sc, ground_y - 34 * sc
                brad = 58 * sc

            if math.hypot(pr["x"] - bbx, pr["y"] - bby) < brad:
                if pr["kind"] == "rocket":
                    _explode_area(pr["x"], pr["y"], pr["dmg"], owner_p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc, crit=pr.get("crit", False))
                    hit = True
                else:
                    is_crit = pr.get("crit", False)
                    hdmg = pr["dmg"] * (2 if is_crit else 1)
                    boss["hp"] -= hdmg
                    boss["hit_flash"] = 4
                    pr["hit_boss"] = True
                    floating_texts.append({"x": pr["x"], "y": pr["y"] - 12 * sc, "text": f"КРИТ! -{hdmg}" if is_crit else f"-{hdmg}", "color": "#FFD700" if is_crit else "#FFD166", "life": 16})
                    for _ in range(4):
                        ang = random.uniform(0, 6.28)
                        spd = random.uniform(1.5, 4.0) * sc
                        feathers.append({
                            "x": pr["x"], "y": pr["y"],
                            "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - sc,
                            "color": boss["fx_col"],
                            "life": 15,
                        })
                    if not pr["pierce"]:
                        hit = True
                    kill_boss_if_dead(bbx, bby)

        if hit and pr in projectiles:
            projectiles.remove(pr)

    for p in dust_particles[:]:
        p["x"] -= 3.8 * sc
        p["y"] -= 0.7 * sc
        p["r"] += 0.45 * sc
        p["life"] -= 1
        if p["life"] <= 0:
            dust_particles.remove(p)

    for f in feathers[:]:
        f["x"] += f["vx"]
        f["y"] += f["vy"]
        f["vy"] += 0.35 * sc
        f["life"] -= 1
        if f["life"] <= 0:
            feathers.remove(f)

    for ft in floating_texts[:]:
        ft["y"] -= 1.5 * sc
        ft["life"] -= 1
        if ft["life"] <= 0:
            floating_texts.remove(ft)

    if net_mode == "host":
        lan_broadcast_state(W, H, sc)


def render_frame(surf):
    global _cam_dx, _cam_dy
    W, H = surf["w"], surf["h"]
    if W < 50 or H < 50:
        return

    cx, cy = W / 2, H / 2
    sc = min(W / 360, H / 460)
    if shake_timer > 0 and not menu_open:
        _cam_dx = random.uniform(-shake_mag, shake_mag) * sc
        _cam_dy = random.uniform(-shake_mag, shake_mag) * sc
    else:
        _cam_dx, _cam_dy = 0.0, 0.0

    lvl = LEVELS[cur_level]
    horizon_y = cy + 25 * sc
    ele_x = min(cx - 12 * sc, W * 0.28) if W > H else cx - 12 * sc
    ground_y = cy + 80 * sc

    draw_sky(surf, W, horizon_y)

    sun_r = 44 * sc
    night, _ = _get_day_blend()
    if night > 0.45:
        draw_oval(surf, W * 0.78 - sun_r * 0.9, horizon_y - 68 * sc - sun_r * 0.9, W * 0.78 + sun_r * 0.9, horizon_y - 68 * sc + sun_r * 0.9, fill="#FFF8E7", outline="#90E0EF", width=1.6)
        draw_oval(surf, W * 0.78 - sun_r * 0.45, horizon_y - 74 * sc - sun_r * 0.6, W * 0.78 + sun_r * 1.0, horizon_y - 62 * sc + sun_r * 0.75, fill="#1B263B")
    else:
        draw_oval(surf, W * 0.78 - sun_r * 1.3, horizon_y - 36 * sc - sun_r * 1.3, W * 0.78 + sun_r * 1.3, horizon_y - 36 * sc + sun_r * 1.3, fill=lvl["sun_halo"])
        draw_oval(surf, W * 0.78 - sun_r, horizon_y - 36 * sc - sun_r, W * 0.78 + sun_r, horizon_y - 36 * sc + sun_r, fill=lvl["sun_core"])

    for c in clouds:
        draw_cloud(surf, c["x"] * W, c["y"] * horizon_y * 1.2, c["s"], sc)

    draw_background_hills(surf, W, horizon_y, sc)

    for ac in acacias:
        draw_tree(surf, ac["x"] * W, horizon_y + 4 * sc, ac["s"], sc)

    draw_rect(surf, 0, horizon_y, W, H - horizon_y + 2, fill=lvl["ground1"])
    hy2 = horizon_y + (H - horizon_y) * 0.45
    draw_rect(surf, 0, hy2, W, H - hy2 + 2, fill=lvl["ground2"])

    ground_h = max(1, H - horizon_y)
    for g in grass_tufts:
        gx, gy, gs = g["x"] * W, horizon_y + g["y"] * ground_h, g["s"] * sc
        lw = max(1.0, 2.0 * gs)
        col = g["color"]
        draw_line_seg(surf, gx, gy, gx - 5 * gs, gy - 11 * gs, lw, col)
        draw_line_seg(surf, gx, gy, gx, gy - 14 * gs, lw, col)
        draw_line_seg(surf, gx, gy, gx + 6 * gs, gy - 10 * gs, lw, col)

    for p in dust_particles:
        r = p["r"]
        draw_oval(surf, p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r, fill=lvl["dust_color"])

    for obs in obstacles:
        draw_obstacle(surf, obs["x"] * W, ground_y, obs, sc)

    with net_lock:
        draw_list = list(players)
    n_pl = len(draw_list)
    slots = []
    for idx, pl in enumerate(draw_list):
        ex, egy = get_elephant_slot(idx, n_pl, W, H, sc, p=pl)
        d_f = -1 if (room_mode == "duel" and net_mode != "solo" and not menu_open and pl.get("team", 0) == 1) else 1
        slots.append((egy, pl, ex, d_f))
    slots.sort(key=lambda item: item[0])
    for egy, pl, ex, d_f in slots:
        draw_elephant(surf, ex, egy, t, sc, pl, show_label=(n_pl > 1), facing=d_f)

    for b in birds:
        draw_bird(surf, b["x"] * W, b["y"] * horizon_y, b, sc)

    for st in shield_targets:
        draw_shield_target(surf, st["x"] * W, st["y"] * horizon_y + math.sin(t * 1.4 + st["p"]) * 8 * sc, sc, st.get("kind", "shield"))

    draw_boss(surf, W, horizon_y, ground_y, sc)
    draw_boss_projectiles(surf, sc)

    if cur_level == "winter":
        for sf in snowflakes:
            sx, sy, sr = sf["x"] * W, sf["y"] * H, sf["r"] * sc
            draw_oval(surf, sx - sr, sy - sr, sx + sr, sy + sr, fill="#FFFFFF")

    for ex in explosions:
        r = ex["r"]
        draw_oval(surf, ex["x"] - r, ex["y"] - r, ex["x"] + r, ex["y"] + r, outline=ex["color"], width=max(2.5, 4 * sc))
        draw_oval(surf, ex["x"] - r * 0.45, ex["y"] - r * 0.45, ex["x"] + r * 0.45, ex["y"] + r * 0.45, outline="#FFF3B0", width=max(1.5, 2 * sc))

    for pr in projectiles:
        ang = math.atan2(pr["vy"], pr["vx"])
        ca, sa = math.cos(ang), math.sin(ang)
        if pr["kind"] == "spear":
            x1, y1 = pr["x"] - ca * 26 * sc, pr["y"] - sa * 26 * sc
            x2, y2 = pr["x"] + ca * 10 * sc, pr["y"] + sa * 10 * sc
            tx, ty = pr["x"] + ca * 20 * sc, pr["y"] + sa * 20 * sc
            px, py = -sa * 4 * sc, ca * 4 * sc
            draw_smooth_line(surf, [(x1, y1), (x2, y2)], max(2, 3.5 * sc), "#8D5524")
            draw_poly(surf, [(x2 + px, y2 + py), (tx, ty), (x2 - px, y2 - py)], fill="#CED4DA", outline="#343A40")
        elif pr["kind"] == "bow":
            x1, y1 = pr["x"] - ca * 20 * sc, pr["y"] - sa * 20 * sc
            x2, y2 = pr["x"] + ca * 10 * sc, pr["y"] + sa * 10 * sc
            tx, ty = pr["x"] + ca * 18 * sc, pr["y"] + sa * 18 * sc
            px, py = -sa * 3.5 * sc, ca * 3.5 * sc
            draw_smooth_line(surf, [(x1 + ca * 3 * sc, y1 + sa * 3 * sc), (x1 - ca * 4 * sc + px * 1.2, y1 - sa * 4 * sc + py * 1.2)], max(1.5, 2.2 * sc), "#E63946")
            draw_smooth_line(surf, [(x1 + ca * 3 * sc, y1 + sa * 3 * sc), (x1 - ca * 4 * sc - px * 1.2, y1 - sa * 4 * sc - py * 1.2)], max(1.5, 2.2 * sc), "#E63946")
            draw_smooth_line(surf, [(x1, y1), (x2, y2)], max(1.8, 2.6 * sc), "#D4A373")
            draw_poly(surf, [(x2 + px, y2 + py), (tx, ty), (x2 - px, y2 - py)], fill="#E2E8F0", outline="#343A40", width=max(1, 1.2 * sc))
        elif pr["kind"] == "boomerang":
            sp_a = pr.get("spin", 0.0)
            cs, ss = math.cos(sp_a), math.sin(sp_a)
            p1 = (pr["x"] + cs * 14 * sc, pr["y"] + ss * 14 * sc)
            p2 = (pr["x"] - ss * 7 * sc, pr["y"] + cs * 7 * sc)
            p3 = (pr["x"] - cs * 14 * sc, pr["y"] - ss * 14 * sc)
            draw_smooth_line(surf, [p1, p2, p3], max(3, 5 * sc), "#E9C46A")
            draw_oval(surf, pr["x"] - 3 * sc, pr["y"] - 3 * sc, pr["x"] + 3 * sc, pr["y"] + 3 * sc, fill="#D94E28")
        elif pr["kind"] == "rocket":
            x1, y1 = pr["x"] - ca * 14 * sc, pr["y"] - sa * 14 * sc
            x2, y2 = pr["x"] + ca * 10 * sc, pr["y"] + sa * 10 * sc
            tx, ty = pr["x"] + ca * 18 * sc, pr["y"] + sa * 18 * sc
            px, py = -sa * 5 * sc, ca * 5 * sc
            draw_oval(surf, x1 - 5 * sc, y1 - 5 * sc, x1 + 5 * sc, y1 + 5 * sc, fill="#FF9F1C")
            draw_smooth_line(surf, [(x1, y1), (x2, y2)], max(4, 7 * sc), "#495057")
            draw_poly(surf, [(x2 + px, y2 + py), (tx, ty), (x2 - px, y2 - py)], fill="#E63946", outline="#FFD166")
        else:
            r = 3.5 * sc
            draw_smooth_line(surf, [(pr["x"] - pr["vx"] * 0.5, pr["y"] - pr["vy"] * 0.5), (pr["x"], pr["y"])], max(2, 3 * sc), "#FFF3B0")
            draw_oval(surf, pr["x"] - r, pr["y"] - r, pr["x"] + r, pr["y"] + r, fill="#222222", outline="#FFD166")

    for f in feathers:
        r = 4 * sc
        draw_oval(surf, f["x"] - r, f["y"] - r * 0.6, f["x"] + r, f["y"] + r * 0.6, fill=f["color"])

    for ft in floating_texts:
        draw_text(surf, ft["x"], ft["y"], ft["text"], max(12, int(14 * sc)), ft["color"])

    _cam_dx, _cam_dy = 0.0, 0.0
    draw_hud(surf, W, H, sc)


_RU_KEY_MAP = {
    "ц": "w", "а": "f", "к": "r", "й": "q",
    "у": "e", "и": "b", "ь": "m", "з": "p",
}
_SPECIAL_KEYS = {
    8: "backspace",
    9: "tab",
    13: "enter",
    27: "escape",
    32: "spacebar",
    46: ".",
    266: ".",
    271: "enter",
    273: "up",
    257: "1",
    258: "2",
    259: "3",
    260: "4",
    256: "0",
    261: "5",
    262: "6",
    263: "7",
    264: "8",
    265: "9",
}


class GameWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Window.bind(on_key_down=self._on_key_down)
        if not IS_ANDROID:
            Window.bind(mouse_pos=self._on_mouse_pos)

    def _on_mouse_pos(self, window, pos):
        if self.height > 1:
            handle_pointer_move(pos[0], self.height - pos[1])

    def _on_key_down(self, window, key, scancode, codepoint, modifier):
        kname = _SPECIAL_KEYS.get(key, "")
        if not kname and 48 <= key <= 122:
            kname = chr(key).lower()
        if codepoint and codepoint.lower() in _RU_KEY_MAP:
            kname = _RU_KEY_MAP[codepoint.lower()]
        return handle_key_down(kname)

    def on_touch_down(self, touch):
        btn = getattr(touch, "button", None)
        if btn == "right":
            button = 3
        elif btn in (None, "left"):
            button = 1
        else:
            return False
        handle_pointer_down(touch.x, self.height - touch.y, button)
        return True

    def on_touch_move(self, touch):
        btn = getattr(touch, "button", None)
        if btn in (None, "left"):
            handle_pointer_move(touch.x, self.height - touch.y)
        return True

    def update(self, _dt):
        global win_w, win_h
        w = max(50.0, float(self.width))
        h = max(50.0, float(self.height))
        win_w, win_h = int(w), int(h)
        step_game(w, h)
        self.canvas.clear()
        with self.canvas:
            render_frame({"w": w, "h": h})


class ElephantSavannaApp(App):
    title = "Слон в саванне 2D — Оружие и Магазин"

    def build(self):
        global last_tick
        last_tick = time.monotonic()
        gw = GameWidget()
        Clock.schedule_interval(gw.update, 1.0 / 33.0)
        return gw

    def on_pause(self):
        return True

    def on_resume(self):
        global last_tick
        last_tick = time.monotonic()

    def on_stop(self):
        lan_stop()


def main():
    ElephantSavannaApp().run()


if __name__ == "__main__":
    main()
