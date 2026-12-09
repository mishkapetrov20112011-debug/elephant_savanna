import math
import os
import random
import time

IS_ANDROID = "ANDROID_ARGUMENT" in os.environ

from kivy.config import Config
if not IS_ANDROID:
    Config.set("graphics", "width", "1024")
    Config.set("graphics", "height", "640")
    Config.set("input", "mouse", "mouse,multitouch_on_demand")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Quad, Rectangle, RoundedRectangle, Triangle
from kivy.uix.widget import Widget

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
    ],
    "winter": [
        {"kind": "snow_owl", "mode": "air", "name": "ЛЕДЯНАЯ СОВА", "short": "Сова", "hp": 20, "hp_step": 8, "reward": 18, "proj": "icicle", "fx_col": "#90E0EF"},
        {"kind": "yeti", "mode": "ground", "name": "СНЕЖНЫЙ ЙЕТИ", "short": "Йети", "hp": 26, "hp_step": 10, "reward": 28, "proj": "snowball", "fx_col": "#DCEBF7"},
    ],
    "mountains": [
        {"kind": "condor", "mode": "air", "name": "ГИГАНТСКИЙ КОНДОР", "short": "Кондор", "hp": 19, "hp_step": 8, "reward": 16, "proj": "stone_feather", "fx_col": "#ADB5BD"},
        {"kind": "leopard", "mode": "ground", "name": "СНЕЖНЫЙ БАРС", "short": "Барс", "hp": 23, "hp_step": 10, "reward": 25, "proj": "rock_shot", "fx_col": "#E5E5E5"},
    ],
}

# === СОСТОЯНИЕ ИГРЫ ===
win_w, win_h = 1024, 640

cur_level = "savanna"
menu_open = True
cur_w = 0
score = 0
coins = 0
hp = 100
max_hp = 100
invuln_timer = 0
game_over = False
paused = False
shop_open = False

reloading = False
reload_progress = 0.0

jump_y = 0.0
jump_vy = 0.0
jump_power = 15.5
jumps_left = 2
armor_lvl = 0

ability_active = 0.0
ability_cd_left = 0.0
shield_timer = 0.0
shield_spawn_cd = 240

ele_upg = {
    "hp": {"lvl": 0, "max": 4, "cost": 5},
    "jump": {"lvl": 0, "max": 3, "cost": 6},
    "armor": {"lvl": 0, "max": 3, "cost": 10},
}

aim_angle = -0.35
mouse_x, mouse_y = 500.0, 260.0
recoil = 0.0
flash_timer = 0
gun_x, gun_y = 200.0, 200.0
current_sc = 1.0
t = 0.0
last_tick = time.monotonic()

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
shop_boxes = {}
menu_boxes = {}

# Фон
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


def make_shield_target():
    return {
        "x": 1.12,
        "y": random.uniform(0.24, 0.56),
        "v": 0.0046,
        "p": random.uniform(0.0, 6.28),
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


def is_protected():
    return invuln_timer > 0 or shield_timer > 0.0 or ability_active > 0.0


def spawn_boss():
    global boss, boss_index, kills_since_boss, boss_banner, boss_banner_timer
    bdef = LEVEL_BOSSES[cur_level][boss_index % 2]
    tier = boss_index // 2 + 1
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
    boss_banner = f"БОСС: {boss['name']}!"
    boss_banner_timer = 75


def reset_game():
    global cur_w, score, coins, hp, max_hp, invuln_timer, game_over, paused, shop_open
    global reloading, reload_progress, jump_y, jump_vy, jump_power, jumps_left, armor_lvl, obstacle_cd
    global recoil, flash_timer, t
    global kills_since_boss, boss_index, boss, boss_banner, boss_banner_timer
    global ability_active, ability_cd_left, shield_timer, shield_spawn_cd

    lvl = LEVELS[cur_level]
    cur_w = 0
    score = 0
    coins = 0
    max_hp = lvl["base_hp"]
    hp = lvl["base_hp"]
    invuln_timer = 0
    game_over = False
    paused = False
    shop_open = False
    reloading = False
    reload_progress = 0.0

    jump_y = 0.0
    jump_vy = 0.0
    jump_power = 15.5
    jumps_left = lvl["max_jumps"]
    armor_lvl = 0
    obstacle_cd = 60
    recoil = 0.0
    flash_timer = 0
    t = 0.0

    ability_active = 0.0
    ability_cd_left = 0.0
    shield_timer = 0.0
    shield_spawn_cd = 240

    kills_since_boss = 0
    boss_index = 0
    boss = None
    boss_banner = ""
    boss_banner_timer = 0

    for i, w in enumerate(WEAPONS):
        w["unlocked"] = (i == 0)
        w["ammo"] = w["max_ammo"]
        w["cd_left"] = 0.0

    for k, base_cost in [("hp", 5), ("jump", 6), ("armor", 10)]:
        ele_upg[k]["lvl"] = 0
        ele_upg[k]["cost"] = base_cost

    birds[:] = [make_bird(random.uniform(0.2, 1.1)) for _ in range(5)]
    obstacles[:] = [make_obstacle(1.3)]
    for g in grass_tufts:
        g["color"] = random.choice(lvl["tuft_colors"])
    projectiles.clear()
    boss_projectiles.clear()
    shield_targets.clear()
    feathers.clear()
    dust_particles.clear()
    floating_texts.clear()


def select_level(level_id):
    global cur_level, menu_open
    if level_id in LEVELS:
        cur_level = level_id
        menu_open = False
        reset_game()


def in_box(x, y, box):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def start_reload():
    global reloading, reload_progress
    w = WEAPONS[cur_w]
    if not reloading and w["ammo"] < w["max_ammo"]:
        reloading = True
        reload_progress = 0.0


def cycle_weapon():
    global cur_w, reloading, reload_progress
    unlocked = [i for i, w in enumerate(WEAPONS) if w["unlocked"]]
    if len(unlocked) <= 1:
        return
    idx = unlocked.index(cur_w)
    cur_w = unlocked[(idx + 1) % len(unlocked)]
    reloading = False
    reload_progress = 0.0


def select_weapon(index):
    global cur_w, reloading, reload_progress
    if 0 <= index < len(WEAPONS) and WEAPONS[index]["unlocked"] and cur_w != index:
        cur_w = index
        reloading = False
        reload_progress = 0.0


def kill_boss_if_dead(bx, by):
    global boss, score, coins
    if boss is None or boss["hp"] > 0:
        return
    reward = boss["reward"] * boss["tier"]
    score += reward
    coins += reward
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


def do_jump():
    global jump_vy, jumps_left
    if not menu_open and not paused and not shop_open and not game_over and jumps_left > 0:
        is_air_jump = (jump_y > 0.0)
        jump_vy = jump_power * (0.92 if is_air_jump else 1.0)
        jumps_left -= 1
        if is_air_jump:
            cx = win_w / 2
            ele_x = min(cx - 12 * current_sc, win_w * 0.28) if win_w > win_h else cx - 12 * current_sc
            ground_y = win_h / 2 + 80 * current_sc
            esc = current_sc * LEVELS[cur_level]["scale"]
            mount_y = ground_y - 80 * esc - jump_y * current_sc
            for ox in (-16, 0, 16):
                dust_particles.append({"x": ele_x + ox * esc, "y": mount_y + 70 * esc, "r": 6 * current_sc, "life": 12})


def use_ability():
    global ability_active, ability_cd_left, boss
    if menu_open or paused or shop_open or game_over or ability_cd_left > 0.0:
        return

    lvl = LEVELS[cur_level]
    ability_cd_left = lvl["ability_cd"]
    ability_active = lvl["ability_dur"]

    cx = win_w / 2
    ele_x = min(cx - 12 * current_sc, win_w * 0.28) if win_w > win_h else cx - 12 * current_sc
    ground_y = win_h / 2 + 80 * current_sc
    horizon_y = win_h / 2 + 25 * current_sc
    esc = current_sc * lvl["scale"]
    mount_cy = ground_y - 80 * esc

    if cur_level == "mountains":
        floating_texts.append({"x": ele_x, "y": mount_cy - 65 * esc, "text": "СПРЯТАЛСЯ 5с!", "color": "#FFD166", "life": 28})
    elif cur_level == "winter":
        boss_projectiles.clear()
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
            by = boss["y"] * horizon_y if boss["mode"] == "air" else ground_y - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-5", "color": "#90E0EF", "life": 20})
            kill_boss_if_dead(bx, by)
    else:
        boss_projectiles.clear()
        for obs in obstacles:
            obs["broken"] = True
        for _ in range(14):
            ang = random.uniform(0, 6.28)
            spd = random.uniform(2.0, 6.0) * current_sc
            feathers.append({"x": ele_x, "y": mount_cy, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "color": "#F4A261", "life": 16})
        floating_texts.append({"x": ele_x, "y": mount_cy - 65 * esc, "text": "ВИХРЬ САВАННЫ!", "color": "#F4A261", "life": 28})


def shoot_at(tx, ty):
    global aim_angle, recoil, flash_timer

    w = WEAPONS[cur_w]
    if reloading or w["cd_left"] > 0.0:
        return
    if w["ammo"] <= 0:
        start_reload()
        return

    dx = tx - gun_x
    dy = ty - gun_y
    dist = math.hypot(dx, dy)
    if dist < 1:
        return

    aim_angle = math.atan2(dy, dx)
    spd = w["speed"] * current_sc
    muzzle = 30 * current_sc
    bx = gun_x + math.cos(aim_angle) * muzzle
    by = gun_y + math.sin(aim_angle) * muzzle

    for _ in range(w["pellets"]):
        sp = random.uniform(-w["spread"], w["spread"]) if w["pellets"] > 1 else 0.0
        ang = aim_angle + sp
        projectiles.append({
            "x": bx, "y": by,
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd,
            "kind": w["id"],
            "grav": w["gravity"] * current_sc,
            "pierce": w["pierce"],
            "dmg": w["dmg"],
            "hit_boss": False,
        })

    w["ammo"] -= 1
    w["cd_left"] = w["cooldown"]
    recoil = 7.0
    if w["id"] in ("rifle", "shotgun"):
        flash_timer = 3

    if w["ammo"] == 0:
        start_reload()


def handle_shop_click(key):
    global coins, cur_w, reloading, reload_progress, max_hp, hp, jump_power, armor_lvl

    if key.startswith("w_"):
        w_idx = int(key.split("_")[1])
        w = WEAPONS[w_idx]
        if w["unlocked"]:
            cur_w = w_idx
            reloading = False
            reload_progress = 0.0
        elif coins >= w["cost"]:
            coins -= w["cost"]
            w["unlocked"] = True
            w["ammo"] = w["max_ammo"]
            cur_w = w_idx
            reloading = False
            reload_progress = 0.0
        return

    it = ele_upg[key]
    if it["lvl"] >= it["max"] or coins < it["cost"]:
        return
    coins -= it["cost"]
    it["lvl"] += 1
    it["cost"] = int(it["cost"] * 1.6) + 2
    if key == "hp":
        max_hp += 25
        hp = min(max_hp, hp + 40)
    elif key == "jump":
        jump_power += 2.2
    elif key == "armor":
        armor_lvl += 1


def handle_pointer_move(px, py):
    global mouse_x, mouse_y, aim_angle
    mouse_x, mouse_y = px, py
    if not menu_open and not paused and not shop_open and not game_over:
        dx = mouse_x - gun_x
        dy = mouse_y - gun_y
        if math.hypot(dx, dy) >= 4:
            aim_angle = math.atan2(dy, dx)


def handle_pointer_down(px, py, button=1):
    global paused, shop_open, menu_open, game_over, mouse_x, mouse_y
    mouse_x, mouse_y = px, py

    if button == 3:
        use_ability()
        return

    if button != 1:
        return

    if menu_open:
        for lvl_id, box in menu_boxes.items():
            if in_box(px, py, box):
                select_level(lvl_id)
                return
        return

    if game_over:
        if in_box(px, py, restart_btn_box):
            reset_game()
        elif in_box(px, py, go_menu_btn_box):
            game_over = False
            menu_open = True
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

    if in_box(px, py, menu_btn_box):
        paused = False
        shop_open = False
        menu_open = True
        return

    if in_box(px, py, shop_btn_box):
        shop_open = True
        return

    if in_box(px, py, pause_btn_box):
        paused = not paused
        return

    if paused:
        if in_box(px, py, pause_menu_btn_box):
            paused = False
            menu_open = True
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
    global paused, shop_open, menu_open, game_over

    if menu_open:
        if key == "1":
            select_level(LEVEL_ORDER[0])
            return True
        elif key == "2":
            select_level(LEVEL_ORDER[1])
            return True
        elif key == "3":
            select_level(LEVEL_ORDER[2])
            return True
        return False

    if game_over:
        if key in ("enter", "numpadenter", "spacebar"):
            reset_game()
            return True
        elif key == "escape":
            game_over = False
            menu_open = True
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

    if shop_open or paused:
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
    rx = x if anchor == "w" else (x - tw / 2.0)
    ry = H - y - th / 2.0
    Color(*C(color))
    Rectangle(texture=tex, pos=(rx, ry), size=(tw, th))


def draw_rect(surf, x, y, w, h, fill=None, outline=None, width=1.5):
    if w <= 0 or h <= 0:
        return
    H = surf["h"]
    ky_bot = H - (y + h)
    if fill is not None:
        Color(*C(fill))
        Rectangle(pos=(x, ky_bot), size=(w, h))
    if outline is not None:
        Color(*C(outline))
        Line(rectangle=(x, ky_bot, w, h), width=max(0.8, width * 0.55))


def draw_line_seg(surf, x1, y1, x2, y2, width, color):
    H = surf["h"]
    Color(*C(color))
    Line(points=[x1, H - y1, x2, H - y2], width=max(0.8, width * 0.55), cap="round")


def draw_rounded_rect(surf, x1, y1, x2, y2, r, fill=None, outline=None, width=2):
    H = surf["h"]
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    rad = max(0.0, min(float(r), w / 2.0, h / 2.0))
    ky_bot = H - y2
    if fill is not None:
        Color(*C(fill))
        RoundedRectangle(pos=(x1, ky_bot), size=(w, h), radius=[rad])
    if outline is not None:
        Color(*C(outline))
        Line(rounded_rectangle=(x1, ky_bot, w, h, rad), width=max(0.8, width * 0.55))


def draw_oval(surf, x1, y1, x2, y2, fill=None, outline=None, width=1.5):
    H = surf["h"]
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    ky_bot = H - y2
    if fill is not None:
        Color(*C(fill))
        Ellipse(pos=(x1, ky_bot), size=(w, h))
    if outline is not None:
        Color(*C(outline))
        Line(ellipse=(x1, ky_bot, w, h), width=max(0.8, width * 0.55))


def draw_dashed_oval(surf, x1, y1, x2, y2, color, width=2, segments=20):
    H = surf["h"]
    cx_e = (x1 + x2) / 2.0
    cy_e = (y1 + y2) / 2.0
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
    H = surf["h"]
    cx_e = (x1 + x2) / 2.0
    cy_e = (y1 + y2) / 2.0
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
        flat.extend((p[0], H - p[1]))
    Color(*C(color))
    Line(points=flat, width=max(0.8, width * 0.5), cap="round", joint="round")


def draw_poly(surf, pts, fill=None, outline=None, width=1.5):
    if len(pts) < 2:
        return
    H = surf["h"]
    kpts = [(p[0], H - p[1]) for p in pts]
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


# === ОТРИСОВКА МИРА И ПЕРСОНАЖЕЙ ===
def draw_sky(surf, W, horizon_y):
    bands = LEVELS[cur_level]["sky_bands"]
    bh = horizon_y / len(bands)
    for i, col in enumerate(bands):
        draw_rect(surf, 0, i * bh, W, bh + 3, fill=col)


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
    draw_oval(surf, bx - 7 * u, by - 2.5 * u, bx - 4.5 * u, by, fill="#FFFFFF")


def draw_shield_target(surf, sx, sy, sc):
    r = 18 * sc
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
        else:
            r = 12 * sc
            draw_oval(surf, x - r, y - r, x + r, y + r, fill="#5C4033", outline="#2B1E16", width=max(1.5, 2 * sc))
            draw_oval(surf, x - r * 0.4, y - r * 0.4, x + r * 0.2, y + r * 0.2, fill="#8D6E63")


def draw_leg(surf, hx, hy, phase, color, sc):
    if jump_y > 2:
        ang1, ang2 = 0.45, -0.35
    else:
        ang1 = math.sin(phase) * 0.55
        ang2 = ang1 - max(0.0, -math.cos(phase)) * 0.75
    kx, ky = hx + math.sin(ang1) * 30 * sc, hy + math.cos(ang1) * 30 * sc
    fx, fy = kx + math.sin(ang2) * 28 * sc, ky + math.cos(ang2) * 28 * sc
    draw_smooth_line(surf, [(hx, hy), (kx, ky), (fx, fy)], 25 * sc, "#4A4238")
    draw_smooth_line(surf, [(hx, hy), (kx, ky), (fx, fy)], 20 * sc, color)
    return fx, fy


def draw_rider(surf, rx, ry, sc):
    global gun_x, gun_y
    ow = max(1.2, 2 * sc)

    draw_arc_shape(surf, rx - 28 * sc, ry - 6 * sc, rx + 28 * sc, ry + 26 * sc, 0, 180, fill="#C0392B", outline="#7B241C", width=ow)
    draw_smooth_line(surf, [(rx - 2 * sc, ry + 2 * sc), (rx + 6 * sc, ry + 16 * sc), (rx + 1 * sc, ry + 28 * sc)], 9 * sc, "#3D5A80")
    draw_oval(surf, rx - 4 * sc, ry + 24 * sc, rx + 9 * sc, ry + 33 * sc, fill="#4A2E1B")
    draw_poly(surf, [(rx - 11 * sc, ry + 4 * sc), (rx + 10 * sc, ry + 4 * sc), (rx + 8 * sc, ry - 26 * sc), (rx - 10 * sc, ry - 26 * sc)], fill="#E0C097", outline="#5C4033", width=ow)
    draw_oval(surf, rx - 9 * sc, ry - 45 * sc, rx + 11 * sc, ry - 25 * sc, fill="#F5CBA7", outline="#5C4033", width=ow)
    eye_dx = 4 * sc if math.cos(aim_angle) >= 0 else -4 * sc
    draw_oval(surf, rx + eye_dx - 1.5 * sc, ry - 37 * sc, rx + eye_dx + 1.5 * sc, ry - 34 * sc, fill="#222222")
    draw_oval(surf, rx - 17 * sc, ry - 46 * sc, rx + 19 * sc, ry - 39 * sc, fill="#C29B61", outline="#5C4033", width=ow)
    draw_arc_shape(surf, rx - 10 * sc, ry - 56 * sc, rx + 12 * sc, ry - 36 * sc, 0, 180, fill="#D4AE72", outline="#5C4033", width=ow)

    gun_x = rx + 2 * sc
    gun_y = ry - 18 * sc

    ca, sa = math.cos(aim_angle), math.sin(aim_angle)
    sh = -recoil * sc
    wid = WEAPONS[cur_w]["id"]

    hx, hy = gun_x + ca * (11 * sc + sh), gun_y + sa * (11 * sc + sh)
    draw_smooth_line(surf, [(gun_x, gun_y), (hx, hy)], 6 * sc, "#D4B083")

    if wid == "spear":
        x1, y1 = gun_x + ca * (-20 * sc + sh), gun_y + sa * (-20 * sc + sh)
        x2, y2 = gun_x + ca * (34 * sc + sh), gun_y + sa * (34 * sc + sh)
        tx, ty = gun_x + ca * (44 * sc + sh), gun_y + sa * (44 * sc + sh)
        draw_smooth_line(surf, [(x1, y1), (x2, y2)], max(2, 4 * sc), "#8D5524")
        px, py = -sa * 4 * sc, ca * 4 * sc
        draw_poly(surf, [(x2 + px, y2 + py), (tx, ty), (x2 - px, y2 - py)], fill="#CED4DA", outline="#343A40")
    elif wid == "bow":
        px, py = -sa * 16 * sc, ca * 16 * sc
        cx_b, cy_b = gun_x + ca * (16 * sc + sh), gun_y + sa * (16 * sc + sh)
        tip1x, tip1y = gun_x + ca * (8 * sc + sh) + px, gun_y + sa * (8 * sc + sh) + py
        tip2x, tip2y = gun_x + ca * (8 * sc + sh) - px, gun_y + sa * (8 * sc + sh) - py
        draw_smooth_line(surf, [(tip1x, tip1y), (cx_b, cy_b), (tip2x, tip2y)], max(2, 3.5 * sc), "#8D5524")
        draw_line_seg(surf, tip1x, tip1y, tip2x, tip2y, max(1.0, 1.5 * sc), "#FFF8E7")
        w_cur = WEAPONS[cur_w]
        if w_cur["cd_left"] <= 0.0 and not reloading and w_cur["ammo"] > 0:
            ax1, ay1 = gun_x + ca * (6 * sc + sh), gun_y + sa * (6 * sc + sh)
            ax2, ay2 = gun_x + ca * (28 * sc + sh), gun_y + sa * (28 * sc + sh)
            atx, aty = gun_x + ca * (34 * sc + sh), gun_y + sa * (34 * sc + sh)
            apx, apy = -sa * 3 * sc, ca * 3 * sc
            draw_line_seg(surf, ax1, ay1, ax2, ay2, max(2.0, 2.2 * sc), "#D4A373")
            draw_poly(surf, [(ax2 + apx, ay2 + apy), (atx, aty), (ax2 - apx, ay2 - apy)], fill="#E2E8F0", outline="#343A40")
            draw_line_seg(surf, ax1, ay1, ax1 - ca * 4 * sc + apx, ay1 - sa * 4 * sc + apy, max(2.0, 2.0 * sc), "#E63946")
            draw_line_seg(surf, ax1, ay1, ax1 - ca * 4 * sc - apx, ay1 - sa * 4 * sc - apy, max(2.0, 2.0 * sc), "#E63946")
    else:
        bx1, by1 = gun_x + ca * (-8 * sc + sh), gun_y + sa * (-8 * sc + sh)
        bx2, by2 = gun_x + ca * (14 * sc + sh), gun_y + sa * (14 * sc + sh)
        length = 38 if wid == "rifle" else 30
        gx2, gy2 = gun_x + ca * (length * sc + sh), gun_y + sa * (length * sc + sh)
        draw_smooth_line(surf, [(bx1, by1), (bx2, by2)], max(3, 6 * sc), "#6E472B")
        draw_smooth_line(surf, [(bx2, by2), (gx2, gy2)], max(2, (4 if wid == "rifle" else 7) * sc), "#2B2D42")
        if flash_timer > 0:
            r = (7 + flash_timer * 2) * sc
            draw_oval(surf, gx2 - r, gy2 - r, gx2 + r, gy2 + r, fill="#FFF275", outline="#FF9F1C", width=max(1, 2 * sc))


def draw_elephant(surf, cx, ground_y, phase, sc):
    lvl = LEVELS[cur_level]
    animal = lvl["animal"]
    esc = sc * lvl["scale"]
    mount_cy = ground_y - 80 * esc

    bob = 0 if jump_y > 0 else math.sin(phase * 2) * 6 * esc
    y = mount_cy + bob - jump_y * sc
    ow = max(1.5, 2.5 * esc)

    shadow_scale = max(0.4, 1.0 - jump_y * 0.004)
    draw_oval(surf, cx - 76 * esc * shadow_scale, ground_y - 8 * esc, cx + 82 * esc * shadow_scale, ground_y + 12 * esc, fill=lvl["shadow_color"])

    hurt = (invuln_timer > 0 and (invuln_timer // 3) % 2 == 0)
    if animal == "mammoth":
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

    draw_leg(surf, cx - 46 * esc, y + 20 * esc, phase + math.pi, dark_c, esc)
    draw_leg(surf, cx + 40 * esc, y + 20 * esc, phase + 0.7, dark_c, esc)

    tail_wave = math.sin(phase * 2) * 7 * esc
    tx, ty = cx - 104 * esc, y + 8 * esc + tail_wave
    draw_smooth_line(surf, [(cx - 72 * esc, y - 6 * esc), (cx - 90 * esc, y + 4 * esc), (tx, ty)], max(2, 5 * esc), line_c)
    draw_oval(surf, tx - 6 * esc, ty - 4 * esc, tx + 4 * esc, ty + 6 * esc, fill=dark_c)

    draw_oval(surf, cx - 80 * esc, y - 48 * esc, cx + 74 * esc, y + 42 * esc, fill=body_c, outline=line_c, width=ow)

    if animal == "mammoth":
        for fx_off in (-55, -30, -5, 20, 42):
            draw_poly(surf, [(cx + (fx_off - 14) * esc, y + 26 * esc), (cx + fx_off * esc, y + 48 * esc), (cx + (fx_off + 14) * esc, y + 26 * esc)], fill=dark_c)

    if animal == "indian" and armor_lvl == 0:
        draw_arc_shape(surf, cx - 56 * esc, y - 46 * esc, cx + 44 * esc, y + 18 * esc, 12, 156, fill="#D62828", outline="#FFD166", width=max(1.5, 2.2 * esc))

    if armor_lvl > 0:
        a_col = "#A8DADC" if armor_lvl == 1 else ("#FFD166" if armor_lvl == 2 else "#FF4D6D")
        draw_arc_shape(surf, cx - 58 * esc, y - 46 * esc, cx + 48 * esc, y + 24 * esc, 10, 160, fill=a_col, outline=line_c, width=ow)

    draw_rider(surf, cx - 6 * esc, y - 46 * esc, sc)

    f_back = draw_leg(surf, cx - 50 * esc, y + 22 * esc, phase, body_c, esc)
    f_front = draw_leg(surf, cx + 36 * esc, y + 22 * esc, phase + math.pi + 0.7, body_c, esc)

    draw_oval(surf, cx + 36 * esc, y - 60 * esc, cx + 110 * esc, y + 10 * esc, fill=head_c, outline=line_c, width=ow)
    if animal == "mammoth":
        draw_oval(surf, cx + 42 * esc, y - 74 * esc, cx + 96 * esc, y - 34 * esc, fill=head_c, outline=line_c, width=ow)
    elif animal == "indian":
        draw_oval(surf, cx + 48 * esc, y - 66 * esc, cx + 94 * esc, y - 38 * esc, fill=head_c, outline=line_c, width=ow)

    tusk_col = "#FFD700" if armor_lvl >= 3 else "#FFFCE6"
    if animal == "mammoth":
        tusk_pts = [
            (cx + 92 * esc, y - 6 * esc), (cx + 132 * esc, y + 6 * esc),
            (cx + 162 * esc, y - 16 * esc), (cx + 158 * esc, y - 46 * esc),
            (cx + 148 * esc, y - 18 * esc), (cx + 124 * esc, y - 4 * esc),
            (cx + 90 * esc, y - 14 * esc),
        ]
        draw_poly(surf, tusk_pts, fill=tusk_col, outline="#8C826B", width=max(1, 1.8 * esc))
    elif animal == "indian":
        draw_poly(surf, [(cx + 94 * esc, y - 5 * esc), (cx + 120 * esc, y - 4 * esc), (cx + 112 * esc, y + 4 * esc), (cx + 92 * esc, y + 3 * esc)], fill=tusk_col, outline="#8C826B", width=max(1, 1.3 * esc))
    else:
        draw_poly(surf, [(cx + 94 * esc, y - 6 * esc), (cx + 138 * esc, y - 8 * esc), (cx + 124 * esc, y + 6 * esc), (cx + 92 * esc, y + 5 * esc)], fill=tusk_col, outline="#8C826B", width=max(1, 1.5 * esc))

    tb = math.sin(phase * 2) * 5 * esc
    trunk_pts = [(cx + 100 * esc, y - 18 * esc), (cx + 124 * esc, y - 8 * esc + tb), (cx + 146 * esc, y - 24 * esc + tb * 1.3), (cx + 156 * esc, y - 48 * esc + tb * 1.6)]
    draw_smooth_line(surf, trunk_pts, 21 * esc, line_c)
    draw_smooth_line(surf, trunk_pts, 16 * esc, head_c)

    ear_flap = math.sin(phase * 2) * 5 * esc
    if animal == "african":
        draw_oval(surf, cx + 14 * esc - ear_flap, y - 60 * esc, cx + 70 * esc, y + 12 * esc, fill=ear_c, outline=line_c, width=ow)
    else:
        draw_oval(surf, cx + 30 * esc - ear_flap * 0.5, y - 48 * esc, cx + 62 * esc, y - 2 * esc, fill=ear_c, outline=line_c, width=ow)

    draw_oval(surf, cx + 80 * esc, y - 36 * esc, cx + 92 * esc, y - 24 * esc, fill="#FFFFFF", outline=line_c, width=max(1, 1.5 * esc))
    draw_oval(surf, cx + 85 * esc, y - 33 * esc, cx + 91 * esc, y - 27 * esc, fill="#000000")
    draw_arc_shape(surf, cx + 80 * esc, y - 18 * esc, cx + 102 * esc, y - 2 * esc, 200, 130, outline=line_c, width=max(1.5, 2 * esc), stroke_only=True)

    if ability_active > 0.0 and animal == "indian":
        draw_dashed_oval(surf, cx - 102 * esc, y - 76 * esc, cx + 126 * esc, y + 66 * esc, "#FFD166", width=max(2, 2.5 * sc))
        draw_text(surf, cx, y - 84 * esc, f"СПРЯТАН {ability_active:.1f}с", max(10, int(12 * sc)), "#FFD166")

    if shield_timer > 0.0 or (ability_active > 0.0 and animal == "african"):
        sh_col = "#F4A261" if (ability_active > 0.0 and animal == "african" and shield_timer <= 0.0) else "#4CC9F0"
        draw_oval(surf, cx - 105 * esc, y - 80 * esc, cx + 132 * esc, y + 72 * esc, outline=sh_col, width=max(2.5, 3.2 * sc))

    if not menu_open and not paused and not shop_open and not game_over and jump_y == 0 and random.random() < 0.35:
        fx, fy = random.choice([f_back, f_front])
        if fy > ground_y - 16 * esc:
            dust_particles.append({"x": fx - 8 * esc, "y": fy + 4 * esc, "r": random.uniform(4, 9) * esc, "life": 14})


def draw_shop(surf, W, H, sc):
    global shop_close_box, shop_boxes
    shop_boxes = {}

    pw = min(W - 30 * sc, 380 * sc)
    ph = min(H - 70 * sc, 365 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 16 * sc, fill="#241812", outline="#E9C46A", width=2.5)

    f_title = max(14, int(17 * sc))
    f_sec = max(10, int(11 * sc))
    f_item = max(9, int(10 * sc))
    f_sub = max(8, int(9 * sc))

    draw_text(surf, x1 + 16 * sc, y1 + 22 * sc, f"МАГАЗИН   ${coins}", f_title, "#FFD166", anchor="w")

    cx1, cy1, cx2, cy2 = x2 - 38 * sc, y1 + 8 * sc, x2 - 10 * sc, y1 + 36 * sc
    shop_close_box = (cx1, cy1, cx2, cy2)
    draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 8 * sc, fill="#D62828", outline="#FFFFFF", width=1.5)
    draw_text(surf, (cx1 + cx2) / 2, (cy1 + cy2) / 2, "X", f_sec, "#FFFFFF")

    col_w = (pw - 30 * sc) / 2
    left_x = x1 + 10 * sc
    right_x = x1 + 20 * sc + col_w
    top_y = y1 + 48 * sc

    draw_text(surf, left_x + col_w / 2, top_y, "ОРУЖИЕ", f_sec, "#4CC9F0")
    draw_text(surf, right_x + col_w / 2, top_y, "СЛОН", f_sec, "#7AE582")

    btn_h = (ph - 76 * sc) / 3 - 8 * sc

    for idx, w_i in enumerate([1, 2, 3]):
        w = WEAPONS[w_i]
        iy1 = top_y + 16 * sc + idx * (btn_h + 8 * sc)
        iy2 = iy1 + btn_h
        shop_boxes[f"w_{w_i}"] = (left_x, iy1, left_x + col_w, iy2)

        is_eq = (cur_w == w_i)
        can_buy = (not w["unlocked"]) and (coins >= w["cost"])
        out_c = "#7AE582" if is_eq else ("#FFD166" if (w["unlocked"] or can_buy) else "#543D2E")
        draw_rounded_rect(surf, left_x, iy1, left_x + col_w, iy2, 10 * sc, fill="#3A2A20" if (w["unlocked"] or can_buy) else "#2B201A", outline=out_c, width=1.8)

        draw_text(surf, left_x + col_w / 2, iy1 + btn_h * 0.25, w["name"], f_item, "#FFF8E7")
        desc = "Стрела (2 сек)" if w_i == 1 else ("Прямой бой" if w_i == 2 else "4 дробины")
        draw_text(surf, left_x + col_w / 2, iy1 + btn_h * 0.53, desc, f_sub, "#D8C3A5")

        st_txt = "В РУКАХ" if is_eq else ("ВЗЯТЬ" if w["unlocked"] else f"КУПИТЬ ${w['cost']}")
        st_col = "#7AE582" if is_eq else ("#4CC9F0" if w["unlocked"] else ("#FFD166" if can_buy else "#FF6B6B"))
        draw_text(surf, left_x + col_w / 2, iy1 + btn_h * 0.80, st_txt, f_item, st_col)

    ele_items = [
        ("hp", "Макс HP +25", f"HP: {hp}/{max_hp}"),
        ("jump", "Прыжок выше", "Выше прыгает"),
        ("armor", "Броня/Бивни", "3ур: таран!"),
    ]
    for idx, (key, title, desc) in enumerate(ele_items):
        iy1 = top_y + 16 * sc + idx * (btn_h + 8 * sc)
        iy2 = iy1 + btn_h
        shop_boxes[key] = (right_x, iy1, right_x + col_w, iy2)

        it = ele_upg[key]
        is_max = it["lvl"] >= it["max"]
        can_buy = (not is_max) and (coins >= it["cost"])
        out_c = "#7AE582" if is_max else ("#FFD166" if can_buy else "#543D2E")
        draw_rounded_rect(surf, right_x, iy1, right_x + col_w, iy2, 10 * sc, fill="#3A2A20" if can_buy else "#2B201A", outline=out_c, width=1.8)

        draw_text(surf, right_x + col_w / 2, iy1 + btn_h * 0.25, title, f_item, "#FFF8E7")
        draw_text(surf, right_x + col_w / 2, iy1 + btn_h * 0.53, desc, f_sub, "#D8C3A5")
        p_txt = "МАКС" if is_max else f"${it['cost']} ({it['lvl']}/{it['max']})"
        p_col = "#7AE582" if is_max else ("#FFD166" if can_buy else "#FF6B6B")
        draw_text(surf, right_x + col_w / 2, iy1 + btn_h * 0.80, p_txt, f_item, p_col)


def draw_menu(surf, W, H, sc):
    global menu_boxes
    menu_boxes = {}

    pw = min(W - 30 * sc, 560 * sc)
    ph = min(H - 50 * sc, 350 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#E9C46A", width=3)

    f_title = max(16, int(20 * sc))
    f_sub = max(10, int(12 * sc))
    f_card_t = max(13, int(15 * sc))
    f_card_s = max(9, int(10 * sc))
    f_btn = max(10, int(11 * sc))

    draw_text(surf, W / 2, y1 + 30 * sc, "ВЫБЕРИТЕ УРОВЕНЬ", f_title, "#FFD166")
    draw_text(surf, W / 2, y1 + 54 * sc, "Нажмите карточку или клавиши 1, 2, 3", f_sub, "#D8C3A5")

    gap = 12 * sc
    cw = (pw - 36 * sc - gap * 2) / 3
    cy1 = y1 + 78 * sc
    cy2 = y2 - 20 * sc
    ch = cy2 - cy1

    for idx, lvl_id in enumerate(LEVEL_ORDER):
        lvl = LEVELS[lvl_id]
        cx1 = x1 + 18 * sc + idx * (cw + gap)
        cx2 = cx1 + cw
        menu_boxes[lvl_id] = (cx1, cy1, cx2, cy2)

        is_cur = (cur_level == lvl_id)
        draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 14 * sc, fill=lvl["card_bg"], outline="#FFD166" if is_cur else lvl["card_accent"], width=2.6 if is_cur else 1.8)
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 22 * sc, f"{idx + 1}. {lvl['title'].upper()}", f_card_t, lvl["card_accent"])

        icon_cx = (cx1 + cx2) / 2
        icon_cy = cy1 + ch * 0.39
        ms = sc * 0.34 * lvl["scale"]
        col = "#6B4423" if lvl_id == "winter" else ("#A6A29E" if lvl_id == "mountains" else "#968D83")
        draw_oval(surf, icon_cx - 46 * ms, icon_cy - 28 * ms, icon_cx + 34 * ms, icon_cy + 22 * ms, fill=col, outline="#241812", width=1.5)
        draw_oval(surf, icon_cx + 16 * ms, icon_cy - 34 * ms, icon_cx + 56 * ms, icon_cy + 4 * ms, fill=col, outline="#241812", width=1.5)
        draw_rect(surf, icon_cx - 34 * ms, icon_cy + 14 * ms, max(2.0, 16 * ms), max(2.0, 22 * ms), fill=col)
        draw_rect(surf, icon_cx + 10 * ms, icon_cy + 14 * ms, max(2.0, 16 * ms), max(2.0, 22 * ms), fill=col)
        if lvl_id == "winter":
            draw_arc_shape(surf, icon_cx + 36 * ms, icon_cy - 22 * ms, icon_cx + 76 * ms, icon_cy + 8 * ms, 230, 130, outline="#FFFCE6", width=max(2, 4 * ms), stroke_only=True)
        elif lvl_id == "mountains":
            draw_arc_shape(surf, icon_cx - 30 * ms, icon_cy - 26 * ms, icon_cx + 20 * ms, icon_cy + 8 * ms, 10, 160, fill="#D62828", outline="#FFD166", width=1.2)

        draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.61, lvl["animal_name"], f_card_s, "#FFF8E7")
        draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.70, lvl["size_label"], f_card_s, "#D8C3A5")
        draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.78, lvl["trait_label"], max(8, int(9 * sc)), "#FFD166")

        bx1, by1 = cx1 + 14 * sc, cy2 - 36 * sc
        bx2, by2 = cx2 - 14 * sc, cy2 - 10 * sc
        draw_rounded_rect(surf, bx1, by1, bx2, by2, 8 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.2)
        draw_text(surf, (bx1 + bx2) / 2, (by1 + by2) / 2, "ИГРАТЬ", f_btn, "#FFFFFF")


def draw_hud(surf, W, H, sc):
    global pause_btn_box, shop_btn_box, menu_btn_box, jump_btn_box, switch_btn_box, reload_btn_box
    global ability_btn_box, restart_btn_box, go_menu_btn_box, pause_menu_btn_box

    if menu_open:
        draw_menu(surf, W, H, sc)
        return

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

    # Верх: HP + Щит
    hp_w = 120 * sc
    draw_rounded_rect(surf, pad, pad, pad + hp_w, pad + top_h, 10 * sc, fill=card_bg, outline=card_border, width=bw)
    draw_text(surf, pad + 8 * sc, pad + 11 * sc, f"HP {hp}/{max_hp}", f_lbl, "#FFF8E7", anchor="w")
    draw_rect(surf, pad + 8 * sc, pad + 23 * sc, max(1.0, hp_w - 16 * sc), max(1.0, 12 * sc), fill="#4A3528")
    hp_r = max(0.0, hp / max_hp)
    draw_rect(surf, pad + 8 * sc, pad + 23 * sc, (hp_w - 16 * sc) * hp_r, max(1.0, 12 * sc), fill="#7AE582" if hp_r > 0.4 else "#FF6B6B")
    if shield_timer > 0.0:
        draw_rounded_rect(surf, pad, pad + top_h + 5 * sc, pad + hp_w, pad + top_h + 23 * sc, 6 * sc, fill="#1D3557", outline="#4CC9F0", width=1.4)
        draw_text(surf, pad + hp_w / 2, pad + top_h + 14 * sc, f"ЩИТ: {shield_timer:.1f}с", f_hint, "#90E0EF")

    # Верх центр: Монеты и Счёт + Босс
    mid_w = 132 * sc
    mx1 = W / 2 - mid_w / 2
    draw_rounded_rect(surf, mx1, pad, mx1 + mid_w, pad + top_h, 10 * sc, fill=card_bg, outline=card_border, width=bw)
    draw_text(surf, W / 2, pad + 14 * sc, f"${coins}", f_val, "#FFD166")
    draw_text(surf, W / 2, pad + 32 * sc, f"Счёт: {score}", f_lbl, "#D8C3A5")

    if boss is not None:
        bw_bar = min(W - 40 * sc, 280 * sc)
        bx1, by1_b = W / 2 - bw_bar / 2, pad + top_h + 6 * sc
        bx2, by2_b = W / 2 + bw_bar / 2, by1_b + 24 * sc
        draw_rounded_rect(surf, bx1, by1_b, bx2, by2_b, 8 * sc, fill=card_bg, outline="#FF4D6D", width=bw)
        ratio = max(0.0, boss["hp"] / boss["max_hp"])
        draw_rect(surf, bx1 + 6 * sc, by1_b + 13 * sc, max(1.0, bw_bar - 12 * sc), max(1.0, 7 * sc), fill="#4A202A")
        draw_rect(surf, bx1 + 6 * sc, by1_b + 13 * sc, (bw_bar - 12 * sc) * ratio, max(1.0, 7 * sc), fill="#FF4D6D")
        draw_text(surf, W / 2, by1_b + 7 * sc, f"{boss['name']}  ({boss['hp']}/{boss['max_hp']})", f_hint, "#FFE5EC")
    else:
        next_name = LEVEL_BOSSES[cur_level][boss_index % 2]["short"]
        pw_bar = 158 * sc
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 17 * sc, 6 * sc, fill=card_bg, outline="#8C6D1F", width=1.2)
        draw_text(surf, W / 2, py_b1 + 8.5 * sc, f"Босс ({next_name}): {kills_since_boss}/30", f_hint, "#FFD166")

    # Верх право: Пауза, Магазин, Меню
    px2 = W - pad
    px1 = px2 - top_h
    pause_btn_box = (px1, pad, px2, pad + top_h)
    draw_rounded_rect(surf, px1, pad, px2, pad + top_h, 10 * sc, fill=card_bg, outline=card_border, width=bw)
    draw_text(surf, (px1 + px2) / 2, pad + top_h / 2 - 4 * sc, ">" if paused else "II", f_val, "#FFF8E7")
    draw_text(surf, (px1 + px2) / 2, pad + top_h - 8 * sc, "[P]", f_hint, "#D8C3A5")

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

    # Нижняя панель управления (удобна и на ПК, и на тачскрине Android)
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

    jx1 = start_x
    jx2 = jx1 + jw
    jump_btn_box = (jx1, jy1, jx2, by2)
    draw_rounded_rect(surf, jx1, jy1, jx2, by2, 14 * sc, fill="#2A9D8F" if jumps_left > 0 else "#1D6F65", outline=card_border, width=bw * 1.2)
    j_txt = "ПРЫЖОК x2" if LEVELS[cur_level]["max_jumps"] == 2 else "ПРЫЖОК"
    draw_text(surf, (jx1 + jx2) / 2, jy1 + jh * 0.38, j_txt, f_jump, "#FFFFFF")
    draw_text(surf, (jx1 + jx2) / 2, jy1 + jh * 0.74, "[SPACE / W]", f_hint, "#E0FBFC")

    w = WEAPONS[cur_w]
    wx1 = jx2 + gap
    wx2 = wx1 + ww
    switch_btn_box = (wx1, by1, wx2, by2)
    draw_rounded_rect(surf, wx1, by1, wx2, by2, 12 * sc, fill="#3D2B1F", outline="#4CC9F0", width=bw)
    draw_text(surf, (wx1 + wx2) / 2, by1 + 16 * sc, w["short"], f_btn, "#4CC9F0")
    draw_text(surf, (wx1 + wx2) / 2, by1 + 34 * sc, "[Q / 1-4]", f_hint, "#D8C3A5")

    rx1 = wx2 + gap
    rx2 = rx1 + rw
    reload_btn_box = (rx1, by1, rx2, by2)
    draw_rounded_rect(surf, rx1, by1, rx2, by2, 12 * sc, fill=card_bg, outline=card_border, width=bw)
    if reloading:
        draw_text(surf, (rx1 + rx2) / 2, by1 + 14 * sc, "ЗАРЯД...", f_lbl, "#FFD166")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, max(1.0, rw - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, (rw - 20 * sc) * reload_progress, max(1.0, 10 * sc), fill="#FFD166")
    elif w["cd_left"] > 0.0 and w["cooldown"] > 0.0:
        cd_ratio = max(0.0, min(1.0, 1.0 - w["cd_left"] / w["cooldown"]))
        draw_text(surf, (rx1 + rx2) / 2, by1 + 14 * sc, f"КД {w['cd_left']:.1f}с", f_lbl, "#FFD166")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, max(1.0, rw - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, rx1 + 10 * sc, by1 + 27 * sc, (rw - 20 * sc) * cd_ratio, max(1.0, 10 * sc), fill="#4CC9F0")
    else:
        draw_text(surf, (rx1 + rx2) / 2, by1 + 17 * sc, f"{w['ammo']}/{w['max_ammo']}", f_val, "#FFF8E7" if w["ammo"] > 1 else "#FF6B6B")
        draw_text(surf, (rx1 + rx2) / 2, by1 + 35 * sc, "[R] ПЕРЕЗАРЯД.", f_hint, "#D8C3A5")

    lvl = LEVELS[cur_level]
    ax1 = rx2 + gap
    ax2 = ax1 + aw
    ability_btn_box = (ax1, by1, ax2, by2)
    ab_ready = (ability_cd_left <= 0.0)
    ab_fill = "#7B2CBF" if ab_ready else card_bg
    ab_out = "#7AE582" if ability_active > 0.0 else ("#FFD166" if ab_ready else "#5C4033")
    draw_rounded_rect(surf, ax1, by1, ax2, by2, 12 * sc, fill=ab_fill, outline=ab_out, width=bw)
    if ability_active > 0.0:
        draw_text(surf, (ax1 + ax2) / 2, by1 + 16 * sc, f"АКТ {ability_active:.1f}с", f_btn, "#7AE582")
        draw_text(surf, (ax1 + ax2) / 2, by1 + 34 * sc, lvl["ability_name"], f_hint, "#FFF8E7")
    elif not ab_ready:
        ab_ratio = max(0.0, min(1.0, 1.0 - ability_cd_left / lvl["ability_cd"]))
        draw_text(surf, (ax1 + ax2) / 2, by1 + 14 * sc, f"КД {ability_cd_left:.1f}с", f_lbl, "#FFD166")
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
        draw_rounded_rect(surf, W / 2 - 150 * sc, H / 2 - 78 * sc, W / 2 + 150 * sc, H / 2 + 78 * sc, 16 * sc, fill=card_bg, outline="#FF6B6B", width=2.5)
        draw_text(surf, W / 2, H / 2 - 44 * sc, "СЛОН УСТАЛ!", max(16, int(20 * sc)), "#FF6B6B")
        draw_text(surf, W / 2, H / 2 - 12 * sc, f"Счёт: {score} | Монеты: ${coins}", f_btn, "#FFF8E7")
        rx1, ry1, rx2, ry2 = W / 2 - 128 * sc, H / 2 + 18 * sc, W / 2 + 18 * sc, H / 2 + 54 * sc
        restart_btn_box = (rx1, ry1, rx2, ry2)
        draw_rounded_rect(surf, rx1, ry1, rx2, ry2, 10 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.5)
        draw_text(surf, (rx1 + rx2) / 2, (ry1 + ry2) / 2, "ЗАНОВО [Enter]", f_btn, "#FFFFFF")

        gmx1, gmy1, gmx2, gmy2 = W / 2 + 28 * sc, H / 2 + 18 * sc, W / 2 + 128 * sc, H / 2 + 54 * sc
        go_menu_btn_box = (gmx1, gmy1, gmx2, gmy2)
        draw_rounded_rect(surf, gmx1, gmy1, gmx2, gmy2, 10 * sc, fill="#3D5A80", outline="#FFFFFF", width=1.5)
        draw_text(surf, (gmx1 + gmx2) / 2, (gmy1 + gmy2) / 2, "В МЕНЮ", f_btn, "#FFFFFF")


def step_game(W, H):
    global t, score, coins, hp, invuln_timer, game_over, current_sc
    global reloading, reload_progress, jump_y, jump_vy, jumps_left, obstacle_cd
    global recoil, flash_timer, kills_since_boss, boss, boss_banner_timer, last_tick
    global ability_active, ability_cd_left, shield_timer, shield_spawn_cd

    now = time.monotonic()
    dt = min(0.1, max(0.0, now - last_tick))
    last_tick = now

    cx, cy = W / 2, H / 2
    sc = min(W / 360, H / 460)
    current_sc = sc
    lvl = LEVELS[cur_level]
    esc = sc * lvl["scale"]
    horizon_y = cy + 25 * sc
    ele_x = min(cx - 12 * sc, W * 0.28) if W > H else cx - 12 * sc
    ground_y = cy + 80 * sc
    mount_cy = ground_y - 80 * esc

    if menu_open:
        t += 0.14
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
        return

    if paused or shop_open or game_over:
        return

    t += 0.22
    for wp in WEAPONS:
        if wp["cd_left"] > 0.0:
            wp["cd_left"] = max(0.0, wp["cd_left"] - dt)
    if ability_active > 0.0:
        ability_active = max(0.0, ability_active - dt)
    if ability_cd_left > 0.0:
        ability_cd_left = max(0.0, ability_cd_left - dt)
    if shield_timer > 0.0:
        shield_timer = max(0.0, shield_timer - dt)
    if invuln_timer > 0:
        invuln_timer -= 1
    recoil = max(0.0, recoil - 0.8)
    if flash_timer > 0:
        flash_timer -= 1
    if boss_banner_timer > 0:
        boss_banner_timer -= 1

    if jump_y > 0 or jump_vy > 0:
        jump_y += jump_vy
        jump_vy -= 1.05
        if jump_y <= 0:
            jump_y = 0.0
            jump_vy = 0.0
            jumps_left = lvl["max_jumps"]

    if reloading:
        w = WEAPONS[cur_w]
        reload_progress += w["reload_spd"]
        if reload_progress >= 1.0:
            w["ammo"] = w["max_ammo"]
            reloading = False
            reload_progress = 0.0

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
    for ac in acacias:
        ac["x"] -= 0.0028
        if ac["x"] < -0.2:
            ac["x"] = 1.2
    for g in grass_tufts:
        g["x"] -= 0.006 + g["y"] * 0.007
        if g["x"] < -0.05:
            g["x"] = 1.05
            g["y"] = random.uniform(0.05, 0.95)

    if not (boss and boss["mode"] == "ground"):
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
            if abs(ox - (ele_x + 20 * esc)) < obs_hit_range and jump_y < 36:
                if armor_lvl >= 3:
                    obs["broken"] = True
                    floating_texts.append({"x": ox, "y": ground_y - 30 * sc, "text": "ТАРАН!", "color": "#FFD700", "life": 20})
                else:
                    obs["hit"] = True
                    if not is_protected():
                        dmg = max(8, 25 - armor_lvl * 7)
                        hp = max(0, hp - dmg)
                        invuln_timer = 25
                        floating_texts.append({"x": ele_x, "y": mount_cy - 50 * esc, "text": f"-{dmg} HP", "color": "#FF6B6B", "life": 22})
                        if hp <= 0:
                            game_over = True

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
                bx, by = boss["x"] * W, boss["y"] * horizon_y
                if not boss["charge_hit"] and abs(bx - (ele_x + 15 * esc)) < 58 * sc and jump_y < 40:
                    boss["charge_hit"] = True
                    if not is_protected():
                        dmg = max(10, 24 - armor_lvl * 5)
                        hp = max(0, hp - dmg)
                        invuln_timer = 28
                        floating_texts.append({"x": ele_x, "y": mount_cy - 55 * esc, "text": f"-{dmg} HP", "color": "#FF6B6B", "life": 24})
                        if hp <= 0:
                            game_over = True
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
                    tx, ty = ele_x + 15 * sc, ground_y - 28 * sc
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
                    if boss["kind"] == "eagle" and boss["attacks_done"] >= 2:
                        boss["state"] = "swoop_warn"
                        boss["state_timer"] = 24
                        boss["attacks_done"] = 0
                        boss["charge_hit"] = False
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
                        tx, ty = ele_x + 15 * sc, mount_cy - 8 * sc
                        ang = math.atan2(ty - by, tx - bx)
                        spd = (11.0 if boss["kind"] == "condor" else 9.5 + boss["tier"] * 0.8) * sc
                        offsets = (-0.12, 0.0, 0.12) if boss["kind"] == "snow_owl" else (-0.08, 0.06)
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
            elif boss["state"] == "charge":
                charge_spd = 0.028 if boss["kind"] == "leopard" else 0.022
                boss["x"] -= charge_spd
                if random.random() < 0.6:
                    dust_particles.append({"x": boss["x"] * W + 30 * sc, "y": ground_y, "r": random.uniform(5, 11) * sc, "life": 12})
                hx = boss["x"] * W
                if not boss["charge_hit"] and abs(hx - (ele_x + 15 * esc)) < 68 * sc and jump_y < 42:
                    boss["charge_hit"] = True
                    if not is_protected():
                        dmg = max(10, 28 - armor_lvl * 5)
                        hp = max(0, hp - dmg)
                        invuln_timer = 28
                        floating_texts.append({"x": ele_x, "y": mount_cy - 55 * esc, "text": f"-{dmg} HP", "color": "#FF6B6B", "life": 24})
                        if hp <= 0:
                            game_over = True
                if boss["x"] <= 0.14:
                    boss["state"] = "retreat"
            elif boss["state"] == "retreat":
                boss["x"] += 0.015
                if boss["x"] >= 0.78:
                    boss["x"] = 0.78
                    boss["state"] = "idle"
                    boss["attack_cd"] = 45

    # Снаряды босса
    ele_hit_y = mount_cy - jump_y * sc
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
        is_ground_proj = bp["kind"] in ("boulder", "snowball", "rock_shot", "shockwave")
        hit_ele = (
            abs(bp["x"] - (ele_x + 10 * esc)) < 48 * esc
            and abs(bp["y"] - ele_hit_y) < (34 * esc if is_ground_proj else 42 * esc)
        )
        if hit_ele:
            boss_projectiles.remove(bp)
            if not is_protected():
                dmg = max(8, 20 - armor_lvl * 4)
                hp = max(0, hp - dmg)
                invuln_timer = 25
                floating_texts.append({"x": ele_x, "y": ele_hit_y - 45 * sc, "text": f"-{dmg} HP", "color": "#FF6B6B", "life": 22})
                if hp <= 0:
                    game_over = True

    # Снаряды игрока
    for pr in projectiles[:]:
        pr["x"] += pr["vx"]
        pr["y"] += pr["vy"]
        pr["vy"] += pr["grav"]
        if pr["x"] < -40 or pr["x"] > W + 40 or pr["y"] < -40 or pr["y"] > H + 40:
            projectiles.remove(pr)
            continue

        hit = False
        for b in birds:
            bx, by = b["x"] * W, b["y"] * horizon_y
            if math.hypot(pr["x"] - bx, pr["y"] - by) < 24 * b["s"] * sc:
                reward = 5 if b["gold"] else 1
                score += reward
                coins += reward
                if boss is None:
                    kills_since_boss += 1
                floating_texts.append({"x": bx, "y": by - 10 * sc, "text": f"+${reward}", "color": "#FFD700" if b["gold"] else "#FFFFFF", "life": 20})
                for _ in range(8):
                    ang = random.uniform(0, 6.28)
                    spd = random.uniform(2, 5.5) * sc
                    feathers.append({"x": bx, "y": by, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 2 * sc, "color": b["color"], "life": 20})
                b.update(make_bird())
                if boss is None and kills_since_boss >= 30:
                    spawn_boss()
                if not pr["pierce"]:
                    hit = True
                    break

        if not hit:
            for st in shield_targets[:]:
                sx = st["x"] * W
                sy = st["y"] * horizon_y + math.sin(t * 1.4 + st["p"]) * 8 * sc
                if math.hypot(pr["x"] - sx, pr["y"] - sy) < 26 * sc:
                    shield_timer = 5.0
                    shield_targets.remove(st)
                    floating_texts.append({"x": sx, "y": sy - 12 * sc, "text": "ЩИТ 5с!", "color": "#4CC9F0", "life": 28})
                    for _ in range(10):
                        ang = random.uniform(0, 6.28)
                        spd = random.uniform(2, 5) * sc
                        feathers.append({"x": sx, "y": sy, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - sc, "color": "#4CC9F0", "life": 18})
                    if not pr["pierce"]:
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
                boss["hp"] -= pr["dmg"]
                boss["hit_flash"] = 4
                pr["hit_boss"] = True
                floating_texts.append({"x": pr["x"], "y": pr["y"] - 12 * sc, "text": f"-{pr['dmg']}", "color": "#FFD166", "life": 16})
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


def render_frame(surf):
    W, H = surf["w"], surf["h"]
    if W < 50 or H < 50:
        return

    cx, cy = W / 2, H / 2
    sc = min(W / 360, H / 460)
    lvl = LEVELS[cur_level]
    horizon_y = cy + 25 * sc
    ele_x = min(cx - 12 * sc, W * 0.28) if W > H else cx - 12 * sc
    ground_y = cy + 80 * sc

    draw_sky(surf, W, horizon_y)

    sun_r = 44 * sc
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

    draw_elephant(surf, ele_x, ground_y, t, sc)

    for b in birds:
        draw_bird(surf, b["x"] * W, b["y"] * horizon_y, b, sc)

    for st in shield_targets:
        draw_shield_target(surf, st["x"] * W, st["y"] * horizon_y + math.sin(t * 1.4 + st["p"]) * 8 * sc, sc)

    draw_boss(surf, W, horizon_y, ground_y, sc)
    draw_boss_projectiles(surf, sc)

    if cur_level == "winter":
        for sf in snowflakes:
            sx, sy, sr = sf["x"] * W, sf["y"] * H, sf["r"] * sc
            draw_oval(surf, sx - sr, sy - sr, sx + sr, sy + sr, fill="#FFFFFF")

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
        else:
            r = 3.5 * sc
            draw_smooth_line(surf, [(pr["x"] - pr["vx"] * 0.5, pr["y"] - pr["vy"] * 0.5), (pr["x"], pr["y"])], max(2, 3 * sc), "#FFF3B0")
            draw_oval(surf, pr["x"] - r, pr["y"] - r, pr["x"] + r, pr["y"] + r, fill="#222222", outline="#FFD166")

    for f in feathers:
        r = 4 * sc
        draw_oval(surf, f["x"] - r, f["y"] - r * 0.6, f["x"] + r, f["y"] + r * 0.6, fill=f["color"])

    for ft in floating_texts:
        draw_text(surf, ft["x"], ft["y"], ft["text"], max(12, int(14 * sc)), ft["color"])

    draw_hud(surf, W, H, sc)


_RU_KEY_MAP = {
    "ц": "w", "а": "f", "к": "r", "й": "q",
    "у": "e", "и": "b", "ь": "m", "з": "p",
}
_SPECIAL_KEYS = {
    9: "tab",
    13: "enter",
    27: "escape",
    32: "spacebar",
    271: "enter",
    273: "up",
    257: "1",
    258: "2",
    259: "3",
    260: "4",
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


def main():
    ElephantSavannaApp().run()


if __name__ == "__main__":
    main()
