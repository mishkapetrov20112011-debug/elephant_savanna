import datetime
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
        "cost": 15, "unlocked": False, "dmg": 2, "cooldown": 0.35, "cd_left": 0.0,
        "max_ammo": 6, "ammo": 6, "reload_spd": 0.036,
        "speed": 23.0, "gravity": 0.0, "pellets": 1, "spread": 0.0, "pierce": False,
    },
    {
        "id": "shotgun", "name": "Дробовик", "short": "ДРОБ.",
        "cost": 25, "unlocked": False, "dmg": 1, "cooldown": 0.45, "cd_left": 0.0,
        "max_ammo": 5, "ammo": 5, "reload_spd": 0.03,
        "speed": 20.0, "gravity": 0.0, "pellets": 3, "spread": 0.22, "pierce": False,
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
    {
        "id": "tesla", "name": "Молния", "short": "МОЛН.",
        "cost": 30, "unlocked": False, "dmg": 2, "cooldown": 1.1, "cd_left": 0.0,
        "max_ammo": 6, "ammo": 6, "reload_spd": 0.045,
        "speed": 24.0, "gravity": 0.0, "pellets": 1, "spread": 0.0, "pierce": False,
    },
    {
        "id": "harpoon", "name": "Гарпун", "short": "ГАРП.",
        "cost": 28, "unlocked": False, "dmg": 3, "cooldown": 1.4, "cd_left": 0.0,
        "max_ammo": 5, "ammo": 5, "reload_spd": 0.045,
        "speed": 20.0, "gravity": 0.14, "pellets": 1, "spread": 0.0, "pierce": True,
    },
]

PETS = [
    {"id": "falcon", "name": "Сокол", "cost": 18, "desc": "Бьёт птиц", "col": "#7AE582"},
    {"id": "firefly", "name": "Светляк", "cost": 16, "desc": "+2 HP/8с", "col": "#4CC9F0"},
    {"id": "monkey", "name": "Обезьяна", "cost": 20, "desc": "+$1/птица", "col": "#FFD166"},
    {"id": "ember", "name": "Ог. дух", "cost": 22, "desc": "Жжёт босса", "col": "#FF6B35"},
]
PET_BY_ID = {pt["id"]: pt for pt in PETS}

# === УРОВНИ ===
LEVEL_ORDER = ["savanna", "winter", "mountains", "swamp", "steppe", "jungle", "volcano", "desert", "moon", "cyber", "reef"]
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
        "obs_kinds": ["rock", "log", "bush", "termite_mound", "acacia_stump"],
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
        "obs_kinds": ["ice", "snowdrift", "frozen_log", "snowman", "ice_spike"],
    },
    "mountains": {
        "title": "Горы",
        "animal_name": "Индийский слон",
        "size_label": "Средне-мал. • 75 HP",
        "trait_label": "Умение: Прятки 5с (КД 15с)",
        "animal": "indian",
        "scale": 0.88,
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
        "obs_kinds": ["rock", "boulder", "pine_stump", "goat_fence", "crystal_ore"],
    },
    "swamp": {
        "title": "Болото",
        "animal_name": "Бегемот",
        "size_label": "Живучий • 135 HP",
        "trait_label": "Волна +20 HP (КД 14с)",
        "animal": "hippo",
        "scale": 0.74,
        "base_hp": 135,
        "max_jumps": 1,
        "ability_name": "ВОЛНА",
        "ability_cd": 14.0,
        "ability_dur": 2.0,
        "card_bg": "#1B3B36",
        "card_accent": "#7AE582",
        "sky_bands": ["#1F363D", "#2E524F", "#40706A", "#688E7E", "#9CB39E"],
        "cloud_color": "#DCE5DC",
        "sun_halo": "#D8F3DC",
        "sun_core": "#FFF3B0",
        "hill1": "#2C4C43",
        "hill2": "#1D3630",
        "ground1": "#2C4A3E",
        "ground2": "#1E352D",
        "tuft_colors": ["#52B788", "#74C69D", "#606C38", "#3A5A40"],
        "dust_color": "#74A57F",
        "shadow_color": "#142822",
        "obs_kinds": ["reed_clump", "moss_log", "swamp_stump", "toadstool", "mud_pit"],
    },
    "steppe": {
        "title": "Степь",
        "animal_name": "Носорог",
        "size_label": "Танк • 115 HP",
        "trait_label": "Прорыв 3.5с (КД 13с)",
        "animal": "rhino",
        "scale": 0.74,
        "base_hp": 115,
        "max_jumps": 1,
        "ability_name": "ПРОРЫВ",
        "ability_cd": 13.0,
        "ability_dur": 3.5,
        "card_bg": "#5A3E1B",
        "card_accent": "#FFD166",
        "sky_bands": ["#2B5876", "#4E89AE", "#7FAEC4", "#B8D0D9", "#F4E2B8"],
        "cloud_color": "#FFFDF7",
        "sun_halo": "#FFD166",
        "sun_core": "#FFF3B0",
        "hill1": "#A68446",
        "hill2": "#8A6B35",
        "ground1": "#B08D57",
        "ground2": "#916E3C",
        "tuft_colors": ["#DDA15E", "#BC6C25", "#E9C46A", "#9C7A3C"],
        "dust_color": "#E9C46A",
        "shadow_color": "#5C4321",
        "obs_kinds": ["hay_bale", "dry_bush", "rock", "wagon_wheel", "steppe_totem"],
    },
    "jungle": {
        "title": "Джунгли",
        "animal_name": "Титанобоа",
        "size_label": "Ловкий • 95 HP",
        "trait_label": "Удушение 2.5с (КД 12с)",
        "animal": "titanoboa",
        "scale": 0.74,
        "base_hp": 95,
        "max_jumps": 2,
        "ability_name": "УДУШЕНИЕ",
        "ability_cd": 12.0,
        "ability_dur": 2.5,
        "card_bg": "#1B4332",
        "card_accent": "#7AE582",
        "sky_bands": ["#1B4332", "#2D6A4F", "#40916C", "#52B788", "#95D5B2"],
        "cloud_color": "#E8F5E9",
        "sun_halo": "#D8F3DC",
        "sun_core": "#FFF3B0",
        "hill1": "#2D6A4F",
        "hill2": "#1B4332",
        "ground1": "#386641",
        "ground2": "#2A4D31",
        "tuft_colors": ["#52B788", "#74C69D", "#40916C", "#2D6A4F"],
        "dust_color": "#A7C957",
        "shadow_color": "#1B4332",
        "obs_kinds": ["vine_log", "bush", "bamboo", "carnivore_plant", "temple_stone"],
    },
    "volcano": {
        "title": "Вулкан",
        "animal_name": "Кальд. ящер",
        "size_label": "Огненный • 125 HP",
        "trait_label": "Лава 3с (КД 14с)",
        "animal": "caldera_lizard",
        "scale": 0.74,
        "base_hp": 125,
        "max_jumps": 1,
        "ability_name": "ЛАВА",
        "ability_cd": 14.0,
        "ability_dur": 3.0,
        "card_bg": "#4A151B",
        "card_accent": "#FF6B35",
        "sky_bands": ["#2B0E11", "#591A1A", "#8C2D19", "#C84B31", "#F28B30"],
        "cloud_color": "#A38A83",
        "sun_halo": "#FF6B35",
        "sun_core": "#FFD166",
        "hill1": "#3D2626",
        "hill2": "#291818",
        "ground1": "#4A3531",
        "ground2": "#362421",
        "tuft_colors": ["#FF6B35", "#D62828", "#6C584C", "#8C2D19"],
        "dust_color": "#B56547",
        "shadow_color": "#261614",
        "obs_kinds": ["lava_rock", "ember", "rock", "obsidian_spike", "magma_vent"],
    },
    "desert": {
        "title": "Пустыня",
        "animal_name": "Верблюд",
        "size_label": "Выносл. • 110 HP",
        "trait_label": "Песч. буря 2.5с (КД 13с)",
        "animal": "camel",
        "scale": 0.94,
        "base_hp": 110,
        "max_jumps": 1,
        "ability_name": "БУРЯ",
        "ability_cd": 13.0,
        "ability_dur": 2.5,
        "card_bg": "#6B4423",
        "card_accent": "#FFD166",
        "sky_bands": ["#C96E3B", "#DE8F4E", "#EEB369", "#F7D08A", "#FCE8B2"],
        "cloud_color": "#FFF6DF",
        "sun_halo": "#FFE082",
        "sun_core": "#FFF9C4",
        "hill1": "#D49B4B",
        "hill2": "#B87E34",
        "ground1": "#E2B15B",
        "ground2": "#C99642",
        "tuft_colors": ["#52B788", "#A47148", "#8C6D1F", "#E9C46A"],
        "dust_color": "#F3D299",
        "shadow_color": "#8C6226",
        "obs_kinds": ["cactus", "sand_dune", "urn", "mini_pyramid", "desert_skull"],
    },
    "moon": {
        "title": "Луна",
        "animal_name": "Космослон",
        "size_label": "Лунный • 105 HP",
        "trait_label": "2x Прыжок • Мал. грав.",
        "animal": "astro_ele",
        "scale": 0.96,
        "base_hp": 105,
        "max_jumps": 2,
        "ability_name": "ИМПУЛЬС",
        "ability_cd": 12.0,
        "ability_dur": 2.5,
        "low_grav": True,
        "card_bg": "#1A1B3A",
        "card_accent": "#4CC9F0",
        "sky_bands": ["#070919", "#0D122B", "#161E42", "#1F2A56", "#2C396E"],
        "cloud_color": "#90E0EF",
        "sun_halo": "#4CC9F0",
        "sun_core": "#90E0EF",
        "hill1": "#4B5267",
        "hill2": "#353B4E",
        "ground1": "#6B7280",
        "ground2": "#4B5563",
        "tuft_colors": ["#4CC9F0", "#90E0EF", "#9CA3AF", "#C77DFF"],
        "dust_color": "#CBD5E1",
        "shadow_color": "#272B38",
        "obs_kinds": ["crater", "moon_rock", "antenna", "lunar_flag", "space_crate"],
    },
    "cyber": {
        "title": "Кибер",
        "animal_name": "Кибер-пантера",
        "size_label": "Быстрая • 100 HP",
        "trait_label": "2x Прыжок • EMP-импульс",
        "animal": "cyber_panther",
        "scale": 0.86,
        "base_hp": 100,
        "max_jumps": 2,
        "ability_name": "EMP",
        "ability_cd": 12.0,
        "ability_dur": 2.5,
        "card_bg": "#12132E",
        "card_accent": "#00F5D4",
        "sky_bands": ["#07051A", "#0F0C29", "#1B1445", "#24195C", "#302270"],
        "cloud_color": "#483D8B",
        "sun_halo": "#C77DFF",
        "sun_core": "#00F5D4",
        "hill1": "#1F1D42",
        "hill2": "#13112B",
        "ground1": "#1B1D36",
        "ground2": "#131426",
        "tuft_colors": ["#00F5D4", "#FF4D6D", "#C77DFF", "#4CC9F0"],
        "dust_color": "#00F5D4",
        "shadow_color": "#0A0B18",
        "obs_kinds": ["neon_barrier", "holo_spike", "drone_mine", "plasma_crate", "cyber_pylon"],
    },
    "reef": {
        "title": "Риф",
        "animal_name": "Боевая акула",
        "size_label": "Морская • 115 HP",
        "trait_label": "Плав. грав. • Волна-щит",
        "animal": "shark",
        "scale": 0.88,
        "base_hp": 115,
        "max_jumps": 2,
        "low_grav": True,
        "ability_name": "ВОЛНА",
        "ability_cd": 13.0,
        "ability_dur": 3.0,
        "card_bg": "#0B3954",
        "card_accent": "#4CC9F0",
        "sky_bands": ["#031926", "#062D42", "#0B4664", "#126180", "#1E7D9E"],
        "cloud_color": "#90E0EF",
        "sun_halo": "#90E0EF",
        "sun_core": "#CAF0F8",
        "hill1": "#0F526E",
        "hill2": "#093A52",
        "ground1": "#C2A878",
        "ground2": "#A88D5E",
        "tuft_colors": ["#2EC4B6", "#7AE582", "#FF9F1C", "#FF4D6D"],
        "dust_color": "#90E0EF",
        "shadow_color": "#062A3D",
        "obs_kinds": ["coral_spire", "sea_mine", "giant_shell", "anchor_wreck", "jelly_pillar"],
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
    "swamp": [
        {"kind": "heron", "mode": "air", "name": "БОЛОТНАЯ ЦАПЛЯ", "short": "Цапля", "hp": 21, "hp_step": 8, "reward": 18, "proj": "feather", "fx_col": "#90E0EF"},
        {"kind": "anaconda", "mode": "ground", "name": "БОЛОТНАЯ АНАКОНДА", "short": "Анаконда", "hp": 27, "hp_step": 10, "reward": 28, "proj": "rock_shot", "fx_col": "#7AE582"},
        {"kind": "swamp_croc", "mode": "ground", "name": "ГИГАНТСКИЙ КРОКОДИЛ", "short": "Крокодил", "hp": 31, "hp_step": 12, "reward": 35, "proj": "shockwave", "fx_col": "#52B788"},
    ],
    "steppe": [
        {"kind": "falcon", "mode": "air", "name": "СТЕПНОЙ БЕРКУТ", "short": "Беркут", "hp": 22, "hp_step": 9, "reward": 20, "proj": "feather", "fx_col": "#FFD166"},
        {"kind": "steppe_wolf", "mode": "ground", "name": "МАТЁРЫЙ ВОЛК", "short": "Волк", "hp": 28, "hp_step": 11, "reward": 30, "proj": "rock_shot", "fx_col": "#ADB5BD"},
        {"kind": "bison", "mode": "ground", "name": "СТЕПНОЙ ЗУБР", "short": "Зубр", "hp": 34, "hp_step": 13, "reward": 38, "proj": "horn_rock", "fx_col": "#E76F51"},
    ],
    "jungle": [
        {"kind": "toucan", "mode": "air", "name": "ГИГАНТСКИЙ ТУКАН", "short": "Тукан", "hp": 21, "hp_step": 8, "reward": 18, "proj": "feather", "fx_col": "#FFD166"},
        {"kind": "gorilla", "mode": "ground", "name": "СЕРЕБРИСТАЯ ГОРИЛЛА", "short": "Горилла", "hp": 29, "hp_step": 11, "reward": 30, "proj": "boulder", "fx_col": "#ADB5BD"},
        {"kind": "jaguar", "mode": "ground", "name": "ЧЁРНЫЙ ЯГУАР", "short": "Ягуар", "hp": 32, "hp_step": 12, "reward": 36, "proj": "horn_rock", "fx_col": "#C77DFF"},
    ],
    "volcano": [
        {"kind": "phoenix", "mode": "air", "name": "ОГНЕННЫЙ ФЕНИКС", "short": "Феникс", "hp": 23, "hp_step": 9, "reward": 22, "proj": "fireball", "fx_col": "#FF9F1C"},
        {"kind": "lavacroc", "mode": "ground", "name": "ЛАВОВЫЙ КРОКОДИЛ", "short": "Крокодил", "hp": 29, "hp_step": 11, "reward": 32, "proj": "shockwave", "fx_col": "#FF6B35"},
        {"kind": "magma_golem", "mode": "ground", "name": "МАГМОВЫЙ ГОЛЕМ", "short": "Голем", "hp": 35, "hp_step": 13, "reward": 40, "proj": "boulder", "fx_col": "#E63946"},
    ],
    "desert": [
        {"kind": "scorpion", "mode": "ground", "name": "ГИГАНТСКИЙ СКОРПИОН", "short": "Скорпион", "hp": 24, "hp_step": 9, "reward": 22, "proj": "sting_shot", "fx_col": "#FFD166"},
        {"kind": "cobra", "mode": "ground", "name": "ПУСТЫННАЯ КОБРА", "short": "Кобра", "hp": 30, "hp_step": 11, "reward": 30, "proj": "poison_spit", "fx_col": "#7AE582"},
        {"kind": "anubis", "mode": "air", "name": "СТРАЖ ПИРАМИД", "short": "Страж", "hp": 34, "hp_step": 13, "reward": 38, "proj": "sun_orb", "fx_col": "#FFB703"},
    ],
    "moon": [
        {"kind": "ufo", "mode": "air", "name": "БОЕВОЕ НЛО", "short": "НЛО", "hp": 25, "hp_step": 9, "reward": 24, "proj": "laser_orb", "fx_col": "#00F5D4"},
        {"kind": "rover", "mode": "ground", "name": "БОЕВОЙ ЛУНОХОД", "short": "Луноход", "hp": 31, "hp_step": 11, "reward": 34, "proj": "rocket_shot", "fx_col": "#4CC9F0"},
        {"kind": "kraken", "mode": "air", "name": "КОСМО-КРАКЕН", "short": "Кракен", "hp": 38, "hp_step": 14, "reward": 44, "proj": "void_bolt", "fx_col": "#C77DFF"},
    ],
    "cyber": [
        {"kind": "drone_omega", "mode": "air", "name": "ОМЕГА-ДРОН", "short": "Дрон", "hp": 26, "hp_step": 10, "reward": 26, "proj": "laser_orb", "fx_col": "#00F5D4"},
        {"kind": "mech_hound", "mode": "ground", "name": "МЕХА-ГОНЧАЯ", "short": "Мех-пёс", "hp": 32, "hp_step": 11, "reward": 34, "proj": "plasma_bolt", "fx_col": "#FF4D6D"},
        {"kind": "cyber_core", "mode": "air", "name": "КИБЕР-ЯДРО", "short": "Ядро", "hp": 39, "hp_step": 14, "reward": 45, "proj": "void_bolt", "fx_col": "#C77DFF"},
    ],
    "reef": [
        {"kind": "electric_eel", "mode": "air", "name": "ЭЛЕКТРО-УГОРЬ", "short": "Угорь", "hp": 25, "hp_step": 10, "reward": 25, "proj": "shock_orb", "fx_col": "#00F5D4"},
        {"kind": "poseidon_crab", "mode": "ground", "name": "КРАБ-ТИТАН", "short": "Краб", "hp": 33, "hp_step": 12, "reward": 35, "proj": "bubble_bomb", "fx_col": "#FF6B35"},
        {"kind": "leviathan", "mode": "air", "name": "ЛЕВИАФАН", "short": "Левиафан", "hp": 40, "hp_step": 14, "reward": 46, "proj": "hydro_beam", "fx_col": "#4CC9F0"},
    ],
}
ALL_BOSSES_RUSH = (
    LEVEL_BOSSES["savanna"] + LEVEL_BOSSES["winter"] + LEVEL_BOSSES["mountains"]
    + LEVEL_BOSSES["swamp"] + LEVEL_BOSSES["steppe"]
    + LEVEL_BOSSES["jungle"] + LEVEL_BOSSES["volcano"]
    + LEVEL_BOSSES["desert"] + LEVEL_BOSSES["moon"]
    + LEVEL_BOSSES["cyber"] + LEVEL_BOSSES["reef"]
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
ANIMAL_TO_LVL = {
    "african": "savanna", "mammoth": "winter", "indian": "mountains",
    "hippo": "swamp", "rhino": "steppe",
    "titanoboa": "jungle", "caldera_lizard": "volcano",
    "camel": "desert", "astro_ele": "moon",
    "cyber_panther": "cyber", "shark": "reef",
}
ELE_ORDER = ["african", "mammoth", "indian", "hippo", "rhino", "titanoboa", "caldera_lizard", "camel", "astro_ele", "cyber_panther", "shark"]
ELE_NAMES = {
    "african": "Афр. слон", "mammoth": "Мамонт", "indian": "Инд. слон",
    "hippo": "Бегемот", "rhino": "Носорог",
    "titanoboa": "Титанобоа", "caldera_lizard": "Кальд. ящер",
    "camel": "Верблюд", "astro_ele": "Космослон",
    "cyber_panther": "Кибер-пантера", "shark": "Боевая акула",
}
DIFF_ORDER = ["easy", "normal", "hard"]
DIFFS = {
    "easy": {"name": "Лёгкая", "dmg_in": 0.65, "boss_hp": 0.80, "rew": 1},
    "normal": {"name": "Обычная", "dmg_in": 1.0, "boss_hp": 1.0, "rew": 1},
    "hard": {"name": "Хардкор x2", "dmg_in": 1.4, "boss_hp": 1.35, "rew": 2},
}
MOD_ORDER = ["none", "low_grav", "turbo", "gold_rush"]
MOD_NAMES = {
    "none": "Обычный",
    "low_grav": "Малая грав.",
    "turbo": "Ураган x1.5",
    "gold_rush": "Золотой дождь",
}
QUICK_EMOTES = ["Привет!", "GG!", "Ура!", "Помоги!"]
ROGUELIKE_PERKS = [
    {"id": "multishot", "name": "Двойной залп", "desc": "+1 снаряд при выстреле", "col": "#FFD166"},
    {"id": "vampire", "name": "Вампиризм", "desc": "+2 HP за каждую птицу", "col": "#7AE582"},
    {"id": "blast", "name": "Взрывные пули", "desc": "Урон по соседним птицам", "col": "#FF6B35"},
    {"id": "frenzy", "name": "Шквал огня", "desc": "+30% скорость атаки", "col": "#4CC9F0"},
    {"id": "quick_ab", "name": "Быстрый откат", "desc": "-30% КД способности", "col": "#C77DFF"},
    {"id": "titan", "name": "Закалка титана", "desc": "+25 Макс. HP и лечение", "col": "#FF9F1C"},
]
PERK_BY_ID = {pk["id"]: pk for pk in ROGUELIKE_PERKS}
CTRL_LAYOUTS = ["classic", "split", "mirror", "swipe", "custom"]
CTRL_LAYOUT_INFO = {
    "classic": ("СНИЗУ В РЯД", "Все кнопки снизу"),
    "split": ("ПО БОКАМ", "Прыжок/Присед слева"),
    "mirror": ("ЗЕРКАЛЬНО", "Для левши справа"),
    "swipe": ("СВАЙПЫ", "Свайп вверх/вниз"),
    "custom": ("СВОЯ СХЕМА", "Двигай кнопки сам"),
}
DEFAULT_CUSTOM_BTNS = {
    "jump": [0.12, 0.88],
    "crouch": [0.27, 0.88],
    "switch": [0.55, 0.89],
    "reload": [0.70, 0.89],
    "ability": [0.87, 0.89],
    "shield": [0.71, 0.72],
    "fire": [0.87, 0.72],
}
CTRL_SCALES = [("compact", "Компакт", 0.85), ("normal", "Обычные", 1.0), ("large", "Крупные", 1.2)]
CTRL_SCALE_MAP = {k: m for k, _, m in CTRL_SCALES}
TCP_PORT = 5055
UDP_PORT = 5056
MAX_NET_BUF = 65536

net_mode = "solo"  # solo, host, client
room_mode = "coop"  # coop, duel, waves, race, gungame
duel_winner = -1
duel_score = [0, 0]
duel_target_wins = 3
race_score = [0, 0]
race_target = 120
race_time = 0.0
invasion = None


def is_pvp_room():
    return room_mode in ("duel", "gungame")
pin_required = False
room_pin = "1234"
pin_input = ""
pending_join_room = None
sound_enabled = True
music_enabled = True
vibration_enabled = True
auto_fire = False
pointer_held = False
fire_btn_held = False
_touch_start = (0.0, 0.0)
_swipe_used = False
_drag_btn_key = None
perk_choices = []
perk_boxes = {}
event_cd = 420
event_timer = 0
event_kind = ""
lightning_timer = 0
chat_menu_open = False
difficulty = "normal"
round_mod = "none"
boss_rush_mode = False
waves_mode = False
daily_challenge_mode = False
wave_num = 1
wave_enemies_left = 0
wave_enemies_total = 0
wave_break_timer = 0.0
rematch_boss_kind = None
bestiary_page = 0
profile_tab = "skins"  # skins, trails, auras, quests
lightning_arcs = []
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
    {"id": "default", "name": "Обычный", "desc": "Базовый наездник", "cost": 0, "col": "#D4AE72"},
    {"id": "shades", "name": "Очки", "desc": "Тёмные очки", "cost": 4, "col": "#4CC9F0"},
    {"id": "pirate", "name": "Пират", "desc": "Треуголка пирата", "cost": 6, "col": "#E63946"},
    {"id": "viking", "name": "Викинг", "desc": "Рогатый шлем", "cost": 8, "col": "#F4A261"},
    {"id": "crown", "name": "Корона", "desc": "Золотая корона", "cost": 10, "col": "#FFD700"},
    {"id": "neon", "name": "Неон", "desc": "Светлый шарф", "cost": 12, "col": "#00F5D4"},
    {"id": "ninja", "name": "Ниндзя", "desc": "Маска и повязка", "cost": 14, "col": "#9B5DE5"},
    {"id": "astro", "name": "Космо", "desc": "Шлем космонавта", "cost": 16, "col": "#90E0EF"},
    {"id": "wizard", "name": "Маг", "desc": "Звёздный колпак", "cost": 18, "col": "#C77DFF"},
    {"id": "cyber", "name": "Киборг", "desc": "Лазерный визор", "cost": 20, "col": "#FF4D6D"},
    {"id": "gold", "name": "Золотой", "desc": "Золотой слон!", "cost": 24, "col": "#FFB703"},
    {"id": "angel", "name": "Ангел", "desc": "Сияющий нимб", "cost": 28, "col": "#FFF3B0"},
]
SKIN_IDS = [s["id"] for s in SKINS]
SKIN_BY_ID = {s["id"]: s for s in SKINS}

TRAILS = [
    {"id": "default", "name": "Обычный", "desc": "Стандартный след", "cost": 0, "col": "#FFF3B0"},
    {"id": "fire", "name": "Огонь", "desc": "Огненные искры", "cost": 5, "col": "#FF6B35"},
    {"id": "ice", "name": "Лёд", "desc": "Морозный след", "cost": 7, "col": "#4CC9F0"},
    {"id": "toxic", "name": "Токсик", "desc": "Неон-яд", "cost": 9, "col": "#7AE582"},
    {"id": "star", "name": "Звёзды", "desc": "Золотая пыльца", "cost": 12, "col": "#FFD700"},
    {"id": "rainbow", "name": "Радуга", "desc": "Яркие цвета!", "cost": 16, "col": "#E0AAFF"},
]
TRAIL_IDS = [tr["id"] for tr in TRAILS]
TRAIL_BY_ID = {tr["id"]: tr for tr in TRAILS}

AURAS = [
    {"id": "none", "name": "Без ауры", "desc": "Чистый вид", "cost": 0, "col": "#D8C3A5"},
    {"id": "spark", "name": "Искры", "desc": "Золотые блики", "cost": 6, "col": "#FFD166"},
    {"id": "frost", "name": "Мороз", "desc": "Ледяное кольцо", "cost": 8, "col": "#90E0EF"},
    {"id": "emerald", "name": "Изумруд", "desc": "Зелёное сияние", "cost": 11, "col": "#7AE582"},
    {"id": "flame", "name": "Пламя", "desc": "Кольцо огня", "cost": 15, "col": "#FF6B35"},
    {"id": "void", "name": "Космос", "desc": "Неон-орбита", "cost": 20, "col": "#C77DFF"},
]
AURA_IDS = [a["id"] for a in AURAS]
AURA_BY_ID = {a["id"]: a for a in AURAS}

CROSSHAIRS = [
    {"id": "default", "name": "Обычный", "desc": "Без прицела", "cost": 0, "col": "#D8C3A5"},
    {"id": "dot", "name": "Неон-точка", "desc": "Бирюзовая точка", "cost": 4, "col": "#00F5D4"},
    {"id": "sniper", "name": "Снайпер", "desc": "Перекрестие", "cost": 7, "col": "#FFD166"},
    {"id": "star", "name": "Звезда", "desc": "Вращающийся знак", "cost": 10, "col": "#C77DFF"},
    {"id": "laser", "name": "Лазер", "desc": "Красный луч!", "cost": 14, "col": "#FF4D6D"},
]
CROSSHAIR_IDS = [c["id"] for c in CROSSHAIRS]
CROSSHAIR_BY_ID = {c["id"]: c for c in CROSSHAIRS}

CRIT_FX = [
    {"id": "gold", "name": "Золотой", "desc": "Классика крита", "cost": 0, "col": "#FFD700"},
    {"id": "neon", "name": "Неон", "desc": "Бирюзовый крит", "cost": 5, "col": "#00F5D4"},
    {"id": "crimson", "name": "Багровый", "desc": "Кровавый крит", "cost": 8, "col": "#FF4D6D"},
    {"id": "violet", "name": "Космос", "desc": "Фиолетовый крит", "cost": 11, "col": "#C77DFF"},
    {"id": "rainbow", "name": "Радуга", "desc": "Перелив цвета!", "cost": 15, "col": "#7AE582"},
]
CRIT_FX_IDS = [c["id"] for c in CRIT_FX]
CRIT_FX_BY_ID = {c["id"]: c for c in CRIT_FX}

DAILY_QUEST_POOL = [
    {"id": "q_birds15", "type": "birds", "target": 15, "reward": 5, "desc": "Сбить 15 птиц"},
    {"id": "q_birds30", "type": "birds", "target": 30, "reward": 8, "desc": "Сбить 30 птиц"},
    {"id": "q_boss1", "type": "boss", "target": 1, "reward": 7, "desc": "Победить 1 босса"},
    {"id": "q_gold2", "type": "gold_bird", "target": 2, "reward": 6, "desc": "Сбить 2 золотые птицы"},
    {"id": "q_duck5", "type": "crouch", "target": 6, "reward": 5, "desc": "Присесть 6 раз"},
    {"id": "q_wave2", "type": "wave", "target": 2, "reward": 7, "desc": "Пройти 2 волны"},
    {"id": "q_duel1", "type": "duel_win", "target": 1, "reward": 9, "desc": "Победить в Дуэли"},
]

DAILY_RULES = [
    {"id": "spear_only", "name": "Только Копьё ур.2", "short": "Копьё"},
    {"id": "double_boss", "name": "Босс каждые 15 птиц", "short": "Босс x2"},
    {"id": "rich_start", "name": "Старт +$35 и Щит", "short": "+$35/Щит"},
    {"id": "fragile_speed", "name": "60% HP, очки x1.5", "short": "x1.5 очк."},
]
DAILY_MILESTONES = [(35, 5), (80, 10), (140, 16)]


def get_daily_challenge(date_str=None):
    dstr = date_str or datetime.date.today().isoformat()
    rng = random.Random("daily_chal_" + dstr)
    lvl = rng.choice(LEVEL_ORDER)
    mod = rng.choice(["low_grav", "turbo", "gold_rush", "none"])
    diff = rng.choice(["normal", "hard"])
    rule = rng.choice(DAILY_RULES)
    return {
        "date": dstr,
        "level": lvl,
        "mod": mod,
        "diff": diff,
        "rule": rule["id"],
        "rule_name": rule["name"],
        "rule_short": rule["short"],
        "milestones": list(DAILY_MILESTONES),
    }

ACHIEVEMENTS = [
    {"id": "hunter", "name": "Охотник", "desc": "Сбить 15 птиц (+5💎)", "crystals": 5, "check": lambda d: d["total_birds"] >= 15},
    {"id": "boss1", "name": "Гроза боссов", "desc": "1 босс (+7💎)", "crystals": 7, "check": lambda d: d["bosses_killed"] >= 1},
    {"id": "duelist", "name": "Дуэлянт", "desc": "Победа в Дуэли (+8💎)", "crystals": 8, "check": lambda d: d["duel_wins"] >= 1},
    {"id": "hundred", "name": "Сотня!", "desc": "100 очков (+6💎)", "crystals": 6, "check": lambda d: max(d["best_scores"].values() or [0]) >= 100},
    {"id": "master", "name": "Босс-мастер", "desc": "5 боссов (+12💎)", "crystals": 12, "check": lambda d: d["bosses_killed"] >= 5},
]


def _make_daily_quests(date_str):
    rng = random.Random(date_str)
    chosen = rng.sample(DAILY_QUEST_POOL, 3)
    return [
        {"id": q["id"], "type": q["type"], "target": q["target"], "prog": 0, "reward": q["reward"], "desc": q["desc"], "done": False}
        for q in chosen
    ]


def _default_progress():
    today_str = datetime.date.today().isoformat()
    return {
        "player_name": "Игрок",
        "crystals": 5,
        "best_scores": {"savanna": 0, "winter": 0, "mountains": 0, "swamp": 0, "steppe": 0, "jungle": 0, "volcano": 0, "desert": 0, "moon": 0, "cyber": 0, "reef": 0, "boss_rush": 0, "waves": 0},
        "best_wave": 0,
        "bosses_killed": 0,
        "boss_kills_by_kind": {},
        "duel_wins": 0,
        "total_birds": 0,
        "unlocked_skins": ["default"],
        "equipped_skin": "default",
        "unlocked_trails": ["default"],
        "equipped_trail": "default",
        "unlocked_auras": ["none"],
        "equipped_aura": "none",
        "unlocked_crosshairs": ["default"],
        "equipped_crosshair": "default",
        "unlocked_crit_fx": ["gold"],
        "equipped_crit_fx": "gold",
        "achievements": [],
        "daily_date": today_str,
        "daily_quests": _make_daily_quests(today_str),
        "daily_challenge_date": today_str,
        "daily_challenge_best": 0,
        "daily_challenge_claimed": [],
        "control_layout": "classic",
        "btn_scale": "normal",
        "auto_fire": False,
        "show_fire_btn": False,
        "custom_btns": {k: list(v) for k, v in DEFAULT_CUSTOM_BTNS.items()},
    }


progress_data = _default_progress()


_running_app = None


def _get_save_path():
    try:
        app = _running_app
        if app is None:
            get_app = getattr(App, "get_running_app", None)
            app = get_app() if callable(get_app) else None
        if app is not None and getattr(app, "user_data_dir", None):
            os.makedirs(app.user_data_dir, exist_ok=True)
            return os.path.join(app.user_data_dir, "ele_save.json")
    except Exception:
        pass
    if IS_ANDROID:
        for env_key in ("ANDROID_PRIVATE", "ANDROID_APP_PATH"):
            try:
                priv = os.environ.get(env_key)
                if priv and os.path.isdir(priv) and os.access(priv, os.W_OK):
                    return os.path.join(priv, "ele_save.json")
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
    global progress_data, auto_fire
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
                pn = str(raw.get("player_name", "Игрок")).strip()[:14]
                d["player_name"] = pn if pn else "Игрок"
                d["crystals"] = max(0, int(raw.get("crystals", 5)))
                d["best_wave"] = max(0, int(raw.get("best_wave", 0)))
                d["bosses_killed"] = max(0, int(raw.get("bosses_killed", 0)))
                bkb = raw.get("boss_kills_by_kind", {})
                if isinstance(bkb, dict):
                    d["boss_kills_by_kind"] = {str(k): max(0, int(v)) for k, v in bkb.items() if isinstance(v, (int, float))}
                d["duel_wins"] = max(0, int(raw.get("duel_wins", 0)))
                d["total_birds"] = max(0, int(raw.get("total_birds", 0)))
                us = [s for s in raw.get("unlocked_skins", []) if s in SKIN_IDS]
                if "default" not in us:
                    us.insert(0, "default")
                d["unlocked_skins"] = us
                eq = raw.get("equipped_skin", "default")
                d["equipped_skin"] = eq if eq in us else "default"
                ut = [tr for tr in raw.get("unlocked_trails", []) if tr in TRAIL_IDS]
                if "default" not in ut:
                    ut.insert(0, "default")
                d["unlocked_trails"] = ut
                eqt = raw.get("equipped_trail", "default")
                d["equipped_trail"] = eqt if eqt in ut else "default"
                ua = [au for au in raw.get("unlocked_auras", []) if au in AURA_IDS]
                if "none" not in ua:
                    ua.insert(0, "none")
                d["unlocked_auras"] = ua
                eqa = raw.get("equipped_aura", "none")
                d["equipped_aura"] = eqa if eqa in ua else "none"
                uc = [ch for ch in raw.get("unlocked_crosshairs", []) if ch in CROSSHAIR_IDS]
                if "default" not in uc:
                    uc.insert(0, "default")
                d["unlocked_crosshairs"] = uc
                eqc = raw.get("equipped_crosshair", "default")
                d["equipped_crosshair"] = eqc if eqc in uc else "default"
                ucf = [cf for cf in raw.get("unlocked_crit_fx", []) if cf in CRIT_FX_IDS]
                if "gold" not in ucf:
                    ucf.insert(0, "gold")
                d["unlocked_crit_fx"] = ucf
                eqcf = raw.get("equipped_crit_fx", "gold")
                d["equipped_crit_fx"] = eqcf if eqcf in ucf else "gold"
                d["achievements"] = [a for a in raw.get("achievements", []) if isinstance(a, str)]
                today_str = datetime.date.today().isoformat()
                if raw.get("daily_date") == today_str and isinstance(raw.get("daily_quests"), list) and len(raw.get("daily_quests")) == 3:
                    d["daily_date"] = today_str
                    d["daily_quests"] = raw["daily_quests"]
                if raw.get("daily_challenge_date") == today_str:
                    d["daily_challenge_date"] = today_str
                    d["daily_challenge_best"] = max(0, int(raw.get("daily_challenge_best", 0)))
                    dc_cl = raw.get("daily_challenge_claimed", [])
                    if isinstance(dc_cl, list):
                        d["daily_challenge_claimed"] = [int(x) for x in dc_cl if isinstance(x, (int, float))]
                cl = raw.get("control_layout", "classic")
                d["control_layout"] = cl if cl in CTRL_LAYOUTS else "classic"
                bs_k = raw.get("btn_scale", "normal")
                d["btn_scale"] = bs_k if bs_k in CTRL_SCALE_MAP else "normal"
                d["auto_fire"] = bool(raw.get("auto_fire", False))
                d["show_fire_btn"] = bool(raw.get("show_fire_btn", False))
                cb_raw = raw.get("custom_btns")
                if isinstance(cb_raw, dict):
                    for bk, bpos in DEFAULT_CUSTOM_BTNS.items():
                        v = cb_raw.get(bk)
                        if isinstance(v, list) and len(v) == 2:
                            try:
                                d["custom_btns"][bk] = [max(0.06, min(0.94, float(v[0]))), max(0.16, min(0.93, float(v[1])))]
                            except (TypeError, ValueError):
                                pass
    except Exception:
        pass
    progress_data = d
    auto_fire = bool(d.get("auto_fire", False))
    return d


def _sync_loaded_profile_to_player():
    changed = False
    for ach in ACHIEVEMENTS:
        if ach["id"] not in progress_data["achievements"] and ach["check"](progress_data):
            progress_data["achievements"].append(ach["id"])
            progress_data["crystals"] = progress_data.get("crystals", 0) + ach.get("crystals", 5)
            changed = True
    if "players" in globals() and players and net_mode == "solo":
        pn = str(progress_data.get("player_name", "Игрок")).strip()[:14]
        players[0]["name"] = pn if pn else "Игрок"
        players[0]["skin"] = progress_data.get("equipped_skin", "default")
        players[0]["trail"] = progress_data.get("equipped_trail", "default")
        players[0]["aura"] = progress_data.get("equipped_aura", "none")
        players[0]["crosshair"] = progress_data.get("equipped_crosshair", "default")
        players[0]["crit_fx"] = progress_data.get("equipped_crit_fx", "gold")
    if changed:
        save_progress()


def save_progress():
    try:
        path = _get_save_path()
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(progress_data, f, ensure_ascii=False, indent=2)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
        os.replace(tmp_path, path)
    except Exception:
        pass


def ensure_daily_quests():
    today_str = datetime.date.today().isoformat()
    changed = False
    if progress_data.get("daily_date") != today_str or not isinstance(progress_data.get("daily_quests"), list):
        progress_data["daily_date"] = today_str
        progress_data["daily_quests"] = _make_daily_quests(today_str)
        changed = True
    if progress_data.get("daily_challenge_date") != today_str:
        progress_data["daily_challenge_date"] = today_str
        progress_data["daily_challenge_best"] = 0
        progress_data["daily_challenge_claimed"] = []
        changed = True
    if changed:
        save_progress()


def advance_daily_quest(qtype, amount=1, announce=True):
    if net_mode == "client" and qtype not in ("duel_win", "boss"):
        pass
    ensure_daily_quests()
    changed = False
    for q in progress_data.get("daily_quests", []):
        if q.get("type") == qtype and not q.get("done"):
            q["prog"] = min(q["target"], q.get("prog", 0) + amount)
            changed = True
            if q["prog"] >= q["target"]:
                q["done"] = True
                rew = int(q.get("reward", 5))
                progress_data["crystals"] = progress_data.get("crystals", 0) + rew
                if announce:
                    floating_texts.append({"x": win_w / 2, "y": win_h * 0.24, "text": f"КВЕСТ ВЫПОЛНЕН! +{rew} 💎", "color": "#4CC9F0", "life": 45})
                    play_sfx("coin")
    if changed:
        save_progress()


def check_progress_unlocks(announce=True):
    changed = False
    d = progress_data
    for ach in ACHIEVEMENTS:
        aid = ach["id"]
        if aid not in d["achievements"] and ach["check"](d):
            d["achievements"].append(aid)
            rew = int(ach.get("crystals", 5))
            d["crystals"] = d.get("crystals", 0) + rew
            changed = True
            if announce:
                floating_texts.append({"x": win_w / 2, "y": win_h * 0.34, "text": f"ДОСТИЖЕНИЕ: {ach['name']} +{rew}💎!", "color": "#7AE582", "life": 45})
                play_sfx("coin")
    if changed:
        save_progress()


def record_score_progress():
    global new_record_flag
    if net_mode == "client":
        return
    key = "waves" if (waves_mode or room_mode == "waves") else ("boss_rush" if boss_rush_mode else cur_level)
    if score > progress_data["best_scores"].get(key, 0):
        if not new_record_flag and progress_data["best_scores"].get(key, 0) > 0:
            floating_texts.append({"x": win_w / 2, "y": win_h * 0.22, "text": "НОВЫЙ РЕКОРД!", "color": "#FFD700", "life": 40})
        new_record_flag = True
        progress_data["best_scores"][key] = score
        save_progress()
    if daily_challenge_mode and net_mode == "solo":
        ensure_daily_quests()
        dc_changed = False
        if score > progress_data.get("daily_challenge_best", 0):
            progress_data["daily_challenge_best"] = score
            dc_changed = True
        claimed = progress_data.setdefault("daily_challenge_claimed", [])
        for th, rew in DAILY_MILESTONES:
            if score >= th and th not in claimed:
                claimed.append(th)
                progress_data["crystals"] = progress_data.get("crystals", 0) + rew
                dc_changed = True
                floating_texts.append({"x": win_w / 2, "y": win_h * 0.29, "text": f"ЗАБЕГ ДНЯ {th}+! +{rew}💎", "color": "#4CC9F0", "life": 45})
                play_sfx("coin")
        if dc_changed:
            save_progress()
    check_progress_unlocks(announce=True)


def buy_or_equip_cosmetic(cat, cid):
    if cat == "skin":
        meta = SKIN_BY_ID.get(cid)
        u_key, e_key, p_key = "unlocked_skins", "equipped_skin", "skin"
    elif cat == "trail":
        meta = TRAIL_BY_ID.get(cid)
        u_key, e_key, p_key = "unlocked_trails", "equipped_trail", "trail"
    elif cat == "aura":
        meta = AURA_BY_ID.get(cid)
        u_key, e_key, p_key = "unlocked_auras", "equipped_aura", "aura"
    elif cat == "crosshair":
        meta = CROSSHAIR_BY_ID.get(cid)
        u_key, e_key, p_key = "unlocked_crosshairs", "equipped_crosshair", "crosshair"
    elif cat == "crit_fx":
        meta = CRIT_FX_BY_ID.get(cid)
        u_key, e_key, p_key = "unlocked_crit_fx", "equipped_crit_fx", "crit_fx"
    else:
        return False
    if meta is None:
        return False
    unlocked_list = progress_data.setdefault(u_key, [])
    if cid not in unlocked_list:
        cost = int(meta.get("cost", 0))
        if progress_data.get("crystals", 0) < cost:
            return False
        progress_data["crystals"] -= cost
        unlocked_list.append(cid)
        play_sfx("coin")
    progress_data[e_key] = cid
    save_progress()
    with net_lock:
        lp = get_local_player()
        lp[p_key] = cid
    if net_mode == "client":
        lan_send_client({"type": "set_cosmetic", "cat": cat, "cid": cid})
    elif net_mode == "host":
        lan_broadcast_lobby()
    return True


def equip_skin(skin_id):
    return buy_or_equip_cosmetic("skin", skin_id)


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
    elif name == "tesla":
        n = int(sr * 0.16)
        for i in range(n):
            p = i / n
            f = 540 - 220 * p + 60 * math.sin(40 * p)
            out.append(0.30 * (1.0 - p * 0.6) * (0.6 * math.sin(2 * math.pi * f * (i / sr)) + 0.4 * random.uniform(-1, 1)))
    elif name == "harpoon":
        n = int(sr * 0.17)
        for i in range(n):
            p = i / n
            f = 240 + 180 * (1.0 - p)
            out.append(0.34 * (1.0 - p * 0.75) * (0.55 * math.sin(2 * math.pi * f * (i / sr)) + 0.45 * random.uniform(-1, 1)))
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
        for name in ("jump", "spear", "bow", "rifle", "shotgun", "boomerang", "rocket", "tesla", "harpoon", "boom", "coin", "hit", "boss", "roar"):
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
    elif track == "swamp":
        notes = [220.0, 261.63, 293.66, 349.23, 329.63, 293.66, 246.94, 220.0]
        bass = 110.0
    elif track == "steppe":
        notes = [261.63, 329.63, 392.0, 440.0, 523.25, 440.0, 392.0, 329.63]
        bass = 130.81
    elif track == "jungle":
        notes = [246.94, 293.66, 369.99, 440.0, 369.99, 329.63, 293.66, 246.94]
        bass = 123.47
    elif track == "volcano":
        notes = [196.0, 233.08, 261.63, 311.13, 293.66, 261.63, 233.08, 196.0]
        bass = 98.0
    elif track == "desert":
        notes = [220.0, 233.08, 293.66, 329.63, 349.23, 329.63, 293.66, 233.08]
        bass = 110.0
    elif track == "moon":
        notes = [329.63, 440.0, 493.88, 659.25, 587.33, 493.88, 440.0, 392.0]
        bass = 164.81
    elif track == "cyber":
        notes = [293.66, 349.23, 440.0, 587.33, 523.25, 440.0, 392.0, 349.23]
        bass = 146.83
    elif track == "reef":
        notes = [261.63, 329.63, 392.0, 493.88, 440.0, 392.0, 329.63, 293.66]
        bass = 130.81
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
        for name in ("menu", "savanna", "winter", "mountains", "swamp", "steppe", "jungle", "volcano", "desert", "moon", "cyber", "reef"):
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
    if is_pvp_room() and net_mode != "solo" and p is not None:
        lid = ANIMAL_TO_LVL.get(p.get("ele", "african"), cur_level)
        return LEVELS[lid]
    return LEVELS[cur_level]


def make_player(pid=0, is_host=True, team=None, ele=None, skin=None, name=None):
    ele_id = ele if ele in ANIMAL_TO_LVL else LEVELS[cur_level]["animal"]
    lvl = LEVELS[ANIMAL_TO_LVL.get(ele_id, cur_level)] if (is_pvp_room() and net_mode != "solo") else LEVELS[cur_level]
    tm = (pid % 2) if team is None else team
    sk = skin if skin in SKIN_IDS else (progress_data.get("equipped_skin", "default") if is_host else "default")
    if name:
        p_name = str(name)[:12]
    elif is_host:
        pn = progress_data.get("player_name", "Игрок")
        p_name = pn if pn and pn != "Игрок" else "Вы"
    else:
        p_name = "Вы" if pid == 0 else f"Друг {pid}"
    return {
        "id": pid,
        "name": p_name,
        "is_host": is_host,
        "team": tm,
        "ele": ele_id,
        "skin": sk,
        "trail": progress_data.get("equipped_trail", "default") if is_host else "default",
        "aura": progress_data.get("equipped_aura", "none") if is_host else "none",
        "crosshair": progress_data.get("equipped_crosshair", "default") if is_host else "default",
        "crit_fx": progress_data.get("equipped_crit_fx", "gold") if is_host else "gold",
        "gg_stage": 0,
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
        "crouch_timer": 0.0,
        "armor_lvl": 0,
        "ability_active": 0.0,
        "ability_cd": 0.0,
        "block_shield": False,
        "block_shield_cd": 0.0,
        "shield_timer": 0.0,
        "x2_timer": 0.0,
        "rapid_timer": 0.0,
        "fire_timer": 0.0,
        "combo": 0,
        "combo_timer": 0.0,
        "pet": False,
        "pet_kind": "",
        "pet_cd": 0.0,
        "chat_text": "",
        "chat_timer": 0.0,
        "aim_angle": -0.35,
        "recoil": 0.0,
        "flash_timer": 0,
        "gun_x": 200.0,
        "gun_y": 200.0,
        "down_timer": 0.0,
        "perks": {},
        "weapons": [
            {"unlocked": (i == 0), "ammo": w["max_ammo"], "cd_left": 0.0, "lvl": 1}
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
    if is_pvp_room() and net_mode != "solo" and p is not None and not menu_open:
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
crouch_btn_box = (0, 0, 0, 0)
fire_btn_box = (0, 0, 0, 0)
switch_btn_box = (0, 0, 0, 0)
reload_btn_box = (0, 0, 0, 0)
ability_btn_box = (0, 0, 0, 0)
block_shield_btn_box = (0, 0, 0, 0)
restart_btn_box = (0, 0, 0, 0)
go_menu_btn_box = (0, 0, 0, 0)
pause_menu_btn_box = (0, 0, 0, 0)
shop_close_box = (0, 0, 0, 0)
sound_btn_box = (0, 0, 0, 0)
music_btn_box = (0, 0, 0, 0)
auto_btn_box = (0, 0, 0, 0)
chat_btn_box = (0, 0, 0, 0)
emote_boxes = {}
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
weather_particles = [
    {
        "x": random.uniform(0.0, 1.0),
        "y": random.uniform(0.0, 1.0),
        "l": random.uniform(0.6, 1.4),
    }
    for _ in range(55)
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


def make_bird(start_x=None, gold=None, kind=None):
    if kind is None:
        if gold:
            b_kind = "gold"
        else:
            r = random.random()
            if r < (0.55 if round_mod == "gold_rush" else 0.14):
                b_kind = "gold"
            elif r < 0.28:
                b_kind = "armored"
            elif r < 0.40:
                b_kind = "bomber"
            elif r < 0.52:
                b_kind = "swift"
            elif r < 0.62:
                b_kind = "pelican"
            else:
                b_kind = "normal"
    else:
        b_kind = kind
    is_gold = (b_kind == "gold")
    hp_val = 2 if b_kind == "armored" else 1
    v_base = random.uniform(0.004, 0.007)
    if is_gold:
        v_base *= 1.3
    elif b_kind == "swift":
        v_base *= 1.85
    elif b_kind == "pelican":
        v_base *= 0.85
    col_map = {
        "gold": "#FFD700",
        "armored": "#4CC9F0",
        "bomber": "#FF6B35",
        "swift": "#00F5D4",
        "pelican": "#FFF8E7",
    }
    return {
        "x": start_x if start_x is not None else random.uniform(1.05, 1.4),
        "y": random.uniform(0.24, 0.62),
        "v": v_base,
        "p": random.uniform(0, 6.28),
        "s": 1.25 if b_kind == "pelican" else (0.85 if b_kind == "swift" else random.uniform(0.85, 1.2)),
        "gold": is_gold,
        "kind": b_kind,
        "hp": hp_val,
        "max_hp": hp_val,
        "dropped": False,
        "color": col_map.get(b_kind, random.choice(["#3D2B1F", "#5C3D24", "#2B3A42", "#7A2E1D"])),
    }


def make_obstacle(start_x=1.25, duck=None):
    if duck is None:
        r_o = random.random()
        if r_o < 0.16:
            return {"x": start_x, "kind": "barrel", "duck": False, "hit": False, "broken": False}
        if r_o < 0.30:
            return {"x": start_x, "kind": "geyser", "duck": False, "hit": False, "broken": False}
        duck = (random.random() < 0.36)
    if duck:
        if cur_level == "cyber":
            kind = "duck_laser"
        elif cur_level == "reef":
            kind = "duck_torpedo"
        elif cur_level in ("winter", "mountains", "moon"):
            kind = "duck_ice"
        elif cur_level in ("volcano", "steppe", "desert"):
            kind = "duck_rock"
        else:
            kind = "duck_branch"
    else:
        kind = random.choice(LEVELS[cur_level]["obs_kinds"])
    return {
        "x": start_x,
        "kind": kind,
        "duck": bool(duck),
        "hit": False,
        "broken": False,
    }


def make_shield_target(kind=None):
    if kind is None:
        r = random.random()
        kind = "shield" if r < 0.24 else ("med" if r < 0.48 else ("fruit" if r < 0.68 else ("x2" if r < 0.86 else "bomb")))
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
duel_barriers = []
duel_crates = []
duel_round_time = 0.0
duel_crate_cd = 150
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
    global race_score, race_time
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
    race_score = [0, 0]
    race_time = 0.0
    duel_barriers.clear()
    duel_crates.clear()
    duel_round_time = 0.0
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
                "sk": p.get("skin", "default"),
            }
            for p in players
        ]
    _host_send_all({
        "type": "lobby",
        "level": cur_level,
        "rm": room_mode,
        "df": difficulty,
        "md": round_mod,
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
    if key in ("hp", "jump", "armor", "heal", "pet") or (key.startswith("pet_") and key[4:] in PET_BY_ID):
        return True
    if (key.startswith("w_") and key[2:].isdigit()) or (key.startswith("up_w_") and key[5:].isdigit()):
        idx_s = key[2:] if key.startswith("w_") else key[5:]
        return 0 <= int(idx_s) < len(WEAPONS)
    return False


def _handle_client_msg_on_host(pid, msg):
    mtype = msg.get("type")
    if mtype == "set_ele":
        ele = msg.get("ele")
        if isinstance(ele, str) and ele in ANIMAL_TO_LVL and is_pvp_room() and screen_mode != "playing":
            with net_lock:
                for pl in players:
                    if pl["id"] == pid:
                        pl["ele"] = ele
                        _reset_player_stats(pl)
                        break
            lan_broadcast_lobby()
        return
    if mtype == "set_cosmetic":
        cat = msg.get("cat")
        cid = msg.get("cid")
        if isinstance(cat, str) and isinstance(cid, str):
            ok_c = (
                (cat == "skin" and cid in SKIN_IDS)
                or (cat == "trail" and cid in TRAIL_IDS)
                or (cat == "aura" and cid in AURA_IDS)
                or (cat == "crosshair" and cid in CROSSHAIR_IDS)
                or (cat == "crit_fx" and cid in CRIT_FX_IDS)
            )
            if ok_c:
                with net_lock:
                    for pl in players:
                        if pl["id"] == pid:
                            pl[cat] = cid
                            break
                if screen_mode != "playing":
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
    if mtype == "set_name":
        nm = msg.get("name")
        sk = msg.get("skin")
        if isinstance(nm, str):
            clean = nm.strip()[:12]
            with net_lock:
                for pl in players:
                    if pl["id"] == pid:
                        if clean and clean != "Игрок":
                            pl["name"] = clean
                        if isinstance(sk, str) and sk in SKIN_IDS:
                            pl["skin"] = sk
                        break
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
        if mtype == "emote":
            txt = msg.get("txt")
            if isinstance(txt, str) and txt in QUICK_EMOTES:
                target["chat_text"] = txt
                target["chat_timer"] = 3.0
        elif mtype == "aim":
            ang = msg.get("ang")
            if isinstance(ang, (int, float)) and not isinstance(ang, bool) and math.isfinite(ang):
                target["aim_angle"] = float(ang)
        elif mtype == "jump":
            do_jump_p(target)
        elif mtype == "crouch":
            do_crouch_p(target)
        elif mtype == "ability":
            use_ability_p(target)
        elif mtype == "block_shield":
            use_block_shield_p(target)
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
    global race_score, race_time
    lan_stop()
    can_resume = False
    net_mode = "host"
    room_mode = mode if mode in ("coop", "duel", "waves", "race", "gungame") else "coop"
    duel_winner = -1
    duel_score = [0, 0]
    race_score = [0, 0]
    race_time = 0.0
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
            "df": difficulty,
            "md": round_mod,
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
        global players, screen_mode, menu_open, lan_status, pending_net_state, difficulty, round_mod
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
        _send_json_line(cs, client_send_lock, {
            "type": "set_name",
            "name": progress_data.get("player_name", "Игрок"),
            "skin": progress_data.get("equipped_skin", "default"),
        })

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
                            if msg.get("df") in DIFFS:
                                difficulty = msg["df"]
                            if msg.get("md") in MOD_NAMES:
                                round_mod = msg["md"]
                            ds = msg.get("ds")
                            if isinstance(ds, list) and len(ds) == 2:
                                duel_score = [int(ds[0]), int(ds[1])]
                            players = [
                                make_player(
                                    pl["id"],
                                    pl.get("is_host", False),
                                    team=pl.get("team", pl["id"] % 2),
                                    ele=pl.get("ele", LEVELS.get(cur_level, LEVELS["savanna"])["animal"]),
                                    skin=pl.get("sk", "default"),
                                    name=pl.get("name"),
                                )
                                for pl in msg.get("players", [])
                            ]
                            for pl in players:
                                if pl["name"] in ("Вы", "Хост", "") or pl["name"].startswith("Друг "):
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
                            if msg.get("df") in DIFFS:
                                difficulty = msg["df"]
                            if msg.get("md") in MOD_NAMES:
                                round_mod = msg["md"]
                            ds = msg.get("ds")
                            if isinstance(ds, list) and len(ds) == 2:
                                duel_score = [int(ds[0]), int(ds[1])]
                            players = [
                                make_player(
                                    pl["id"],
                                    pl.get("is_host", False),
                                    team=pl.get("team", pl["id"] % 2),
                                    ele=pl.get("ele", LEVELS.get(cur_level, LEVELS["savanna"])["animal"]),
                                    skin=pl.get("sk", "default"),
                                    name=pl.get("name"),
                                )
                                for pl in msg.get("players", [])
                            ]
                            for pl in players:
                                if pl["name"] in ("Вы", "Хост", "") or pl["name"].startswith("Друг "):
                                    pl["name"] = "Вы" if pl["id"] == local_pid else ("Хост" if pl["id"] == 0 else f"Друг {pl['id']}")
                        if msg.get("started"):
                            menu_open = False
                            screen_mode = "playing"
                            globals()["can_resume"] = True
                    elif mtype == "start":
                        cur_level = msg.get("level", cur_level)
                        room_mode = msg.get("rm", room_mode)
                        if msg.get("df") in DIFFS:
                            difficulty = msg["df"]
                        if msg.get("md") in MOD_NAMES:
                            round_mod = msg["md"]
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
            "df": difficulty,
            "md": round_mod,
            "dw": duel_winner,
            "ds": list(duel_score),
            "rs": list(race_score),
            "rt": round(race_time, 1),
            "drt": round(duel_round_time, 1),
            "sc": score,
            "shk": shake_timer,
            "smg": round(shake_mag, 1),
            "ksb": kills_since_boss,
            "bi": boss_index,
            "bb": boss_banner if boss_banner_timer > 0 else "",
            "bbt": boss_banner_timer,
            "wv": wave_num,
            "wvl": wave_enemies_left,
            "wvt": wave_enemies_total,
            "wvb": round(wave_break_timer, 1),
            "go": game_over,
            "pl": [
                {
                    "id": p["id"],
                    "ih": int(p["is_host"]),
                    "nm": p["name"],
                    "em": p.get("chat_text", "") if p.get("chat_timer", 0.0) > 0.0 else "",
                    "tm": p.get("team", 0),
                    "el": p.get("ele", "african"),
                    "sk": p.get("skin", "default"),
                    "tr": p.get("trail", "default"),
                    "au": p.get("aura", "none"),
                    "cfx": p.get("crit_fx", "gold"),
                    "gg": int(p.get("gg_stage", 0)),
                    "pt": int(p.get("pet", False)),
                    "pkd": p.get("pet_kind", ""),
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
                    "cr": round(p.get("crouch_timer", 0.0), 2),
                    "ar": p["armor_lvl"],
                    "aa": round(p["ability_active"], 2),
                    "ac": round(p["ability_cd"], 2),
                    "bs": int(bool(p.get("block_shield", False))),
                    "bsc": round(p.get("block_shield_cd", 0.0), 2),
                    "sh": round(p["shield_timer"], 2),
                    "x2": round(p.get("x2_timer", 0.0), 1),
                    "rp2": round(p.get("rapid_timer", 0.0), 1),
                    "fr2": round(p.get("fire_timer", 0.0), 1),
                    "aim": round(p["aim_angle"], 3),
                    "rec": round(p["recoil"], 1),
                    "fl": p["flash_timer"],
                    "dt": round(p["down_timer"], 1),
                    "pk": p.get("perks", {}),
                    "wp": [[int(w["unlocked"]), w["ammo"], round(w["cd_left"], 2), int(w.get("lvl", 1))] for w in p["weapons"]],
                    "up": [
                        p["ele_upg"]["hp"]["lvl"], p["ele_upg"]["hp"]["cost"],
                        p["ele_upg"]["jump"]["lvl"], p["ele_upg"]["jump"]["cost"],
                        p["ele_upg"]["armor"]["lvl"], p["ele_upg"]["armor"]["cost"],
                    ],
                }
                for p in players
            ],
            "br": [
                [round(b["x"], 4), round(b["y"], 4), round(b["v"], 4), round(b["p"], 2), round(b["s"], 2), int(b["gold"]), b["color"], b.get("kind", "normal"), int(b.get("hp", 1))]
                for b in birds
            ],
            "ob": [
                [round(o["x"], 4), o["kind"], int(o["hit"]), int(o["broken"]), int(o.get("duck", False))]
                for o in obstacles
            ],
            "st": [
                [round(s["x"], 4), round(s["y"], 4), round(s["p"], 2), s.get("kind", "shield")]
                for s in shield_targets
            ],
            "db": [
                [round(b["x"], 3), b["team"], b["hp"], b["max_hp"]]
                for b in duel_barriers
            ],
            "dc": [
                [round(c["x"], 3), round(c["y"], 3), c["kind"], round(c["p"], 2)]
                for c in duel_crates
            ],
            "iv": None if invasion is None else {
                "k": invasion["kind"], "x": round(invasion["x"], 4), "y": round(invasion["y"], 4),
                "hp": invasion["hp"], "mhp": invasion["max_hp"], "ph": round(invasion.get("phase", 0.0), 2),
                "hf": invasion.get("hit_flash", 0),
            },
            "bs": None if boss is None else {
                "k": boss["kind"], "m": boss["mode"], "nm": boss["name"], "fx": boss["fx_col"],
                "x": round(boss["x"], 4), "y": round(boss["y"], 4),
                "hp": boss["hp"], "mhp": boss["max_hp"], "tr": boss["tier"],
                "ph": round(boss["phase"], 2), "hf": boss["hit_flash"],
                "st": boss["state"], "stt": boss["state_timer"],
            },
            "pr": [
                [round(pr["x"] / W, 4), round(pr["y"] / H, 4), round(pr["vx"] / W, 5), round(pr["vy"] / H, 5), pr["kind"], round(pr.get("spin", 0.0), 2), pr.get("trail", "default"), int(pr.get("w_lvl", 1))]
                for pr in projectiles
            ],
            "la": [
                [round(a["x1"] / W, 4), round(a["y1"] / H, 4), round(a["x2"] / W, 4), round(a["y2"] / H, 4)]
                for a in lightning_arcs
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
    global pending_net_state, t, cur_level, room_mode, duel_winner, duel_score, duel_round_time, score, kills_since_boss, boss_index
    global boss_banner, boss_banner_timer, game_over, boss, shake_timer, shake_mag, difficulty, round_mod
    global waves_mode, wave_num, wave_enemies_left, wave_enemies_total, wave_break_timer, race_score, race_time, invasion
    with net_lock:
        pkt = pending_net_state
        pending_net_state = None
    if pkt is None:
        return
    prev_score = score
    prev_bbt = boss_banner_timer
    prev_ex_len = len(explosions)
    prev_had_boss = (boss is not None)
    prev_boss_kind = boss["kind"] if boss is not None else None
    prev_go = game_over

    t = float(pkt.get("t", t))
    cur_level = pkt.get("lvl", cur_level)
    room_mode = pkt.get("rm", room_mode)
    waves_mode = (room_mode == "waves")
    wave_num = int(pkt.get("wv", wave_num))
    wave_enemies_left = int(pkt.get("wvl", wave_enemies_left))
    wave_enemies_total = int(pkt.get("wvt", wave_enemies_total))
    wave_break_timer = float(pkt.get("wvb", wave_break_timer))
    if pkt.get("df") in DIFFS:
        difficulty = pkt["df"]
    if pkt.get("md") in MOD_NAMES:
        round_mod = pkt["md"]
    duel_winner = int(pkt.get("dw", -1))
    ds = pkt.get("ds")
    if isinstance(ds, list) and len(ds) == 2:
        duel_score = [int(ds[0]), int(ds[1])]
    rs = pkt.get("rs")
    if isinstance(rs, list) and len(rs) == 2:
        race_score = [int(rs[0]), int(rs[1])]
    race_time = float(pkt.get("rt", race_time))
    duel_round_time = float(pkt.get("drt", 0.0))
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
            name=sp.get("nm"),
        )
        pl["pet"] = bool(sp.get("pt", 0))
        pl["pet_kind"] = str(sp.get("pkd", "falcon" if pl["pet"] else ""))
        pl["trail"] = str(sp.get("tr", "default"))
        pl["aura"] = str(sp.get("au", "none"))
        pl["crit_fx"] = str(sp.get("cfx", "gold"))
        pl["gg_stage"] = int(sp.get("gg", 0))
        pl["combo"] = int(sp.get("cb", 0))
        pl["chat_text"] = str(sp.get("em", ""))
        pl["chat_timer"] = 1.0 if pl["chat_text"] else 0.0
        if not sp.get("nm"):
            pl["name"] = "Вы" if pid == local_pid else ("Хост" if pid == 0 else f"Друг {pid}")
        if is_pvp_room():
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
        pl["crouch_timer"] = float(sp.get("cr", 0.0))
        pl["armor_lvl"] = int(sp["ar"])
        pl["ability_active"] = float(sp["aa"])
        pl["ability_cd"] = float(sp["ac"])
        pl["block_shield"] = bool(sp.get("bs", 0))
        pl["block_shield_cd"] = float(sp.get("bsc", 0.0))
        pl["shield_timer"] = float(sp["sh"])
        pl["x2_timer"] = float(sp.get("x2", 0.0))
        pl["rapid_timer"] = float(sp.get("rp2", 0.0))
        pl["fire_timer"] = float(sp.get("fr2", 0.0))
        pl["aim_angle"] = float(sp["aim"])
        pl["recoil"] = float(sp["rec"])
        pl["perks"] = dict(sp.get("pk", {})) if isinstance(sp.get("pk"), dict) else {}
        pl["flash_timer"] = int(sp["fl"])
        pl["down_timer"] = float(sp.get("dt", 0.0))
        wps = sp.get("wp", [])
        for i in range(min(len(pl["weapons"]), len(wps))):
            pl["weapons"][i]["unlocked"] = bool(wps[i][0])
            pl["weapons"][i]["ammo"] = int(wps[i][1])
            pl["weapons"][i]["cd_left"] = float(wps[i][2])
            if len(wps[i]) > 3:
                pl["weapons"][i]["lvl"] = max(1, min(3, int(wps[i][3])))
        up = sp.get("up", [])
        if len(up) == 6:
            pl["ele_upg"]["hp"]["lvl"], pl["ele_upg"]["hp"]["cost"] = int(up[0]), int(up[1])
            pl["ele_upg"]["jump"]["lvl"], pl["ele_upg"]["jump"]["cost"] = int(up[2]), int(up[3])
            pl["ele_upg"]["armor"]["lvl"], pl["ele_upg"]["armor"]["cost"] = int(up[4]), int(up[5])
        new_players.append(pl)
    if new_players:
        players[:] = new_players

    birds[:] = [
        {"x": b[0], "y": b[1], "v": b[2], "p": b[3], "s": b[4], "gold": bool(b[5]), "color": b[6], "kind": b[7] if len(b) > 7 else "normal", "hp": b[8] if len(b) > 8 else 1, "max_hp": 2 if (len(b) > 7 and b[7] == "armored") else 1, "dropped": False}
        for b in pkt.get("br", [])
    ]
    obstacles[:] = [
        {"x": o[0], "kind": o[1], "hit": bool(o[2]), "broken": bool(o[3]), "duck": bool(o[4]) if len(o) > 4 else str(o[1]).startswith("duck_")}
        for o in pkt.get("ob", [])
    ]
    shield_targets[:] = [
        {"x": s[0], "y": s[1], "p": s[2], "kind": s[3] if len(s) > 3 else "shield"}
        for s in pkt.get("st", [])
    ]
    duel_barriers[:] = [
        {"x": b[0], "team": int(b[1]), "hp": int(b[2]), "max_hp": int(b[3])}
        for b in pkt.get("db", [])
    ]
    duel_crates[:] = [
        {"x": c[0], "y": c[1], "kind": c[2], "p": c[3]}
        for c in pkt.get("dc", [])
    ]
    iv = pkt.get("iv")
    if iv is None:
        invasion = None
    else:
        invasion = {
            "kind": iv["k"], "x": iv["x"], "y": iv["y"],
            "hp": iv["hp"], "max_hp": iv["mhp"], "phase": iv.get("ph", 0.0), "hit_flash": iv.get("hf", 0),
        }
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
        {"x": p[0] * W, "y": p[1] * H, "vx": p[2] * W, "vy": p[3] * H, "kind": p[4], "spin": p[5] if len(p) > 5 else 0.0, "trail": p[6] if len(p) > 6 else "default", "w_lvl": p[7] if len(p) > 7 else 1}
        for p in pkt.get("pr", [])
    ]
    lightning_arcs[:] = [
        {"x1": a[0] * W, "y1": a[1] * H, "x2": a[2] * W, "y2": a[3] * H, "life": 4}
        for a in pkt.get("la", [])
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
    if prev_had_boss and boss is None and not game_over and score >= prev_score and score > 0:
        progress_data["bosses_killed"] += 1
        if prev_boss_kind:
            bkb = progress_data.setdefault("boss_kills_by_kind", {})
            bkb[prev_boss_kind] = bkb.get(prev_boss_kind, 0) + 1
        progress_data["crystals"] = progress_data.get("crystals", 0) + 2
        save_progress()
        advance_daily_quest("boss", 1, announce=True)
        check_progress_unlocks(announce=True)
    if not prev_go and game_over and room_mode in ("duel", "race", "gungame") and duel_winner >= 0:
        lp = get_local_player()
        if lp.get("team", 0) == duel_winner:
            progress_data["duel_wins"] += 1
            progress_data["crystals"] = progress_data.get("crystals", 0) + 2
            save_progress()
            advance_daily_quest("duel_win", 1, announce=True)
            check_progress_unlocks(announce=True)


def is_protected_p(p):
    return p["invuln"] > 0 or p["shield_timer"] > 0.0 or p["ability_active"] > 0.0


def _reset_player_stats(p):
    lvl = get_player_lvl(p)
    p["cur_w"] = 0
    p["gg_stage"] = 0
    is_duel_m = (is_pvp_room() and net_mode != "solo")
    p["coins"] = 25 if boss_rush_mode else (12 if is_duel_m else 0)
    p["max_hp"] = lvl["base_hp"]
    p["hp"] = lvl["base_hp"]
    p["invuln"] = 0
    p["reloading"] = False
    p["reload_prog"] = 0.0
    p["jump_y"] = 0.0
    p["jump_vy"] = 0.0
    p["jump_power"] = 15.5
    p["jumps_left"] = lvl["max_jumps"]
    p["crouch_timer"] = 0.0
    p["armor_lvl"] = 0
    p["ability_active"] = 0.0
    p["ability_cd"] = 0.0
    p["block_shield"] = False
    p["block_shield_cd"] = 0.0
    p["shield_timer"] = 0.0
    p["x2_timer"] = 0.0
    p["rapid_timer"] = 0.0
    p["fire_timer"] = 0.0
    p["combo"] = 0
    p["combo_timer"] = 0.0
    p["pet"] = False
    p["pet_kind"] = ""
    p["pet_cd"] = 0.0
    p["chat_text"] = ""
    p["chat_timer"] = 0.0
    p["recoil"] = 0.0
    p["flash_timer"] = 0
    p["down_timer"] = 0.0
    p["perks"] = {}
    if room_mode in ("duel", "race", "gungame") and net_mode != "solo":
        p["aim_angle"] = ((math.pi + 0.18) if is_pvp_room() and p.get("team", 0) == 1 else -0.35)
        p["scarf"] = "#2A9D8F" if p.get("team", 0) == 0 else "#E63946"
    else:
        p["aim_angle"] = -0.35
        p["scarf"] = PLAYER_COLORS[p["id"] % len(PLAYER_COLORS)]
    for i, w in enumerate(WEAPONS):
        p["weapons"][i]["unlocked"] = (i == 0)
        p["weapons"][i]["ammo"] = w["max_ammo"]
        p["weapons"][i]["cd_left"] = 0.0
        p["weapons"][i]["lvl"] = 1
    for k, base_cost in [("hp", 5), ("jump", 6), ("armor", 10)]:
        p["ele_upg"][k]["lvl"] = 0
        p["ele_upg"][k]["cost"] = base_cost


def spawn_boss():
    global boss, boss_index, kills_since_boss, boss_banner, boss_banner_timer
    if rematch_boss_kind:
        bdef = next((b for b in ALL_BOSSES_RUSH if b["kind"] == rematch_boss_kind), LEVEL_BOSSES[cur_level][0])
        tier = boss_index + 1
    else:
        blist = ALL_BOSSES_RUSH if boss_rush_mode else LEVEL_BOSSES[cur_level]
        bdef = blist[boss_index % len(blist)]
        tier = boss_index // len(blist) + 1
    boss_index += 1
    kills_since_boss = 0

    max_bhp = max(6, int(round((bdef["hp"] + (tier - 1) * bdef["hp_step"]) * DIFFS[difficulty]["boss_hp"])))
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
        "burn_timer": 0.0,
        "burn_tick": 0.0,
        "state": "enter",
        "state_timer": 0,
        "attacks_done": 0,
        "burst_left": 0,
        "burst_cd": 0,
        "charge_hit": False,
        "did_sweep": False,
        "sweep_pending": False,
    }
    boss_banner = f"РЕВАНШ {tier}: {boss['name']}!" if rematch_boss_kind else (f"БОСС {boss_index}: {boss['name']}!" if boss_rush_mode else f"БОСС: {boss['name']}!")
    boss_banner_timer = 75
    play_sfx("boss")
    trigger_vibrate(60)


def reset_game(keep_players=False):
    global score, game_over, paused, shop_open, obstacle_cd, t, can_resume, duel_winner, new_record_flag
    global kills_since_boss, boss_index, boss, boss_banner, boss_banner_timer, shield_spawn_cd
    global duel_round_time, duel_crate_cd, perk_choices, event_cd, event_timer, event_kind, lightning_timer
    global wave_num, wave_enemies_left, wave_enemies_total, wave_break_timer, race_time, lightning_arcs, race_score, invasion

    lvl = LEVELS[cur_level]
    score = 0
    new_record_flag = False
    game_over = False
    paused = False
    shop_open = False
    perk_choices = []
    event_cd = 420
    event_timer = 0
    event_kind = ""
    lightning_timer = 0
    lightning_arcs.clear()
    invasion = None
    can_resume = True
    duel_winner = -1
    duel_round_time = 0.0
    race_score = [0, 0]
    race_time = 0.0
    duel_crate_cd = 150
    obstacle_cd = 60
    t = 0.0
    shield_spawn_cd = 240
    wave_num = 1
    wave_enemies_total = 8
    wave_enemies_left = 8
    wave_break_timer = 0.0

    kills_since_boss = 0
    boss_index = 0
    boss = None
    boss_banner = ""
    boss_banner_timer = 0

    if not keep_players:
        players[:] = [make_player(0, True)]
    for p in players:
        _reset_player_stats(p)
        if rematch_boss_kind or boss_rush_mode:
            p["coins"] = max(p["coins"], 25)
        elif waves_mode or room_mode == "waves":
            p["coins"] = max(p["coins"], 12)
        if daily_challenge_mode:
            dc = get_daily_challenge()
            if dc["rule"] == "spear_only":
                p["weapons"][0]["lvl"] = 2
            elif dc["rule"] == "rich_start":
                p["coins"] += 35
                p["block_shield"] = True
            elif dc["rule"] == "fragile_speed":
                p["max_hp"] = max(35, int(round(p["max_hp"] * 0.6)))
                p["hp"] = p["max_hp"]

    birds[:] = [make_bird(random.uniform(0.2, 1.1)) for _ in range(5)]
    is_duel_m = (is_pvp_room() and net_mode != "solo")
    obstacles[:] = [] if (is_duel_m or waves_mode or room_mode == "waves") else [make_obstacle(1.3)]
    duel_barriers.clear()
    duel_crates.clear()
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
    global cur_level, menu_open, screen_mode, can_resume, boss_rush_mode, waves_mode, rematch_boss_kind, daily_challenge_mode
    if level_id in LEVELS:
        if net_mode != "solo":
            lan_stop()
        boss_rush_mode = False
        waves_mode = False
        daily_challenge_mode = False
        rematch_boss_kind = None
        cur_level = level_id
        menu_open = False
        screen_mode = "playing"
        reset_game(keep_players=False)


def start_daily_challenge(date_str=None):
    global cur_level, menu_open, screen_mode, can_resume, boss_rush_mode, waves_mode, rematch_boss_kind
    global daily_challenge_mode, difficulty, round_mod, boss_banner, boss_banner_timer
    if net_mode != "solo":
        lan_stop()
    dc = get_daily_challenge(date_str)
    daily_challenge_mode = True
    boss_rush_mode = False
    waves_mode = False
    rematch_boss_kind = None
    cur_level = dc["level"]
    difficulty = dc["diff"]
    round_mod = dc["mod"]
    menu_open = False
    screen_mode = "playing"
    reset_game(keep_players=False)
    boss_banner = f"ЗАБЕГ ДНЯ: {dc['rule_name']}"
    boss_banner_timer = 75


def start_boss_rush():
    global cur_level, menu_open, screen_mode, can_resume, boss_rush_mode, waves_mode, rematch_boss_kind, daily_challenge_mode
    if net_mode != "solo":
        lan_stop()
    boss_rush_mode = True
    waves_mode = False
    daily_challenge_mode = False
    rematch_boss_kind = None
    cur_level = "savanna"
    menu_open = False
    screen_mode = "playing"
    reset_game(keep_players=False)
    spawn_boss()


def start_boss_rematch(boss_kind):
    global cur_level, menu_open, screen_mode, can_resume, boss_rush_mode, waves_mode, rematch_boss_kind, daily_challenge_mode
    if net_mode != "solo":
        lan_stop()
    target_lvl = cur_level
    for lid, blist in LEVEL_BOSSES.items():
        if any(b["kind"] == boss_kind for b in blist):
            target_lvl = lid
            break
    boss_rush_mode = False
    waves_mode = False
    daily_challenge_mode = False
    rematch_boss_kind = boss_kind
    cur_level = target_lvl
    menu_open = False
    screen_mode = "playing"
    reset_game(keep_players=False)
    spawn_boss()


def start_waves_mode(level_id=None):
    global cur_level, menu_open, screen_mode, can_resume, boss_rush_mode, waves_mode, rematch_boss_kind, daily_challenge_mode
    global boss_banner, boss_banner_timer
    if net_mode != "solo":
        lan_stop()
    boss_rush_mode = False
    waves_mode = True
    daily_challenge_mode = False
    rematch_boss_kind = None
    if level_id in LEVELS:
        cur_level = level_id
    menu_open = False
    screen_mode = "playing"
    reset_game(keep_players=False)
    boss_banner = "РЕЖИМ ВОЛН — ВОЛНА 1!"
    boss_banner_timer = 65


def lan_start_coop_game(reset_duel=False):
    global menu_open, screen_mode, can_resume, duel_score, race_score, race_time, daily_challenge_mode
    if net_mode != "host":
        return
    daily_challenge_mode = False
    if reset_duel:
        duel_score = [0, 0]
        race_score = [0, 0]
        race_time = 0.0
    menu_open = False
    screen_mode = "playing"
    can_resume = True
    reset_game(keep_players=True)
    _host_send_all({"type": "start", "level": cur_level, "rm": room_mode, "df": difficulty, "md": round_mod, "ds": list(duel_score)})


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


def apply_perk_p(p, perk_id):
    if perk_id not in PERK_BY_ID:
        return
    pks = p.setdefault("perks", {})
    pks[perk_id] = pks.get(perk_id, 0) + 1
    if perk_id == "titan":
        p["max_hp"] += 25
        p["hp"] = p["max_hp"]


def pick_perk(idx):
    global perk_choices
    if not (0 <= idx < len(perk_choices)):
        return
    pk = perk_choices[idx]
    p = get_local_player()
    apply_perk_p(p, pk["id"])
    perk_choices = []
    play_sfx("coin")
    ex, egy = _player_slot_pos(p)
    floating_texts.append({"x": ex, "y": egy - 120 * current_sc, "text": f"+{pk['name'].upper()}!", "color": pk["col"], "life": 35})


def _check_race_win(time_up=False):
    global game_over, duel_winner, duel_score
    if game_over or room_mode != "race" or net_mode == "solo":
        return
    win_tm = -1
    if race_score[0] >= race_target or race_score[1] >= race_target:
        win_tm = 0 if race_score[0] >= race_score[1] else 1
    elif time_up:
        win_tm = 0 if race_score[0] >= race_score[1] else 1
    if win_tm >= 0:
        duel_winner = win_tm
        duel_score[win_tm] += 1
        game_over = True
        if net_mode != "client":
            lp = get_local_player()
            if lp.get("team", 0) == win_tm:
                progress_data["duel_wins"] += 1
                progress_data["crystals"] = progress_data.get("crystals", 0) + 2
                save_progress()
                advance_daily_quest("duel_win", 1, announce=True)
                check_progress_unlocks(announce=True)


def kill_boss_if_dead(bx, by):
    global boss, score, perk_choices
    if boss is None or boss["hp"] > 0:
        return
    reward = boss["reward"] * boss["tier"] * DIFFS[difficulty]["rew"]
    if daily_challenge_mode and get_daily_challenge()["rule"] == "fragile_speed":
        reward = max(1, int(round(reward * 1.5)))
    score += reward
    if room_mode == "race" and net_mode != "solo":
        lt = int(boss.get("last_team", 0)) % 2
        race_score[lt] += 25
        floating_texts.append({"x": bx, "y": by - 64 * current_sc, "text": f"КОМ.{'А' if lt == 0 else 'Б'} +25 ГОНКА!", "color": "#4CC9F0", "life": 35})
        _check_race_win()
    for p in players:
        p["coins"] += reward
        vamp = p.get("perks", {}).get("vampire", 0)
        if vamp > 0 and p["hp"] > 0:
            p["hp"] = min(p["max_hp"], p["hp"] + 6 * vamp)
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
    dead_kind = boss["kind"]
    boss = None
    boss_projectiles.clear()
    if net_mode != "client":
        progress_data["bosses_killed"] += 1
        bkb = progress_data.setdefault("boss_kills_by_kind", {})
        bkb[dead_kind] = bkb.get(dead_kind, 0) + 1
        cry_rew = 3 if boss_rush_mode else 2
        progress_data["crystals"] = progress_data.get("crystals", 0) + cry_rew
        floating_texts.append({"x": bx, "y": by - 46 * current_sc, "text": f"+{cry_rew} 💎 КРИСТАЛЛА!", "color": "#4CC9F0", "life": 35})
        save_progress()
        advance_daily_quest("boss", 1, announce=True)
        record_score_progress()
        trigger_vibrate(55)
        if net_mode == "solo" and len(players) == 1:
            perk_choices = random.sample(ROGUELIKE_PERKS, 3)
        elif not (room_mode in ("duel", "race", "gungame") and net_mode != "solo"):
            pk = random.choice(ROGUELIKE_PERKS)
            for pl in players:
                apply_perk_p(pl, pk["id"])
            floating_texts.append({"x": win_w / 2, "y": win_h * 0.35, "text": f"БОНУС КОМАНДЫ: {pk['name']}!", "color": pk["col"], "life": 40})
    if (waves_mode or room_mode == "waves") and wave_enemies_left <= 0 and wave_break_timer <= 0.0:
        _trigger_wave_clear()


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
        p["crouch_timer"] = 0.0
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


def do_crouch_p(p):
    if menu_open or game_over or p["hp"] <= 0:
        return
    if net_mode == "solo" and (paused or shop_open):
        return
    was_up = p.get("crouch_timer", 0.0) <= 0.1
    p["crouch_timer"] = 0.85
    if p["jump_y"] > 0.0 or p["jump_vy"] > 0.0:
        p["jump_vy"] = min(p["jump_vy"], -12.5)
    if was_up and p.get("id") == local_pid:
        advance_daily_quest("crouch", 1, announce=True)


def do_crouch():
    if net_mode == "client":
        if not menu_open and not game_over:
            get_local_player()["crouch_timer"] = 0.85
            lan_send_client({"type": "crouch"})
    else:
        do_crouch_p(get_local_player())


def use_block_shield_p(p):
    if menu_open or game_over or p["hp"] <= 0:
        return
    if net_mode == "solo" and (paused or shop_open):
        return
    if p.get("block_shield") or p.get("block_shield_cd", 0.0) > 0.0:
        return
    p["block_shield"] = True
    p["block_shield_cd"] = 10.0
    play_sfx("coin")
    ele_x, ground_y = _player_slot_pos(p)
    esc = current_sc * get_player_lvl(p)["scale"]
    floating_texts.append({"x": ele_x, "y": ground_y - 125 * esc, "text": "ЩИТ 1 УДАР!", "color": "#4CC9F0", "life": 24})


def use_block_shield():
    if net_mode == "client":
        if not menu_open and not game_over:
            lan_send_client({"type": "block_shield"})
    else:
        use_block_shield_p(get_local_player())


def use_ability_p(p):
    global boss
    if menu_open or game_over or p["hp"] <= 0 or p["ability_cd"] > 0.0:
        return
    if net_mode == "solo" and (paused or shop_open):
        return

    lvl = get_player_lvl(p)
    animal = lvl["animal"]
    qa = p.get("perks", {}).get("quick_ab", 0)
    p["ability_cd"] = lvl["ability_cd"] * (0.70 ** qa)
    p["ability_active"] = lvl["ability_dur"]
    play_sfx("roar")

    ele_x, ground_y = _player_slot_pos(p)
    horizon_y = win_h / 2 + 25 * current_sc
    esc = current_sc * lvl["scale"]
    mount_cy = ground_y - 80 * esc

    if animal == "indian":
        floating_texts.append({"x": ele_x, "y": mount_cy - 65 * esc, "text": "СПРЯТАЛСЯ 5с!", "color": "#FFD166", "life": 28})
    elif animal == "hippo":
        boss_projectiles.clear()
        heal = min(20, p["max_hp"] - p["hp"])
        p["hp"] += heal
        trigger_shake(8, 5.0)
        explosions.append({"x": ele_x + 15 * esc, "y": mount_cy, "r": 16 * current_sc, "max_r": 120 * current_sc, "color": "#4CC9F0", "life": 14})
        if is_pvp_room() and net_mode != "solo":
            projectiles[:] = [pr for pr in projectiles if pr.get("team") == p.get("team")]
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 6, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        for obs in obstacles:
            obs["broken"] = True
        floating_texts.append({"x": ele_x, "y": mount_cy - 65 * esc, "text": f"ВОЛНА! +{heal} HP" if heal > 0 else "ВОЛНА!", "color": "#4CC9F0", "life": 28})
    elif animal == "rhino":
        boss_projectiles.clear()
        trigger_shake(10, 6.5)
        explosions.append({"x": ele_x + 25 * esc, "y": mount_cy, "r": 16 * current_sc, "max_r": 115 * current_sc, "color": "#FF6B35", "life": 14})
        if is_pvp_room() and net_mode != "solo":
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 12, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        for obs in obstacles:
            obs["broken"] = True
        floating_texts.append({"x": ele_x + 15 * esc, "y": mount_cy - 65 * esc, "text": "ПРОРЫВ 3.5с!", "color": "#FF6B35", "life": 28})
        if boss is not None:
            boss["hp"] -= 8
            boss["hit_flash"] = 6
            bx = boss["x"] * win_w
            by = boss["y"] * horizon_y if boss["mode"] == "air" else win_h / 2 + 80 * current_sc - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-8", "color": "#FF6B35", "life": 20})
            kill_boss_if_dead(bx, by)
    elif animal == "titanoboa":
        boss_projectiles.clear()
        trigger_shake(7, 4.5)
        explosions.append({"x": ele_x + 25 * esc, "y": mount_cy, "r": 14 * current_sc, "max_r": 115 * current_sc, "color": "#52B788", "life": 14})
        if is_pvp_room() and net_mode != "solo":
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 11, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        for obs in obstacles:
            obs["broken"] = True
        floating_texts.append({"x": ele_x + 15 * esc, "y": mount_cy - 65 * esc, "text": "УДУШЕНИЕ 2.5с!", "color": "#7AE582", "life": 28})
        if boss is not None:
            boss["hp"] -= 10
            boss["hit_flash"] = 6
            bx = boss["x"] * win_w
            by = boss["y"] * horizon_y if boss["mode"] == "air" else win_h / 2 + 80 * current_sc - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-10", "color": "#7AE582", "life": 20})
            kill_boss_if_dead(bx, by)
    elif animal == "caldera_lizard":
        boss_projectiles.clear()
        trigger_shake(10, 6.5)
        explosions.append({"x": ele_x + 25 * esc, "y": mount_cy, "r": 18 * current_sc, "max_r": 140 * current_sc, "color": "#FF6B35", "life": 16})
        if is_pvp_room() and net_mode != "solo":
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 13, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        else:
            for b in birds:
                if 0.0 <= b["x"] <= 1.0:
                    bx_b = b["x"] * win_w
                    by_b = b["y"] * horizon_y
                    _kill_bird_hit(b, p, bx_b, by_b, current_sc, False)
                    b.update(make_bird())
        for obs in obstacles:
            obs["broken"] = True
        floating_texts.append({"x": ele_x + 15 * esc, "y": mount_cy - 65 * esc, "text": "ЛАВА 3.0с!", "color": "#FF9F1C", "life": 28})
        if boss is not None:
            boss["hp"] -= 9
            boss["hit_flash"] = 6
            bx = boss["x"] * win_w
            by = boss["y"] * horizon_y if boss["mode"] == "air" else win_h / 2 + 80 * current_sc - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-9", "color": "#FF6B35", "life": 20})
            kill_boss_if_dead(bx, by)
    elif animal in ("camel", "astro_ele"):
        boss_projectiles.clear()
        trigger_shake(9, 5.5)
        ab_col = "#FFD166" if animal == "camel" else "#4CC9F0"
        ab_lbl = "ПЕСЧАНАЯ БУРЯ!" if animal == "camel" else "ГРАВИ-ИМПУЛЬС!"
        explosions.append({"x": ele_x + 20 * esc, "y": mount_cy, "r": 16 * current_sc, "max_r": 135 * current_sc, "color": ab_col, "life": 15})
        if is_pvp_room() and net_mode != "solo":
            projectiles[:] = [pr for pr in projectiles if pr.get("team") == p.get("team")]
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 11, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        else:
            for b in birds:
                if 0.0 <= b["x"] <= 1.0:
                    _kill_bird_hit(b, p, b["x"] * win_w, b["y"] * horizon_y, current_sc, room_mode == "duel")
        for obs in obstacles:
            obs["broken"] = True
        floating_texts.append({"x": ele_x + 15 * esc, "y": mount_cy - 65 * esc, "text": ab_lbl, "color": ab_col, "life": 28})
        if boss is not None:
            boss["hp"] -= 8
            boss["hit_flash"] = 6
            bx = boss["x"] * win_w
            by = boss["y"] * horizon_y if boss["mode"] == "air" else win_h / 2 + 80 * current_sc - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-8", "color": ab_col, "life": 20})
            kill_boss_if_dead(bx, by)
    elif animal == "cyber_panther":
        boss_projectiles.clear()
        trigger_shake(10, 6.0)
        explosions.append({"x": ele_x + 25 * esc, "y": mount_cy, "r": 18 * current_sc, "max_r": 145 * current_sc, "color": "#00F5D4", "life": 16})
        lightning_arcs.append({"x1": ele_x, "y1": mount_cy, "x2": ele_x + 180 * current_sc, "y2": mount_cy - 45 * current_sc, "life": 8})
        if is_pvp_room() and net_mode != "solo":
            projectiles[:] = [pr for pr in projectiles if pr.get("team") == p.get("team")]
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 11, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        else:
            for b in birds:
                if 0.0 <= b["x"] <= 1.0:
                    _kill_bird_hit(b, p, b["x"] * win_w, b["y"] * horizon_y, current_sc, False)
                    b.update(make_bird())
        for obs in obstacles:
            obs["broken"] = True
        floating_texts.append({"x": ele_x + 15 * esc, "y": mount_cy - 65 * esc, "text": "EMP-РАЗРЯД!", "color": "#00F5D4", "life": 28})
        if boss is not None:
            boss["hp"] -= 9
            boss["hit_flash"] = 6
            bx = boss["x"] * win_w
            by = boss["y"] * horizon_y if boss["mode"] == "air" else win_h / 2 + 80 * current_sc - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-9", "color": "#00F5D4", "life": 20})
            kill_boss_if_dead(bx, by)
    elif animal == "shark":
        boss_projectiles.clear()
        heal = min(12, p["max_hp"] - p["hp"])
        p["hp"] += heal
        trigger_shake(9, 5.5)
        explosions.append({"x": ele_x + 25 * esc, "y": mount_cy, "r": 18 * current_sc, "max_r": 140 * current_sc, "color": "#4CC9F0", "life": 16})
        if is_pvp_room() and net_mode != "solo":
            projectiles[:] = [pr for pr in projectiles if pr.get("team") == p.get("team")]
            for i_e, en in enumerate(players):
                if en.get("team") != p.get("team") and en["hp"] > 0:
                    ex_e, egy_e = get_elephant_slot(i_e, len(players), win_w, win_h, current_sc, p=en)
                    en_esc = current_sc * get_player_lvl(en)["scale"]
                    _damage_player(en, 10, ex_e, egy_e - 125 * en_esc, current_sc, en_esc, 15)
        else:
            for b in birds:
                if 0.0 <= b["x"] <= 1.0:
                    _kill_bird_hit(b, p, b["x"] * win_w, b["y"] * horizon_y, current_sc, False)
        for obs in obstacles:
            obs["broken"] = True
        lbl_sh = f"ЦУНАМИ! +{heal} HP" if heal > 0 else "ЦУНАМИ-ЩИТ!"
        floating_texts.append({"x": ele_x + 15 * esc, "y": mount_cy - 65 * esc, "text": lbl_sh, "color": "#4CC9F0", "life": 28})
        if boss is not None:
            boss["hp"] -= 8
            boss["hit_flash"] = 6
            bx = boss["x"] * win_w
            by = boss["y"] * horizon_y if boss["mode"] == "air" else win_h / 2 + 80 * current_sc - 34 * current_sc
            floating_texts.append({"x": bx, "y": by - 16 * current_sc, "text": "-8", "color": "#4CC9F0", "life": 20})
            kill_boss_if_dead(bx, by)
    elif animal == "mammoth":
        boss_projectiles.clear()
        trigger_shake(10, 6.0)
        explosions.append({"x": ele_x + 25 * esc, "y": mount_cy, "r": 18 * current_sc, "max_r": 130 * current_sc, "color": "#90E0EF", "life": 14})
        if is_pvp_room() and net_mode != "solo":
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
        if is_pvp_room() and net_mode != "solo":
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


def send_emote(txt):
    if txt not in QUICK_EMOTES:
        return
    if net_mode == "client":
        lan_send_client({"type": "emote", "txt": txt})
    else:
        p = get_local_player()
        p["chat_text"] = txt
        p["chat_timer"] = 3.0


def weapon_upgrade_cost(w_idx, cur_lvl):
    return 10 + w_idx * 2 + max(0, cur_lvl - 1) * 8


def get_weapon_stats(p, w_idx):
    w_def = WEAPONS[w_idx]
    wp = p["weapons"][w_idx]
    lvl = max(1, min(3, int(wp.get("lvl", 1))))
    if w_def["id"] == "shotgun":
        pellets = w_def["pellets"] + (1 if lvl >= 2 else 0)
        dmg = w_def["dmg"] + (1 if lvl >= 3 else 0)
    else:
        pellets = w_def["pellets"]
        dmg = w_def["dmg"] + (lvl - 1)
    cd = w_def["cooldown"] * (0.85 ** (lvl - 1))
    reload_spd = w_def["reload_spd"] * (1.15 ** (lvl - 1))
    return dmg, pellets, cd, reload_spd, lvl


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

    w_dmg, w_pellets, w_cd, _, w_lvl = get_weapon_stats(p, p["cur_w"])
    p["aim_angle"] = angle
    spd = w_def["speed"] * current_sc
    muzzle = 30 * current_sc
    gx, gy = p["gun_x"], p["gun_y"]
    bx = gx + math.cos(angle) * muzzle
    by = gy + math.sin(angle) * muzzle

    has_fire = (p.get("fire_timer", 0.0) > 0.0)
    proj_dmg = max(w_dmg + 1, int(round(w_dmg * 1.5))) if has_fire else w_dmg
    grav_mod = 0.55 if round_mod == "low_grav" else 1.0
    ms_lvl = p.get("perks", {}).get("multishot", 0)
    extra_offs = [0.0] + [0.11 * ((i // 2) + 1) * (1 if i % 2 == 0 else -1) for i in range(min(4, ms_lvl))]
    for ex_off in extra_offs:
        for _ in range(w_pellets):
            sp = random.uniform(-w_def["spread"], w_def["spread"]) if w_pellets > 1 else 0.0
            ang = angle + sp + ex_off
            projectiles.append({
                "x": bx, "y": by,
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd,
                "kind": w_def["id"],
                "grav": w_def["gravity"] * current_sc * grav_mod,
                "pierce": w_def["pierce"],
                "dmg": proj_dmg,
                "w_lvl": w_lvl,
                "trail": p.get("trail", "default"),
                "crit": has_fire or (random.random() < 0.15),
                "hit_boss": False,
                "owner": p["id"],
                "team": p.get("team", 0),
                "age": 0,
                "ret": False,
                "spin": 0.0,
            })

    wp["ammo"] -= 1
    cd_mult = 0.45 if p.get("rapid_timer", 0.0) > 0.0 else 1.0
    fr_lvl = p.get("perks", {}).get("frenzy", 0)
    wp["cd_left"] = w_cd * cd_mult * (0.76 ** fr_lvl)
    p["recoil"] = 9.0 if w_def["id"] in ("shotgun", "rocket", "harpoon") else 7.0
    play_sfx(w_def["id"])
    if w_def["id"] in ("rifle", "shotgun", "rocket", "tesla"):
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

    if key == "pet" or key.startswith("pet_"):
        pk_id = "falcon" if key == "pet" else key[4:]
        pt_meta = PET_BY_ID.get(pk_id)
        if pt_meta is not None and p.get("pet_kind") != pk_id and p["coins"] >= pt_meta["cost"]:
            p["coins"] -= pt_meta["cost"]
            p["pet"] = True
            p["pet_kind"] = pk_id
            p["pet_cd"] = 0.6
            play_sfx("coin")
        return

    if key.startswith("up_w_"):
        w_idx = int(key.split("_")[2])
        if not (0 <= w_idx < len(WEAPONS)):
            return
        wp = p["weapons"][w_idx]
        cur_lvl = int(wp.get("lvl", 1))
        ucost = weapon_upgrade_cost(w_idx, cur_lvl)
        if wp["unlocked"] and cur_lvl < 3 and p["coins"] >= ucost:
            p["coins"] -= ucost
            wp["lvl"] = cur_lvl + 1
            wp["ammo"] = WEAPONS[w_idx]["max_ammo"]
            p["reloading"] = False
            p["reload_prog"] = 0.0
            play_sfx("coin")
        return

    if key.startswith("w_"):
        w_idx = int(key.split("_")[1])
        if not (0 <= w_idx < len(WEAPONS)):
            return
        if daily_challenge_mode and get_daily_challenge()["rule"] == "spear_only" and w_idx != 0:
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
    global mouse_x, mouse_y, last_aim_send, _swipe_used
    mouse_x, mouse_y = px, py
    if menu_open and screen_mode == "ctrl_editor" and _drag_btn_key:
        w = max(50.0, float(win_w))
        h = max(50.0, float(win_h))
        cb = progress_data.setdefault("custom_btns", {k: list(v) for k, v in DEFAULT_CUSTOM_BTNS.items()})
        cb[_drag_btn_key] = [max(0.06, min(0.94, px / w)), max(0.16, min(0.93, py / h))]
        return
    p = get_local_player()
    if not menu_open and not shop_open and not perk_choices and not game_over and (net_mode != "solo" or not paused):
        if pointer_held and progress_data.get("control_layout") == "swipe" and not _swipe_used:
            dy_s = py - _touch_start[1]
            if dy_s < -32 * max(0.8, current_sc):
                do_jump()
                _swipe_used = True
                return
            elif dy_s > 32 * max(0.8, current_sc):
                do_crouch()
                _swipe_used = True
                return
        dx = mouse_x - p["gun_x"]
        dy = mouse_y - p["gun_y"]
        if math.hypot(dx, dy) >= 4:
            p["aim_angle"] = math.atan2(dy, dx)
            if net_mode == "client":
                now = time.monotonic()
                if now - last_aim_send >= 0.06:
                    last_aim_send = now
                    lan_send_client({"type": "aim", "ang": round(p["aim_angle"], 3)})


def handle_pointer_up(px=0.0, py=0.0):
    global pointer_held, fire_btn_held, _swipe_used, _drag_btn_key
    pointer_held = False
    fire_btn_held = False
    _swipe_used = False
    if _drag_btn_key is not None:
        _drag_btn_key = None
        save_progress()


def _return_to_start_menu():
    global menu_open, screen_mode, paused, shop_open, game_over, can_resume
    save_progress()
    lan_stop()
    paused = False
    shop_open = False
    game_over = False
    can_resume = False
    menu_open = True
    screen_mode = "start_menu"


def _open_menu_preserve_game():
    global menu_open, screen_mode, paused, shop_open, can_resume
    save_progress()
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


def _cycle_difficulty():
    global difficulty
    idx = DIFF_ORDER.index(difficulty) if difficulty in DIFF_ORDER else 1
    difficulty = DIFF_ORDER[(idx + 1) % len(DIFF_ORDER)]


def _cycle_round_mod():
    global round_mod
    idx = MOD_ORDER.index(round_mod) if round_mod in MOD_ORDER else 0
    round_mod = MOD_ORDER[(idx + 1) % len(MOD_ORDER)]


def _save_nick_and_sync():
    nm = (progress_data.get("player_name", "") or "").strip()[:14]
    if not nm:
        nm = "Игрок"
    progress_data["player_name"] = nm
    save_progress()
    with net_lock:
        lp = get_local_player()
        lp["name"] = nm
    if net_mode == "client":
        lan_send_client({"type": "set_name", "name": nm})
    elif net_mode == "host":
        lan_broadcast_lobby()


def handle_pointer_down(px, py, button=1):
    global paused, shop_open, menu_open, game_over, mouse_x, mouse_y, screen_mode, ip_input, cur_level
    global pin_required, pin_input, pending_join_room, sound_enabled, music_enabled, lan_status
    global auto_fire, chat_menu_open, pointer_held, fire_btn_held, _touch_start, _swipe_used, _drag_btn_key
    global profile_tab, bestiary_page
    mouse_x, mouse_y = px, py

    if button == 3:
        use_ability()
        return

    if button != 1:
        return

    pointer_held = True
    _touch_start = (px, py)
    _swipe_used = False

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
            elif "bestiary" in ui_boxes and in_box(px, py, ui_boxes["bestiary"]):
                screen_mode = "bestiary"
            elif "controls" in ui_boxes and in_box(px, py, ui_boxes["controls"]):
                screen_mode = "controls"
            return
        elif screen_mode == "controls":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "start_menu"
                return
            for cl in CTRL_LAYOUTS:
                kb = f"ctrl_lay_{cl}"
                if kb in ui_boxes and in_box(px, py, ui_boxes[kb]):
                    progress_data["control_layout"] = cl
                    save_progress()
                    return
            for sk_id, _, _ in CTRL_SCALES:
                kb = f"ctrl_sz_{sk_id}"
                if kb in ui_boxes and in_box(px, py, ui_boxes[kb]):
                    progress_data["btn_scale"] = sk_id
                    save_progress()
                    return
            if "ctrl_auto" in ui_boxes and in_box(px, py, ui_boxes["ctrl_auto"]):
                auto_fire = not auto_fire
                progress_data["auto_fire"] = auto_fire
                save_progress()
                return
            if "ctrl_fire" in ui_boxes and in_box(px, py, ui_boxes["ctrl_fire"]):
                progress_data["show_fire_btn"] = not bool(progress_data.get("show_fire_btn", False))
                save_progress()
                return
            if "open_editor" in ui_boxes and in_box(px, py, ui_boxes["open_editor"]):
                progress_data["control_layout"] = "custom"
                save_progress()
                screen_mode = "ctrl_editor"
                return
            return
        elif screen_mode == "ctrl_editor":
            if "ed_done" in ui_boxes and in_box(px, py, ui_boxes["ed_done"]):
                _drag_btn_key = None
                save_progress()
                screen_mode = "controls"
                return
            if "ed_reset" in ui_boxes and in_box(px, py, ui_boxes["ed_reset"]):
                progress_data["custom_btns"] = {k: list(v) for k, v in DEFAULT_CUSTOM_BTNS.items()}
                save_progress()
                return
            if "ed_fire" in ui_boxes and in_box(px, py, ui_boxes["ed_fire"]):
                progress_data["show_fire_btn"] = not bool(progress_data.get("show_fire_btn", False))
                save_progress()
                return
            for bk in DEFAULT_CUSTOM_BTNS:
                kb = f"drag_{bk}"
                if kb in ui_boxes and in_box(px, py, ui_boxes[kb]):
                    _drag_btn_key = bk
                    return
            return
        elif screen_mode == "profile":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "start_menu"
                return
            if "edit_nick" in ui_boxes and in_box(px, py, ui_boxes["edit_nick"]):
                screen_mode = "edit_nick"
                return
            for tid in ("skins", "trails", "auras", "crosshairs", "crit_fx", "quests"):
                kb = f"tab_{tid}"
                if kb in ui_boxes and in_box(px, py, ui_boxes[kb]):
                    profile_tab = tid
                    return
            for sid in SKIN_IDS:
                k = f"skin_{sid}"
                if k in ui_boxes and in_box(px, py, ui_boxes[k]):
                    buy_or_equip_cosmetic("skin", sid)
                    return
            for tid in TRAIL_IDS:
                k = f"trail_{tid}"
                if k in ui_boxes and in_box(px, py, ui_boxes[k]):
                    buy_or_equip_cosmetic("trail", tid)
                    return
            for aid in AURA_IDS:
                k = f"aura_{aid}"
                if k in ui_boxes and in_box(px, py, ui_boxes[k]):
                    buy_or_equip_cosmetic("aura", aid)
                    return
            for chid in CROSSHAIR_IDS:
                k = f"crosshair_{chid}"
                if k in ui_boxes and in_box(px, py, ui_boxes[k]):
                    buy_or_equip_cosmetic("crosshair", chid)
                    return
            for cfid in CRIT_FX_IDS:
                k = f"crit_fx_{cfid}"
                if k in ui_boxes and in_box(px, py, ui_boxes[k]):
                    buy_or_equip_cosmetic("crit_fx", cfid)
                    return
            return
        elif screen_mode == "bestiary":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "start_menu"
                return
            if "best_prev" in ui_boxes and in_box(px, py, ui_boxes["best_prev"]):
                bestiary_page = (bestiary_page - 1) % 5
                return
            if "best_next" in ui_boxes and in_box(px, py, ui_boxes["best_next"]):
                bestiary_page = (bestiary_page + 1) % 5
                return
            for k, box in ui_boxes.items():
                if k.startswith("rematch_") and in_box(px, py, box):
                    start_boss_rematch(k[8:])
                    return
            return
        elif screen_mode == "edit_nick":
            if ("back" in ui_boxes and in_box(px, py, ui_boxes["back"])) or ("nick_ok" in ui_boxes and in_box(px, py, ui_boxes["nick_ok"])):
                _save_nick_and_sync()
                screen_mode = "profile"
                return
            if "nick_del" in ui_boxes and in_box(px, py, ui_boxes["nick_del"]):
                progress_data["player_name"] = progress_data.get("player_name", "")[:-1]
                save_progress()
                return
            presets = ["ЛЕВ", "СЛОН", "ТИГР", "ПРО", "БОСС"]
            for i, pr_name in enumerate(presets):
                kb = f"nick_pre_{i}"
                if kb in ui_boxes and in_box(px, py, ui_boxes[kb]):
                    progress_data["player_name"] = pr_name
                    if players:
                        players[0]["name"] = pr_name
                    save_progress()
                    return
            for k, box in ui_boxes.items():
                if k.startswith("nick_ch_") and in_box(px, py, box):
                    cur_n = progress_data.get("player_name", "")
                    if len(cur_n) < 14:
                        new_n = cur_n + k[8:]
                        progress_data["player_name"] = new_n
                        if players and new_n.strip():
                            players[0]["name"] = new_n.strip()
                        save_progress()
                    return
            return
        elif screen_mode == "level_select":
            if "resume" in ui_boxes and in_box(px, py, ui_boxes["resume"]):
                resume_current_game()
                return
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                screen_mode = "start_menu"
                return
            if "cycle_diff" in ui_boxes and in_box(px, py, ui_boxes["cycle_diff"]):
                _cycle_difficulty()
                return
            if "cycle_mod" in ui_boxes and in_box(px, py, ui_boxes["cycle_mod"]):
                _cycle_round_mod()
                return
            if "boss_rush" in ui_boxes and in_box(px, py, ui_boxes["boss_rush"]):
                start_boss_rush()
                return
            if "waves_mode" in ui_boxes and in_box(px, py, ui_boxes["waves_mode"]):
                start_waves_mode()
                return
            if "daily_challenge" in ui_boxes and in_box(px, py, ui_boxes["daily_challenge"]):
                start_daily_challenge()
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
            elif "mode_waves" in ui_boxes and in_box(px, py, ui_boxes["mode_waves"]):
                lan_start_host("waves")
            elif "mode_race" in ui_boxes and in_box(px, py, ui_boxes["mode_race"]):
                lan_start_host("race")
            elif "mode_gungame" in ui_boxes and in_box(px, py, ui_boxes["mode_gungame"]):
                lan_start_host("gungame")
            return
        elif screen_mode == "lan_host_lobby":
            if "back" in ui_boxes and in_box(px, py, ui_boxes["back"]):
                lan_stop()
                screen_mode = "lan_host_mode"
                return
            if "toggle_pin" in ui_boxes and in_box(px, py, ui_boxes["toggle_pin"]):
                pin_required = not pin_required
                return
            if "cycle_diff" in ui_boxes and in_box(px, py, ui_boxes["cycle_diff"]):
                _cycle_difficulty()
                lan_broadcast_lobby()
                return
            if "cycle_mod" in ui_boxes and in_box(px, py, ui_boxes["cycle_mod"]):
                _cycle_round_mod()
                lan_broadcast_lobby()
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
                    if room_mode in ("coop", "waves", "race"):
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
                lan_start_coop_game(reset_duel=(room_mode in ("duel", "race", "gungame") and max(duel_score) >= duel_target_wins))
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

    if perk_choices:
        for idx_pk, box_pk in perk_boxes.items():
            if in_box(px, py, box_pk):
                pick_perk(idx_pk)
                return
        return

    if in_box(px, py, sound_btn_box):
        sound_enabled = not sound_enabled
        return

    if in_box(px, py, music_btn_box):
        music_enabled = not music_enabled
        update_music()
        return

    if in_box(px, py, auto_btn_box):
        auto_fire = not auto_fire
        progress_data["auto_fire"] = auto_fire
        save_progress()
        return

    if in_box(px, py, chat_btn_box):
        chat_menu_open = not chat_menu_open
        return

    if chat_menu_open:
        for em_txt, em_box in emote_boxes.items():
            if in_box(px, py, em_box):
                send_emote(em_txt)
                chat_menu_open = False
                return
        chat_menu_open = False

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

    if in_box(px, py, crouch_btn_box):
        do_crouch()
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

    if in_box(px, py, block_shield_btn_box):
        use_block_shield()
        return

    if in_box(px, py, fire_btn_box):
        fire_btn_held = True
        p_loc = get_local_player()
        if net_mode == "client":
            if p_loc["hp"] > 0 and not p_loc["reloading"] and p_loc["weapons"][p_loc["cur_w"]]["cd_left"] <= 0.0:
                play_sfx(WEAPONS[p_loc["cur_w"]]["id"])
                lan_send_client({"type": "shoot", "ang": round(p_loc["aim_angle"], 4)})
        else:
            shoot_angle_p(p_loc, p_loc["aim_angle"])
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
            elif key == "4":
                screen_mode = "bestiary"
                return True
            elif key == "5":
                screen_mode = "controls"
                return True
            return False
        elif screen_mode == "controls":
            if key == "escape":
                screen_mode = "start_menu"
                return True
            if key in ("1", "2", "3", "4", "5"):
                progress_data["control_layout"] = CTRL_LAYOUTS[int(key) - 1]
                save_progress()
                return True
            return False
        elif screen_mode == "ctrl_editor":
            if key == "escape":
                save_progress()
                screen_mode = "controls"
                return True
            return False
        elif screen_mode == "profile":
            if key == "escape":
                screen_mode = "start_menu"
                return True
            return False
        elif screen_mode == "bestiary":
            if key == "escape":
                screen_mode = "start_menu"
                return True
            return False
        elif screen_mode == "edit_nick":
            if key in ("escape", "enter", "numpadenter"):
                _save_nick_and_sync()
                screen_mode = "profile"
                return True
            elif key == "backspace":
                progress_data["player_name"] = progress_data.get("player_name", "")[:-1]
                return True
            elif len(key) == 1 and (key.isalnum() or key in ("_", "-", " ")):
                cur_n = progress_data.get("player_name", "")
                if len(cur_n) < 14:
                    progress_data["player_name"] = cur_n + key
                return True
            return False
        elif screen_mode == "level_select":
            if key == "escape":
                screen_mode = "start_menu"
                return True
            if key in ("1", "2", "3", "4", "5", "6", "7"):
                select_level(LEVEL_ORDER[int(key) - 1])
                return True
            elif key == "8":
                start_boss_rush()
                return True
            elif key == "9":
                start_waves_mode()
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
            elif key == "3":
                lan_start_host("waves")
                return True
            elif key == "4":
                lan_start_host("race")
                return True
            elif key == "5":
                lan_start_host("gungame")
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
            elif key in ("1", "2", "3", "4", "5", "6", "7"):
                cur_level = LEVEL_ORDER[int(key) - 1]
                if room_mode in ("coop", "waves", "race"):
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
                lan_start_coop_game(reset_duel=(room_mode in ("duel", "race", "gungame") and max(duel_score) >= duel_target_wins))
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

    if perk_choices:
        if key in ("1", "2", "3"):
            pick_perk(int(key) - 1)
            return True
        return False

    if key in ("spacebar", "w", "up"):
        do_jump()
        return True
    elif key in ("s", "down", "c"):
        do_crouch()
        return True
    elif key == "f":
        use_ability()
        return True
    elif key == "g":
        use_block_shield()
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
    if cur_level == "cyber":
        blds = [(0.06, 0.14, 108), (0.20, 0.30, 142), (0.36, 0.44, 88), (0.52, 0.63, 152), (0.70, 0.80, 116), (0.85, 0.96, 134)]
        for bx1, bx2, bh in blds:
            draw_rect(surf, bx1 * W, horizon_y - bh * sc, (bx2 - bx1) * W, bh * sc + 10 * sc, fill=lvl["hill2"], outline="#00F5D4" if bh > 130 else "#C77DFF", width=1.2)
            draw_rect(surf, (bx1 + 0.02) * W, horizon_y - (bh - 14) * sc, max(3 * sc, (bx2 - bx1 - 0.04) * W), 4 * sc, fill="#00F5D4")
        return
    if cur_level == "reef":
        draw_oval(surf, -W * 0.15, horizon_y - 42 * sc, W * 0.58, horizon_y + 72 * sc, fill=lvl["hill2"])
        draw_oval(surf, W * 0.42, horizon_y - 50 * sc, W * 1.18, horizon_y + 78 * sc, fill=lvl["hill1"])
        draw_arc_shape(surf, W * 0.28, horizon_y - 95 * sc, W * 0.54, horizon_y + 18 * sc, 0, 180, outline="#2EC4B6", width=max(4, 9 * sc), stroke_only=True)
        return
    if cur_level == "desert":
        draw_poly(surf, [(W * 0.05, horizon_y + 10 * sc), (W * 0.25, horizon_y - 95 * sc), (W * 0.45, horizon_y + 10 * sc)], fill="#C98A3E", outline="#8C6226", width=1.4)
        draw_poly(surf, [(W * 0.50, horizon_y + 10 * sc), (W * 0.72, horizon_y - 115 * sc), (W * 0.94, horizon_y + 10 * sc)], fill="#D49B4B", outline="#8C6226", width=1.4)
        return
    if cur_level == "moon":
        draw_oval(surf, W * 0.14 - 28 * sc, horizon_y - 150 * sc, W * 0.14 + 28 * sc, horizon_y - 94 * sc, fill="#1D4ED8", outline="#90E0EF", width=1.6)
        draw_oval(surf, W * 0.14 - 16 * sc, horizon_y - 140 * sc, W * 0.14 + 8 * sc, horizon_y - 112 * sc, fill="#52B788")
        draw_oval(surf, -W * 0.15, horizon_y - 36 * sc, W * 0.65, horizon_y + 72 * sc, fill=lvl["hill2"])
        draw_oval(surf, W * 0.38, horizon_y - 44 * sc, W * 1.2, horizon_y + 78 * sc, fill=lvl["hill1"])
        return
    if cur_level == "volcano":
        draw_oval(surf, -W * 0.2, horizon_y - 48 * sc, W * 0.6, horizon_y + 90 * sc, fill=lvl["hill2"])
        vx, vy = W * 0.68, horizon_y - 125 * sc
        draw_poly(surf, [(W * 0.34, horizon_y + 10 * sc), (vx - 26 * sc, vy), (vx + 26 * sc, vy), (W * 1.02, horizon_y + 10 * sc)], fill=lvl["hill1"])
        draw_poly(surf, [(vx - 26 * sc, vy), (vx + 26 * sc, vy), (vx + 10 * sc, vy + 18 * sc), (vx - 10 * sc, vy + 18 * sc)], fill="#FF6B35")
        draw_oval(surf, vx - 18 * sc, vy - 26 * sc, vx + 18 * sc, vy - 2 * sc, fill="#6C584C")
        return
    if cur_level == "swamp":
        draw_oval(surf, -W * 0.15, horizon_y - 34 * sc, W * 0.55, horizon_y + 70 * sc, fill=lvl["hill2"])
        draw_oval(surf, W * 0.45, horizon_y - 40 * sc, W * 1.15, horizon_y + 72 * sc, fill=lvl["hill1"])
        draw_rect(surf, 0, horizon_y - 10 * sc, W, 16 * sc, fill="#2A5B56")
        draw_line_seg(surf, W * 0.12, horizon_y - 3 * sc, W * 0.36, horizon_y - 3 * sc, 2 * sc, "#74C69D")
        draw_line_seg(surf, W * 0.58, horizon_y - 5 * sc, W * 0.84, horizon_y - 5 * sc, 2 * sc, "#74C69D")
        return
    if cur_level == "steppe":
        draw_oval(surf, -W * 0.15, horizon_y - 26 * sc, W * 0.72, horizon_y + 78 * sc, fill=lvl["hill2"])
        draw_oval(surf, W * 0.48, horizon_y - 30 * sc, W * 1.25, horizon_y + 82 * sc, fill=lvl["hill1"])
        draw_rect(surf, 0, horizon_y - 6 * sc, W, 12 * sc, fill="#C9A255")
        return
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
    elif cur_level == "swamp":
        draw_smooth_line(surf, [(x, base_y + 2 * u), (x + 4 * u, base_y - 28 * u), (x - 2 * u, base_y - 54 * u)], max(2, 7.5 * u), "#3E2F26")
        draw_oval(surf, x - 34 * u, base_y - 72 * u, x + 32 * u, base_y - 40 * u, fill="#2D6A4F")
        for mx in (-24, -12, 0, 12, 22):
            draw_line_seg(surf, x + mx * u, base_y - 48 * u, x + (mx - 2) * u, base_y - 18 * u, max(1.5, 2.2 * u), "#74A57F")
    elif cur_level == "steppe":
        draw_smooth_line(surf, [(x, base_y + 2 * u), (x - 10 * u, base_y - 26 * u)], max(1.5, 4 * u), "#6C584C")
        draw_smooth_line(surf, [(x - 4 * u, base_y - 12 * u), (x + 16 * u, base_y - 30 * u)], max(1.5, 3 * u), "#6C584C")
        draw_oval(surf, x - 24 * u, base_y - 38 * u, x + 6 * u, base_y - 20 * u, fill="#BC8A3E")
        draw_oval(surf, x + 4 * u, base_y - 36 * u, x + 28 * u, base_y - 22 * u, fill="#D4A373")
    elif cur_level == "jungle":
        draw_smooth_line(surf, [(x, base_y + 2 * u), (x + 6 * u, base_y - 30 * u), (x + 2 * u, base_y - 60 * u)], max(2, 7 * u), "#6F4E37")
        for dx, dy in [(-32, -52), (32, -52), (-24, -72), (24, -70), (0, -78)]:
            draw_oval(surf, x + dx * u - 14 * u, base_y + dy * u - 6 * u, x + dx * u + 16 * u, base_y + dy * u + 8 * u, fill="#2D6A4F" if dy < -60 else "#52B788")
    elif cur_level == "desert":
        draw_rect(surf, x - 4 * u, base_y - 52 * u, 8 * u, 54 * u, fill="#2D6A4F", outline="#1B4332", width=1.2)
        draw_rect(surf, x - 18 * u, base_y - 34 * u, 14 * u, 6 * u, fill="#2D6A4F")
        draw_rect(surf, x - 18 * u, base_y - 46 * u, 6 * u, 16 * u, fill="#2D6A4F")
        draw_rect(surf, x + 4 * u, base_y - 28 * u, 14 * u, 6 * u, fill="#2D6A4F")
        draw_rect(surf, x + 12 * u, base_y - 42 * u, 6 * u, 18 * u, fill="#2D6A4F")
    elif cur_level == "moon":
        draw_poly(surf, [(x - 8 * u, base_y + 2 * u), (x - 2 * u, base_y - 48 * u), (x + 8 * u, base_y + 2 * u)], fill="#C77DFF", outline="#4CC9F0", width=1.2)
        draw_poly(surf, [(x + 4 * u, base_y + 2 * u), (x + 12 * u, base_y - 34 * u), (x + 18 * u, base_y + 2 * u)], fill="#4CC9F0", outline="#FFFFFF", width=1.0)
    elif cur_level == "volcano":
        draw_poly(surf, [(x - 12 * u, base_y + 2 * u), (x - 3 * u, base_y - 52 * u), (x + 12 * u, base_y + 2 * u)], fill="#291818", outline="#591A1A", width=1.4)
        draw_oval(surf, x - 5 * u, base_y - 60 * u, x + 6 * u, base_y - 50 * u, fill="#FF6B35")
    elif cur_level == "cyber":
        draw_rect(surf, x - 4 * u, base_y - 56 * u, 8 * u, 58 * u, fill="#1F1D42", outline="#00F5D4", width=1.3)
        draw_rect(surf, x - 18 * u, base_y - 58 * u, 36 * u, 16 * u, fill="#302270", outline="#FF4D6D", width=1.2)
    elif cur_level == "reef":
        sw_k = math.sin(t * 2.0 + x * 0.05) * 6 * u
        draw_smooth_line(surf, [(x, base_y + 2 * u), (x + sw_k, base_y - 26 * u), (x - sw_k * 0.7, base_y - 56 * u)], max(2.5, 5.5 * u), "#2EC4B6")
        draw_oval(surf, x - sw_k * 0.7 - 7 * u, base_y - 62 * u, x - sw_k * 0.7 + 7 * u, base_y - 48 * u, fill="#7AE582")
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
    if obs.get("duck") or str(k).startswith("duck_"):
        hy_bot = ground_y - 72 * sc
        hy_top = ground_y - 118 * sc
        if k == "duck_laser":
            draw_rect(surf, ox - 28 * sc, hy_top + 10 * sc, 56 * sc, 10 * sc, fill="#1F1D42", outline="#00F5D4", width=ow)
            draw_line_seg(surf, ox - 28 * sc, hy_bot - 4 * sc, ox + 28 * sc, hy_bot - 4 * sc, max(3, 5 * sc), "#FF4D6D")
            draw_line_seg(surf, ox - 28 * sc, hy_bot - 4 * sc, ox + 28 * sc, hy_bot - 4 * sc, max(1.5, 2 * sc), "#FFF3B0")
        elif k == "duck_torpedo":
            draw_oval(surf, ox - 28 * sc, hy_top + 12 * sc, ox + 26 * sc, hy_bot, fill="#1D3557", outline="#4CC9F0", width=ow)
            draw_poly(surf, [(ox + 22 * sc, hy_top + 14 * sc), (ox + 34 * sc, hy_top + 8 * sc), (ox + 34 * sc, hy_bot + 4 * sc)], fill="#FF6B35")
            draw_oval(surf, ox - 22 * sc, hy_top + 17 * sc, ox - 10 * sc, hy_bot - 5 * sc, fill="#FFD166")
        elif k == "duck_ice":
            draw_rect(surf, ox - 24 * sc, hy_top, 48 * sc, 24 * sc, fill="#90E0EF", outline="#0077B6", width=ow)
            for ix in (-14, 0, 14):
                draw_poly(surf, [(ox + (ix - 6) * sc, hy_top + 22 * sc), (ox + ix * sc, hy_bot + 4 * sc), (ox + (ix + 6) * sc, hy_top + 22 * sc)], fill="#CAF0F8", outline="#0077B6", width=1.2)
        elif k == "duck_rock":
            draw_line_seg(surf, ox + 20 * sc, hy_top + 18 * sc, ox + 52 * sc, hy_top + 18 * sc, 2.5 * sc, "#FF9F1C")
            draw_oval(surf, ox - 26 * sc, hy_top + 4 * sc, ox + 26 * sc, hy_bot + 2 * sc, fill="#495057", outline="#FF6B35", width=ow)
            draw_oval(surf, ox - 12 * sc, hy_top + 12 * sc, ox + 12 * sc, hy_bot - 6 * sc, fill="#FF6B35")
        else:
            draw_rect(surf, ox - 28 * sc, hy_top + 12 * sc, 56 * sc, 28 * sc, fill="#5C3D24", outline="#1B4332", width=ow)
            for lx in (-20, -4, 14):
                draw_oval(surf, ox + lx * sc - 10 * sc, hy_top, ox + lx * sc + 12 * sc, hy_top + 22 * sc, fill="#40916C", outline="#1B4332", width=1.2)
                draw_poly(surf, [(ox + (lx - 4) * sc, hy_bot - 4 * sc), (ox + lx * sc, hy_bot + 6 * sc), (ox + (lx + 4) * sc, hy_bot - 4 * sc)], fill="#FFD166")
        draw_text(surf, ox, hy_top - 10 * sc, "ПРИГНИСЬ ▼", max(9, int(10 * sc)), "#FFD166")
        return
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
    elif k == "reed_clump":
        for rx_o, rh in [(-12, 34), (0, 42), (12, 30)]:
            draw_line_seg(surf, ox + rx_o * sc, ground_y + 2 * sc, ox + rx_o * sc, ground_y - rh * sc, 2.5 * sc, "#52B788")
            draw_oval(surf, ox + (rx_o - 3.5) * sc, ground_y - rh * sc, ox + (rx_o + 3.5) * sc, ground_y - (rh - 11) * sc, fill="#5C3D24")
    elif k == "moss_log":
        draw_rect(surf, ox - 26 * sc, ground_y - 22 * sc, 52 * sc, 24 * sc, fill="#4A3528", outline="#1B3B36", width=ow)
        draw_arc_shape(surf, ox - 24 * sc, ground_y - 28 * sc, ox + 20 * sc, ground_y - 12 * sc, 0, 180, fill="#52B788", outline="#1B4332", width=1.2)
    elif k == "swamp_stump":
        draw_rect(surf, ox - 16 * sc, ground_y - 26 * sc, 32 * sc, 29 * sc, fill="#3E2F26", outline="#1B3B36", width=ow)
        draw_oval(surf, ox - 22 * sc, ground_y - 8 * sc, ox + 24 * sc, ground_y + 4 * sc, fill="#40916C", outline="#1B4332")
    elif k == "hay_bale":
        draw_oval(surf, ox - 22 * sc, ground_y - 34 * sc, ox + 22 * sc, ground_y + 4 * sc, fill="#E9C46A", outline="#8C6D1F", width=ow)
        draw_line_seg(surf, ox - 16 * sc, ground_y - 22 * sc, ox + 16 * sc, ground_y - 10 * sc, 1.8 * sc, "#B58432")
        draw_line_seg(surf, ox - 16 * sc, ground_y - 10 * sc, ox + 16 * sc, ground_y - 22 * sc, 1.8 * sc, "#B58432")
    elif k == "dry_bush":
        draw_oval(surf, ox - 20 * sc, ground_y - 30 * sc, ox + 20 * sc, ground_y + 4 * sc, fill="#9C7A3C", outline="#5C4321", width=ow)
        draw_oval(surf, ox - 12 * sc, ground_y - 24 * sc, ox + 12 * sc, ground_y - 4 * sc, fill="#BC8A3E")
    elif k == "vine_log":
        draw_rect(surf, ox - 26 * sc, ground_y - 22 * sc, 52 * sc, 24 * sc, fill="#5C4033", outline="#1B4332", width=ow)
        draw_smooth_line(surf, [(ox - 18 * sc, ground_y - 22 * sc), (ox - 6 * sc, ground_y - 2 * sc), (ox + 10 * sc, ground_y - 20 * sc)], max(2, 3.5 * sc), "#52B788")
    elif k == "bamboo":
        for bx_o in (-10 * sc, 4 * sc):
            draw_rect(surf, ox + bx_o - 5 * sc, ground_y - 40 * sc, 10 * sc, 42 * sc, fill="#52B788", outline="#1B4332", width=ow)
            draw_line_seg(surf, ox + bx_o - 5 * sc, ground_y - 20 * sc, ox + bx_o + 5 * sc, ground_y - 20 * sc, 1.5 * sc, "#D8F3DC")
    elif k == "lava_rock":
        draw_poly(surf, [(ox - 24 * sc, ground_y + 4 * sc), (ox - 16 * sc, ground_y - 34 * sc), (ox + 6 * sc, ground_y - 36 * sc), (ox + 24 * sc, ground_y + 4 * sc)], fill="#2B1B17", outline="#FF6B35", width=ow)
        draw_line_seg(surf, ox - 6 * sc, ground_y - 24 * sc, ox + 4 * sc, ground_y - 6 * sc, 2.5 * sc, "#FF9F1C")
    elif k == "termite_mound":
        draw_poly(surf, [(ox - 18 * sc, ground_y + 4 * sc), (ox - 10 * sc, ground_y - 38 * sc), (ox + 10 * sc, ground_y - 34 * sc), (ox + 18 * sc, ground_y + 4 * sc)], fill="#B5651D", outline="#5C3D24", width=ow)
        for hx_o, hy_o in [(-5, -14), (4, -22), (2, -8)]:
            draw_oval(surf, ox + (hx_o - 2.5) * sc, ground_y + (hy_o - 2.5) * sc, ox + (hx_o + 2.5) * sc, ground_y + (hy_o + 2.5) * sc, fill="#3D2514")
    elif k == "acacia_stump":
        draw_rect(surf, ox - 18 * sc, ground_y - 22 * sc, 36 * sc, 25 * sc, fill="#6F4E37", outline="#3E2723", width=ow)
        draw_oval(surf, ox - 18 * sc, ground_y - 27 * sc, ox + 18 * sc, ground_y - 17 * sc, fill="#C98A42", outline="#3E2723", width=ow)
    elif k == "snowman":
        draw_oval(surf, ox - 16 * sc, ground_y - 26 * sc, ox + 16 * sc, ground_y + 4 * sc, fill="#FFFFFF", outline="#8ECAE6", width=ow)
        draw_oval(surf, ox - 12 * sc, ground_y - 44 * sc, ox + 12 * sc, ground_y - 22 * sc, fill="#FFFFFF", outline="#8ECAE6", width=ow)
        draw_poly(surf, [(ox - 10 * sc, ground_y - 34 * sc), (ox - 20 * sc, ground_y - 31 * sc), (ox - 10 * sc, ground_y - 28 * sc)], fill="#FF9F1C")
        draw_rect(surf, ox - 8 * sc, ground_y - 52 * sc, 16 * sc, 10 * sc, fill="#3D5A80", outline="#1D3557")
    elif k == "ice_spike":
        draw_poly(surf, [(ox - 16 * sc, ground_y + 4 * sc), (ox - 4 * sc, ground_y - 44 * sc), (ox + 8 * sc, ground_y - 26 * sc), (ox + 18 * sc, ground_y + 4 * sc)], fill="#4CC9F0", outline="#FFFFFF", width=ow)
    elif k == "goat_fence":
        draw_line_seg(surf, ox - 20 * sc, ground_y + 4 * sc, ox + 14 * sc, ground_y - 34 * sc, max(3, 5 * sc), "#6F4E37")
        draw_line_seg(surf, ox + 20 * sc, ground_y + 4 * sc, ox - 14 * sc, ground_y - 34 * sc, max(3, 5 * sc), "#8D5524")
        draw_rect(surf, ox - 22 * sc, ground_y - 20 * sc, 44 * sc, 5 * sc, fill="#A47148", outline="#3E2723")
    elif k == "crystal_ore":
        draw_poly(surf, [(ox - 20 * sc, ground_y + 4 * sc), (ox - 12 * sc, ground_y - 24 * sc), (ox + 18 * sc, ground_y - 14 * sc), (ox + 22 * sc, ground_y + 4 * sc)], fill="#495057", outline="#212529", width=ow)
        draw_poly(surf, [(ox - 8 * sc, ground_y - 18 * sc), (ox - 2 * sc, ground_y - 42 * sc), (ox + 7 * sc, ground_y - 16 * sc)], fill="#C77DFF", outline="#FFFFFF", width=1.2)
    elif k == "toadstool":
        draw_rect(surf, ox - 6 * sc, ground_y - 24 * sc, 12 * sc, 27 * sc, fill="#FFF8E7", outline="#5C4033", width=ow)
        draw_arc_shape(surf, ox - 22 * sc, ground_y - 40 * sc, ox + 22 * sc, ground_y - 8 * sc, 0, 180, fill="#D62828", outline="#5C4033", width=ow)
        for sx_m, sy_m in [(-10, -28), (0, -33), (10, -27)]:
            draw_oval(surf, ox + (sx_m - 3) * sc, ground_y + (sy_m - 3) * sc, ox + (sx_m + 3) * sc, ground_y + (sy_m + 3) * sc, fill="#FFFFFF")
    elif k == "mud_pit":
        draw_oval(surf, ox - 26 * sc, ground_y - 14 * sc, ox + 26 * sc, ground_y + 8 * sc, fill="#3A5A40", outline="#1B4332", width=ow)
        draw_oval(surf, ox - 12 * sc, ground_y - 18 * sc, ox - 2 * sc, ground_y - 8 * sc, fill="#74C69D", outline="#1B4332")
        draw_oval(surf, ox + 4 * sc, ground_y - 12 * sc, ox + 12 * sc, ground_y - 4 * sc, fill="#74C69D", outline="#1B4332")
    elif k == "wagon_wheel":
        draw_oval(surf, ox - 20 * sc, ground_y - 36 * sc, ox + 20 * sc, ground_y + 4 * sc, outline="#6F4E37", width=max(3, 5 * sc))
        draw_line_seg(surf, ox - 18 * sc, ground_y - 16 * sc, ox + 18 * sc, ground_y - 16 * sc, max(1.5, 2.5 * sc), "#A47148")
        draw_line_seg(surf, ox, ground_y - 34 * sc, ox, ground_y + 2 * sc, max(1.5, 2.5 * sc), "#A47148")
    elif k == "steppe_totem":
        draw_rect(surf, ox - 12 * sc, ground_y - 40 * sc, 24 * sc, 43 * sc, fill="#8D99AE", outline="#343A40", width=ow)
        draw_rect(surf, ox - 8 * sc, ground_y - 32 * sc, 16 * sc, 6 * sc, fill="#FFD166")
        draw_oval(surf, ox - 5 * sc, ground_y - 20 * sc, ox + 5 * sc, ground_y - 10 * sc, fill="#E76F51")
    elif k == "carnivore_plant":
        draw_smooth_line(surf, [(ox, ground_y + 4 * sc), (ox - 4 * sc, ground_y - 28 * sc)], max(2, 4 * sc), "#2D6A4F")
        draw_oval(surf, ox - 18 * sc, ground_y - 42 * sc, ox + 12 * sc, ground_y - 16 * sc, fill="#D62828", outline="#FFD166", width=ow)
        draw_poly(surf, [(ox - 16 * sc, ground_y - 28 * sc), (ox - 10 * sc, ground_y - 22 * sc), (ox - 4 * sc, ground_y - 28 * sc)], fill="#FFFFFF")
    elif k == "temple_stone":
        draw_rect(surf, ox - 20 * sc, ground_y - 34 * sc, 40 * sc, 37 * sc, fill="#6C757D", outline="#1B4332", width=ow)
        draw_rect(surf, ox - 12 * sc, ground_y - 26 * sc, 24 * sc, 20 * sc, outline="#52B788", width=1.4)
    elif k == "obsidian_spike":
        draw_poly(surf, [(ox - 16 * sc, ground_y + 4 * sc), (ox, ground_y - 44 * sc), (ox + 16 * sc, ground_y + 4 * sc)], fill="#1B1B1E", outline="#FF6B35", width=ow)
    elif k == "magma_vent":
        draw_poly(surf, [(ox - 24 * sc, ground_y + 4 * sc), (ox - 10 * sc, ground_y - 28 * sc), (ox + 10 * sc, ground_y - 28 * sc), (ox + 24 * sc, ground_y + 4 * sc)], fill="#4A3531", outline="#261614", width=ow)
        draw_oval(surf, ox - 10 * sc, ground_y - 34 * sc, ox + 10 * sc, ground_y - 22 * sc, fill="#FF6B35", outline="#FFD166")
    elif k == "mini_pyramid":
        draw_poly(surf, [(ox - 24 * sc, ground_y + 4 * sc), (ox, ground_y - 38 * sc), (ox + 24 * sc, ground_y + 4 * sc)], fill="#E9C46A", outline="#8C6226", width=ow)
        draw_line_seg(surf, ox, ground_y - 38 * sc, ox + 6 * sc, ground_y + 4 * sc, 1.5 * sc, "#BC8A3E")
    elif k == "desert_skull":
        draw_oval(surf, ox - 14 * sc, ground_y - 24 * sc, ox + 14 * sc, ground_y + 2 * sc, fill="#FFF8E7", outline="#5C4033", width=ow)
        draw_arc_shape(surf, ox - 26 * sc, ground_y - 34 * sc, ox - 6 * sc, ground_y - 12 * sc, 80, 140, outline="#FFF8E7", width=max(2, 3.5 * sc), stroke_only=True)
        draw_arc_shape(surf, ox + 6 * sc, ground_y - 34 * sc, ox + 26 * sc, ground_y - 12 * sc, 320, 140, outline="#FFF8E7", width=max(2, 3.5 * sc), stroke_only=True)
    elif k == "lunar_flag":
        draw_line_seg(surf, ox, ground_y + 4 * sc, ox, ground_y - 44 * sc, max(2, 3 * sc), "#E2E8F0")
        draw_rect(surf, ox, ground_y - 44 * sc, 24 * sc, 15 * sc, fill="#4CC9F0", outline="#FFFFFF", width=1.2)
    elif k == "space_crate":
        draw_rounded_rect(surf, ox - 18 * sc, ground_y - 32 * sc, ox + 18 * sc, ground_y + 4 * sc, 4 * sc, fill="#374151", outline="#90E0EF", width=ow)
        draw_rect(surf, ox - 18 * sc, ground_y - 18 * sc, 36 * sc, 4 * sc, fill="#C77DFF")
    elif k == "barrel":
        draw_rounded_rect(surf, ox - 16 * sc, ground_y - 36 * sc, ox + 16 * sc, ground_y + 4 * sc, 5 * sc, fill="#D62828", outline="#241812", width=ow)
        draw_rect(surf, ox - 16 * sc, ground_y - 26 * sc, 32 * sc, 5 * sc, fill="#FFD166")
        draw_rect(surf, ox - 16 * sc, ground_y - 10 * sc, 32 * sc, 5 * sc, fill="#FFD166")
        draw_text(surf, ox, ground_y - 16 * sc, "💥", max(9, int(11 * sc)), "#FFFFFF")
    elif k == "geyser":
        draw_oval(surf, ox - 24 * sc, ground_y - 10 * sc, ox + 24 * sc, ground_y + 8 * sc, fill="#1D3557", outline="#4CC9F0", width=ow)
        w_off = math.sin(t * 3.0) * 4 * sc
        draw_poly(surf, [(ox - 12 * sc, ground_y - 4 * sc), (ox + w_off, ground_y - 48 * sc), (ox + 12 * sc, ground_y - 4 * sc)], fill="#90E0EF", outline="#FFFFFF", width=1.2)
        draw_text(surf, ox, ground_y - 56 * sc, "▲ ПОТОК", max(8.5, int(9.5 * sc)), "#90E0EF")
    elif k == "cactus":
        draw_rect(surf, ox - 5 * sc, ground_y - 38 * sc, 10 * sc, 42 * sc, fill="#2D6A4F", outline="#1B4332", width=ow)
        draw_rect(surf, ox - 16 * sc, ground_y - 26 * sc, 11 * sc, 5 * sc, fill="#2D6A4F")
        draw_rect(surf, ox - 16 * sc, ground_y - 36 * sc, 5 * sc, 14 * sc, fill="#2D6A4F")
        draw_rect(surf, x_o := ox + 5 * sc, ground_y - 20 * sc, 11 * sc, 5 * sc, fill="#2D6A4F")
    elif k == "sand_dune":
        draw_arc_shape(surf, ox - 28 * sc, ground_y - 28 * sc, ox + 28 * sc, ground_y + 20 * sc, 0, 180, fill="#D49B4B", outline="#8C6226", width=ow)
    elif k == "urn":
        draw_oval(surf, ox - 15 * sc, ground_y - 30 * sc, ox + 15 * sc, ground_y + 4 * sc, fill="#BC6C25", outline="#5C3D24", width=ow)
        draw_rect(surf, ox - 9 * sc, ground_y - 36 * sc, 18 * sc, 8 * sc, fill="#FFD166", outline="#5C3D24", width=1.2)
    elif k == "crater":
        draw_oval(surf, ox - 26 * sc, ground_y - 16 * sc, ox + 26 * sc, ground_y + 8 * sc, fill="#374151", outline="#90E0EF", width=ow)
    elif k == "moon_rock":
        draw_poly(surf, [(ox - 22 * sc, ground_y + 4 * sc), (ox - 12 * sc, ground_y - 34 * sc), (ox + 10 * sc, ground_y - 32 * sc), (ox + 22 * sc, ground_y + 4 * sc)], fill="#4B5563", outline="#C77DFF", width=ow)
    elif k == "antenna":
        draw_rect(surf, ox - 4 * sc, ground_y - 40 * sc, 8 * sc, 44 * sc, fill="#9CA3AF", outline="#1D3557", width=ow)
        draw_oval(surf, ox - 7 * sc, ground_y - 48 * sc, ox + 7 * sc, ground_y - 34 * sc, fill="#4CC9F0")
    elif k == "ember":
        draw_oval(surf, ox - 22 * sc, ground_y - 26 * sc, ox + 22 * sc, ground_y + 6 * sc, fill="#591A1A", outline="#FFD166", width=ow)
        draw_oval(surf, ox - 10 * sc, ground_y - 18 * sc, ox + 10 * sc, ground_y - 2 * sc, fill="#FF6B35")
    elif k == "neon_barrier":
        draw_rect(surf, ox - 16 * sc, ground_y - 36 * sc, 6 * sc, 39 * sc, fill="#302270", outline="#00F5D4", width=ow)
        draw_rect(surf, ox + 10 * sc, ground_y - 36 * sc, 6 * sc, 39 * sc, fill="#302270", outline="#00F5D4", width=ow)
        draw_line_seg(surf, ox - 12 * sc, ground_y - 26 * sc, ox + 12 * sc, ground_y - 26 * sc, 3 * sc, "#FF4D6D")
        draw_line_seg(surf, ox - 12 * sc, ground_y - 14 * sc, ox + 12 * sc, ground_y - 14 * sc, 3 * sc, "#00F5D4")
    elif k == "holo_spike":
        draw_poly(surf, [(ox - 18 * sc, ground_y + 4 * sc), (ox - 4 * sc, ground_y - 42 * sc), (ox + 18 * sc, ground_y + 4 * sc)], fill="#24195C", outline="#C77DFF", width=ow)
        draw_poly(surf, [(ox - 6 * sc, ground_y + 4 * sc), (ox + 6 * sc, ground_y - 30 * sc), (ox + 16 * sc, ground_y + 4 * sc)], fill="#00F5D4", outline="#FFFFFF", width=1.2)
    elif k == "drone_mine":
        draw_oval(surf, ox - 16 * sc, ground_y - 32 * sc, ox + 16 * sc, ground_y, fill="#1F1D42", outline="#FF4D6D", width=ow)
        draw_oval(surf, ox - 6 * sc, ground_y - 22 * sc, ox + 6 * sc, ground_y - 10 * sc, fill="#FF4D6D")
    elif k == "plasma_crate":
        draw_rounded_rect(surf, ox - 18 * sc, ground_y - 32 * sc, ox + 18 * sc, ground_y + 4 * sc, 4 * sc, fill="#1B1445", outline="#00F5D4", width=ow)
        draw_rect(surf, ox - 12 * sc, ground_y - 22 * sc, 24 * sc, 10 * sc, fill="#C77DFF")
    elif k == "cyber_pylon":
        draw_rect(surf, ox - 10 * sc, ground_y - 42 * sc, 20 * sc, 45 * sc, fill="#13112B", outline="#4CC9F0", width=ow)
        draw_oval(surf, ox - 6 * sc, ground_y - 38 * sc, ox + 6 * sc, ground_y - 26 * sc, fill="#00F5D4")
    elif k == "coral_spire":
        draw_poly(surf, [(ox - 16 * sc, ground_y + 4 * sc), (ox - 12 * sc, ground_y - 36 * sc), (ox - 2 * sc, ground_y - 18 * sc), (ox + 8 * sc, ground_y - 42 * sc), (ox + 18 * sc, ground_y + 4 * sc)], fill="#FF4D6D", outline="#FFF3B0", width=ow)
    elif k == "sea_mine":
        draw_oval(surf, ox - 15 * sc, ground_y - 34 * sc, ox + 15 * sc, ground_y - 4 * sc, fill="#2B2D42", outline="#90E0EF", width=ow)
        for sx_m, sy_m in [(-18, -19), (18, -19), (0, -37), (-12, -31), (12, -31)]:
            draw_line_seg(surf, ox, ground_y - 19 * sc, ox + sx_m * sc, ground_y + sy_m * sc, 2.2 * sc, "#8D99AE")
        draw_oval(surf, ox - 5 * sc, ground_y - 24 * sc, ox + 5 * sc, ground_y - 14 * sc, fill="#FF6B35")
    elif k == "giant_shell":
        draw_arc_shape(surf, ox - 24 * sc, ground_y - 32 * sc, ox + 24 * sc, ground_y + 12 * sc, 0, 180, fill="#F4A261", outline="#5C3D24", width=ow)
        draw_oval(surf, ox - 6 * sc, ground_y - 14 * sc, ox + 6 * sc, ground_y - 2 * sc, fill="#FFF8E7")
    elif k == "anchor_wreck":
        draw_line_seg(surf, ox, ground_y - 40 * sc, ox, ground_y + 2 * sc, max(3, 5 * sc), "#495057")
        draw_line_seg(surf, ox - 14 * sc, ground_y - 32 * sc, ox + 14 * sc, ground_y - 32 * sc, max(2.5, 4 * sc), "#495057")
        draw_arc_shape(surf, ox - 20 * sc, ground_y - 22 * sc, ox + 20 * sc, ground_y + 4 * sc, 180, 180, outline="#8D99AE", width=max(2.5, 4 * sc), stroke_only=True)
    elif k == "jelly_pillar":
        draw_arc_shape(surf, ox - 18 * sc, ground_y - 42 * sc, ox + 18 * sc, ground_y - 14 * sc, 0, 180, fill="#C77DFF", outline="#90E0EF", width=ow)
        for jx in (-10, 0, 10):
            draw_line_seg(surf, ox + jx * sc, ground_y - 24 * sc, ox + jx * sc, ground_y + 2 * sc, 2.2 * sc, "#E0AAFF")
    else:
        draw_oval(surf, ox - 24 * sc, ground_y - 28 * sc, ox + 6 * sc, ground_y + 4 * sc, fill="#4A5D23", outline="#283618", width=ow)
        draw_oval(surf, ox - 6 * sc, ground_y - 34 * sc, ox + 24 * sc, ground_y + 4 * sc, fill="#606C38", outline="#283618", width=ow)


def draw_bird(surf, bx, by, b, sc):
    u = b["s"] * sc
    wing = math.sin(t * 2.2 + b["p"]) * 12 * u
    col = b["color"]
    bk = b.get("kind", "normal")
    draw_smooth_line(surf, [(bx - 16 * u, by - wing), (bx - 2 * u, by - 2 * u), (bx + 14 * u, by - wing * 0.85)], max(2, 3.8 * u), col)
    draw_oval(surf, bx - 10 * u, by - 5 * u, bx + 11 * u, by + 6 * u, fill=col, outline="#8C6D1F" if b["gold"] else ("#FFFFFF" if bk == "armored" else None), width=1.4)
    if bk == "armored" and b.get("hp", 1) > 1:
        draw_oval(surf, bx - 13 * u, by - 8 * u, bx + 14 * u, by + 9 * u, outline="#90E0EF", width=max(1.5, 2 * sc))
    elif bk == "bomber":
        draw_oval(surf, bx - 3 * u, by + 5 * u, bx + 5 * u, by + 13 * u, fill="#222222", outline="#FF6B35", width=1.2)
    elif bk == "pelican":
        draw_rect(surf, bx - 4 * u, by + 4 * u, 9 * u, 8 * u, fill="#FFD166", outline="#5C3D24", width=1.1)
    elif bk == "swift":
        draw_line_seg(surf, bx + 10 * u, by, bx + 22 * u, by, max(1.5, 2 * sc), "#00F5D4")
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
    elif kind == "fruit":
        draw_oval(surf, sx - r * 1.15, sy - r * 1.05, sx + r * 1.15, sy + r * 1.25, fill="#E63946", outline="#FFD166", width=max(1.5, 2 * sc))
        draw_poly(surf, [(sx, sy - r * 0.9), (sx + 10 * sc, sy - r * 1.5), (sx + 6 * sc, sy - r * 0.7)], fill="#7AE582", outline="#1B4332")
        draw_text(surf, sx, sy + 2 * sc, "+15", max(8.5, int(10 * sc)), "#FFF8E7")
    elif kind == "chest":
        draw_rounded_rect(surf, sx - 17 * sc, sy - 13 * sc, sx + 17 * sc, sy + 13 * sc, 5 * sc, fill="#8D5524", outline="#FFD700", width=max(1.8, 2.4 * sc))
        draw_rect(surf, sx - 17 * sc, sy - 4 * sc, 34 * sc, 4 * sc, fill="#FFD700")
        draw_oval(surf, sx - 4 * sc, sy - 5 * sc, sx + 4 * sc, sy + 5 * sc, fill="#FFD700", outline="#241812", width=1.2)
        draw_text(surf, sx, sy - 20 * sc, "СУНДУК!", max(8.5, int(9.5 * sc)), "#FFD700")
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

    if k in ("anubis", "ufo", "kraken", "drone_omega", "cyber_core", "electric_eel", "leviathan"):
        bx = boss["x"] * W
        by = boss["y"] * horizon_y
        u = 2.4 * sc
        if k == "ufo":
            c_b = "#FF8FA3" if flash else "#4CC9F0"
            draw_oval(surf, bx - 14 * u, by - 14 * u, bx + 14 * u, by + 2 * u, fill="#90E0EF", outline="#FFFFFF", width=ow)
            draw_oval(surf, bx - 28 * u, by - 3 * u, bx + 28 * u, by + 11 * u, fill=c_b, outline="#1D3557", width=ow)
            for lx in (-16, 0, 16):
                draw_oval(surf, bx + (lx - 3) * u, by + 2 * u, bx + (lx + 3) * u, by + 7 * u, fill="#FFD166")
        elif k == "drone_omega":
            c_b = "#FF8FA3" if flash else "#1F1D42"
            draw_oval(surf, bx - 20 * u, by - 12 * u, bx + 20 * u, by + 12 * u, fill=c_b, outline="#00F5D4", width=ow)
            draw_line_seg(surf, bx - 28 * u, by - 12 * u, bx - 6 * u, by - 12 * u, max(2, 3.5 * sc), "#C77DFF")
            draw_line_seg(surf, bx + 6 * u, by - 12 * u, bx + 28 * u, by - 12 * u, max(2, 3.5 * sc), "#C77DFF")
            draw_oval(surf, bx - 9 * u, by - 5 * u, bx + 1 * u, by + 5 * u, fill="#FF4D6D", outline="#FFFFFF")
        elif k == "cyber_core":
            c_b = "#FF8FA3" if flash else "#302270"
            draw_poly(surf, [(bx - 22 * u, by), (bx, by - 20 * u), (bx + 22 * u, by), (bx, by + 20 * u)], fill=c_b, outline="#00F5D4", width=ow)
            draw_oval(surf, bx - 9 * u, by - 9 * u, bx + 9 * u, by + 9 * u, fill="#C77DFF", outline="#FFFFFF", width=1.6)
        elif k == "electric_eel":
            c_b = "#FF8FA3" if flash else "#0B4664"
            wv_e = math.sin(boss["phase"] * 2.5) * 7 * u
            draw_smooth_line(surf, [(bx - 24 * u, by), (bx - 4 * u, by + wv_e), (bx + 16 * u, by - wv_e), (bx + 32 * u, by + 4 * u)], max(5, 11 * u), c_b)
            draw_oval(surf, bx - 28 * u, by - 9 * u, bx - 10 * u, by + 7 * u, fill="#1E7D9E", outline="#00F5D4", width=ow)
            draw_oval(surf, bx - 22 * u, by - 5 * u, bx - 16 * u, by + 1 * u, fill="#FFD166")
        elif k == "leviathan":
            c_b = "#FF8FA3" if flash else "#093A52"
            draw_oval(surf, bx - 26 * u, by - 14 * u, bx + 24 * u, by + 12 * u, fill=c_b, outline="#4CC9F0", width=ow)
            draw_poly(surf, [(bx - 10 * u, by - 12 * u), (bx + 2 * u, by - 24 * u), (bx + 12 * u, by - 12 * u)], fill="#2EC4B6", outline="#CAF0F8")
            draw_poly(surf, [(bx + 22 * u, by), (bx + 36 * u, by - 12 * u), (bx + 36 * u, by + 12 * u)], fill="#2EC4B6")
            draw_oval(surf, bx - 18 * u, by - 6 * u, bx - 10 * u, by + 2 * u, fill="#00F5D4")
        elif k == "anubis":
            c_b = "#FF8FA3" if flash else "#1B1B1E"
            draw_poly(surf, [(bx - 18 * u, by + 10 * u), (bx, by - 14 * u), (bx + 18 * u, by + 10 * u)], fill=c_b, outline="#FFD700", width=ow)
            draw_poly(surf, [(bx - 10 * u, by - 12 * u), (bx - 12 * u, by - 25 * u), (bx - 3 * u, by - 13 * u)], fill="#FFD700")
            draw_poly(surf, [(bx + 10 * u, by - 12 * u), (bx + 12 * u, by - 25 * u), (bx + 3 * u, by - 13 * u)], fill="#FFD700")
            draw_oval(surf, bx - 9 * u, by - 8 * u, bx - 3 * u, by - 2 * u, fill="#00F5D4")
        else:
            c_b = "#FF8FA3" if flash else "#7B2CBF"
            draw_oval(surf, bx - 20 * u, by - 16 * u, bx + 20 * u, by + 10 * u, fill=c_b, outline="#E0AAFF", width=ow)
            for tx in (-14, -5, 5, 14):
                sw = math.sin(boss["phase"] * 2 + tx) * 4 * u
                draw_smooth_line(surf, [(bx + tx * u, by + 8 * u), (bx + tx * u + sw, by + 24 * u)], max(3, 5 * u), "#C77DFF")
            draw_oval(surf, bx - 12 * u, by - 6 * u, bx - 4 * u, by + 2 * u, fill="#00F5D4")
        if boss["state"] == "swoop_warn":
            draw_text(surf, bx, by - 26 * u, "ПИКЕ!", max(12, int(15 * sc)), "#FF4D6D")
    elif k == "eagle":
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

    elif k == "heron":
        bx, by = boss["x"] * W, boss["y"] * horizon_y
        u = 2.4 * sc
        wing = math.sin(boss["phase"] * 2.4) * 16 * u
        body_col = "#FF8FA3" if flash else "#B8C4CC"
        draw_smooth_line(surf, [(bx + 2 * u, by - 3 * u), (bx + 20 * u, by - wing * 0.9 - 10 * u)], max(3, 7 * u), "#7A8B99")
        draw_oval(surf, bx - 15 * u, by - 8 * u, bx + 16 * u, by + 8 * u, fill=body_col, outline="#243440", width=ow)
        draw_oval(surf, bx - 22 * u, by - 14 * u, bx - 10 * u, by - 2 * u, fill="#EDF2F4", outline="#243440", width=ow)
        draw_poly(surf, [(bx - 12 * u, by - 12 * u), (bx + 2 * u, by - 18 * u), (bx - 8 * u, by - 8 * u)], fill="#2B2D42")
        draw_poly(surf, [(bx - 21 * u, by - 10 * u), (bx - 42 * u, by - 6 * u), (bx - 21 * u, by - 3 * u)], fill="#FF9F1C", outline="#243440", width=1.3)
        draw_oval(surf, bx - 18 * u, by - 10 * u, bx - 14 * u, by - 6 * u, fill="#FFD166")
        draw_smooth_line(surf, [(bx - 2 * u, by), (bx + 16 * u, by - wing * 1.15)], max(3, 8 * u), body_col)
    elif k == "falcon":
        bx, by = boss["x"] * W, boss["y"] * horizon_y
        u = 2.5 * sc
        wing = math.sin(boss["phase"] * 2.7) * 18 * u
        body_col = "#FFF3B0" if flash else "#8B5A2B"
        draw_poly(surf, [(bx - 2 * u, by - 3 * u), (bx + 18 * u, by - wing - 12 * u), (bx + 20 * u, by - wing * 0.3)], fill="#A67B5B", outline="#3E2723", width=ow)
        draw_oval(surf, bx - 16 * u, by - 9 * u, bx + 16 * u, by + 9 * u, fill=body_col, outline="#3E2723", width=ow)
        draw_oval(surf, bx - 23 * u, by - 12 * u, bx - 7 * u, by + 2 * u, fill=body_col, outline="#3E2723", width=ow)
        draw_poly(surf, [(bx - 22 * u, by - 7 * u), (bx - 33 * u, by - 2 * u), (bx - 21 * u, by + 1 * u)], fill="#FFD166", outline="#3E2723")
        draw_oval(surf, bx - 18 * u, by - 8 * u, bx - 13 * u, by - 3 * u, fill="#FFD60A")
        draw_poly(surf, [(bx - 4 * u, by), (bx + 15 * u, by - wing * 1.2 - 5 * u), (bx + 16 * u, by - wing * 0.2 + 4 * u)], fill="#C9A255", outline="#3E2723", width=ow)
        if boss["state"] == "swoop_warn":
            draw_text(surf, bx, by - 26 * u, "ПИКЕ!", max(12, int(15 * sc)), "#FF4D6D")
    elif k == "toucan":
        bx, by = boss["x"] * W, boss["y"] * horizon_y
        u = 2.4 * sc
        wing = math.sin(boss["phase"] * 2.5) * 16 * u
        body_col = "#FF8FA3" if flash else "#1B1B1E"
        draw_smooth_line(surf, [(bx + 2 * u, by - 3 * u), (bx + 20 * u, by - wing * 0.9 - 10 * u)], max(3, 7 * u), "#2D6A4F")
        draw_oval(surf, bx - 15 * u, by - 9 * u, bx + 16 * u, by + 9 * u, fill=body_col, outline="#111111", width=ow)
        draw_oval(surf, bx - 11 * u, by - 7 * u, bx - 1 * u, by + 6 * u, fill="#FFD166")
        draw_oval(surf, bx - 22 * u, by - 11 * u, bx - 8 * u, by + 2 * u, fill=body_col, outline="#111111", width=ow)
        draw_poly(surf, [(bx - 21 * u, by - 8 * u), (bx - 36 * u, by - 2 * u), (bx - 21 * u, by + 4 * u)], fill="#FF6B35", outline="#111111", width=1.4)
        draw_oval(surf, bx - 17 * u, by - 7 * u, bx - 13 * u, by - 3 * u, fill="#4CC9F0")
        draw_smooth_line(surf, [(bx - 2 * u, by), (bx + 15 * u, by - wing * 1.15)], max(3, 8 * u), body_col)
    elif k == "phoenix":
        bx, by = boss["x"] * W, boss["y"] * horizon_y
        u = 2.5 * sc
        wing = math.sin(boss["phase"] * 2.7) * 18 * u
        body_col = "#FFF3B0" if flash else "#E63946"
        draw_smooth_line(surf, [(bx + 12 * u, by + 2 * u), (bx + 32 * u, by + 8 * u), (bx + 42 * u, by - 2 * u)], max(3, 5 * u), "#FF9F1C")
        draw_poly(surf, [(bx - 2 * u, by - 3 * u), (bx + 18 * u, by - wing - 12 * u), (bx + 20 * u, by - wing * 0.3)], fill="#FF9F1C", outline="#7B241C", width=ow)
        draw_oval(surf, bx - 16 * u, by - 9 * u, bx + 16 * u, by + 9 * u, fill=body_col, outline="#7B241C", width=ow)
        draw_oval(surf, bx - 23 * u, by - 12 * u, bx - 7 * u, by + 2 * u, fill=body_col, outline="#7B241C", width=ow)
        draw_poly(surf, [(bx - 16 * u, by - 11 * u), (bx - 10 * u, by - 21 * u), (bx - 8 * u, by - 10 * u)], fill="#FFD166")
        draw_oval(surf, bx - 18 * u, by - 8 * u, bx - 13 * u, by - 3 * u, fill="#FFF3B0")
        draw_poly(surf, [(bx - 4 * u, by), (bx + 15 * u, by - wing * 1.2 - 5 * u), (bx + 16 * u, by - wing * 0.2 + 4 * u)], fill="#FFD166", outline="#7B241C", width=ow)
        if boss["state"] == "swoop_warn":
            draw_text(surf, bx, by - 26 * u, "ПИКЕ!", max(12, int(15 * sc)), "#FF4D6D")
    elif k == "anaconda":
        hx = boss["x"] * W
        hy = ground_y - 26 * sc
        warn = (boss["state"] == "warn")
        body_c = "#FF8FA3" if flash else ("#E63946" if warn else "#2D6A4F")
        draw_oval(surf, hx - 52 * sc, ground_y - 6 * sc, hx + 64 * sc, ground_y + 10 * sc, fill=LEVELS[cur_level]["shadow_color"])
        wv = math.sin(boss["phase"] * 2.4) * 14 * sc
        draw_smooth_line(surf, [(hx - 36 * sc, hy), (hx - 6 * sc, hy - wv), (hx + 24 * sc, hy + wv), (hx + 56 * sc, ground_y - 10 * sc)], max(6, 22 * sc), body_c)
        draw_oval(surf, hx - 62 * sc, hy - 18 * sc, hx - 22 * sc, hy + 10 * sc, fill="#40916C", outline="#1B4332", width=ow)
        draw_oval(surf, hx - 50 * sc, hy - 12 * sc, hx - 41 * sc, hy - 4 * sc, fill="#FFD166", outline="#111111")
        draw_line_seg(surf, hx - 62 * sc, hy - 2 * sc, hx - 74 * sc, hy - 4 * sc, 2 * sc, "#FF4D6D")
        if warn:
            draw_text(surf, hx - 10 * sc, hy - 40 * sc, "БРОСОК!", max(12, int(15 * sc)), "#FF4D6D")
    elif k in ("swamp_croc", "bison", "lavacroc", "magma_golem", "gorilla", "scorpion", "cobra", "rover", "mech_hound", "poseidon_crab"):
        hx = boss["x"] * W
        hy = ground_y - (28 if k in ("swamp_croc", "lavacroc") else 44) * sc
        warn = (boss["state"] == "warn")
        draw_oval(surf, hx - 60 * sc, ground_y - 6 * sc, hx + 60 * sc, ground_y + 10 * sc, fill=LEVELS[cur_level]["shadow_color"])
        if k == "mech_hound":
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#1F1D42")
            draw_rect(surf, hx - 34 * sc, hy - 4 * sc, 16 * sc, 48 * sc, fill=c_b, outline="#00F5D4", width=ow)
            draw_rect(surf, hx + 16 * sc, hy - 4 * sc, 16 * sc, 48 * sc, fill=c_b, outline="#00F5D4", width=ow)
            draw_oval(surf, hx - 44 * sc, hy - 28 * sc, hx + 46 * sc, hy + 16 * sc, fill=c_b, outline="#C77DFF", width=ow)
            draw_poly(surf, [(hx - 74 * sc, hy - 14 * sc), (hx - 40 * sc, hy - 34 * sc), (hx - 32 * sc, hy + 4 * sc)], fill="#302270", outline="#00F5D4", width=ow)
            draw_oval(surf, hx - 58 * sc, hy - 22 * sc, hx - 48 * sc, hy - 12 * sc, fill="#FF4D6D")
        elif k == "poseidon_crab":
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#D94E28")
            draw_oval(surf, hx - 52 * sc, hy - 26 * sc, hx + 52 * sc, hy + 22 * sc, fill=c_b, outline="#FFD166", width=ow)
            for lx_c in (-36, -14, 14, 36):
                draw_line_seg(surf, hx + lx_c * sc, hy + 16 * sc, hx + lx_c * 1.15 * sc, ground_y + 2 * sc, max(3, 6 * sc), "#B5334A")
            draw_oval(surf, hx - 82 * sc, hy - 14 * sc, hx - 46 * sc, hy + 12 * sc, fill="#FF6B35", outline="#FFD166", width=ow)
            draw_oval(surf, hx - 22 * sc, hy - 36 * sc, hx - 10 * sc, hy - 24 * sc, fill="#00F5D4")
            draw_oval(surf, hx + 8 * sc, hy - 36 * sc, hx + 20 * sc, hy - 24 * sc, fill="#00F5D4")
        elif k == "scorpion":
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#D97706")
            draw_oval(surf, hx - 46 * sc, hy - 14 * sc, hx + 42 * sc, hy + 24 * sc, fill=c_b, outline="#241812", width=ow)
            draw_smooth_line(surf, [(hx + 34 * sc, hy), (hx + 56 * sc, hy - 34 * sc), (hx + 22 * sc, hy - 56 * sc), (hx + 6 * sc, hy - 44 * sc)], max(4, 10 * sc), c_b)
            draw_oval(surf, hx - 66 * sc, hy - 4 * sc, hx - 36 * sc, hy + 22 * sc, fill="#FFD166", outline="#241812", width=ow)
        elif k == "cobra":
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#2D6A4F")
            draw_smooth_line(surf, [(hx + 40 * sc, ground_y - 8 * sc), (hx + 8 * sc, ground_y - 12 * sc), (hx - 24 * sc, hy - 14 * sc)], max(6, 16 * sc), c_b)
            draw_oval(surf, hx - 46 * sc, hy - 38 * sc, hx - 4 * sc, hy + 2 * sc, fill="#7AE582", outline="#1B4332", width=ow)
            draw_oval(surf, hx - 38 * sc, hy - 28 * sc, hx - 28 * sc, hy - 18 * sc, fill="#FFD166")
        elif k == "rover":
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#4CC9F0")
            draw_rect(surf, hx - 44 * sc, hy - 14 * sc, 88 * sc, 36 * sc, fill=c_b, outline="#1D3557", width=ow)
            draw_rect(surf, hx - 54 * sc, hy - 34 * sc, 48 * sc, 16 * sc, fill="#1D3557", outline="#FFFFFF", width=1.4)
            for wx in (-28, 0, 28):
                draw_oval(surf, hx + (wx - 12) * sc, ground_y - 18 * sc, hx + (wx + 12) * sc, ground_y + 6 * sc, fill="#2B2D42", outline="#90E0EF", width=1.6)
        elif k in ("swamp_croc", "lavacroc"):
            base_c = "#2D6A4F" if k == "swamp_croc" else "#591A1A"
            out_c = "#1B4332" if k == "swamp_croc" else "#FF6B35"
            sp_c = "#7AE582" if k == "swamp_croc" else "#FF9F1C"
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else base_c)
            draw_oval(surf, hx - 52 * sc, hy - 20 * sc, hx + 56 * sc, hy + 18 * sc, fill=c_b, outline=out_c, width=ow)
            draw_poly(surf, [(hx - 82 * sc, hy - 6 * sc), (hx - 40 * sc, hy - 22 * sc), (hx - 40 * sc, hy + 12 * sc)], fill=c_b, outline=out_c, width=ow)
            for sx in (-20, 0, 20):
                draw_poly(surf, [(hx + (sx - 6) * sc, hy - 18 * sc), (hx + sx * sc, hy - 30 * sc), (hx + (sx + 6) * sc, hy - 18 * sc)], fill=sp_c)
            draw_oval(surf, hx - 58 * sc, hy - 16 * sc, hx - 48 * sc, hy - 7 * sc, fill="#FFD166")
        elif k == "magma_golem":
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#3D2626")
            draw_rect(surf, hx - 34 * sc, hy - 10 * sc, 24 * sc, 56 * sc, fill=c_b, outline="#FF6B35", width=ow)
            draw_rect(surf, hx + 10 * sc, hy - 10 * sc, 24 * sc, 56 * sc, fill=c_b, outline="#FF6B35", width=ow)
            draw_oval(surf, hx - 46 * sc, hy - 44 * sc, hx + 46 * sc, hy + 20 * sc, fill=c_b, outline="#FF6B35", width=ow)
            draw_oval(surf, hx - 26 * sc, hy - 68 * sc, hx + 22 * sc, hy - 26 * sc, fill="#291818", outline="#FF9F1C", width=ow)
            draw_oval(surf, hx - 16 * sc, hy - 54 * sc, hx - 4 * sc, hy - 44 * sc, fill="#FFD166")
            draw_line_seg(surf, hx - 20 * sc, hy - 18 * sc, hx + 16 * sc, hy + 4 * sc, 3 * sc, "#FF6B35")
        elif k == "gorilla":
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#343A40")
            draw_rect(surf, hx - 34 * sc, hy - 8 * sc, 22 * sc, 52 * sc, fill=c_b, outline="#1B1B1E", width=ow)
            draw_rect(surf, hx + 10 * sc, hy - 8 * sc, 22 * sc, 52 * sc, fill=c_b, outline="#1B1B1E", width=ow)
            draw_oval(surf, hx - 48 * sc, hy - 44 * sc, hx + 46 * sc, hy + 18 * sc, fill=c_b, outline="#1B1B1E", width=ow)
            draw_oval(surf, hx - 12 * sc, hy - 38 * sc, hx + 34 * sc, hy + 4 * sc, fill="#ADB5BD")
            draw_oval(surf, hx - 54 * sc, hy - 66 * sc, hx - 10 * sc, hy - 26 * sc, fill=c_b, outline="#1B1B1E", width=ow)
            draw_oval(surf, hx - 44 * sc, hy - 52 * sc, hx - 34 * sc, hy - 43 * sc, fill="#FF9F1C")
        else:
            c_b = "#FF8FA3" if flash else ("#E63946" if warn else "#5C3D24")
            draw_rect(surf, hx - 34 * sc, hy - 10 * sc, 22 * sc, 54 * sc, fill=c_b, outline="#2B1B12", width=ow)
            draw_rect(surf, hx + 12 * sc, hy - 10 * sc, 22 * sc, 54 * sc, fill=c_b, outline="#2B1B12", width=ow)
            draw_oval(surf, hx - 48 * sc, hy - 42 * sc, hx + 48 * sc, hy + 18 * sc, fill=c_b, outline="#2B1B12", width=ow)
            draw_oval(surf, hx - 66 * sc, hy - 34 * sc, hx - 14 * sc, hy + 16 * sc, fill="#3E2723", outline="#2B1B12", width=ow)
            draw_arc_shape(surf, hx - 74 * sc, hy - 54 * sc, hx - 32 * sc, hy - 16 * sc, 160, 140, outline="#FFFCE6", width=max(2, 5 * sc), stroke_only=True)
            draw_oval(surf, hx - 52 * sc, hy - 20 * sc, hx - 42 * sc, hy - 10 * sc, fill="#FFD166")
        if warn:
            draw_text(surf, hx - 12 * sc, hy - 62 * sc, "РЫВОК!", max(12, int(15 * sc)), "#FF4D6D")
    else:
        hx = boss["x"] * W
        pounce = math.sin((0.78 - boss["x"]) / 0.64 * math.pi) * 26 * sc if boss["state"] == "charge" else 0.0
        hy = ground_y - 28 * sc - pounce
        warn = (boss["state"] == "warn")
        if k == "jaguar":
            fur_col = "#FF8FA3" if flash else ("#E63946" if warn else "#2B2D42")
            dark_col = "#FFB3C1" if flash else ("#A81D2B" if warn else "#1A1B26")
            spot_col = "#7B2CBF"
        elif k == "steppe_wolf":
            fur_col = "#FF8FA3" if flash else ("#E63946" if warn else "#8D99AE")
            dark_col = "#FFB3C1" if flash else ("#A81D2B" if warn else "#5C677D")
            spot_col = "#6C757D"
        else:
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
    if boss["state"] == "duck_warn":
        bx_w = boss["x"] * W
        by_w = (boss["y"] * horizon_y - 36 * sc) if boss["mode"] == "air" else (ground_y - 86 * sc)
        draw_text(surf, bx_w - 16 * sc, by_w, "ПРИГНИСЬ! ▼", max(13, int(16 * sc)), "#FF9F1C")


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
        elif pk == "high_sweep":
            draw_arc_shape(surf, x - 34 * sc, y - 22 * sc, x + 28 * sc, y + 22 * sc, 95, 170, fill="#FF4D6D", outline="#FFD166", width=max(2, 2.8 * sc))
            draw_line_seg(surf, x - 20 * sc, y, x + 36 * sc, y, max(2, 3.2 * sc), "#FFF3B0")
            draw_text(surf, x, y - 24 * sc, "▼", max(10, int(12 * sc)), "#FFD166")
        elif pk == "horn_rock":
            r = 14 * sc
            draw_poly(
                surf,
                [(x - r, y + r * 0.5), (x - r * 0.6, y - r), (x + r * 0.4, y - r * 0.9), (x + r, y - r * 0.1), (x + r * 0.7, y + r * 0.8)],
                fill="#8D6E63", outline="#3E2723", width=max(1.5, 2 * sc),
            )
        elif pk in ("laser_orb", "plasma_bolt", "void_bolt", "shock_orb"):
            r = 11 * sc
            c_m = "#00F5D4" if pk in ("laser_orb", "shock_orb") else ("#FF4D6D" if pk == "plasma_bolt" else "#C77DFF")
            draw_oval(surf, x - r * 1.2, y - r * 1.2, x + r * 1.2, y + r * 1.2, fill=c_m, outline="#FFFFFF", width=max(1.4, 2 * sc))
            draw_oval(surf, x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5, fill="#FFFFFF")
        elif pk == "bubble_bomb":
            r = 14 * sc
            draw_oval(surf, x - r, y - r, x + r, y + r, fill="#4CC9F0", outline="#CAF0F8", width=max(1.5, 2 * sc))
            draw_oval(surf, x - r * 0.5, y - r * 0.5, x, y, fill="#FFFFFF")
        elif pk == "hydro_beam":
            draw_rounded_rect(surf, x - 20 * sc, y - 6 * sc, x + 20 * sc, y + 6 * sc, 5 * sc, fill="#00F5D4", outline="#FFFFFF", width=1.5)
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
    elif skin == "cyber":
        draw_rect(surf, rx + eye_dx - 8 * sc, ry - 40 * sc, 16 * sc, 6 * sc, fill="#FF4D6D", outline="#4CC9F0", width=1.2)
    else:
        draw_oval(surf, rx + eye_dx - 1.5 * sc, ry - 37 * sc, rx + eye_dx + 1.5 * sc, ry - 34 * sc, fill="#222222")

    if skin == "pirate":
        draw_poly(surf, [(rx - 16 * sc * dir_f, ry - 41 * sc), (rx + 18 * sc * dir_f, ry - 41 * sc), (rx + 1 * sc * dir_f, ry - 60 * sc)], fill="#1B1B1E", outline="#FFD166", width=ow)
        draw_oval(surf, rx - 2 * sc, ry - 52 * sc, rx + 4 * sc, ry - 46 * sc, fill="#FFFFFF")
    elif skin == "crown":
        draw_poly(surf, [(rx - 10 * sc * dir_f, ry - 42 * sc), (rx - 12 * sc * dir_f, ry - 56 * sc), (rx - 4 * sc * dir_f, ry - 48 * sc), (rx + 1 * sc * dir_f, ry - 58 * sc), (rx + 6 * sc * dir_f, ry - 48 * sc), (rx + 13 * sc * dir_f, ry - 56 * sc), (rx + 11 * sc * dir_f, ry - 42 * sc)], fill="#FFD700", outline="#B45309", width=ow)
    elif skin == "viking":
        draw_arc_shape(surf, rx - 12 * sc, ry - 55 * sc, rx + 12 * sc, ry - 35 * sc, 0, 180, fill="#8D99AE", outline="#2B2D42", width=ow)
        draw_poly(surf, [(rx - 10 * sc, ry - 44 * sc), (rx - 19 * sc, ry - 59 * sc), (rx - 6 * sc, ry - 49 * sc)], fill="#FFFCE6", outline="#5C4033")
        draw_poly(surf, [(rx + 10 * sc, ry - 44 * sc), (rx + 19 * sc, ry - 59 * sc), (rx + 6 * sc, ry - 49 * sc)], fill="#FFFCE6", outline="#5C4033")
    elif skin == "ninja":
        draw_oval(surf, rx - 10 * sc, ry - 47 * sc, rx + 12 * sc, ry - 31 * sc, fill="#1E1E24", outline="#9B5DE5", width=1.2)
        draw_line_seg(surf, rx - 9 * sc * dir_f, ry - 43 * sc, rx - 22 * sc * dir_f, ry - 47 * sc, max(2, 3 * sc), "#9B5DE5")
    elif skin == "astro":
        draw_oval(surf, rx - 14 * sc, ry - 50 * sc, rx + 15 * sc, ry - 23 * sc, outline="#90E0EF", width=max(1.5, 2.2 * sc))
        draw_arc_shape(surf, rx - 9 * sc, ry - 45 * sc, rx + 11 * sc, ry - 28 * sc, 30, 120, outline="#FFFFFF", width=1.2, stroke_only=True)
    elif skin == "wizard":
        draw_poly(surf, [(rx - 15 * sc, ry - 41 * sc), (rx + 16 * sc, ry - 41 * sc), (rx + 1 * sc * dir_f, ry - 66 * sc)], fill="#5A189A", outline="#FFD166", width=ow)
        draw_oval(surf, rx - 1 * sc, ry - 55 * sc, rx + 4 * sc, ry - 50 * sc, fill="#FFD700")
    elif skin == "cyber":
        draw_arc_shape(surf, rx - 11 * sc, ry - 54 * sc, rx + 11 * sc, ry - 36 * sc, 0, 180, fill="#2B2D42", outline="#4CC9F0", width=ow)
        draw_line_seg(surf, rx - 6 * sc * dir_f, ry - 52 * sc, rx - 8 * sc * dir_f, ry - 64 * sc, max(1.5, 2 * sc), "#4CC9F0")
        draw_oval(surf, rx - 10 * sc * dir_f, ry - 66 * sc, rx - 6 * sc * dir_f, ry - 62 * sc, fill="#FF4D6D")
    elif skin == "angel":
        draw_oval(surf, rx - 12 * sc, ry - 58 * sc, rx + 12 * sc, ry - 50 * sc, outline="#FFF3B0", width=max(2, 2.6 * sc))
        draw_poly(surf, [(rx - 8 * sc * dir_f, ry - 18 * sc), (rx - 28 * sc * dir_f, ry - 34 * sc), (rx - 16 * sc * dir_f, ry - 4 * sc)], fill="#FFF8E7", outline="#FFD166", width=1.2)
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
    elif wid == "tesla":
        bx1, by1 = gx + ca * (-12 * sc + sh), gy + sa * (-12 * sc + sh)
        gx2, gy2 = gx + ca * (36 * sc + sh), gy + sa * (36 * sc + sh)
        draw_smooth_line(surf, [(bx1, by1), (gx2, gy2)], max(3, 5 * sc), "#1D3557")
        draw_oval(surf, gx2 - 6 * sc, gy2 - 6 * sc, gx2 + 6 * sc, gy2 + 6 * sc, fill="#00F5D4", outline="#FFFFFF", width=1.6)
        if p["flash_timer"] > 0:
            draw_oval(surf, gx2 - 11 * sc, gy2 - 11 * sc, gx2 + 11 * sc, gy2 + 11 * sc, outline="#4CC9F0", width=2)
    elif wid == "harpoon":
        bx1, by1 = gx + ca * (-12 * sc + sh), gy + sa * (-12 * sc + sh)
        gx2, gy2 = gx + ca * (36 * sc + sh), gy + sa * (36 * sc + sh)
        draw_smooth_line(surf, [(bx1, by1), (gx2, gy2)], max(3, 6 * sc), "#495057")
        px_h, py_h = -sa * 5 * sc, ca * 5 * sc
        draw_poly(surf, [(gx2 + px_h, gy2 + py_h), (gx2 + ca * 12 * sc, gy2 + sa * 12 * sc), (gx2 - px_h, gy2 - py_h)], fill="#90E0EF", outline="#1D3557")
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
    is_crouched = (p.get("crouch_timer", 0.0) > 0.0 and jy <= 4)
    bob = 0 if (jy > 0 or is_crouched) else math.sin(phase * 2) * 6 * esc
    y = mount_cy + bob - jy * sc + (26 * esc if is_crouched else 0.0)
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
    elif animal == "hippo":
        body_c = "#E76F51" if hurt else "#7D6B91"
        head_c = "#E76F51" if hurt else "#8E7AA3"
        dark_c = "#B54830" if hurt else "#5B4B6B"
        ear_c = "#6D597A"
        line_c = "#2B1E2E"
    elif animal == "rhino":
        body_c = "#E76F51" if hurt else "#78828E"
        head_c = "#E76F51" if hurt else "#858F9C"
        dark_c = "#B54830" if hurt else "#495057"
        ear_c = "#5C677D"
        line_c = "#212529"
    elif animal == "titanoboa":
        body_c = "#E76F51" if hurt else "#2D6A4F"
        head_c = "#E76F51" if hurt else "#40916C"
        dark_c = "#B54830" if hurt else "#1B4332"
        ear_c = "#7AE582"
        line_c = "#0F291E"
    elif animal == "caldera_lizard":
        body_c = "#E76F51" if hurt else "#5C2626"
        head_c = "#E76F51" if hurt else "#73302A"
        dark_c = "#B54830" if hurt else "#3D1818"
        ear_c = "#FF6B35"
        line_c = "#260E0E"
    elif animal == "mammoth":
        body_c = "#E76F51" if hurt else "#6B4423"
        head_c = "#E76F51" if hurt else "#7D522D"
        dark_c = "#B54830" if hurt else "#4E3017"
        ear_c = "#5C3A1E"
        line_c = "#36200F"
    elif animal == "camel":
        body_c = "#E76F51" if hurt else "#D4A373"
        head_c = "#E76F51" if hurt else "#E0B686"
        dark_c = "#B54830" if hurt else "#A47148"
        ear_c = "#8C5E3C"
        line_c = "#4A321F"
    elif animal == "astro_ele":
        body_c = "#E76F51" if hurt else "#DCEBF7"
        head_c = "#E76F51" if hurt else "#90E0EF"
        dark_c = "#B54830" if hurt else "#4CC9F0"
        ear_c = "#4CC9F0"
        line_c = "#1D3557"
    elif animal == "cyber_panther":
        body_c = "#E76F51" if hurt else "#1F244B"
        head_c = "#E76F51" if hurt else "#2D326B"
        dark_c = "#B54830" if hurt else "#121530"
        ear_c = "#00F5D4"
        line_c = "#00F5D4"
    elif animal == "shark":
        body_c = "#E76F51" if hurt else "#2B6CB0"
        head_c = "#E76F51" if hurt else "#4CC9F0"
        dark_c = "#B54830" if hurt else "#1A365D"
        ear_c = "#90E0EF"
        line_c = "#0B2545"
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

    ar = p["armor_lvl"]
    if animal == "titanoboa":
        wv = math.sin(phase * 2.4) * 10 * esc
        draw_smooth_line(surf, [(cx - 106 * de, y + 48 * esc - wv), (cx - 64 * de, y + 36 * esc + wv), (cx - 16 * de, y + 46 * esc - wv), (cx + 38 * de, y + 38 * esc), (cx + 68 * de, y - 6 * esc)], max(10, 30 * esc), dark_c)
        draw_smooth_line(surf, [(cx - 98 * de, y + 46 * esc - wv), (cx - 56 * de, y + 32 * esc + wv), (cx - 8 * de, y + 42 * esc - wv), (cx + 42 * de, y + 34 * esc), (cx + 68 * de, y - 10 * esc)], max(8, 22 * esc), body_c)
        for sx in (-66, -34, -2, 26):
            draw_oval(surf, cx + sx * de - 8 * esc, y + 24 * esc, cx + sx * de + 8 * esc, y + 36 * esc, fill="#D8F3DC" if ar < 3 else "#FFD700")
        draw_oval(surf, cx - 54 * de, y - 40 * esc, cx + 52 * de, y + 36 * esc, fill=body_c, outline=line_c, width=ow)
        if ar > 0:
            a_col = "#A8DADC" if ar == 1 else ("#FFD166" if ar == 2 else "#FF4D6D")
            draw_arc_shape(surf, cx - 56 * de, y - 42 * esc, cx + 48 * de, y + 20 * esc, 10, 160, fill=a_col, outline=line_c, width=ow)
        draw_rider(surf, cx - 6 * de, y - 46 * esc, sc, p, d)
        draw_oval(surf, cx + 40 * de, y - 48 * esc, cx + 114 * de, y - 4 * esc, fill=head_c, outline=line_c, width=ow)
        draw_line_seg(surf, cx + 110 * de, y - 22 * esc, cx + 132 * de, y - 26 * esc, max(1.5, 2.5 * esc), "#FF4D6D")
        draw_line_seg(surf, cx + 132 * de, y - 26 * esc, cx + 140 * de, y - 32 * esc, max(1.2, 2 * esc), "#FF4D6D")
        draw_line_seg(surf, cx + 132 * de, y - 26 * esc, cx + 140 * de, y - 20 * esc, max(1.2, 2 * esc), "#FF4D6D")
        draw_oval(surf, cx + 82 * de, y - 38 * esc, cx + 94 * de, y - 26 * esc, fill="#FFD60A", outline=line_c)
        draw_oval(surf, cx + 87 * de, y - 36 * esc, cx + 90 * de, y - 28 * esc, fill="#000000")
        f_back = (cx - 46 * de, ground_y)
        f_front = (cx + 36 * de, ground_y)
    elif animal == "shark":
        wv_s = math.sin(phase * 2.2) * 8 * esc
        draw_poly(surf, [(cx - 72 * de, y + wv_s), (cx - 114 * de, y - 34 * esc + wv_s), (cx - 98 * de, y + wv_s), (cx - 114 * de, y + 32 * esc + wv_s)], fill=dark_c, outline=line_c, width=ow)
        draw_poly(surf, [(cx - 18 * de, y - 38 * esc), (cx - 4 * de, y - 82 * esc), (cx + 18 * de, y - 36 * esc)], fill=dark_c, outline=line_c, width=ow)
        draw_oval(surf, cx - 78 * de, y - 42 * esc, cx + 82 * de, y + 34 * esc, fill=body_c, outline=line_c, width=ow)
        draw_oval(surf, cx - 64 * de, y + 2 * esc, cx + 68 * de, y + 30 * esc, fill="#E0FBFC" if not hurt else "#FFB3C1")
        if ar > 0:
            a_col = "#A8DADC" if ar == 1 else ("#FFD166" if ar == 2 else "#FF4D6D")
            draw_arc_shape(surf, cx - 56 * de, y - 42 * esc, cx + 48 * de, y + 20 * esc, 10, 160, fill=a_col, outline=line_c, width=ow)
        draw_rider(surf, cx - 6 * de, y - 46 * esc, sc, p, d)
        draw_poly(surf, [(cx + 48 * de, y - 34 * esc), (cx + 126 * de, y - 6 * esc), (cx + 68 * de, y + 24 * esc)], fill=head_c, outline=line_c, width=ow)
        for tx_s in (78, 90, 102):
            draw_poly(surf, [(cx + tx_s * de, y + 8 * esc), (cx + (tx_s + 4) * de, y + 18 * esc), (cx + (tx_s + 8) * de, y + 8 * esc)], fill="#FFFFFF")
        draw_oval(surf, cx + 66 * de, y - 24 * esc, cx + 78 * de, y - 12 * esc, fill="#00F5D4", outline=line_c)
        draw_oval(surf, cx + 70 * de, y - 20 * esc, cx + 74 * de, y - 16 * esc, fill="#000000")
        f_back = (cx - 46 * de, ground_y)
        f_front = (cx + 36 * de, ground_y)
    else:
        draw_leg(surf, cx - 46 * de, y + 20 * esc, phase + math.pi, dark_c, esc, jy, d)
        draw_leg(surf, cx + 40 * de, y + 20 * esc, phase + 0.7, dark_c, esc, jy, d)

        tail_wave = math.sin(phase * 2) * 7 * esc
        tx, ty = cx - 104 * de, y + 8 * esc + tail_wave
        if animal == "caldera_lizard":
            draw_poly(surf, [(cx - 64 * de, y - 14 * esc), (cx - 122 * de, y + 10 * esc + tail_wave), (cx - 64 * de, y + 22 * esc)], fill=dark_c, outline=line_c, width=ow)
        else:
            draw_smooth_line(surf, [(cx - 72 * de, y - 6 * esc), (cx - 90 * de, y + 4 * esc), (tx, ty)], max(2, 5 * esc), line_c)
            draw_oval(surf, tx - 6 * esc, ty - 4 * esc, tx + 4 * esc, ty + 6 * esc, fill=dark_c)

        draw_oval(surf, cx - 80 * de, y - 48 * esc, cx + 74 * de, y + 42 * esc, fill=body_c, outline=line_c, width=ow)

        if animal == "mammoth":
            for fx_off in (-55, -30, -5, 20, 42):
                draw_poly(surf, [(cx + (fx_off - 14) * de, y + 26 * esc), (cx + fx_off * de, y + 48 * esc), (cx + (fx_off + 14) * de, y + 26 * esc)], fill=dark_c)
        elif animal == "caldera_lizard":
            for sx_off in (-52, -26, 0, 26):
                draw_poly(surf, [(cx + (sx_off - 10) * de, y - 42 * esc), (cx + sx_off * de, y - 66 * esc), (cx + (sx_off + 10) * de, y - 42 * esc)], fill="#FF9F1C", outline=line_c, width=1.4)
        elif animal == "camel":
            draw_oval(surf, cx - 34 * esc, y - 74 * esc, cx + 18 * esc, y - 22 * esc, fill=body_c, outline=line_c, width=ow)
        elif animal == "astro_ele":
            draw_rect(surf, cx - 44 * esc, y - 34 * esc, 36 * esc, 18 * esc, fill="#1D3557", outline="#4CC9F0", width=1.4)
        elif animal == "cyber_panther":
            draw_line_seg(surf, cx - 64 * de, y - 4 * esc, cx + 52 * de, y - 12 * esc, max(2, 4 * esc), "#00F5D4")
            draw_line_seg(surf, cx - 46 * de, y + 8 * esc, cx + 32 * de, y + 4 * esc, max(1.5, 2.5 * esc), "#C77DFF")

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
        if animal == "caldera_lizard":
            draw_poly(surf, [(cx + 80 * de, y - 44 * esc), (cx + 136 * de, y - 22 * esc), (cx + 128 * de, y + 4 * esc), (cx + 76 * de, y + 2 * esc)], fill=head_c, outline=line_c, width=ow)
            draw_poly(surf, [(cx + 50 * de, y - 48 * esc), (cx + 34 * de, y - 74 * esc), (cx + 66 * de, y - 52 * esc)], fill="#FF9F1C", outline=line_c)
            draw_poly(surf, [(cx + 102 * de, y - 4 * esc), (cx + 108 * de, y - 16 * esc), (cx + 114 * de, y - 4 * esc)], fill="#FFFCE6")
        elif animal == "hippo":
            draw_oval(surf, cx + 68 * de, y - 42 * esc, cx + 132 * de, y + 6 * esc, fill=head_c, outline=line_c, width=ow)
            draw_oval(surf, cx + 112 * de, y - 30 * esc, cx + 122 * de, y - 20 * esc, fill=dark_c)
            draw_poly(surf, [(cx + 96 * de, y - 8 * esc), (cx + 102 * de, y - 22 * esc), (cx + 108 * de, y - 8 * esc)], fill=tusk_col, outline=line_c)
            draw_poly(surf, [(cx + 114 * de, y - 6 * esc), (cx + 119 * de, y - 18 * esc), (cx + 124 * de, y - 6 * esc)], fill=tusk_col, outline=line_c)
        elif animal == "rhino":
            draw_poly(surf, [(cx + 96 * de, y - 30 * esc), (cx + 132 * de, y - 66 * esc), (cx + 116 * de, y - 18 * esc)], fill=tusk_col, outline=line_c, width=ow)
            draw_poly(surf, [(cx + 80 * de, y - 38 * esc), (cx + 96 * de, y - 58 * esc), (cx + 96 * de, y - 32 * esc)], fill=tusk_col, outline=line_c, width=max(1, 1.4 * esc))
        elif animal == "mammoth":
            tusk_pts = [
                (cx + 92 * de, y - 6 * esc), (cx + 132 * de, y + 6 * esc),
                (cx + 162 * de, y - 16 * esc), (cx + 158 * de, y - 46 * esc),
                (cx + 148 * de, y - 18 * esc), (cx + 124 * de, y - 4 * esc),
                (cx + 90 * de, y - 14 * esc),
            ]
            draw_poly(surf, tusk_pts, fill=tusk_col, outline="#8C826B", width=max(1, 1.8 * esc))
        elif animal == "indian":
            draw_poly(surf, [(cx + 94 * de, y - 5 * esc), (cx + 120 * de, y - 4 * esc), (cx + 112 * de, y + 4 * esc), (cx + 92 * de, y + 3 * esc)], fill=tusk_col, outline="#8C826B", width=max(1, 1.3 * esc))
        elif animal == "camel":
            draw_oval(surf, cx + 82 * de, y - 40 * esc, cx + 130 * de, y - 2 * esc, fill=head_c, outline=line_c, width=ow)
        elif animal == "cyber_panther":
            draw_poly(surf, [(cx + 42 * de, y - 48 * esc), (cx + 50 * de, y - 76 * esc), (cx + 66 * de, y - 50 * esc)], fill=dark_c, outline="#00F5D4", width=ow)
            draw_poly(surf, [(cx + 66 * de, y - 48 * esc), (cx + 76 * de, y - 74 * esc), (cx + 88 * de, y - 48 * esc)], fill=dark_c, outline="#00F5D4", width=ow)
            draw_oval(surf, cx + 84 * de, y - 34 * esc, cx + 128 * de, y - 4 * esc, fill=head_c, outline="#00F5D4", width=ow)
            draw_rect(surf, cx + 74 * de, y - 40 * esc, 28 * esc * d, 10 * esc, fill="#FF4D6D", outline="#FFFFFF", width=1.1)
        else:
            draw_poly(surf, [(cx + 94 * de, y - 6 * esc), (cx + 138 * de, y - 8 * esc), (cx + 124 * de, y + 6 * esc), (cx + 92 * de, y + 5 * esc)], fill=tusk_col, outline="#8C826B", width=max(1, 1.5 * esc))
            if animal == "astro_ele":
                draw_oval(surf, cx + 34 * de, y - 66 * esc, cx + 114 * de, y + 14 * esc, outline="#4CC9F0", width=max(1.8, 2.5 * esc))

        if animal not in ("hippo", "rhino", "caldera_lizard", "camel", "cyber_panther"):
            tb = math.sin(phase * 2) * 5 * esc
            trunk_pts = [(cx + 100 * de, y - 18 * esc), (cx + 124 * de, y - 8 * esc + tb), (cx + 146 * de, y - 24 * esc + tb * 1.3), (cx + 156 * de, y - 48 * esc + tb * 1.6)]
            draw_smooth_line(surf, trunk_pts, 21 * esc, line_c)
            draw_smooth_line(surf, trunk_pts, 16 * esc, head_c)

        ear_flap = math.sin(phase * 2) * 5 * esc
        if animal == "african":
            draw_oval(surf, cx + (14 * esc - ear_flap) * d, y - 60 * esc, cx + 70 * de, y + 12 * esc, fill=ear_c, outline=line_c, width=ow)
        elif animal == "hippo":
            draw_oval(surf, cx + 44 * de, y - 68 * esc, cx + 58 * de, y - 50 * esc, fill=ear_c, outline=line_c, width=ow)
        elif animal == "rhino":
            draw_poly(surf, [(cx + 48 * de, y - 52 * esc), (cx + 56 * de, y - 72 * esc), (cx + 66 * de, y - 52 * esc)], fill=ear_c, outline=line_c, width=ow)
        elif animal not in ("caldera_lizard", "camel", "cyber_panther"):
            draw_oval(surf, cx + (30 * esc - ear_flap * 0.5) * d, y - 48 * esc, cx + 62 * de, y - 2 * esc, fill=ear_c, outline=line_c, width=ow)

        eye_bg = "#00F5D4" if animal == "cyber_panther" else ("#FFD60A" if animal == "caldera_lizard" else "#FFFFFF")
        draw_oval(surf, cx + 80 * de, y - 36 * esc, cx + 92 * de, y - 24 * esc, fill=eye_bg, outline=line_c, width=max(1, 1.5 * esc))
        draw_oval(surf, cx + 85 * de, y - 33 * esc, cx + 91 * de, y - 27 * esc, fill="#000000")
        if animal not in ("caldera_lizard", "cyber_panther"):
            draw_arc_shape(surf, cx + 80 * de, y - 18 * esc, cx + 102 * de, y - 2 * esc, 200, 130, outline=line_c, width=max(1.5, 2 * esc), stroke_only=True)

    aa = p["ability_active"]
    sh_t = p["shield_timer"]
    if aa > 0.0 and animal == "indian":
        draw_dashed_oval(surf, cx - 102 * esc, y - 76 * esc, cx + 126 * esc, y + 66 * esc, "#FFD166", width=max(2, 2.5 * sc))
        draw_text(surf, cx, y - 84 * esc, f"СПРЯТАН {aa:.1f}с", max(10, int(12 * sc)), "#FFD166")

    if sh_t > 0.0 or (aa > 0.0 and animal in ("african", "hippo", "rhino", "titanoboa", "caldera_lizard", "cyber_panther", "shark")):
        if sh_t > 0.0:
            sh_col = "#4CC9F0"
        elif animal == "cyber_panther":
            sh_col = "#00F5D4"
        elif animal == "shark":
            sh_col = "#4CC9F0"
        elif animal in ("hippo", "titanoboa"):
            sh_col = "#7AE582"
        elif animal in ("rhino", "caldera_lizard"):
            sh_col = "#FF6B35"
        else:
            sh_col = "#F4A261"
        draw_oval(surf, cx - 105 * esc, y - 80 * esc, cx + 132 * esc, y + 72 * esc, outline=sh_col, width=max(2.5, 3.2 * sc))

    if p.get("block_shield") and not is_down:
        draw_dashed_oval(surf, cx - 98 * esc, y - 74 * esc, cx + 124 * esc, y + 64 * esc, "#00F5D4", width=max(2.2, 3.0 * sc), segments=16)
        draw_text(surf, cx + 82 * esc, y - 78 * esc, "ЩИТ 1x", max(8.5, int(9.5 * sc)), "#00F5D4")

    au_id = p.get("aura", "none")
    if au_id != "none" and not is_down and au_id in AURA_BY_ID:
        au_col = AURA_BY_ID[au_id]["col"]
        pulse = math.sin(phase * 3.5) * 4 * esc
        draw_dashed_oval(surf, cx - 108 * esc - pulse, y - 82 * esc - pulse, cx + 134 * esc + pulse, y + 68 * esc + pulse, au_col, width=max(1.8, 2.2 * sc), segments=12)

    if p.get("pet") and not is_down:
        pkd = p.get("pet_kind") or "falcon"
        px_p = cx - 38 * de
        py_p = y - 98 * esc + math.sin(phase * 3) * 6 * sc
        pw_f = math.sin(phase * 5) * 9 * sc
        if pkd == "firefly":
            draw_oval(surf, px_p - 10 * sc, py_p - 10 * sc, px_p + 10 * sc, py_p + 10 * sc, outline="#4CC9F0", width=1.4)
            draw_oval(surf, px_p - 5 * sc, py_p - 5 * sc, px_p + 5 * sc, py_p + 5 * sc, fill="#90E0EF", outline="#FFFFFF")
        elif pkd == "monkey":
            draw_oval(surf, px_p - 7 * sc, py_p - 6 * sc, px_p + 7 * sc, py_p + 6 * sc, fill="#8D5524", outline="#3D2514", width=1.3)
            draw_oval(surf, px_p - 10 * sc, py_p - 4 * sc, px_p - 5 * sc, py_p + 1 * sc, fill="#F5CBA7")
            draw_oval(surf, px_p + 5 * sc, py_p - 4 * sc, px_p + 10 * sc, py_p + 1 * sc, fill="#F5CBA7")
            draw_oval(surf, px_p - 4 * sc, py_p - 3 * sc, px_p + 4 * sc, py_p + 4 * sc, fill="#F5CBA7")
        elif pkd == "ember":
            draw_oval(surf, px_p - 10 * sc, py_p - 10 * sc, px_p + 10 * sc, py_p + 10 * sc, outline="#FF9F1C", width=1.6)
            draw_poly(surf, [(px_p - 7 * sc, py_p + 4 * sc), (px_p, py_p - 10 * sc), (px_p + 7 * sc, py_p + 4 * sc)], fill="#FF6B35", outline="#FFD166")
        else:
            draw_smooth_line(surf, [(px_p - 12 * sc, py_p - pw_f), (px_p, py_p), (px_p + 12 * sc, py_p - pw_f)], max(2, 3 * sc), "#2A9D8F")
            draw_oval(surf, px_p - 7 * sc, py_p - 5 * sc, px_p + 7 * sc, py_p + 5 * sc, fill="#7AE582", outline="#1B4332", width=1.4)
            draw_oval(surf, px_p + 2 * d * sc, py_p - 3 * sc, px_p + 5 * d * sc, py_p, fill="#FFD166")

    if show_label:
        tm_tag = (" [А]" if p.get("team", 0) == 0 else " [Б]") if (room_mode in ("duel", "race", "gungame") and net_mode != "solo") else ""
        if room_mode == "gungame" and net_mode != "solo":
            tm_tag += f" ({min(len(WEAPONS), p.get('gg_stage', 0) + 1)}/{len(WEAPONS)})"
        lbl_txt = f"{p['name']}{tm_tag} ({p['down_timer']:.0f}с)" if (is_down and room_mode != "duel") else (f"{p['name']}{tm_tag}" if not is_down else f"{p['name']} ✖")
        lbl_col = "#FF6B6B" if is_down else ("#7AE582" if p["id"] == local_pid else "#FFD166")
        draw_text(surf, cx - 4 * de, y - 102 * esc, lbl_txt, max(10, int(11 * sc)), lbl_col)

    if p.get("chat_timer", 0.0) > 0.0 and p.get("chat_text"):
        em_txt = p["chat_text"]
        bw_em = max(58 * sc, (len(em_txt) * 8 + 18) * sc)
        ey_b = y - 126 * esc
        draw_rounded_rect(surf, cx - bw_em / 2, ey_b - 12 * sc, cx + bw_em / 2, ey_b + 12 * sc, 8 * sc, fill="#FFF8E7", outline="#241812", width=1.6)
        draw_text(surf, cx, ey_b, em_txt, max(10, int(11.5 * sc)), "#241812")

    if net_mode != "client" and not menu_open and not (net_mode == "solo" and (paused or shop_open)) and not game_over and jy == 0 and random.random() < 0.35:
        fx, fy = random.choice([f_back, f_front])
        if fy > ground_y - 16 * esc:
            dust_particles.append({"x": fx - 8 * esc, "y": fy + 4 * esc, "r": random.uniform(4, 9) * esc, "life": 14})


def draw_shop(surf, W, H, sc):
    global shop_close_box, shop_boxes
    shop_boxes = {}
    p = get_local_player()

    pw = min(W - 18 * sc, 450 * sc)
    ph = min(H - 26 * sc, 430 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 16 * sc, fill="#241812", outline="#E9C46A", width=2.5)

    f_title = max(14, int(17 * sc))
    f_sec = max(10, int(11 * sc))
    f_item = max(8.2, int(9.2 * sc))
    f_sub = max(7.2, int(8.0 * sc))

    draw_text(surf, x1 + 16 * sc, y1 + 20 * sc, f"МАГАЗИН   ${p['coins']}", f_title, "#FFD166", anchor="w")

    cx1, cy1, cx2, cy2 = x2 - 38 * sc, y1 + 8 * sc, x2 - 10 * sc, y1 + 34 * sc
    shop_close_box = (cx1, cy1, cx2, cy2)
    draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 8 * sc, fill="#D62828", outline="#FFFFFF", width=1.5)
    draw_text(surf, (cx1 + cx2) / 2, (cy1 + cy2) / 2, "X", f_sec, "#FFFFFF")

    col_w = (pw - 28 * sc) / 2
    left_x = x1 + 10 * sc
    right_x = x1 + 18 * sc + col_w
    top_y = y1 + 40 * sc

    draw_text(surf, left_x + col_w / 2, top_y, "ОРУЖИЕ И АПГРЕЙД", f_sec, "#4CC9F0")
    draw_text(surf, right_x + col_w / 2, top_y, "СЛОН, ЛЕЧЕНИЕ И ПИТОМЦЫ", f_sec, "#7AE582")

    w_descs = {1: "Стрела (2с)", 2: "Снаряд", 3: "3 дробины", 4: "Возврат!", 5: "Взрыв!", 6: "Цепная дуга", 7: "Магнит+Босс"}
    w_indices = [1, 2, 3, 4, 5, 6, 7]
    btn_h_l = (ph - 64 * sc) / len(w_indices) - 3.5 * sc
    for idx, w_i in enumerate(w_indices):
        w_def = WEAPONS[w_i]
        wp = p["weapons"][w_i]
        w_lvl = int(wp.get("lvl", 1))
        iy1 = top_y + 13 * sc + idx * (btn_h_l + 3.5 * sc)
        iy2 = iy1 + btn_h_l
        has_upg_btn = wp["unlocked"] and w_lvl < 3
        split_x = left_x + col_w * 0.63 if has_upg_btn else left_x + col_w
        shop_boxes[f"w_{w_i}"] = (left_x, iy1, split_x, iy2)

        is_eq = (p["cur_w"] == w_i)
        can_buy = (not wp["unlocked"]) and (p["coins"] >= w_def["cost"])
        out_c = "#7AE582" if is_eq else ("#FFD166" if (wp["unlocked"] or can_buy) else "#543D2E")
        draw_rounded_rect(surf, left_x, iy1, split_x - (2 * sc if has_upg_btn else 0), iy2, 7 * sc, fill="#3A2A20" if (wp["unlocked"] or can_buy) else "#2B201A", outline=out_c, width=1.5)

        lvl_tag = f" У{w_lvl}" if wp["unlocked"] else ""
        draw_text(surf, left_x + 6 * sc, iy1 + btn_h_l * 0.30, f"{w_def['name']}{lvl_tag}", f_item, "#FFF8E7", anchor="w")
        draw_text(surf, left_x + 6 * sc, iy1 + btn_h_l * 0.72, w_descs.get(w_i, ""), f_sub, "#D8C3A5", anchor="w")

        if has_upg_btn:
            ucost = weapon_upgrade_cost(w_i, w_lvl)
            can_up = (p["coins"] >= ucost)
            ux1, ux2 = split_x + 2 * sc, left_x + col_w
            shop_boxes[f"up_w_{w_i}"] = (ux1, iy1, ux2, iy2)
            draw_rounded_rect(surf, ux1, iy1, ux2, iy2, 7 * sc, fill="#1E3A2F" if can_up else "#2B201A", outline="#7AE582" if can_up else "#543D2E", width=1.5)
            draw_text(surf, (ux1 + ux2) / 2, iy1 + btn_h_l * 0.32, f"УР.{w_lvl + 1}", f_sub, "#4CC9F0")
            draw_text(surf, (ux1 + ux2) / 2, iy1 + btn_h_l * 0.72, f"▲${ucost}", f_item, "#FFD166" if can_up else "#FF6B6B")
        else:
            st_txt = "МАКС" if (wp["unlocked"] and w_lvl >= 3 and is_eq) else ("В РУК" if is_eq else ("ВЗЯТЬ" if wp["unlocked"] else f"${w_def['cost']}"))
            st_col = "#7AE582" if is_eq else ("#4CC9F0" if wp["unlocked"] else ("#FFD166" if can_buy else "#FF6B6B"))
            draw_text(surf, split_x - 6 * sc, iy1 + btn_h_l * 0.50, st_txt, f_item, st_col, anchor="e")

    btn_h_r = (ph - 122 * sc) / 4 - 4 * sc
    ele_items = [
        ("hp", "Макс HP +25", f"HP: {p['hp']}/{p['max_hp']}"),
        ("jump", "Прыжок выше", "Выше прыгает"),
        ("armor", "Броня/Бивни", "3ур: таран!"),
    ]
    for idx, (key, title, desc) in enumerate(ele_items):
        iy1 = top_y + 13 * sc + idx * (btn_h_r + 4 * sc)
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
        draw_text(surf, right_x + col_w - 8 * sc, iy1 + btn_h_r * 0.50, p_txt, f_item, p_col, anchor="e")

    hy1 = top_y + 13 * sc + 3 * (btn_h_r + 4 * sc)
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
    draw_text(surf, right_x + col_w - 8 * sc, hy1 + btn_h_r * 0.50, ht_txt, f_item, ht_col, anchor="e")

    # Выбор одного из 4 питомцев (сетка 2x2)
    pet_top = hy2 + 6 * sc
    draw_text(surf, right_x + col_w / 2, pet_top + 4 * sc, "ПИТОМЦЫ (1 активный)", f_sub, "#FFD166")
    pgap = 4 * sc
    pw_cell = (col_w - pgap) / 2
    ph_cell = (y2 - 10 * sc - (pet_top + 12 * sc) - pgap) / 2
    for p_idx, pt in enumerate(PETS):
        pr, pc = p_idx // 2, p_idx % 2
        px1 = right_x + pc * (pw_cell + pgap)
        py1 = pet_top + 12 * sc + pr * (ph_cell + pgap)
        px2, py2 = px1 + pw_cell, py1 + ph_cell
        shop_boxes[f"pet_{pt['id']}"] = (px1, py1, px2, py2)
        is_act = (p.get("pet") and p.get("pet_kind", "falcon") == pt["id"])
        can_p = (not is_act) and (p["coins"] >= pt["cost"])
        draw_rounded_rect(surf, px1, py1, px2, py2, 7 * sc, fill="#1E3A2F" if is_act else ("#3A2A20" if can_p else "#2B201A"), outline="#7AE582" if is_act else (pt["col"] if can_p else "#543D2E"), width=1.6 if is_act else 1.3)
        draw_text(surf, (px1 + px2) / 2, py1 + ph_cell * 0.30, pt["name"], f_sub, pt["col"])
        draw_text(surf, (px1 + px2) / 2, py1 + ph_cell * 0.68, "ЛЕТИТ" if is_act else f"{pt['desc']} • ${pt['cost']}", max(6.8, int(7.3 * sc)), "#7AE582" if is_act else ("#FFF8E7" if can_p else "#FF6B6B"))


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
    draw_text(surf, W / 2, y1 + 54 * sc, f"Рекорд: {best_all}  •  Боссов: {progress_data['bosses_killed']}  •  💎 {progress_data.get('crystals', 0)}", max(9.5, int(11 * sc)), "#D8C3A5")

    bw = pw - 44 * sc
    bx1, bx2 = W / 2 - bw / 2, W / 2 + bw / 2
    cur_y = y1 + 74 * sc
    if has_res:
        bh_r = 56 * sc
        r_y1, r_y2 = cur_y, cur_y + bh_r
        ui_boxes["resume"] = (bx1, r_y1, bx2, r_y2)
        draw_rounded_rect(surf, bx1, r_y1, bx2, r_y2, 14 * sc, fill="#D97706", outline="#FFF3B0", width=2.2)
        draw_text(surf, W / 2, r_y1 + bh_r * 0.36, "ВЕРНУТЬСЯ В ИГРУ", max(13.5, int(15.5 * sc)), "#FFFFFF")
        lvl_t = "Волны" if (waves_mode or room_mode == "waves") else ("Boss Rush" if boss_rush_mode else LEVELS.get(cur_level, {}).get("title", "Саванна"))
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
    draw_text(surf, W / 2, s_y1 + bh * 0.72, "11 карт • Волны • День • Rush", max(9, int(10 * sc)), "#E0FBFC")

    l_y1, l_y2 = s_y2 + gap, s_y2 + gap + bh
    ui_boxes["lan"] = (bx1, l_y1, bx2, l_y2)
    draw_rounded_rect(surf, bx1, l_y1, bx2, l_y2, 14 * sc, fill="#1D3557", outline="#FFD166", width=2)
    draw_text(surf, W / 2, l_y1 + bh * 0.36, "2. ИГРА С ДРУЗЬЯМИ (Wi-Fi)", max(13.5, int(15.5 * sc)), "#FFD166")
    draw_text(surf, W / 2, l_y1 + bh * 0.72, "Кооператив • Волны • Дуэль 1х1 / 2х2", max(9, int(10 * sc)), "#A8DADC")

    p_y1, p_y2 = l_y2 + gap, y2 - 14 * sc
    gap_bot = 6 * sc
    tri_w = (bw - gap_bot * 2) / 3
    p_box = (bx1, p_y1, bx1 + tri_w, p_y2)
    b_box = (bx1 + tri_w + gap_bot, p_y1, bx1 + tri_w * 2 + gap_bot, p_y2)
    c_box = (bx1 + tri_w * 2 + gap_bot * 2, p_y1, bx2, p_y2)
    ui_boxes["profile"] = p_box
    ui_boxes["bestiary"] = b_box
    ui_boxes["controls"] = c_box
    draw_rounded_rect(surf, p_box[0], p_box[1], p_box[2], p_box[3], 11 * sc, fill="#3D2B1F", outline="#C77DFF", width=1.8)
    draw_text(surf, (p_box[0] + p_box[2]) / 2, p_y1 + (p_y2 - p_y1) * 0.34, "3. КОСМЕТИКА", max(8.5, int(9.5 * sc)), "#E0AAFF")
    draw_text(surf, (p_box[0] + p_box[2]) / 2, p_y1 + (p_y2 - p_y1) * 0.72, f"💎 {progress_data.get('crystals', 0)} • Квесты", max(7.5, int(8.2 * sc)), "#FFD166")

    draw_rounded_rect(surf, b_box[0], b_box[1], b_box[2], b_box[3], 11 * sc, fill="#4A151B", outline="#FF6B6B", width=1.8)
    draw_text(surf, (b_box[0] + b_box[2]) / 2, p_y1 + (p_y2 - p_y1) * 0.34, "4. БЕСТИАРИЙ", max(8.5, int(9.5 * sc)), "#FF8FA3")
    draw_text(surf, (b_box[0] + b_box[2]) / 2, p_y1 + (p_y2 - p_y1) * 0.72, "33 босса • Реванш", max(7.5, int(8.2 * sc)), "#FFF8E7")

    cur_lay_n = CTRL_LAYOUT_INFO.get(progress_data.get("control_layout", "classic"), ("Снизу", ""))[0]
    draw_rounded_rect(surf, c_box[0], c_box[1], c_box[2], c_box[3], 11 * sc, fill="#1B3B36", outline="#7AE582", width=1.8)
    draw_text(surf, (c_box[0] + c_box[2]) / 2, p_y1 + (p_y2 - p_y1) * 0.34, "5. УПРАВЛЕНИЕ", max(8.5, int(9.5 * sc)), "#7AE582")
    draw_text(surf, (c_box[0] + c_box[2]) / 2, p_y1 + (p_y2 - p_y1) * 0.72, cur_lay_n, max(7.5, int(8.2 * sc)), "#FFF8E7")


def draw_controls_menu(surf, W, H, sc):
    pw = min(W - 18 * sc, 620 * sc)
    ph = min(H - 22 * sc, 395 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#7AE582", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 24 * sc, y1 + 28 * sc, "УПРАВЛЕНИЕ НА ТЕЛЕФОНЕ", max(14, int(18 * sc)), "#7AE582")
    draw_text(surf, W / 2, y1 + 52 * sc, "Выберите схему кнопок, свайпы или настройте вручную", max(9.5, int(10.5 * sc)), "#D8C3A5")

    cur_lay = progress_data.get("control_layout", "classic")
    cur_sz = progress_data.get("btn_scale", "normal")
    gap = 6 * sc
    cw = (pw - 24 * sc - gap * 4) / 5
    cy1, cy2 = y1 + 66 * sc, y1 + 206 * sc
    for idx, cl in enumerate(CTRL_LAYOUTS):
        cx1 = x1 + 12 * sc + idx * (cw + gap)
        cx2 = cx1 + cw
        ui_boxes[f"ctrl_lay_{cl}"] = (cx1, cy1, cx2, cy2)
        sel = (cur_lay == cl)
        title, desc = CTRL_LAYOUT_INFO[cl]
        draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 10 * sc, fill="#1E3A2F" if sel else "#2B1E16", outline="#FFD166" if sel else "#543D2E", width=2.2 if sel else 1.3)
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 16 * sc, f"{idx + 1}.{title}", max(8, int(9 * sc)), "#FFD166" if sel else "#FFF8E7")
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 34 * sc, desc, max(7.2, int(7.8 * sc)), "#D8C3A5")

        mx1, my1, mx2, my2 = cx1 + 8 * sc, cy1 + 48 * sc, cx2 - 8 * sc, cy2 - 24 * sc
        draw_rounded_rect(surf, mx1, my1, mx2, my2, 6 * sc, fill="#16100C", outline="#4A3528", width=1.2)
        bh_s = 10 * sc
        if cl == "classic":
            draw_rect(surf, mx1 + 5 * sc, my2 - bh_s - 4 * sc, (mx2 - mx1 - 10 * sc) * 0.40, bh_s, fill="#2A9D8F")
            draw_rect(surf, mx1 + 5 * sc + (mx2 - mx1 - 10 * sc) * 0.44, my2 - bh_s - 4 * sc, (mx2 - mx1 - 10 * sc) * 0.56, bh_s, fill="#7B2CBF")
        elif cl == "split":
            draw_rect(surf, mx1 + 4 * sc, my2 - bh_s - 4 * sc, (mx2 - mx1) * 0.34, bh_s, fill="#2A9D8F")
            draw_rect(surf, mx2 - 4 * sc - (mx2 - mx1) * 0.38, my2 - bh_s - 4 * sc, (mx2 - mx1) * 0.38, bh_s, fill="#7B2CBF")
        elif cl == "mirror":
            draw_rect(surf, mx1 + 5 * sc, my2 - bh_s - 4 * sc, (mx2 - mx1 - 10 * sc) * 0.56, bh_s, fill="#7B2CBF")
            draw_rect(surf, mx1 + 5 * sc + (mx2 - mx1 - 10 * sc) * 0.60, my2 - bh_s - 4 * sc, (mx2 - mx1 - 10 * sc) * 0.40, bh_s, fill="#2A9D8F")
        elif cl == "swipe":
            draw_text(surf, (mx1 + mx2) / 2, (my1 + my2) / 2, "↕", max(16, int(20 * sc)), "#4CC9F0")
        else:
            draw_oval(surf, mx1 + 8 * sc, my1 + 10 * sc, mx1 + 22 * sc, my1 + 24 * sc, fill="#2A9D8F")
            draw_oval(surf, mx2 - 22 * sc, my2 - 24 * sc, mx2 - 8 * sc, my2 - 10 * sc, fill="#E76F51")

        draw_text(surf, (cx1 + cx2) / 2, cy2 - 11 * sc, "ВЫБРАНО" if sel else "ВЫБРАТЬ", max(7.8, int(8.6 * sc)), "#7AE582" if sel else "#FFD166")

    draw_text(surf, W / 2, cy2 + 16 * sc, "Размер экранных кнопок:", max(9.5, int(10.5 * sc)), "#4CC9F0")
    sy1, sy2 = cy2 + 28 * sc, cy2 + 62 * sc
    sw3 = (pw - 28 * sc - gap * 2) / 3
    for idx, (sk_id, sk_lbl, _) in enumerate(CTRL_SCALES):
        sx1 = x1 + 14 * sc + idx * (sw3 + gap)
        sx2 = sx1 + sw3
        ui_boxes[f"ctrl_sz_{sk_id}"] = (sx1, sy1, sx2, sy2)
        sel = (cur_sz == sk_id)
        draw_rounded_rect(surf, sx1, sy1, sx2, sy2, 9 * sc, fill="#1D3557" if sel else "#2B1E16", outline="#4CC9F0" if sel else "#543D2E", width=2.0 if sel else 1.2)
        draw_text(surf, (sx1 + sx2) / 2, (sy1 + sy2) / 2, sk_lbl.upper(), max(9.5, int(11 * sc)), "#FFFFFF" if sel else "#D8C3A5")

    ry1, ry2 = sy2 + 12 * sc, y2 - 14 * sc
    b_w3 = (pw - 28 * sc - gap * 2) / 3
    ab_box = (x1 + 14 * sc, ry1, x1 + 14 * sc + b_w3, ry2)
    fb_box = (ab_box[2] + gap, ry1, ab_box[2] + gap + b_w3, ry2)
    ed_box = (fb_box[2] + gap, ry1, x2 - 14 * sc, ry2)
    ui_boxes["ctrl_auto"] = ab_box
    ui_boxes["ctrl_fire"] = fb_box
    ui_boxes["open_editor"] = ed_box

    draw_rounded_rect(surf, ab_box[0], ab_box[1], ab_box[2], ab_box[3], 10 * sc, fill="#78350F" if auto_fire else "#2B1E16", outline="#FFD166" if auto_fire else "#8C6D1F", width=1.6)
    draw_text(surf, (ab_box[0] + ab_box[2]) / 2, (ry1 + ry2) / 2, f"АВТО: {'ВКЛ' if auto_fire else 'ВЫКЛ'}", max(9.5, int(10.5 * sc)), "#FFD166" if auto_fire else "#FFF8E7")

    sf = bool(progress_data.get("show_fire_btn", False))
    draw_rounded_rect(surf, fb_box[0], fb_box[1], fb_box[2], fb_box[3], 10 * sc, fill="#7B241C" if sf else "#2B1E16", outline="#FF6B35" if sf else "#8C6D1F", width=1.6)
    draw_text(surf, (fb_box[0] + fb_box[2]) / 2, (ry1 + ry2) / 2, f"КН. ОГОНЬ: {'ВКЛ' if sf else 'ВЫКЛ'}", max(9, int(10 * sc)), "#FF9F1C" if sf else "#FFF8E7")

    draw_rounded_rect(surf, ed_box[0], ed_box[1], ed_box[2], ed_box[3], 10 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.6)
    draw_text(surf, (ed_box[0] + ed_box[2]) / 2, (ry1 + ry2) / 2, "ДВИГАТЬ КНОПКИ", max(9, int(10 * sc)), "#FFFFFF")


def draw_ctrl_editor(surf, W, H, sc):
    draw_rounded_rect(surf, 12 * sc, 10 * sc, W - 12 * sc, 54 * sc, 12 * sc, fill="#241812", outline="#7AE582", width=2)
    draw_text(surf, W * 0.25, 32 * sc, "ПЕРЕТАЩИТЕ КНОПКИ ПАЛЬЦЕМ", max(10, int(12 * sc)), "#FFD166")

    btn_y1, btn_y2 = 16 * sc, 48 * sc
    sf = bool(progress_data.get("show_fire_btn", False))
    f_box = (W - 310 * sc, btn_y1, W - 196 * sc, btn_y2)
    r_box = (W - 190 * sc, btn_y1, W - 108 * sc, btn_y2)
    d_box = (W - 102 * sc, btn_y1, W - 20 * sc, btn_y2)
    ui_boxes["ed_fire"] = f_box
    ui_boxes["ed_reset"] = r_box
    ui_boxes["ed_done"] = d_box

    draw_rounded_rect(surf, f_box[0], f_box[1], f_box[2], f_box[3], 8 * sc, fill="#7B241C" if sf else "#3D2B1F", outline="#FF6B35")
    draw_text(surf, (f_box[0] + f_box[2]) / 2, 32 * sc, f"ОГОНЬ:{'ВКЛ' if sf else 'ВЫКЛ'}", max(9, int(10 * sc)), "#FFF8E7")
    draw_rounded_rect(surf, r_box[0], r_box[1], r_box[2], r_box[3], 8 * sc, fill="#3D2B1F", outline="#4CC9F0")
    draw_text(surf, (r_box[0] + r_box[2]) / 2, 32 * sc, "СБРОС", max(9.5, int(10.5 * sc)), "#4CC9F0")
    draw_rounded_rect(surf, d_box[0], d_box[1], d_box[2], d_box[3], 8 * sc, fill="#2A9D8F", outline="#FFFFFF")
    draw_text(surf, (d_box[0] + d_box[2]) / 2, 32 * sc, "ГОТОВО", max(9.5, int(10.5 * sc)), "#FFFFFF")

    bs_m = CTRL_SCALE_MAP.get(progress_data.get("btn_scale", "normal"), 1.0)
    bw_e = 84 * sc * bs_m
    bh_e = 48 * sc * bs_m
    cb = progress_data.get("custom_btns", DEFAULT_CUSTOM_BTNS)
    labels = [
        ("jump", "ПРЫЖОК", "#2A9D8F"),
        ("crouch", "ПРИСЕСТЬ", "#6C462F"),
        ("switch", "ОРУЖИЕ", "#3D2B1F"),
        ("reload", "ЗАРЯД", "#2B1E16"),
        ("shield", "ЩИТ 1x", "#0077B6"),
        ("ability", "УМЕНИЕ", "#7B2CBF"),
    ]
    if sf:
        labels.append(("fire", "ОГОНЬ", "#9B2226"))
    for bk, lbl, fill_c in labels:
        nx, ny = cb.get(bk, DEFAULT_CUSTOM_BTNS[bk])
        cx_b = max(bw_e / 2 + 8 * sc, min(W - bw_e / 2 - 8 * sc, nx * W))
        cy_b = max(62 * sc + bh_e / 2, min(H - bh_e / 2 - 8 * sc, ny * H))
        box = (cx_b - bw_e / 2, cy_b - bh_e / 2, cx_b + bw_e / 2, cy_b + bh_e / 2)
        ui_boxes[f"drag_{bk}"] = box
        is_dr = (_drag_btn_key == bk)
        draw_rounded_rect(surf, box[0], box[1], box[2], box[3], 12 * sc, fill=fill_c, outline="#FFD166" if is_dr else "#FFFFFF", width=2.4 if is_dr else 1.5)
        draw_text(surf, cx_b, cy_b, lbl, max(9.5, int(11 * sc)), "#FFFFFF")


def draw_profile(surf, W, H, sc):
    ensure_daily_quests()
    pw = min(W - 18 * sc, 620 * sc)
    ph = min(H - 18 * sc, 415 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#C77DFF", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    d = progress_data
    draw_text(surf, W / 2 - 22 * sc, y1 + 26 * sc, f"КОСМЕТИКА И КВЕСТЫ  •  💎 {d.get('crystals', 0)}", max(13.5, int(16 * sc)), "#E0AAFF")

    nb = (x2 - 184 * sc, y1 + 12 * sc, x2 - 14 * sc, y1 + 40 * sc)
    ui_boxes["edit_nick"] = nb
    draw_rounded_rect(surf, nb[0], nb[1], nb[2], nb[3], 8 * sc, fill="#1D3557", outline="#4CC9F0", width=1.5)
    draw_text(surf, (nb[0] + nb[2]) / 2, (nb[1] + nb[3]) / 2, f"Ник: {d.get('player_name', 'Игрок')} [✎]", max(9.5, int(10.5 * sc)), "#FFFFFF")

    bs = d["best_scores"]
    stat_txt = (
        f"Сав:{bs['savanna']} Зим:{bs['winter']} Гор:{bs['mountains']} Бол:{bs.get('swamp',0)} "
        f"Степ:{bs.get('steppe',0)} Дж:{bs.get('jungle',0)} Вул:{bs.get('volcano',0)} "
        f"Пус:{bs.get('desert',0)} Лун:{bs.get('moon',0)} Киб:{bs.get('cyber',0)} Риф:{bs.get('reef',0)} | В:{d.get('best_wave',0)} B:{d['bosses_killed']}"
    )
    draw_rounded_rect(surf, x1 + 14 * sc, y1 + 46 * sc, x2 - 14 * sc, y1 + 70 * sc, 8 * sc, fill="#2B1E16", outline="#543D2E", width=1.3)
    draw_text(surf, W / 2, y1 + 58 * sc, stat_txt, max(7.6, int(8.6 * sc)), "#FFD166")

    tabs = [
        ("skins", "СКИНЫ"), ("trails", "ШЛЕЙФЫ"), ("auras", "АУРЫ"),
        ("crosshairs", "ПРИЦЕЛЫ"), ("crit_fx", "КРИТЫ"), ("quests", "КВЕСТЫ"),
    ]
    tgap = 4 * sc
    tw = (pw - 28 * sc - tgap * (len(tabs) - 1)) / len(tabs)
    ty1, ty2 = y1 + 76 * sc, y1 + 102 * sc
    for ti, (tid, tlbl) in enumerate(tabs):
        tx1 = x1 + 14 * sc + ti * (tw + tgap)
        tx2 = tx1 + tw
        ui_boxes[f"tab_{tid}"] = (tx1, ty1, tx2, ty2)
        act = (profile_tab == tid)
        draw_rounded_rect(surf, tx1, ty1, tx2, ty2, 8 * sc, fill="#3D2B1F" if act else "#1E140F", outline="#4CC9F0" if act else "#543D2E", width=2.0 if act else 1.2)
        draw_text(surf, (tx1 + tx2) / 2, (ty1 + ty2) / 2, tlbl, max(7.8, int(8.6 * sc)), "#4CC9F0" if act else "#D8C3A5")

    body_y = ty2 + 8 * sc
    body_h = y2 - 14 * sc - body_y
    if profile_tab == "skins":
        gap = 6 * sc
        cw = (pw - 28 * sc - gap * 3) / 4
        ch = (body_h - gap * 2) / 3
        for idx, sk in enumerate(SKINS):
            r, c = idx // 4, idx % 4
            cx1 = x1 + 14 * sc + c * (cw + gap)
            cy1 = body_y + r * (ch + gap)
            cx2, cy2 = cx1 + cw, cy1 + ch
            sid = sk["id"]
            unlocked = (sid in d.get("unlocked_skins", []))
            equipped = (d.get("equipped_skin") == sid)
            can_buy = (not unlocked) and (d.get("crystals", 0) >= sk["cost"])
            ui_boxes[f"skin_{sid}"] = (cx1, cy1, cx2, cy2)
            out_c = "#7AE582" if equipped else (sk["col"] if unlocked else ("#4CC9F0" if can_buy else "#543D2E"))
            draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 8 * sc, fill="#1E3A2F" if equipped else ("#2F2118" if unlocked else "#1B1410"), outline=out_c, width=2.0 if equipped else 1.3)
            draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.24, sk["name"], max(9.5, int(10.5 * sc)), sk["col"] if unlocked else "#D8C3A5")
            draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.52, sk["desc"], max(7.2, int(7.8 * sc)), "#A8DADC" if unlocked else "#7A6A58")
            st_lbl = "НАДЕТ" if equipped else ("ВЫБРАТЬ" if unlocked else f"💎 {sk['cost']}")
            st_col = "#7AE582" if equipped else ("#FFD166" if unlocked else ("#4CC9F0" if can_buy else "#FF6B6B"))
            draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.80, st_lbl, max(8.2, int(9.0 * sc)), st_col)
    elif profile_tab in ("trails", "auras", "crosshairs", "crit_fx"):
        if profile_tab == "trails":
            items, cat, uk, ek = TRAILS, "trail", "unlocked_trails", "equipped_trail"
        elif profile_tab == "auras":
            items, cat, uk, ek = AURAS, "aura", "unlocked_auras", "equipped_aura"
        elif profile_tab == "crosshairs":
            items, cat, uk, ek = CROSSHAIRS, "crosshair", "unlocked_crosshairs", "equipped_crosshair"
        else:
            items, cat, uk, ek = CRIT_FX, "crit_fx", "unlocked_crit_fx", "equipped_crit_fx"
        u_list = d.get(uk, [])
        eq_id = d.get(ek)
        gap = 8 * sc
        cw = (pw - 28 * sc - gap * 2) / 3
        ch = (body_h - gap) / 2
        for idx, it in enumerate(items):
            r, c = idx // 3, idx % 3
            cx1 = x1 + 14 * sc + c * (cw + gap)
            cy1 = body_y + r * (ch + gap)
            cx2, cy2 = cx1 + cw, cy1 + ch
            cid = it["id"]
            unlocked = (cid in u_list)
            equipped = (eq_id == cid)
            can_buy = (not unlocked) and (d.get("crystals", 0) >= it["cost"])
            ui_boxes[f"{cat}_{cid}"] = (cx1, cy1, cx2, cy2)
            out_c = "#7AE582" if equipped else (it["col"] if unlocked else ("#4CC9F0" if can_buy else "#543D2E"))
            draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 10 * sc, fill="#1E3A2F" if equipped else ("#2F2118" if unlocked else "#1B1410"), outline=out_c, width=2.2 if equipped else 1.4)
            draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.25, it["name"], max(11, int(12.5 * sc)), it["col"])
            draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.52, it["desc"], max(8.2, int(9.2 * sc)), "#D8C3A5")
            st_lbl = "НАДЕТ" if equipped else ("ВЫБРАТЬ" if unlocked else f"КУПИТЬ: 💎 {it['cost']}")
            st_col = "#7AE582" if equipped else ("#FFD166" if unlocked else ("#4CC9F0" if can_buy else "#FF6B6B"))
            draw_text(surf, (cx1 + cx2) / 2, cy1 + ch * 0.80, st_lbl, max(9, int(10 * sc)), st_col)
    else:
        draw_text(surf, W / 2, body_y + 8 * sc, "ЕЖЕДНЕВНЫЕ ЗАДАНИЯ (КРИСТАЛЛЫ ЗА ВЫПОЛНЕНИЕ)", max(9.5, int(10.5 * sc)), "#4CC9F0")
        qgap = 6 * sc
        qw = (pw - 28 * sc - qgap * 2) / 3
        qy1, qy2 = body_y + 20 * sc, body_y + body_h * 0.52
        for idx, q in enumerate(d.get("daily_quests", [])[:3]):
            qx1 = x1 + 14 * sc + idx * (qw + qgap)
            qx2 = qx1 + qw
            qdone = bool(q.get("done"))
            draw_rounded_rect(surf, qx1, qy1, qx2, qy2, 9 * sc, fill="#1E5128" if qdone else "#2B1E16", outline="#7AE582" if qdone else "#4CC9F0", width=1.6)
            draw_text(surf, (qx1 + qx2) / 2, qy1 + 20 * sc, q.get("desc", ""), max(8.8, int(9.6 * sc)), "#FFF8E7")
            draw_text(surf, (qx1 + qx2) / 2, qy1 + 44 * sc, f"Прогресс: {q.get('prog', 0)}/{q.get('target', 1)}", max(8.5, int(9.2 * sc)), "#FFD166")
            draw_text(surf, (qx1 + qx2) / 2, qy2 - 16 * sc, "ГОТОВО!" if qdone else f"Награда: +{q.get('reward', 5)} 💎", max(8.5, int(9.5 * sc)), "#7AE582" if qdone else "#4CC9F0")

        ay1 = qy2 + 12 * sc
        draw_text(surf, W / 2, ay1, "ДОСТИЖЕНИЯ", max(9.5, int(10.5 * sc)), "#7AE582")
        ach_y = ay1 + 14 * sc
        aw = (pw - 28 * sc - 4 * (len(ACHIEVEMENTS) - 1) * sc) / len(ACHIEVEMENTS)
        for idx, ach in enumerate(ACHIEVEMENTS):
            ax1 = x1 + 14 * sc + idx * (aw + 4 * sc)
            ax2 = ax1 + aw
            done = (ach["id"] in d["achievements"])
            draw_rounded_rect(surf, ax1, ach_y, ax2, y2 - 14 * sc, 7 * sc, fill="#1E5128" if done else "#2B1E16", outline="#7AE582" if done else "#543D2E", width=1.4)
            draw_text(surf, (ax1 + ax2) / 2, ach_y + 18 * sc, f"[{'OK' if done else '...'}] {ach['name']}", max(7.8, int(8.6 * sc)), "#7AE582" if done else "#D8C3A5")
            draw_text(surf, (ax1 + ax2) / 2, ach_y + 40 * sc, ach["desc"], max(7.0, int(7.8 * sc)), "#FFF8E7" if done else "#7A6A58")


def draw_bestiary(surf, W, H, sc):
    pw = min(W - 18 * sc, 620 * sc)
    ph = min(H - 18 * sc, 415 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#FF6B6B", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    page = max(0, min(4, bestiary_page))
    draw_text(surf, W / 2, y1 + 26 * sc, f"БЕСТИАРИЙ БОССОВ  (Стр. {page + 1}/5)", max(14, int(17 * sc)), "#FF8FA3")

    pb = (x2 - 160 * sc, y1 + 12 * sc, x2 - 90 * sc, y1 + 40 * sc)
    nb = (x2 - 84 * sc, y1 + 12 * sc, x2 - 14 * sc, y1 + 40 * sc)
    ui_boxes["best_prev"] = pb
    ui_boxes["best_next"] = nb
    draw_rounded_rect(surf, pb[0], pb[1], pb[2], pb[3], 8 * sc, fill="#3D2B1F", outline="#FFD166", width=1.4)
    draw_text(surf, (pb[0] + pb[2]) / 2, (pb[1] + pb[3]) / 2, "< ПРЕД", max(9, int(10 * sc)), "#FFD166")
    draw_rounded_rect(surf, nb[0], nb[1], nb[2], nb[3], 8 * sc, fill="#3D2B1F", outline="#FFD166", width=1.4)
    draw_text(surf, (nb[0] + nb[2]) / 2, (nb[1] + nb[3]) / 2, "СЛЕД >", max(9, int(10 * sc)), "#FFD166")

    # 7 боссов на страницу (каждая страница ~ 2-3 локации)
    b_entries = []
    for lid in LEVEL_ORDER:
        ltitle = LEVELS[lid]["title"]
        for bd in LEVEL_BOSSES[lid]:
            b_entries.append((ltitle, bd))
    chunk = b_entries[page * 7:(page + 1) * 7]
    kills_map = progress_data.get("boss_kills_by_kind", {})
    ry0 = y1 + 50 * sc
    rh = (y2 - 12 * sc - ry0) / max(1, len(chunk)) - 4 * sc
    for idx, (ltitle, bd) in enumerate(chunk):
        ry1 = ry0 + idx * (rh + 4 * sc)
        ry2 = ry1 + rh
        kills = int(kills_map.get(bd["kind"], 0))
        draw_rounded_rect(surf, x1 + 14 * sc, ry1, x2 - 14 * sc, ry2, 8 * sc, fill="#2B1E16", outline=bd["fx_col"] if kills > 0 else "#543D2E", width=1.5)
        draw_oval(surf, x1 + 24 * sc, ry1 + rh / 2 - 10 * sc, x1 + 44 * sc, ry1 + rh / 2 + 10 * sc, fill=bd["fx_col"], outline="#241812", width=1.2)
        draw_text(surf, x1 + 54 * sc, ry1 + rh * 0.34, f"{bd['name']}  ({ltitle})", max(9.5, int(10.5 * sc)), "#FFF8E7", anchor="w")
        m_txt = "Воздух • Пике/Выстрел" if bd["mode"] == "air" else "Земля • Таран/Волны"
        draw_text(surf, x1 + 54 * sc, ry1 + rh * 0.72, f"HP: {bd['hp']} • {m_txt} • Награда: ${bd['reward']} • Побеждён: {kills}", max(7.8, int(8.5 * sc)), "#D8C3A5", anchor="w")

        rb1, rb2 = x2 - 114 * sc, x2 - 22 * sc
        ui_boxes[f"rematch_{bd['kind']}"] = (rb1, ry1 + 5 * sc, rb2, ry2 - 5 * sc)
        draw_rounded_rect(surf, rb1, ry1 + 5 * sc, rb2, ry2 - 5 * sc, 7 * sc, fill="#9B2226", outline="#FFD166", width=1.4)
        draw_text(surf, (rb1 + rb2) / 2, (ry1 + ry2) / 2, "РЕВАНШ!", max(9, int(10 * sc)), "#FFD166")


def draw_edit_nick(surf, W, H, sc):
    pw = min(W - 22 * sc, 540 * sc)
    ph = min(H - 26 * sc, 360 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#4CC9F0", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 24 * sc, y1 + 28 * sc, "ВВЕДИТЕ НИКНЕЙМ", max(15, int(18 * sc)), "#4CC9F0")

    nb = (x1 + 24 * sc, y1 + 52 * sc, x2 - 24 * sc, y1 + 88 * sc)
    draw_rounded_rect(surf, nb[0], nb[1], nb[2], nb[3], 9 * sc, fill="#1A120D", outline="#FFD166", width=1.8)
    cur_n = progress_data.get("player_name", "Игрок")
    draw_text(surf, W / 2, (nb[1] + nb[3]) / 2, cur_n if cur_n else "...", max(14, int(16 * sc)), "#FFFFFF")

    # Готовые ники в 1 нажатие
    presets = ["ЛЕВ", "СЛОН", "ТИГР", "ПРО", "БОСС"]
    pg = 6 * sc
    prw = (pw - 48 * sc - pg * 4) / 5
    py_p = y1 + 96 * sc
    for i, pr_name in enumerate(presets):
        px1 = x1 + 24 * sc + i * (prw + pg)
        box = (px1, py_p, px1 + prw, py_p + 26 * sc)
        ui_boxes[f"nick_pre_{i}"] = box
        draw_rounded_rect(surf, box[0], box[1], box[2], box[3], 7 * sc, fill="#1D3557", outline="#4CC9F0", width=1.2)
        draw_text(surf, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, pr_name, max(9.5, int(10.5 * sc)), "#FFD166")

    # Экранная клавиатура (буквы + цифры + пробел/удалить)
    rows = [
        list("АБВГДЕЖЗИКЛМ"),
        list("НОПРСТУФХЧШЯ"),
        list("1234567890") + ["_", "⌫"],
    ]
    ky0 = py_p + 34 * sc
    kh = 34 * sc
    for r_i, row in enumerate(rows):
        kg = 4 * sc
        kw = (pw - 48 * sc - kg * (len(row) - 1)) / len(row)
        for c_i, ch in enumerate(row):
            kx1 = x1 + 24 * sc + c_i * (kw + kg)
            ky1 = ky0 + r_i * (kh + 5 * sc)
            kx2, ky2 = kx1 + kw, ky1 + kh
            bkey = "nick_del" if ch == "⌫" else f"nick_ch_{ch}"
            ui_boxes[bkey] = (kx1, ky1, kx2, ky2)
            draw_rounded_rect(surf, kx1, ky1, kx2, ky2, 6 * sc, fill="#3D2B1F", outline="#8C6D1F", width=1.2)
            draw_text(surf, (kx1 + kx2) / 2, (ky1 + ky2) / 2, ch, max(10, int(11.5 * sc)), "#FFF8E7")

    okb = (x1 + 60 * sc, y2 - 48 * sc, x2 - 60 * sc, y2 - 14 * sc)
    ui_boxes["nick_ok"] = okb
    draw_rounded_rect(surf, okb[0], okb[1], okb[2], okb[3], 10 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.8)
    draw_text(surf, W / 2, (okb[1] + okb[3]) / 2, "СОХРАНИТЬ [Enter]", max(12, int(14 * sc)), "#FFFFFF")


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
    pw = min(W - 30 * sc, 500 * sc)
    ph = min(H - 18 * sc, 415 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#7AE582", width=2.8)
    _draw_back_btn(surf, x1, y1, sc)
    draw_text(surf, W / 2 + 24 * sc, y1 + 26 * sc, "РЕЖИМ КОМНАТЫ", max(14, int(17 * sc)), "#7AE582")
    draw_text(surf, W / 2, y1 + 48 * sc, "Выберите, как будете играть с друзьями", max(8.5, int(9.5 * sc)), "#D8C3A5")

    bw = pw - 40 * sc
    gap = 6 * sc
    bh = (y2 - 12 * sc - (y1 + 60 * sc) - gap * 4) / 5
    bx1, bx2 = W / 2 - bw / 2, W / 2 + bw / 2

    modes_ui = [
        ("mode_coop", "#2A9D8F", "#FFFFFF", "1. ПРОСТО ИГРАТЬ И БЕГАТЬ", "Вместе бежим по карте, бьём птиц и боссов", "#FFFFFF", "#E0FBFC"),
        ("mode_duel", "#9B2226", "#FFD166", "2. ДУЭЛЬ (1 НА 1 ИЛИ 2 НА 2)", "Команда А против Б • Перестрелка слонов!", "#FFD166", "#FFE5EC"),
        ("mode_waves", "#1D3557", "#4CC9F0", "3. ВОЛНЫ / ВЫЖИВАНИЕ (Кооп)", "Держите оборону • Босс каждые 3 волны!", "#4CC9F0", "#DCEBF7"),
        ("mode_race", "#5A189A", "#FFD700", "4. ГОНКА БОССОВ / НАПЕРЕГОНКИ", "Команда А vs Б • Набери 120 очков первым!", "#FFD700", "#E0AAFF"),
        ("mode_gungame", "#7C2D12", "#FF9F1C", "5. ГОНКА ВООРУЖЕНИЙ (Gun Game)", "Каждое попадание меняет пушку (1→8)!", "#FF9F1C", "#FFF3B0"),
    ]
    for m_i, (ukey, bg_c, out_c, t_lbl, s_lbl, tc, stc) in enumerate(modes_ui):
        my1 = y1 + 60 * sc + m_i * (bh + gap)
        my2 = my1 + bh
        ui_boxes[ukey] = (bx1, my1, bx2, my2)
        draw_rounded_rect(surf, bx1, my1, bx2, my2, 11 * sc, fill=bg_c, outline=out_c, width=1.8)
        draw_text(surf, W / 2, my1 + bh * 0.36, t_lbl, max(11.5, int(13 * sc)), tc)
        draw_text(surf, W / 2, my1 + bh * 0.72, s_lbl, max(7.8, int(8.6 * sc)), stc)


def draw_lan_host_lobby(surf, W, H, sc):
    pw = min(W - 26 * sc, 540 * sc)
    ph = min(H - 36 * sc, 360 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2

    is_duel = is_pvp_room()
    is_race = (room_mode == "race")
    is_gg = (room_mode == "gungame")
    draw_rounded_rect(surf, x1, y1, x2, y2, 18 * sc, fill="#241812", outline="#FF9F1C" if is_gg else ("#FF6B6B" if is_duel else ("#C77DFF" if is_race else ("#4CC9F0" if room_mode == "waves" else "#7AE582"))), width=2.8)
    _draw_back_btn(surf, x1, y1, sc, "ВЫЙТИ")
    title_txt = "ГОНКА ВООРУЖЕНИЙ" if is_gg else ("ДУЭЛЬ 1х1 / 2х2" if is_duel else ("ГОНКА БОССОВ (А vs Б)" if is_race else ("ВОЛНЫ (ВЫЖИВАНИЕ)" if room_mode == "waves" else "КООПЕРАТИВ (БЕГ)")))
    draw_text(surf, W / 2 + 24 * sc, y1 + 28 * sc, title_txt, max(15, int(18 * sc)), "#FFD166" if (is_duel or is_race) else ("#4CC9F0" if room_mode == "waves" else "#7AE582"))

    draw_rounded_rect(surf, x1 + 20 * sc, y1 + 52 * sc, x2 - 144 * sc, y1 + 86 * sc, 10 * sc, fill="#1D3557", outline="#4CC9F0", width=1.6)
    draw_text(surf, (x1 + 20 * sc + x2 - 144 * sc) / 2, y1 + 69 * sc, f"IP: {host_ip_str}  |  {len(players)}/4", max(11, int(13 * sc)), "#FFD166")

    pin_box = (x2 - 136 * sc, y1 + 52 * sc, x2 - 20 * sc, y1 + 86 * sc)
    ui_boxes["toggle_pin"] = pin_box
    pin_txt = f"PIN: {room_pin}" if pin_required else "PIN: ВЫКЛ"
    draw_rounded_rect(surf, pin_box[0], pin_box[1], pin_box[2], pin_box[3], 10 * sc, fill="#1E5128" if pin_required else "#3D2B1F", outline="#7AE582" if pin_required else "#8C6D1F", width=1.6)
    draw_text(surf, (pin_box[0] + pin_box[2]) / 2, y1 + 69 * sc, pin_txt, max(10, int(11.5 * sc)), "#FFFFFF")

    draw_text(surf, W / 2, y1 + 98 * sc, "Карта, сложность и модификатор:", max(9.5, int(10.5 * sc)), "#D8C3A5")
    gap = 4 * sc
    n_lvls = len(LEVEL_ORDER)
    cw = (pw - 36 * sc - gap * (n_lvls - 1)) / n_lvls
    ly1, ly2 = y1 + 108 * sc, y1 + 136 * sc
    for idx, lid in enumerate(LEVEL_ORDER):
        cx1 = x1 + 18 * sc + idx * (cw + gap)
        cx2 = cx1 + cw
        ui_boxes[f"lvl_{lid}"] = (cx1, ly1, cx2, ly2)
        is_sel = (cur_level == lid)
        draw_rounded_rect(surf, cx1, ly1, cx2, ly2, 7 * sc, fill=LEVELS[lid]["card_bg"], outline="#FFD166" if is_sel else "#543D2E", width=2.0 if is_sel else 1.2)
        draw_text(surf, (cx1 + cx2) / 2, (ly1 + ly2) / 2, f"{idx + 1}.{LEVELS[lid]['title'][:4]}", max(7.5, int(8.5 * sc)), "#FFD166" if is_sel else "#FFF8E7")

    my1, my2 = ly2 + 6 * sc, ly2 + 28 * sc
    hw = (pw - 48 * sc) / 2
    df_box = (x1 + 20 * sc, my1, x1 + 20 * sc + hw, my2)
    md_box = (x1 + 28 * sc + hw, my1, x2 - 20 * sc, my2)
    ui_boxes["cycle_diff"] = df_box
    ui_boxes["cycle_mod"] = md_box
    draw_rounded_rect(surf, df_box[0], df_box[1], df_box[2], df_box[3], 6 * sc, fill="#3D2B1F", outline="#FF9F1C", width=1.2)
    draw_text(surf, (df_box[0] + df_box[2]) / 2, (my1 + my2) / 2, f"Сложн: {DIFFS[difficulty]['name']}", max(8.5, int(9.5 * sc)), "#FFD166")
    draw_rounded_rect(surf, md_box[0], md_box[1], md_box[2], md_box[3], 6 * sc, fill="#1D3557", outline="#4CC9F0", width=1.2)
    draw_text(surf, (md_box[0] + md_box[2]) / 2, (my1 + my2) / 2, f"Мод: {MOD_NAMES[round_mod]}", max(8.5, int(9.5 * sc)), "#4CC9F0")

    draw_rounded_rect(surf, x1 + 20 * sc, my2 + 6 * sc, x2 - 20 * sc, y2 - 58 * sc, 10 * sc, fill="#2B1E16", outline="#543D2E", width=1.4)
    with net_lock:
        plist = list(players)
    for idx, pl in enumerate(plist[:4]):
        py = my2 + 21 * sc + idx * 21 * sc
        role_txt = " (Хост)" if pl["is_host"] else ""
        draw_text(surf, x1 + 32 * sc, py, f"{idx + 1}. {pl['name']}{role_txt}", max(10, int(11 * sc)), pl["scarf"], anchor="w")
        if is_duel or is_race:
            el_id = pl.get("ele", "african")
            el_name = ELE_NAMES.get(el_id, "Афр. слон")
            if is_duel:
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
    if screen_mode == "bestiary":
        draw_bestiary(surf, W, H, sc)
        return
    if screen_mode == "controls":
        draw_controls_menu(surf, W, H, sc)
        return
    if screen_mode == "ctrl_editor":
        draw_ctrl_editor(surf, W, H, sc)
        return
    if screen_mode == "edit_nick":
        draw_edit_nick(surf, W, H, sc)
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

    pw = min(W - 14 * sc, 640 * sc)
    ph = min(H - 18 * sc, 420 * sc)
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

    f_title = max(14, int(18 * sc))
    f_sub = max(9, int(10.5 * sc))
    f_card_t = max(10.5, int(12 * sc))
    f_card_s = max(8, int(9 * sc))
    f_btn = max(8.5, int(9.5 * sc))

    draw_text(surf, W / 2 + 24 * sc, y1 + 26 * sc, "ВЫБЕРИТЕ УРОВЕНЬ", f_title, "#FFD166")
    draw_text(surf, W / 2, y1 + 46 * sc, "Нажмите карточку или клавиши 1-7", f_sub, "#D8C3A5")

    gap = 7 * sc
    r1_top = y1 + 60 * sc
    mod_top = y2 - 80 * sc
    grid_h = mod_top - 6 * sc - r1_top
    row_h = (grid_h - gap) / 2
    rows = [LEVEL_ORDER[:6], LEVEL_ORDER[6:]]

    for r_i, row_lvls in enumerate(rows):
        cols = len(row_lvls)
        cw = (pw - 24 * sc - gap * (cols - 1)) / cols
        cy1 = r1_top + r_i * (row_h + gap)
        cy2 = cy1 + row_h
        for c_i, lvl_id in enumerate(row_lvls):
            idx = LEVEL_ORDER.index(lvl_id)
            lvl = LEVELS[lvl_id]
            cx1 = x1 + 12 * sc + c_i * (cw + gap)
            cx2 = cx1 + cw
            menu_boxes[lvl_id] = (cx1, cy1, cx2, cy2)

            is_cur = (cur_level == lvl_id and not boss_rush_mode and not daily_challenge_mode)
            draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 11 * sc, fill=lvl["card_bg"], outline="#FFD166" if is_cur else lvl["card_accent"], width=2.4 if is_cur else 1.5)
            draw_text(surf, (cx1 + cx2) / 2, cy1 + 15 * sc, f"{idx + 1}. {lvl['title'].upper()}", f_card_t, lvl["card_accent"])

            icon_cx = (cx1 + cx2) / 2
            icon_cy = cy1 + row_h * 0.38
            ms = sc * 0.22 * lvl["scale"]
            col = "#6B4423" if lvl_id == "winter" else ("#A6A29E" if lvl_id == "mountains" else ("#7D6B91" if lvl_id == "swamp" else ("#78828E" if lvl_id == "steppe" else ("#2D6A4F" if lvl_id == "jungle" else ("#5C2626" if lvl_id == "volcano" else ("#D4A373" if lvl_id == "desert" else ("#DCEBF7" if lvl_id == "moon" else ("#2D326B" if lvl_id == "cyber" else ("#2B6CB0" if lvl_id == "reef" else "#968D83")))))))))
            if lvl_id == "jungle":
                draw_smooth_line(surf, [(icon_cx - 32 * ms, icon_cy + 14 * ms), (icon_cx, icon_cy - 6 * ms), (icon_cx + 28 * ms, icon_cy + 6 * ms)], max(3, 14 * ms), col)
                draw_oval(surf, icon_cx + 14 * ms, icon_cy - 18 * ms, icon_cx + 46 * ms, icon_cy + 4 * ms, fill="#40916C", outline="#0F291E")
                draw_line_seg(surf, icon_cx + 44 * ms, icon_cy - 6 * ms, icon_cx + 58 * ms, icon_cy - 10 * ms, max(1.2, 2 * ms), "#FF4D6D")
            elif lvl_id == "reef":
                draw_poly(surf, [(icon_cx - 28 * ms, icon_cy), (icon_cx - 46 * ms, icon_cy - 16 * ms), (icon_cx - 46 * ms, icon_cy + 16 * ms)], fill="#1A365D")
                draw_poly(surf, [(icon_cx - 8 * ms, icon_cy - 16 * ms), (icon_cx + 2 * ms, icon_cy - 34 * ms), (icon_cx + 12 * ms, icon_cy - 16 * ms)], fill="#1A365D")
                draw_oval(surf, icon_cx - 32 * ms, icon_cy - 18 * ms, icon_cx + 38 * ms, icon_cy + 16 * ms, fill=col, outline="#4CC9F0", width=1.3)
            else:
                draw_oval(surf, icon_cx - 40 * ms, icon_cy - 22 * ms, icon_cx + 30 * ms, icon_cy + 18 * ms, fill=col, outline="#241812", width=1.3)
                draw_rect(surf, icon_cx - 30 * ms, icon_cy + 10 * ms, max(2.0, 12 * ms), max(2.0, 16 * ms), fill=col)
                draw_rect(surf, icon_cx + 10 * ms, icon_cy + 10 * ms, max(2.0, 12 * ms), max(2.0, 16 * ms), fill=col)
                if lvl_id == "cyber":
                    draw_line_seg(surf, icon_cx - 24 * ms, icon_cy, icon_cx + 24 * ms, icon_cy - 6 * ms, max(1.5, 2.5 * ms), "#00F5D4")
                    draw_oval(surf, icon_cx + 16 * ms, icon_cy - 26 * ms, icon_cx + 50 * ms, icon_cy + 2 * ms, fill=col, outline="#00F5D4", width=1.3)
                elif lvl_id == "swamp":
                    draw_oval(surf, icon_cx + 16 * ms, icon_cy - 26 * ms, icon_cx + 54 * ms, icon_cy + 6 * ms, fill=col, outline="#241812", width=1.3)
                    draw_rect(surf, icon_cx + 34 * ms, icon_cy - 2 * ms, max(2.0, 5 * ms), max(2.0, 7 * ms), fill="#FFFCE6")
                elif lvl_id == "steppe":
                    draw_oval(surf, icon_cx + 16 * ms, icon_cy - 26 * ms, icon_cx + 52 * ms, icon_cy + 2 * ms, fill=col, outline="#241812", width=1.3)
                    draw_poly(surf, [(icon_cx + 40 * ms, icon_cy - 16 * ms), (icon_cx + 62 * ms, icon_cy - 34 * ms), (icon_cx + 48 * ms, icon_cy - 4 * ms)], fill="#FFFCE6", outline="#241812", width=1.1)
                elif lvl_id == "volcano":
                    draw_oval(surf, icon_cx + 16 * ms, icon_cy - 24 * ms, icon_cx + 54 * ms, icon_cy + 4 * ms, fill=col, outline="#241812", width=1.3)
                    draw_poly(surf, [(icon_cx - 12 * ms, icon_cy - 20 * ms), (icon_cx - 4 * ms, icon_cy - 36 * ms), (icon_cx + 4 * ms, icon_cy - 20 * ms)], fill="#FF9F1C")
                else:
                    draw_oval(surf, icon_cx + 16 * ms, icon_cy - 28 * ms, icon_cx + 50 * ms, icon_cy + 4 * ms, fill=col, outline="#241812", width=1.3)
                    if lvl_id == "winter":
                        draw_arc_shape(surf, icon_cx + 32 * ms, icon_cy - 20 * ms, icon_cx + 68 * ms, icon_cy + 6 * ms, 230, 130, outline="#FFFCE6", width=max(2, 3 * ms), stroke_only=True)
                    elif lvl_id == "mountains":
                        draw_arc_shape(surf, icon_cx - 26 * ms, icon_cy - 22 * ms, icon_cx + 16 * ms, icon_cy + 6 * ms, 10, 160, fill="#D62828", outline="#FFD166", width=1.1)

            best_lvl = progress_data["best_scores"].get(lvl_id, 0)
            draw_text(surf, (cx1 + cx2) / 2, cy1 + row_h * 0.62, f"{lvl['animal_name']} • Рек:{best_lvl}", f_card_s, "#FFF8E7")
            draw_text(surf, (cx1 + cx2) / 2, cy1 + row_h * 0.76, lvl["trait_label"], max(7.5, int(8 * sc)), "#90E0EF")

            bx1, by1 = cx1 + 10 * sc, cy2 - 22 * sc
            bx2, by2 = cx2 - 10 * sc, cy2 - 4 * sc
            draw_rounded_rect(surf, bx1, by1, bx2, by2, 6 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.1)
            draw_text(surf, (bx1 + bx2) / 2, (by1 + by2) / 2, "ИГРАТЬ", f_btn, "#FFFFFF")

    my1, my2 = mod_top, mod_top + 28 * sc
    hw = (pw - 32 * sc) / 2
    df_box = (x1 + 12 * sc, my1, x1 + 12 * sc + hw, my2)
    md_box = (x1 + 20 * sc + hw, my1, x2 - 12 * sc, my2)
    ui_boxes["cycle_diff"] = df_box
    ui_boxes["cycle_mod"] = md_box
    draw_rounded_rect(surf, df_box[0], df_box[1], df_box[2], df_box[3], 8 * sc, fill="#3D2B1F", outline="#FF9F1C", width=1.5)
    draw_text(surf, (df_box[0] + df_box[2]) / 2, (my1 + my2) / 2, f"СЛОЖНОСТЬ: {DIFFS[difficulty]['name']}", max(9.5, int(10.5 * sc)), "#FFD166")
    draw_rounded_rect(surf, md_box[0], md_box[1], md_box[2], md_box[3], 8 * sc, fill="#1D3557", outline="#4CC9F0", width=1.5)
    draw_text(surf, (md_box[0] + md_box[2]) / 2, (my1 + my2) / 2, f"МОДИФИКАТОР: {MOD_NAMES[round_mod]}", max(9.5, int(10.5 * sc)), "#4CC9F0")

    bot_gap = 6 * sc
    bot_w3 = (pw - 24 * sc - bot_gap * 2) / 3
    br_box = (x1 + 12 * sc, my2 + 7 * sc, x1 + 12 * sc + bot_w3, y2 - 10 * sc)
    wv_box = (br_box[2] + bot_gap, my2 + 7 * sc, br_box[2] + bot_gap + bot_w3, y2 - 10 * sc)
    dc_box = (wv_box[2] + bot_gap, my2 + 7 * sc, x2 - 12 * sc, y2 - 10 * sc)
    ui_boxes["boss_rush"] = br_box
    ui_boxes["waves_mode"] = wv_box
    ui_boxes["daily_challenge"] = dc_box
    br_best = progress_data["best_scores"].get("boss_rush", 0)
    draw_rounded_rect(surf, br_box[0], br_box[1], br_box[2], br_box[3], 10 * sc, fill="#7B241C", outline="#FF6B6B", width=1.8)
    draw_text(surf, (br_box[0] + br_box[2]) / 2, (br_box[1] + br_box[3]) / 2, f"BOSS RUSH ({br_best})", max(8.5, int(9.5 * sc)), "#FFD166")
    wv_best = progress_data.get("best_wave", 0)
    draw_rounded_rect(surf, wv_box[0], wv_box[1], wv_box[2], wv_box[3], 10 * sc, fill="#1D3557", outline="#4CC9F0", width=1.8)
    draw_text(surf, (wv_box[0] + wv_box[2]) / 2, (wv_box[1] + wv_box[3]) / 2, f"ВОЛНЫ (в.{wv_best})", max(8.5, int(9.5 * sc)), "#4CC9F0")
    ensure_daily_quests()
    dc_info = get_daily_challenge()
    dc_cl = len(progress_data.get("daily_challenge_claimed", []))
    draw_rounded_rect(surf, dc_box[0], dc_box[1], dc_box[2], dc_box[3], 10 * sc, fill="#1B4332", outline="#7AE582", width=1.8)
    draw_text(surf, (dc_box[0] + dc_box[2]) / 2, (dc_box[1] + dc_box[3]) / 2 - 6 * sc, f"ЗАБЕГ ДНЯ ({dc_cl}/3💎)", max(8.2, int(9.2 * sc)), "#7AE582")
    draw_text(surf, (dc_box[0] + dc_box[2]) / 2, (dc_box[1] + dc_box[3]) / 2 + 7 * sc, f"{LEVELS[dc_info['level']]['title']} • {dc_info['rule_short']}", max(7.2, int(8.0 * sc)), "#FFF8E7")


def draw_perk_modal(surf, W, H, sc):
    global perk_boxes
    perk_boxes = {}
    pw = min(W - 22 * sc, 560 * sc)
    ph = min(H - 40 * sc, 250 * sc)
    x1, y1 = W / 2 - pw / 2, H / 2 - ph / 2
    x2, y2 = W / 2 + pw / 2, H / 2 + ph / 2
    draw_rounded_rect(surf, x1, y1, x2, y2, 16 * sc, fill="#241812", outline="#FFD700", width=2.8)
    draw_text(surf, W / 2, y1 + 26 * sc, "БОСС ПОВЕРЖЕН! ВЫБЕРИ УСИЛЕНИЕ:", max(14, int(17 * sc)), "#FFD700")
    draw_text(surf, W / 2, y1 + 48 * sc, "Нажмите карточку или клавиши 1, 2, 3", max(9.5, int(10.5 * sc)), "#D8C3A5")

    gap = 10 * sc
    cw = (pw - 30 * sc - gap * 2) / 3
    cy1, cy2 = y1 + 66 * sc, y2 - 16 * sc
    for idx, pk in enumerate(perk_choices[:3]):
        cx1 = x1 + 15 * sc + idx * (cw + gap)
        cx2 = cx1 + cw
        perk_boxes[idx] = (cx1, cy1, cx2, cy2)
        draw_rounded_rect(surf, cx1, cy1, cx2, cy2, 12 * sc, fill="#2F2118", outline=pk["col"], width=2.2)
        draw_text(surf, (cx1 + cx2) / 2, cy1 + 24 * sc, f"[{idx + 1}] {pk['name'].upper()}", max(10.5, int(12 * sc)), pk["col"])
        draw_text(surf, (cx1 + cx2) / 2, cy1 + (cy2 - cy1) * 0.56, pk["desc"], max(9, int(10 * sc)), "#FFF8E7")
        draw_rounded_rect(surf, cx1 + 14 * sc, cy2 - 34 * sc, cx2 - 14 * sc, cy2 - 8 * sc, 7 * sc, fill="#2A9D8F", outline="#FFFFFF", width=1.2)
        draw_text(surf, (cx1 + cx2) / 2, cy2 - 21 * sc, "ВЗЯТЬ", max(9.5, int(10.5 * sc)), "#FFFFFF")


def draw_hud(surf, W, H, sc):
    global pause_btn_box, shop_btn_box, menu_btn_box, jump_btn_box, crouch_btn_box, fire_btn_box, switch_btn_box, reload_btn_box
    global ability_btn_box, block_shield_btn_box, restart_btn_box, go_menu_btn_box, pause_menu_btn_box, sound_btn_box, music_btn_box
    global auto_btn_box, chat_btn_box, emote_boxes, perk_boxes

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
    if p.get("rapid_timer", 0.0) > 0.0:
        draw_rounded_rect(surf, pad, sub_y, pad + hp_w, sub_y + 18 * sc, 6 * sc, fill="#1D3557", outline="#4CC9F0", width=1.4)
        draw_text(surf, pad + hp_w / 2, sub_y + 9 * sc, f"ШКВАЛ: {p['rapid_timer']:.1f}с", f_hint, "#4CC9F0")
        sub_y += 22 * sc
    if p.get("fire_timer", 0.0) > 0.0:
        draw_rounded_rect(surf, pad, sub_y, pad + hp_w, sub_y + 18 * sc, 6 * sc, fill="#7C2D12", outline="#FF6B35", width=1.4)
        draw_text(surf, pad + hp_w / 2, sub_y + 9 * sc, f"ОГОНЬ: {p['fire_timer']:.1f}с", f_hint, "#FFD166")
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

    if room_mode == "gungame" and net_mode != "solo":
        pw_bar = min(W - 40 * sc, 285 * sc)
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        st_idx = min(len(WEAPONS) - 1, p.get("gg_stage", 0))
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 19 * sc, 6 * sc, fill="#4A151B", outline="#FF9F1C", width=1.5)
        draw_text(surf, W / 2, py_b1 + 9.5 * sc, f"ГОНКА ПУШЕК {duel_score[0]}:{duel_score[1]} | У вас: {st_idx + 1}/{len(WEAPONS)} ({WEAPONS[p['cur_w']]['short']})", f_hint, "#FFD166")
    elif room_mode == "duel" and net_mode != "solo":
        hp_a = sum(max(0, pl["hp"]) for pl in players if pl.get("team", 0) == 0)
        hp_b = sum(max(0, pl["hp"]) for pl in players if pl.get("team", 0) == 1)
        is_sd = (duel_round_time >= 45.0)
        pw_bar = min(W - 40 * sc, 270 * sc)
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 19 * sc, 6 * sc, fill="#4A151B" if is_sd else card_bg, outline="#FF4D6D" if is_sd else "#FFD166", width=1.6 if is_sd else 1.3)
        sd_tag = "ЯРОСТЬ x2!" if is_sd else f"{int(duel_round_time)}с"
        draw_text(surf, W / 2, py_b1 + 9.5 * sc, f"ДУЭЛЬ {duel_score[0]}:{duel_score[1]} | А({hp_a}) vs Б({hp_b}) • {sd_tag}", f_hint, "#FF8FA3" if is_sd else "#FFD166")
    elif room_mode == "race" and net_mode != "solo":
        pw_bar = min(W - 40 * sc, 285 * sc)
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        rem_s = max(0, int(90 - race_time))
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 19 * sc, 6 * sc, fill="#241812", outline="#C77DFF", width=1.4)
        draw_text(surf, W / 2, py_b1 + 9.5 * sc, f"ГОНКА {duel_score[0]}:{duel_score[1]} | А:{race_score[0]}/{race_target} vs Б:{race_score[1]} • {rem_s}с", f_hint, "#E0AAFF")
    elif boss is not None:
        bw_bar = min(W - 40 * sc, 280 * sc)
        bx1, by1_b = W / 2 - bw_bar / 2, pad + top_h + 6 * sc
        bx2, by2_b = W / 2 + bw_bar / 2, by1_b + 24 * sc
        draw_rounded_rect(surf, bx1, by1_b, bx2, by2_b, 8 * sc, fill=card_bg, outline="#FF4D6D", width=bw)
        ratio = max(0.0, boss["hp"] / max(1, boss["max_hp"]))
        draw_rect(surf, bx1 + 6 * sc, by1_b + 13 * sc, max(1.0, bw_bar - 12 * sc), max(1.0, 7 * sc), fill="#4A202A")
        draw_rect(surf, bx1 + 6 * sc, by1_b + 13 * sc, (bw_bar - 12 * sc) * ratio, max(1.0, 7 * sc), fill="#FF4D6D")
        draw_text(surf, W / 2, by1_b + 7 * sc, f"{boss['name']}  ({boss['hp']}/{boss['max_hp']})", f_hint, "#FFE5EC")
    elif waves_mode or room_mode == "waves":
        pw_bar = 200 * sc
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 17 * sc, 6 * sc, fill="#1D3557", outline="#4CC9F0", width=1.4)
        w_lbl = f"ПЕРЕРЫВ {wave_break_timer:.1f}с — МАГАЗИН!" if wave_break_timer > 0.0 else f"ВОЛНА {wave_num} • Врагов: {wave_enemies_left}/{wave_enemies_total}"
        draw_text(surf, W / 2, py_b1 + 8.5 * sc, w_lbl, f_hint, "#FFD166" if wave_break_timer > 0.0 else "#90E0EF")
    else:
        blist = ALL_BOSSES_RUSH if boss_rush_mode else LEVEL_BOSSES[cur_level]
        next_name = blist[boss_index % len(blist)]["short"]
        pw_bar = 192 * sc if daily_challenge_mode else 166 * sc
        px_b1, py_b1 = W / 2 - pw_bar / 2, pad + top_h + 5 * sc
        draw_rounded_rect(surf, px_b1, py_b1, px_b1 + pw_bar, py_b1 + 17 * sc, 6 * sc, fill=card_bg, outline="#4CC9F0" if daily_challenge_mode else ("#FF6B6B" if boss_rush_mode else "#8C6D1F"), width=1.2)
        b_need = 15 if (daily_challenge_mode and get_daily_challenge()["rule"] == "double_boss") else 30
        b_lbl = (f"ДЕНЬ ({get_daily_challenge()['rule_short']}) • Босс {kills_since_boss}/{b_need}" if daily_challenge_mode else (f"BOSS RUSH: {next_name}" if boss_rush_mode else (f"РЕВАНШ: {next_name}" if rematch_boss_kind else f"Босс ({next_name}): {kills_since_boss}/{b_need}")))
        draw_text(surf, W / 2, py_b1 + 8.5 * sc, b_lbl, f_hint, "#4CC9F0" if daily_challenge_mode else "#FFD166")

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

    ab_y1 = mb_y2 + 4 * sc
    ab_y2 = ab_y1 + 20 * sc
    auto_btn_box = (sb_x1, ab_y1, px2, ab_y2)
    draw_rounded_rect(surf, sb_x1, ab_y1, px2, ab_y2, 6 * sc, fill="#78350F" if auto_fire else "#3D2B1F", outline="#FFD166" if auto_fire else "#8C6D1F", width=1.2)
    draw_text(surf, (sb_x1 + px2) / 2, (ab_y1 + ab_y2) / 2, "АВТО ВКЛ" if auto_fire else "АВТО ВЫКЛ", f_hint, "#FFD166" if auto_fire else "#FFF8E7")

    cb_y1 = ab_y2 + 4 * sc
    cb_y2 = cb_y1 + 20 * sc
    chat_btn_box = (sb_x1, cb_y1, px2, cb_y2)
    draw_rounded_rect(surf, sb_x1, cb_y1, px2, cb_y2, 6 * sc, fill="#1D3557" if chat_menu_open else "#2B1E16", outline="#4CC9F0", width=1.2)
    draw_text(surf, (sb_x1 + px2) / 2, (cb_y1 + cb_y2) / 2, "ЧАТ", f_hint, "#4CC9F0")

    emote_boxes = {}
    if chat_menu_open:
        ew = 64 * sc
        ex_cur = sb_x1 - 4 * sc
        for em_txt in reversed(QUICK_EMOTES):
            ex1_e = ex_cur - ew
            emote_boxes[em_txt] = (ex1_e, cb_y1, ex_cur, cb_y2)
            draw_rounded_rect(surf, ex1_e, cb_y1, ex_cur, cb_y2, 6 * sc, fill="#241812", outline="#FFD166", width=1.3)
            draw_text(surf, (ex1_e + ex_cur) / 2, (cb_y1 + cb_y2) / 2, em_txt, f_hint, "#FFF8E7")
            ex_cur = ex1_e - 4 * sc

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

    # Нижняя панель управления (адаптируется под выбранную раскладку и размер)
    lay = progress_data.get("control_layout", "classic")
    bs_m = CTRL_SCALE_MAP.get(progress_data.get("btn_scale", "normal"), 1.0)
    bh = 46 * sc * bs_m
    jh = 52 * sc * bs_m
    by2 = H - pad
    by1 = by2 - bh
    jy1 = by2 - jh
    gap = 6 * sc
    plvl = get_player_lvl(p)
    w_def = WEAPONS[p["cur_w"]]
    wp = p["weapons"][p["cur_w"]]
    lvl = plvl

    if lay == "split":
        split_s = min(bs_m, (W - pad * 4) / max(1.0, 490 * sc))
        bh_sp = 46 * sc * split_s
        jh_sp = 52 * sc * split_s
        by1_s = by2 - bh_sp
        jy1_s = by2 - jh_sp
        jw_s = 82 * sc * split_s
        cw_s = 82 * sc * split_s
        ww_s = 60 * sc * split_s
        rw_s = 66 * sc * split_s
        sh_s = 64 * sc * split_s
        aw_s = 74 * sc * split_s

        jx1, jx2 = pad, pad + jw_s
        cx_b1, cx_b2 = jx2 + gap, jx2 + gap + cw_s
        ax2 = W - pad
        ax1 = ax2 - aw_s
        shx2 = ax1 - gap
        shx1 = shx2 - sh_s
        rx2 = shx1 - gap
        rx1 = rx2 - rw_s
        wx2 = rx1 - gap
        wx1 = wx2 - ww_s
        jump_btn_box = (jx1, jy1_s, jx2, by2)
        crouch_btn_box = (cx_b1, jy1_s, cx_b2, by2)
        switch_btn_box = (wx1, by1_s, wx2, by2)
        reload_btn_box = (rx1, by1_s, rx2, by2)
        block_shield_btn_box = (shx1, by1_s, shx2, by2)
        ability_btn_box = (ax1, by1_s, ax2, by2)
        j_y1, b_y1 = jy1_s, by1_s
    elif lay == "swipe":
        jump_btn_box = (0, 0, 0, 0)
        crouch_btn_box = (0, 0, 0, 0)
        pw_sw = min(W - pad * 2, 410 * sc * max(0.9, bs_m))
        sx0 = W / 2 - pw_sw / 2
        uw = (pw_sw - gap * 3) / 4
        switch_btn_box = (sx0, by1, sx0 + uw, by2)
        reload_btn_box = (sx0 + uw + gap, by1, sx0 + uw * 2 + gap, by2)
        block_shield_btn_box = (sx0 + (uw + gap) * 2, by1, sx0 + (uw + gap) * 2 + uw, by2)
        ability_btn_box = (sx0 + (uw + gap) * 3, by1, sx0 + pw_sw, by2)
        j_y1, b_y1 = jy1, by1
        draw_text(surf, W / 2, by1 - 12 * sc, "Свайп ↑ Прыжок • Свайп ↓ Присед", f_hint, "#D8C3A5")
    elif lay == "custom":
        bw_c = 84 * sc * bs_m
        bh_c = 48 * sc * bs_m
        cb_map = progress_data.get("custom_btns", DEFAULT_CUSTOM_BTNS)
        def _cbox(k_c):
            nx, ny = cb_map.get(k_c, DEFAULT_CUSTOM_BTNS[k_c])
            cxb = max(bw_c / 2 + 6 * sc, min(W - bw_c / 2 - 6 * sc, nx * W))
            cyb = max(62 * sc + bh_c / 2, min(H - bh_c / 2 - 6 * sc, ny * H))
            return (cxb - bw_c / 2, cyb - bh_c / 2, cxb + bw_c / 2, cyb + bh_c / 2)
        jump_btn_box = _cbox("jump")
        crouch_btn_box = _cbox("crouch")
        switch_btn_box = _cbox("switch")
        reload_btn_box = _cbox("reload")
        block_shield_btn_box = _cbox("shield")
        ability_btn_box = _cbox("ability")
        fire_btn_box = _cbox("fire") if progress_data.get("show_fire_btn") else (0, 0, 0, 0)
        j_y1, b_y1 = jump_btn_box[1], ability_btn_box[1]
    else:
        panel_w = min(W - pad * 2, 660 * sc * max(0.9, bs_m))
        start_x = W / 2 - panel_w / 2
        avail_w = panel_w - gap * 5
        widths = {
            "jump": avail_w * 0.18,
            "crouch": avail_w * 0.18,
            "switch": avail_w * 0.15,
            "reload": avail_w * 0.17,
            "shield": avail_w * 0.16,
            "ability": avail_w * 0.16,
        }
        order = ["ability", "shield", "reload", "switch", "crouch", "jump"] if lay == "mirror" else ["jump", "crouch", "switch", "reload", "shield", "ability"]
        boxes_map = {}
        cur_x = start_x
        for key_b in order:
            bw_k = widths[key_b]
            top_y_b = jy1 if key_b in ("jump", "crouch") else by1
            boxes_map[key_b] = (cur_x, top_y_b, cur_x + bw_k, by2)
            cur_x += bw_k + gap
        jump_btn_box = boxes_map["jump"]
        crouch_btn_box = boxes_map["crouch"]
        switch_btn_box = boxes_map["switch"]
        reload_btn_box = boxes_map["reload"]
        block_shield_btn_box = boxes_map["shield"]
        ability_btn_box = boxes_map["ability"]
        j_y1, b_y1 = jy1, by1

    if lay != "custom":
        if progress_data.get("show_fire_btn"):
            fx2_b = W - pad
            fx1_b = fx2_b - 86 * sc * bs_m
            fy2_b = b_y1 - 8 * sc
            fy1_b = fy2_b - 44 * sc * bs_m
            fire_btn_box = (fx1_b, fy1_b, fx2_b, fy2_b)
        else:
            fire_btn_box = (0, 0, 0, 0)

    if jump_btn_box[2] > jump_btn_box[0]:
        jx1, jy_b1, jx2, jy_b2 = jump_btn_box
        draw_rounded_rect(surf, jx1, jy_b1, jx2, jy_b2, 14 * sc, fill="#2A9D8F" if p["jumps_left"] > 0 else "#1D6F65", outline=card_border, width=bw * 1.2)
        j_txt = "ПРЫЖОК x2" if plvl["max_jumps"] == 2 else "ПРЫЖОК"
        draw_text(surf, (jx1 + jx2) / 2, jy_b1 + (jy_b2 - jy_b1) * 0.38, j_txt, max(10, int(12.5 * sc * min(1.15, bs_m))), "#FFFFFF")
        draw_text(surf, (jx1 + jx2) / 2, jy_b1 + (jy_b2 - jy_b1) * 0.74, "[SPACE / W]", f_hint, "#E0FBFC")

    if crouch_btn_box[2] > crouch_btn_box[0]:
        cx_b1, cy_b1, cx_b2, cy_b2 = crouch_btn_box
        cr_act = (p.get("crouch_timer", 0.0) > 0.0)
        draw_rounded_rect(surf, cx_b1, cy_b1, cx_b2, cy_b2, 14 * sc, fill="#E76F51" if cr_act else "#6C462F", outline="#FFD166" if cr_act else card_border, width=bw * 1.2)
        draw_text(surf, (cx_b1 + cx_b2) / 2, cy_b1 + (cy_b2 - cy_b1) * 0.38, "ПРИСЕЛ!" if cr_act else "ПРИСЕСТЬ", max(10, int(12.5 * sc * min(1.15, bs_m))), "#FFFFFF")
        draw_text(surf, (cx_b1 + cx_b2) / 2, cy_b1 + (cy_b2 - cy_b1) * 0.74, "[S / ↓]", f_hint, "#FFF3B0")

    wx1, wy_b1, wx2, wy_b2 = switch_btn_box
    draw_rounded_rect(surf, wx1, wy_b1, wx2, wy_b2, 12 * sc, fill="#3D2B1F", outline="#4CC9F0", width=bw)
    draw_text(surf, (wx1 + wx2) / 2, wy_b1 + (wy_b2 - wy_b1) * 0.34, w_def["short"], f_btn, "#4CC9F0")
    draw_text(surf, (wx1 + wx2) / 2, wy_b1 + (wy_b2 - wy_b1) * 0.72, "[Q / 1-6]", f_hint, "#D8C3A5")

    rx1, ry_b1, rx2, ry_b2 = reload_btn_box
    rw_cur = rx2 - rx1
    draw_rounded_rect(surf, rx1, ry_b1, rx2, ry_b2, 12 * sc, fill=card_bg, outline=card_border, width=bw)
    if p["reloading"]:
        draw_text(surf, (rx1 + rx2) / 2, ry_b1 + 14 * sc, "ЗАРЯД...", f_lbl, "#FFD166")
        draw_rect(surf, rx1 + 10 * sc, ry_b1 + 27 * sc, max(1.0, rw_cur - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, rx1 + 10 * sc, ry_b1 + 27 * sc, (rw_cur - 20 * sc) * p["reload_prog"], max(1.0, 10 * sc), fill="#FFD166")
    elif wp["cd_left"] > 0.0 and w_def["cooldown"] > 0.0:
        cd_ratio = max(0.0, min(1.0, 1.0 - wp["cd_left"] / w_def["cooldown"]))
        draw_text(surf, (rx1 + rx2) / 2, ry_b1 + 14 * sc, f"КД {wp['cd_left']:.1f}с", f_lbl, "#FFD166")
        draw_rect(surf, rx1 + 10 * sc, ry_b1 + 27 * sc, max(1.0, rw_cur - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, rx1 + 10 * sc, ry_b1 + 27 * sc, (rw_cur - 20 * sc) * cd_ratio, max(1.0, 10 * sc), fill="#4CC9F0")
    else:
        draw_text(surf, (rx1 + rx2) / 2, ry_b1 + (ry_b2 - ry_b1) * 0.35, f"{wp['ammo']}/{w_def['max_ammo']}", f_val, "#FFF8E7" if wp["ammo"] > 1 else "#FF6B6B")
        draw_text(surf, (rx1 + rx2) / 2, ry_b1 + (ry_b2 - ry_b1) * 0.72, "[R] ПЕРЕЗАРЯД.", f_hint, "#D8C3A5")

    ax1, ay_b1, ax2, ay_b2 = ability_btn_box
    aw_cur = ax2 - ax1
    ab_ready = (p["ability_cd"] <= 0.0)
    ab_fill = "#7B2CBF" if ab_ready else card_bg
    ab_out = "#7AE582" if p["ability_active"] > 0.0 else ("#FFD166" if ab_ready else "#5C4033")
    draw_rounded_rect(surf, ax1, ay_b1, ax2, ay_b2, 12 * sc, fill=ab_fill, outline=ab_out, width=bw)
    if p["ability_active"] > 0.0:
        draw_text(surf, (ax1 + ax2) / 2, ay_b1 + (ay_b2 - ay_b1) * 0.34, f"АКТ {p['ability_active']:.1f}с", f_btn, "#7AE582")
        draw_text(surf, (ax1 + ax2) / 2, ay_b1 + (ay_b2 - ay_b1) * 0.72, lvl["ability_name"], f_hint, "#FFF8E7")
    elif not ab_ready:
        ab_ratio = max(0.0, min(1.0, 1.0 - p["ability_cd"] / lvl["ability_cd"]))
        draw_text(surf, (ax1 + ax2) / 2, ay_b1 + 14 * sc, f"КД {p['ability_cd']:.1f}с", f_lbl, "#FFD166")
        draw_rect(surf, ax1 + 10 * sc, ay_b1 + 27 * sc, max(1.0, aw_cur - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, ax1 + 10 * sc, ay_b1 + 27 * sc, (aw_cur - 20 * sc) * ab_ratio, max(1.0, 10 * sc), fill="#C77DFF")
    else:
        draw_text(surf, (ax1 + ax2) / 2, ay_b1 + (ay_b2 - ay_b1) * 0.34, lvl["ability_name"], f_btn, "#FFD166")
        draw_text(surf, (ax1 + ax2) / 2, ay_b1 + (ay_b2 - ay_b1) * 0.72, "[ПКМ / F]", f_hint, "#FFF8E7")

    bsx1, bsy1, bsx2, bsy2 = block_shield_btn_box
    bsw_cur = bsx2 - bsx1
    bs_act = bool(p.get("block_shield", False))
    bs_cd = float(p.get("block_shield_cd", 0.0))
    bs_ready = (not bs_act and bs_cd <= 0.0)
    bs_fill = "#0077B6" if bs_act else ("#1D3557" if bs_ready else card_bg)
    bs_out = "#00F5D4" if bs_act else ("#4CC9F0" if bs_ready else "#5C4033")
    draw_rounded_rect(surf, bsx1, bsy1, bsx2, bsy2, 12 * sc, fill=bs_fill, outline=bs_out, width=bw)
    if bs_act:
        draw_text(surf, (bsx1 + bsx2) / 2, bsy1 + (bsy2 - bsy1) * 0.34, "ЩИТ 1x", f_btn, "#00F5D4")
        draw_text(surf, (bsx1 + bsx2) / 2, bsy1 + (bsy2 - bsy1) * 0.72, "АКТИВЕН", f_hint, "#FFFFFF")
    elif bs_cd > 0.0:
        bs_ratio = max(0.0, min(1.0, 1.0 - bs_cd / 10.0))
        draw_text(surf, (bsx1 + bsx2) / 2, bsy1 + 14 * sc, f"КД {bs_cd:.1f}с", f_lbl, "#FFD166")
        draw_rect(surf, bsx1 + 10 * sc, bsy1 + 27 * sc, max(1.0, bsw_cur - 20 * sc), max(1.0, 10 * sc), fill="#4A3528")
        draw_rect(surf, bsx1 + 10 * sc, bsy1 + 27 * sc, (bsw_cur - 20 * sc) * bs_ratio, max(1.0, 10 * sc), fill="#4CC9F0")
    else:
        draw_text(surf, (bsx1 + bsx2) / 2, bsy1 + (bsy2 - bsy1) * 0.34, "ЩИТ 1x", f_btn, "#4CC9F0")
        draw_text(surf, (bsx1 + bsx2) / 2, bsy1 + (bsy2 - bsy1) * 0.72, "[G]", f_hint, "#FFF8E7")

    if fire_btn_box[2] > fire_btn_box[0]:
        fx1, fy1, fx2, fy2 = fire_btn_box
        draw_rounded_rect(surf, fx1, fy1, fx2, fy2, 12 * sc, fill="#9B2226" if not fire_btn_held else "#E63946", outline="#FFD166", width=bw * 1.1)
        draw_text(surf, (fx1 + fx2) / 2, (fy1 + fy2) / 2, "ОГОНЬ", f_btn, "#FFFFFF")

    if perk_choices and not shop_open and not game_over:
        draw_perk_modal(surf, W, H, sc)
    else:
        perk_boxes = {}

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
        is_duel_end = (room_mode in ("duel", "race", "gungame") and duel_winner in (0, 1))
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
            extra_r = f" ({race_score[0]}:{race_score[1]})" if room_mode == "race" else ""
            draw_text(surf, W / 2, H / 2 - 12 * sc, f"Счёт {duel_score[0]}:{duel_score[1]}{extra_r} • {sub_res} • ${p['coins']}", f_btn, "#FFF8E7")
        else:
            rec_key = "waves" if (waves_mode or room_mode == "waves") else ("boss_rush" if boss_rush_mode else cur_level)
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
    if p.get("block_shield"):
        p["block_shield"] = False
        p["invuln"] = max(p["invuln"], 12)
        play_sfx("coin")
        trigger_vibrate(25)
        floating_texts.append({"x": ele_x, "y": y_msg, "text": "БЛОК!", "color": "#00F5D4", "life": 24})
        explosions.append({"x": ele_x, "y": y_msg + 30 * esc, "r": 12 * sc, "max_r": 65 * sc, "color": "#4CC9F0", "life": 10})
        return
    if not (is_pvp_room() and net_mode != "solo"):
        dmg = max(1, int(round(dmg * DIFFS[difficulty]["dmg_in"])))
    p["hp"] = max(0, p["hp"] - dmg)
    p["invuln"] = inv_frames
    p["combo"] = 0
    p["combo_timer"] = 0.0
    play_sfx("hit")
    trigger_vibrate(45)
    floating_texts.append({"x": ele_x, "y": y_msg, "text": f"-{dmg} HP", "color": "#FF6B6B", "life": 22})
    if p["hp"] <= 0:
        if room_mode == "gungame" and net_mode != "solo":
            if not game_over:
                p["hp"] = p["max_hp"]
                p["invuln"] = 35
                floating_texts.append({"x": ele_x, "y": y_msg - 22 * sc, "text": "ВОЗРОЖДЕНИЕ!", "color": "#7AE582", "life": 24})
        elif room_mode == "duel" and net_mode != "solo":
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
                        progress_data["crystals"] = progress_data.get("crystals", 0) + 2
                        save_progress()
                        advance_daily_quest("duel_win", 1, announce=True)
                        check_progress_unlocks(announce=True)
            elif not alive_a and not alive_b:
                game_over = True
        elif len(players) > 1 and any(pl["hp"] > 0 for pl in players):
            p["down_timer"] = 8.0
            floating_texts.append({"x": ele_x, "y": y_msg - 20 * sc, "text": "НОКАУТ 8с!", "color": "#FFD166", "life": 26})
        else:
            game_over = True


def _step_bg(dt_scroll=True):
    global lightning_timer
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
    if lightning_timer > 0:
        lightning_timer -= 1
    elif cur_level == "swamp" and dt_scroll and random.random() < (0.015 if event_kind == "weather_surge" else 0.004):
        lightning_timer = 5
    wp_mult = 1.8 if (event_timer > 0 and event_kind == "weather_surge") else 1.0
    for wp_p in weather_particles:
        if cur_level == "jungle":
            wp_p["x"] -= 0.005 * wp_mult
            wp_p["y"] += 0.026 * wp_mult
        elif cur_level == "volcano":
            wp_p["x"] -= 0.004 * wp_mult
            wp_p["y"] -= 0.008 * wp_mult
        elif cur_level in ("savanna", "steppe", "desert"):
            wp_p["x"] -= 0.016 * wp_mult
            wp_p["y"] += 0.002
        elif cur_level == "swamp":
            wp_p["x"] -= 0.004 * wp_mult
            wp_p["y"] += 0.004 * wp_mult
        else:
            wp_p["x"] -= 0.009 * wp_mult
            wp_p["y"] += 0.005 * wp_mult
        if wp_p["x"] < -0.04:
            wp_p["x"] = 1.04
        if wp_p["y"] > 1.04:
            wp_p["y"] = -0.03
            wp_p["x"] = random.uniform(0.0, 1.0)
        elif wp_p["y"] < -0.04:
            wp_p["y"] = 1.03
            wp_p["x"] = random.uniform(0.0, 1.0)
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


def _trigger_wave_clear():
    global wave_break_timer, boss_banner, boss_banner_timer
    if wave_break_timer > 0.0:
        return
    bonus = 5 + wave_num * 2
    for pl in players:
        if pl["hp"] > 0:
            pl["coins"] += bonus
            pl["hp"] = min(pl["max_hp"], pl["hp"] + 10)
    wave_break_timer = 10.0
    boss_banner = f"ВОЛНА {wave_num} ПРОЙДЕНА! +${bonus} • ПЕРЕРЫВ 10с"
    boss_banner_timer = 75
    play_sfx("coin")
    if net_mode != "client":
        if wave_num > progress_data.get("best_wave", 0):
            progress_data["best_wave"] = wave_num
            save_progress()
        advance_daily_quest("wave", 1, announce=True)


def _kill_bird_hit(b, owner_p, bx, by, sc, is_duel, dmg=1):
    global score, kills_since_boss, wave_enemies_left
    b_hp = b.get("hp", 1)
    if b_hp > dmg:
        b["hp"] = b_hp - dmg
        floating_texts.append({"x": bx, "y": by - 12 * sc, "text": "БРОНЯ!", "color": "#90E0EF", "life": 16})
        play_sfx("hit")
        return
    bk = b.get("kind", "normal")
    owner_p["combo"] = min(10, owner_p.get("combo", 0) + (2 if bk == "swift" else 1))
    owner_p["combo_timer"] = 3.2
    combo_mult = 1 + min(3, owner_p["combo"] // 3)
    mult = (2 if owner_p.get("x2_timer", 0.0) > 0.0 else 1) * combo_mult * DIFFS[difficulty]["rew"]
    base_rew = 5 if b["gold"] else (4 if bk == "swift" else (3 if bk == "armored" else (2 if bk in ("bomber", "pelican") else 1)))
    reward = base_rew * mult + (1 if owner_p.get("pet_kind") == "monkey" else 0)
    if daily_challenge_mode and get_daily_challenge()["rule"] == "fragile_speed":
        reward = max(1, int(round(reward * 1.5)))
    score += reward
    owner_p["coins"] += reward
    if bk == "pelican":
        st_new = make_shield_target(random.choice(["med", "fruit", "x2"]))
        st_new["x"] = max(0.25, min(0.92, b["x"]))
        st_new["y"] = max(0.22, min(0.56, b["y"]))
        shield_targets.append(st_new)
    vamp = owner_p.get("perks", {}).get("vampire", 0)
    if vamp > 0 and owner_p["hp"] > 0:
        owner_p["hp"] = min(owner_p["max_hp"], owner_p["hp"] + 2 * vamp)
    play_sfx("coin")
    is_waves = (waves_mode or room_mode == "waves")
    if room_mode == "race" and net_mode != "solo" and not game_over:
        tm_r = owner_p.get("team", 0) % 2
        race_score[tm_r] += reward
        _check_race_win()
    if boss is None and not boss_rush_mode and not rematch_boss_kind and not is_waves:
        kills_since_boss += 1
    elif is_waves and wave_break_timer <= 0.0 and wave_enemies_left > 0:
        wave_enemies_left -= 1
    lbl = f"+${reward} x{combo_mult}!" if combo_mult > 1 else f"+${reward}"
    floating_texts.append({"x": bx, "y": by - 10 * sc, "text": lbl, "color": "#FFD700" if (b["gold"] or combo_mult > 1) else "#FFFFFF", "life": 20})
    for _ in range(8):
        ang = random.uniform(0, 6.28)
        spd = random.uniform(2, 5.5) * sc
        feathers.append({"x": bx, "y": by, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 2 * sc, "color": b["color"], "life": 20})
    was_gold = bool(b["gold"])
    b.update(make_bird())
    if net_mode != "client":
        progress_data["total_birds"] += 1
        if progress_data["total_birds"] % 5 == 0:
            save_progress()
        advance_daily_quest("birds", 1, announce=True)
        if was_gold:
            advance_daily_quest("gold_bird", 1, announce=True)
        record_score_progress()
    if is_waves:
        if wave_enemies_left <= 0 and boss is None and wave_break_timer <= 0.0:
            _trigger_wave_clear()
    elif not is_duel and boss is None and (boss_rush_mode or rematch_boss_kind or kills_since_boss >= (15 if (room_mode == "race" or (daily_challenge_mode and get_daily_challenge()["rule"] == "double_boss")) else 30)):
        spawn_boss()


def _advance_gungame(owner_p):
    global game_over, duel_winner, duel_score
    if room_mode != "gungame" or net_mode == "solo" or game_over:
        return
    ns = owner_p.get("gg_stage", 0) + 1
    owner_p["gg_stage"] = ns
    if ns >= len(WEAPONS):
        tm_w = owner_p.get("team", 0) % 2
        duel_winner = tm_w
        duel_score[tm_w] += 1
        game_over = True
        if net_mode != "client":
            lp = get_local_player()
            if lp.get("team", 0) == tm_w:
                progress_data["duel_wins"] += 1
                progress_data["crystals"] = progress_data.get("crystals", 0) + 2
                save_progress()
                advance_daily_quest("duel_win", 1, announce=True)
                check_progress_unlocks(announce=True)
    else:
        owner_p["weapons"][ns]["unlocked"] = True
        owner_p["weapons"][ns]["ammo"] = WEAPONS[ns]["max_ammo"]
        owner_p["weapons"][ns]["cd_left"] = 0.0
        owner_p["cur_w"] = ns
        owner_p["reloading"] = False
        owner_p["reload_prog"] = 0.0
        ex_g, egy_g = _player_slot_pos(owner_p)
        floating_texts.append({"x": ex_g, "y": egy_g - 110 * current_sc, "text": f"ПУШКА {ns + 1}/{len(WEAPONS)}: {WEAPONS[ns]['short']}!", "color": "#4CC9F0", "life": 28})


def spawn_invasion(kind=None):
    global invasion, boss_banner, boss_banner_timer
    k = kind if kind in ("airship", "boulder") else random.choice(["airship", "boulder"])
    hp_v = 14 if k == "airship" else 12
    invasion = {
        "kind": k,
        "x": 1.15,
        "y": 0.24 if k == "airship" else 0.0,
        "hp": hp_v,
        "max_hp": hp_v,
        "phase": 0.0,
        "drop_cd": 35,
        "timer": 360,
        "hit_flash": 0,
    }
    boss_banner = "ДИРИЖАБЛЬ ПТИЦ!" if k == "airship" else "ОГРОМНЫЙ ВАЛУН!"
    boss_banner_timer = 65
    play_sfx("boss")


def _damage_invasion(dmg, ix, iy, sc, owner_p):
    global invasion, score
    if invasion is None:
        return
    invasion["hp"] -= dmg
    invasion["hit_flash"] = 4
    floating_texts.append({"x": ix, "y": iy - 16 * sc, "text": f"-{dmg}", "color": "#FFD166", "life": 16})
    if invasion["hp"] <= 0:
        ik = invasion["kind"]
        invasion = None
        rew = 25 if ik == "airship" else 20
        score += rew
        for pl in players:
            pl["coins"] += rew
        trigger_shake(10, 6.0)
        play_sfx("boom")
        explosions.append({"x": ix, "y": iy, "r": 22 * sc, "max_r": 140 * sc, "color": "#FFD166", "life": 16})
        floating_texts.append({"x": ix, "y": iy - 34 * sc, "text": f"УНИЧТОЖЕНО! +${rew} +1💎!", "color": "#4CC9F0", "life": 36})
        if ik == "airship":
            shield_targets.append(make_shield_target("chest"))
            shield_targets.append(make_shield_target("fruit"))
        if net_mode != "client":
            progress_data["crystals"] = progress_data.get("crystals", 0) + 1
            save_progress()
            record_score_progress()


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
            boss["last_team"] = owner_p.get("team", 0)
            txt_dmg = f"КРИТ! -{final_dmg}" if crit else f"-{final_dmg}"
            floating_texts.append({"x": bbx, "y": bby - 18 * sc, "text": txt_dmg, "color": "#FFD700" if crit else "#FF6B35", "life": 20})
            kill_boss_if_dead(bbx, bby)
    if invasion is not None:
        ivx = invasion["x"] * W
        ivy = invasion["y"] * horizon_y if invasion["kind"] == "airship" else ground_y - 36 * sc
        if math.hypot(rx - ivx, ry - ivy) < rad + 42 * sc:
            _damage_invasion(final_dmg, ivx, ivy, sc, owner_p)
    if is_duel:
        sd_mult = 2 if duel_round_time >= 45.0 else 1
        for idx_t, tgt in enumerate(active_players):
            if tgt["hp"] <= 0 or tgt.get("team", 0) == owner_p.get("team", 0):
                continue
            tex, tegy = get_elephant_slot(idx_t, n_pl, W, H, sc, p=tgt)
            t_esc = sc * get_player_lvl(tgt)["scale"]
            t_cy = (tegy - 80 * t_esc) - tgt["jump_y"] * sc
            if math.hypot(rx - tex, ry - t_cy) < rad + 36 * t_esc:
                _damage_player(tgt, final_dmg * 4 * sd_mult, tex, t_cy - 50 * t_esc, sc, t_esc, 15)
                _advance_gungame(owner_p)


def step_game(W, H):
    global t, score, game_over, current_sc, obstacle_cd, shake_timer, shake_mag
    global kills_since_boss, boss, boss_banner_timer, boss_banner, last_tick, shield_spawn_cd
    global duel_round_time, duel_crate_cd, event_cd, event_timer, event_kind
    global wave_num, wave_enemies_left, wave_enemies_total, wave_break_timer, race_time, invasion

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

    for la in lightning_arcs[:]:
        la["life"] -= 1
        if la["life"] <= 0:
            lightning_arcs.remove(la)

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
            d_f = -1 if (is_pvp_room() and p.get("team", 0) == 1) else 1
            bob = 0 if p["jump_y"] > 0 else math.sin(t * 2) * 6 * pesc
            cr_drop = 26 * pesc if (p.get("crouch_timer", 0.0) > 0.0 and p["jump_y"] <= 4) else 0.0
            ey = egy - 80 * pesc + bob - p["jump_y"] * sc + cr_drop
            rx = ex - 6 * pesc * d_f
            ry = ey - 46 * pesc
            p["gun_x"] = rx + 2 * sc * d_f
            p["gun_y"] = ry - 18 * sc
        if (auto_fire or fire_btn_held) and not paused and not shop_open and not perk_choices and not game_over:
            lp = get_local_player()
            if lp["hp"] > 0 and not lp["reloading"] and lp["weapons"][lp["cur_w"]]["cd_left"] <= 0.0:
                if now - lp.get("_cl_auto_ts", 0.0) >= 0.14:
                    lp["_cl_auto_ts"] = now
                    lan_send_client({"type": "shoot", "ang": round(lp["aim_angle"], 4)})
        return

    if net_mode == "solo" and (paused or shop_open or perk_choices):
        return
    if game_over:
        if net_mode == "host":
            lan_broadcast_state(W, H, sc)
        return

    turbo_sp = 1.45 if round_mod == "turbo" else 1.0
    t_dt = dt * turbo_sp
    t += 0.22 * turbo_sp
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
                wp["cd_left"] = max(0.0, wp["cd_left"] - t_dt)
        if p["ability_active"] > 0.0:
            p["ability_active"] = max(0.0, p["ability_active"] - t_dt)
        if p["ability_cd"] > 0.0:
            p["ability_cd"] = max(0.0, p["ability_cd"] - t_dt)
        if p.get("block_shield_cd", 0.0) > 0.0:
            p["block_shield_cd"] = max(0.0, p["block_shield_cd"] - t_dt)
        if p["shield_timer"] > 0.0:
            p["shield_timer"] = max(0.0, p["shield_timer"] - t_dt)
        if p.get("x2_timer", 0.0) > 0.0:
            p["x2_timer"] = max(0.0, p["x2_timer"] - t_dt)
        if p.get("rapid_timer", 0.0) > 0.0:
            p["rapid_timer"] = max(0.0, p["rapid_timer"] - t_dt)
        if p.get("fire_timer", 0.0) > 0.0:
            p["fire_timer"] = max(0.0, p["fire_timer"] - t_dt)
        if p.get("chat_timer", 0.0) > 0.0:
            p["chat_timer"] = max(0.0, p["chat_timer"] - dt)
        if p.get("crouch_timer", 0.0) > 0.0:
            p["crouch_timer"] = max(0.0, p["crouch_timer"] - t_dt)
        if p.get("combo_timer", 0.0) > 0.0:
            p["combo_timer"] = max(0.0, p["combo_timer"] - t_dt)
            if p["combo_timer"] <= 0.0:
                p["combo"] = 0
        if p.get("pet") and p["hp"] > 0:
            p["pet_cd"] = max(0.0, p.get("pet_cd", 0.0) - t_dt)
        if p["invuln"] > 0:
            p["invuln"] -= 1
        p["recoil"] = max(0.0, p["recoil"] - 0.8)
        if p["flash_timer"] > 0:
            p["flash_timer"] -= 1

        if p["hp"] <= 0 and n_pl > 1 and not (is_pvp_room() and net_mode != "solo"):
            p["down_timer"] = max(0.0, p["down_timer"] - dt)
            if p["down_timer"] <= 0.0:
                p["hp"] = max(1, p["max_hp"] // 2)
                p["invuln"] = 45

        if p["jump_y"] > 0 or p["jump_vy"] > 0:
            p["jump_y"] += p["jump_vy"]
            is_low_g = (round_mod == "low_grav" or bool(plvl.get("low_grav")))
            p["jump_vy"] -= (0.62 if is_low_g else 1.05)
            if p["jump_y"] <= 0:
                p["jump_y"] = 0.0
                p["jump_vy"] = 0.0
                p["jumps_left"] = plvl["max_jumps"]

        if p["reloading"]:
            w_def = WEAPONS[p["cur_w"]]
            wp = p["weapons"][p["cur_w"]]
            fr_lvl = p.get("perks", {}).get("frenzy", 0)
            _, _, _, rel_spd, _ = get_weapon_stats(p, p["cur_w"])
            p["reload_prog"] += rel_spd * turbo_sp * (1.28 ** fr_lvl)
            if p["reload_prog"] >= 1.0:
                wp["ammo"] = w_def["max_ammo"]
                p["reloading"] = False
                p["reload_prog"] = 0.0

        ex, egy = get_elephant_slot(idx, n_pl, W, H, sc, p=p)
        d_f = -1 if (is_pvp_room() and net_mode != "solo" and p.get("team", 0) == 1) else 1
        bob = 0 if p["jump_y"] > 0 else math.sin(t * 2) * 6 * pesc
        cr_drop = 26 * pesc if (p.get("crouch_timer", 0.0) > 0.0 and p["jump_y"] <= 4) else 0.0
        ey = egy - 80 * pesc + bob - p["jump_y"] * sc + cr_drop
        p["gun_x"] = (ex - 6 * pesc * d_f) + 2 * sc * d_f
        p["gun_y"] = (ey - 46 * pesc) - 18 * sc
        if (auto_fire or fire_btn_held) and p["id"] == local_pid and not paused and not shop_open and not perk_choices and not game_over:
            shoot_angle_p(p, p["aim_angle"])

        if p.get("pet") and p["hp"] > 0 and p.get("pet_cd", 0.0) <= 0.0:
            pkd = p.get("pet_kind") or "falcon"
            if pkd == "firefly":
                p["pet_cd"] = 8.0
                if p["hp"] < p["max_hp"]:
                    p["hp"] = min(p["max_hp"], p["hp"] + 2)
                    floating_texts.append({"x": ex, "y": ey - 95 * pesc, "text": "+2 HP", "color": "#4CC9F0", "life": 20})
            else:
                p["pet_cd"] = 2.0 if pkd == "falcon" else (2.4 if pkd == "ember" else 3.4)
                px_pet = ex - 38 * pesc * d_f
                py_pet = ey - 98 * pesc
                tx_t, ty_t = None, None
                if boss is not None:
                    tx_t = boss["x"] * W
                    ty_t = boss["y"] * horizon_y if boss["mode"] == "air" else ground_y - 34 * sc
                elif is_pvp_room() and net_mode != "solo":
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
                        "kind": "bow" if pkd == "monkey" else "rifle",
                        "grav": 0.0, "pierce": False, "dmg": 1 if pkd == "monkey" else 2,
                        "w_lvl": 1, "trail": "fire" if pkd == "ember" else "default",
                        "burn": (pkd == "ember"),
                        "crit": (pkd == "ember") or (random.random() < 0.15), "hit_boss": False,
                        "owner": p["id"], "team": p.get("team", 0), "age": 0, "ret": False, "spin": 0.0,
                    })

    is_waves = (waves_mode or room_mode == "waves")
    _step_bg(dt_scroll=(not is_waves or wave_break_timer <= 0.0))

    is_duel = (is_pvp_room() and net_mode != "solo")
    if is_duel:
        prev_rt = duel_round_time
        duel_round_time += dt
        if duel_round_time >= 45.0 and prev_rt < 45.0:
            floating_texts.append({"x": W / 2, "y": H * 0.28, "text": "ВНЕЗАПНАЯ СМЕРТЬ! x2 УРОН!", "color": "#FF4D6D", "life": 45})
            play_sfx("boss")
            trigger_shake(8, 5.0)
        duel_crate_cd -= 1
        if duel_crate_cd <= 0 and len(duel_crates) < 2:
            duel_crates.append({
                "x": random.uniform(0.43, 0.57),
                "y": 0.08,
                "vy": 0.0042,
                "kind": random.choice(["rapid", "fire", "heal", "coins"]),
                "p": random.uniform(0.0, 6.28),
            })
            duel_crate_cd = 260
        for cr in duel_crates:
            if cr["y"] < 0.56:
                cr["y"] += cr["vy"]
    if room_mode == "race" and net_mode != "solo":
        race_time += dt
        if race_time >= 90.0:
            _check_race_win(time_up=True)
    if (boss_rush_mode or rematch_boss_kind) and not is_duel and boss is None:
        spawn_boss()
    if is_waves and not is_duel:
        if wave_break_timer > 0.0:
            wave_break_timer = max(0.0, wave_break_timer - dt)
            if wave_break_timer <= 0.0:
                wave_num += 1
                wave_enemies_total = 6 + wave_num * 3
                wave_enemies_left = wave_enemies_total
                boss_banner = f"ВОЛНА {wave_num}!"
                boss_banner_timer = 65
                for b_w in birds:
                    b_w.update(make_bird(random.uniform(0.95, 1.35)))
                if wave_num % 3 == 0:
                    spawn_boss()
    if not is_duel and not is_waves and boss is None and invasion is None:
        if event_timer > 0:
            event_timer -= 1
            if event_timer <= 0:
                event_kind = ""
        else:
            event_cd -= 1
            if event_cd <= 0:
                event_cd = random.randint(460, 680)
                event_kind = random.choice(["gold_flock", "chest_drop", "weather_surge", "airship", "boulder"])
                event_timer = 180
                if event_kind == "gold_flock":
                    boss_banner = "СТАЯ ЗОЛОТЫХ ПТИЦ!"
                    boss_banner_timer = 65
                    for i_g in range(min(3, len(birds))):
                        birds[i_g].update(make_bird(start_x=1.06 + i_g * 0.09, gold=True))
                elif event_kind == "chest_drop":
                    boss_banner = "ЛЕТЯЩИЙ СУНДУК В НЕБЕ!"
                    boss_banner_timer = 65
                    shield_targets.append(make_shield_target("chest"))
                elif event_kind in ("airship", "boulder"):
                    spawn_invasion(event_kind)
                else:
                    boss_banner = "ПОРЫВ СТИХИИ! БОНУС!"
                    boss_banner_timer = 65
                    shield_targets.append(make_shield_target("x2"))

    if invasion is not None:
        invasion["phase"] += 0.14
        if invasion["hit_flash"] > 0:
            invasion["hit_flash"] -= 1
        if invasion["kind"] == "airship":
            invasion["timer"] -= 1
            invasion["x"] = 0.68 + math.sin(invasion["phase"] * 0.35) * 0.14 if invasion["timer"] < 320 else invasion["x"] - 0.008
            invasion["drop_cd"] -= 1
            if invasion["drop_cd"] <= 0:
                invasion["drop_cd"] = 65
                for b_i in birds:
                    if b_i["x"] > 0.9 or b_i["x"] < 0.0:
                        b_i.update(make_bird(start_x=invasion["x"], kind=random.choice(["gold", "bomber"])))
                        break
            if invasion["timer"] <= 0:
                invasion = None
        else:
            invasion["x"] -= 0.0048 * turbo_sp
            if random.random() < 0.5:
                dust_particles.append({"x": invasion["x"] * W + 24 * sc, "y": ground_y, "r": random.uniform(6, 12) * sc, "life": 12})
            ix_b = invasion["x"] * W
            for idx_p, p in enumerate(active_players):
                if p["hp"] <= 0:
                    continue
                ex, egy = get_elephant_slot(idx_p, n_pl, W, H, sc)
                if abs(ix_b - (ex + 15 * esc)) < 58 * sc and p["jump_y"] < 42:
                    if p["armor_lvl"] >= 3:
                        _damage_invasion(invasion["hp"], ix_b, ground_y - 36 * sc, sc, p)
                    else:
                        _damage_player(p, max(10, 22 - p["armor_lvl"] * 4), ex, egy - 135 * esc, sc, esc, 28)
                        invasion = None
                    break
            if invasion is not None and invasion["x"] < -0.15:
                invasion = None
    if not is_duel and not (boss and boss["mode"] == "ground") and not (is_waves and wave_break_timer > 0.0):
        obstacle_cd -= 1
        if obstacle_cd <= 0:
            obstacles.append(make_obstacle(1.15))
            obstacle_cd = random.randint(150, 230) if is_waves else random.randint(75, 130)

    obs_hit_range = 52 * sc * (0.85 + 0.15 * lvl["scale"])
    for obs in obstacles[:]:
        obs["x"] -= 0.011 * turbo_sp
        if obs["x"] < -0.15:
            obstacles.remove(obs)
            continue
        ox = obs["x"] * W
        if not obs["hit"] and not obs["broken"]:
            for idx, p in enumerate(active_players):
                if p["hp"] <= 0:
                    continue
                ex, egy = get_elephant_slot(idx, n_pl, W, H, sc)
                if obs.get("duck"):
                    hit_cond = (abs(ox - (ex + 20 * esc)) < obs_hit_range and not (p.get("crouch_timer", 0.0) > 0.0 and p["jump_y"] < 14))
                else:
                    hit_cond = (abs(ox - (ex + 20 * esc)) < obs_hit_range and p["jump_y"] < 36)
                if hit_cond:
                    if obs["kind"] == "geyser":
                        obs["hit"] = True
                        p["jump_vy"] = 22.0
                        p["jump_y"] = max(p["jump_y"], 8.0)
                        p["jumps_left"] = max(1, plvl["max_jumps"])
                        p["invuln"] = max(p["invuln"], 22)
                        play_sfx("jump")
                        floating_texts.append({"x": ox, "y": egy - 50 * sc, "text": "ГЕЙЗЕР ▲!", "color": "#90E0EF", "life": 22})
                    elif obs["kind"] == "barrel":
                        obs["broken"] = True
                        _explode_area(ox, ground_y - 20 * sc, 4, p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc)
                        _damage_player(p, max(6, 14 - p["armor_lvl"] * 4), ex, egy - 120 * esc, sc, esc, 20)
                    elif p["armor_lvl"] >= 3:
                        obs["broken"] = True
                        floating_texts.append({"x": ox, "y": egy - 30 * sc, "text": "ТАРАН!", "color": "#FFD700", "life": 20})
                    else:
                        obs["hit"] = True
                        dmg = max(8, 25 - p["armor_lvl"] * 7)
                        _damage_player(p, dmg, ex, egy - 130 * esc, sc, esc, 25)
                    break

    for b in birds:
        b["x"] -= b["v"] * turbo_sp
        if b.get("kind") == "swift":
            b["y"] = max(0.20, min(0.64, b["y"] + math.sin(t * 2.5 + b["p"]) * 0.006))
        elif b.get("kind") == "bomber" and not b.get("dropped") and 0.22 <= b["x"] <= 0.62 and not is_duel:
            b["dropped"] = True
            boss_projectiles.append({
                "x": b["x"] * W, "y": b["y"] * horizon_y + 10 * sc,
                "vx": -1.5 * sc, "vy": 2.0 * sc,
                "kind": "sky_rock", "grav": 0.28 * sc, "bounce": False,
            })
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
        if boss.get("burn_timer", 0.0) > 0.0:
            boss["burn_timer"] = max(0.0, boss["burn_timer"] - dt)
            boss["burn_tick"] = boss.get("burn_tick", 0.0) + dt
            if boss["burn_tick"] >= 1.1:
                boss["burn_tick"] = 0.0
                boss["hp"] -= 1
                boss["hit_flash"] = 3
                bx_b = boss["x"] * W
                by_b = boss["y"] * horizon_y if boss["mode"] == "air" else ground_y - 34 * sc
                floating_texts.append({"x": bx_b, "y": by_b - 20 * sc, "text": "🔥-1", "color": "#FF6B35", "life": 15})
                kill_boss_if_dead(bx_b, by_b)
    if boss is not None:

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
            elif boss["state"] == "duck_warn":
                boss["state_timer"] -= 1
                if boss["state_timer"] <= 0:
                    boss_projectiles.append({
                        "x": boss["x"] * W - 40 * sc, "y": ground_y - 82 * sc,
                        "vx": -(12.2 + boss["tier"] * 0.7) * sc, "vy": 0.0,
                        "kind": "high_sweep", "grav": 0.0, "bounce": False,
                    })
                    boss["state"] = "hover"
                    boss["attack_cd"] = max(36, 54 - boss["tier"] * 4)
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
                    boss["did_sweep"] = False
                    boss["sweep_pending"] = True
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
                        boss["did_sweep"] = False
                        boss["sweep_pending"] = True
            else:
                boss["x"] = 0.78 + math.sin(boss["phase"] * 0.65) * 0.06
                boss["y"] = 0.36 + math.sin(boss["phase"] * 1.1) * 0.14
                boss["attack_cd"] -= 1
                if boss["attack_cd"] <= 0:
                    bx, by = boss["x"] * W, boss["y"] * horizon_y
                    if (boss.get("sweep_pending") and boss["attacks_done"] == 0) or (not boss.get("did_sweep") and boss["attacks_done"] >= 1 and boss["kind"] not in ("wyvern", "phoenix", "condor")):
                        boss["did_sweep"] = True
                        boss["sweep_pending"] = False
                        boss["state"] = "duck_warn"
                        boss["state_timer"] = 24
                        boss["attacks_done"] += 1
                    elif boss["kind"] in ("eagle", "wyvern", "heron", "falcon", "toucan", "phoenix", "anubis", "ufo", "kraken", "drone_omega", "cyber_core", "electric_eel", "leviathan") and boss["attacks_done"] >= 2:
                        boss["state"] = "swoop_warn"
                        boss["state_timer"] = 24
                        boss["attacks_done"] = 0
                        boss["charge_hit"] = False
                    elif boss["kind"] in ("wyvern", "phoenix") and boss["attacks_done"] == 1:
                        b_msg = "ОГНЕПАД!" if boss["kind"] == "wyvern" else "ПЕПЕЛ!"
                        floating_texts.append({"x": bx, "y": by - 28 * sc, "text": b_msg, "color": "#FF6B35", "life": 24})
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
                        spd = (11.0 if boss["kind"] in ("condor", "wyvern", "falcon", "phoenix", "drone_omega", "electric_eel", "leviathan") else 9.5 + boss["tier"] * 0.8) * sc
                        offsets = (-0.18, 0.0, 0.18) if boss["kind"] in ("heron", "falcon", "toucan", "cyber_core", "leviathan") else ((-0.14, 0.0, 0.14) if boss["kind"] in ("snow_owl", "wyvern", "phoenix", "drone_omega", "electric_eel") else (-0.08, 0.06))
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
            elif boss["state"] == "duck_warn":
                boss["state_timer"] -= 1
                if boss["state_timer"] <= 0:
                    boss_projectiles.append({
                        "x": boss["x"] * W - 45 * sc, "y": ground_y - 82 * sc,
                        "vx": -(12.2 + boss["tier"] * 0.7) * sc, "vy": 0.0,
                        "kind": "high_sweep", "grav": 0.0, "bounce": False,
                    })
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
                        "kind": boss["proj"] if boss["kind"] == "mech_hound" else "rock_shot", "grav": 0.0, "bounce": False,
                    })
                    boss["burst_left"] -= 1
                    boss["burst_cd"] = 11
                    if boss["burst_left"] <= 0:
                        boss["state"] = "idle"
                        boss["attack_cd"] = max(34, 48 - boss["tier"] * 4)
            elif boss["state"] == "idle":
                boss["attack_cd"] -= 1
                if boss["attack_cd"] <= 0:
                    if (boss.get("sweep_pending") and boss["attacks_done"] == 0) or (not boss.get("did_sweep") and boss["attacks_done"] >= 1 and boss["kind"] not in ("hippo", "swamp_croc", "lavacroc", "gorilla", "rhino", "bison", "magma_golem", "polar_bear", "poseidon_crab")):
                        boss["did_sweep"] = True
                        boss["sweep_pending"] = False
                        boss["state"] = "duck_warn"
                        boss["state_timer"] = 24
                        boss["attacks_done"] += 1
                    elif boss["attacks_done"] >= 2:
                        boss["state"] = "warn"
                        boss["state_timer"] = 26
                        boss["attacks_done"] = 0
                        boss["charge_hit"] = False
                    elif boss["kind"] in ("hippo", "swamp_croc", "lavacroc", "gorilla") and boss["attacks_done"] == 1:
                        boss["state"] = "stomp"
                        boss["state_timer"] = 22
                        boss["attacks_done"] += 1
                    elif boss["kind"] in ("rhino", "bison", "magma_golem", "scorpion", "rover", "poseidon_crab") and boss["attacks_done"] == 1:
                        bx = boss["x"] * W - 68 * sc
                        by = ground_y - 24 * sc
                        r_lbl = "РОГ!" if boss["kind"] == "rhino" else ("МАГМА!" if boss["kind"] == "magma_golem" else ("ПУЗЫРИ!" if boss["kind"] == "poseidon_crab" else "РОГА!"))
                        floating_texts.append({"x": bx, "y": by - 36 * sc, "text": r_lbl, "color": "#FFD166", "life": 22})
                        for svx, svy in [(-7.5, -10.5), (-9.8, -8.5), (-12.2, -6.5)]:
                            boss_projectiles.append({
                                "x": bx, "y": by,
                                "vx": (svx - boss["tier"] * 0.4) * sc,
                                "vy": svy * sc,
                                "kind": "bubble_bomb" if boss["kind"] == "poseidon_crab" else "horn_rock", "grav": 0.42 * sc, "bounce": (boss["kind"] == "poseidon_crab"),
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
                    elif boss["kind"] in ("leopard", "anaconda", "steppe_wolf", "jaguar", "cobra", "mech_hound"):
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
                    if boss["kind"] in ("rhino", "bison", "magma_golem", "gorilla"):
                        trigger_shake(6, 4.0)
            elif boss["state"] == "charge":
                charge_spd = 0.028 if boss["kind"] in ("leopard", "steppe_wolf", "jaguar", "mech_hound") else (0.027 if boss["kind"] in ("rhino", "bison", "poseidon_crab") else (0.025 if boss["kind"] in ("polar_bear", "swamp_croc", "lavacroc") else 0.022))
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
                    boss["did_sweep"] = False
                    boss["sweep_pending"] = True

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
        is_ground_proj = bp["kind"] in ("boulder", "snowball", "rock_shot", "shockwave", "horn_rock", "ice_shard", "plasma_bolt", "bubble_bomb")
        for idx, p in enumerate(active_players):
            if p["hp"] <= 0:
                continue
            ex, egy = get_elephant_slot(idx, n_pl, W, H, sc)
            e_hit_y = (egy - 80 * esc) - p["jump_y"] * sc
            if bp["kind"] == "high_sweep":
                is_ducked = (p.get("crouch_timer", 0.0) > 0.0 and p["jump_y"] < 14)
                hit_ele = (
                    abs(bp["x"] - (ex + 10 * esc)) < 50 * esc
                    and not is_ducked
                    and p["jump_y"] < 85
                )
            else:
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
        tr_id = pr.get("trail", "default")
        if tr_id != "default" and pr["age"] % 2 == 0 and len(feathers) < 40:
            tr_cols = {"fire": "#FF6B35", "ice": "#4CC9F0", "toxic": "#7AE582", "star": "#FFD700", "rainbow": random.choice(["#FF4D6D", "#FFD166", "#7AE582", "#4CC9F0", "#C77DFF"])}
            feathers.append({"x": pr["x"], "y": pr["y"], "vx": -pr["vx"] * 0.1, "vy": random.uniform(-0.8, 0.8) * sc, "color": tr_cols.get(tr_id, "#FFF3B0"), "life": 9})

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
                _kill_bird_hit(b, owner_p, bx, by, sc, is_duel, dmg=pr.get("dmg", 1))
                if pr["kind"] == "tesla":
                    chains = 2 + max(0, int(pr.get("w_lvl", 1)) - 1)
                    near = sorted(
                        [nb for nb in birds if nb is not b and math.hypot(nb["x"] * W - bx, nb["y"] * horizon_y - by) < 175 * sc],
                        key=lambda nb: math.hypot(nb["x"] * W - bx, nb["y"] * horizon_y - by),
                    )
                    lx, ly = bx, by
                    for nb in near[:chains]:
                        nx, ny = nb["x"] * W, nb["y"] * horizon_y
                        lightning_arcs.append({"x1": lx, "y1": ly, "x2": nx, "y2": ny, "life": 6})
                        lx, ly = nx, ny
                        _kill_bird_hit(nb, owner_p, nx, ny, sc, is_duel)
                blast_lvl = owner_p.get("perks", {}).get("blast", 0)
                if blast_lvl > 0:
                    b_rad = (48 + 16 * blast_lvl) * sc
                    explosions.append({"x": bx, "y": by, "r": 10 * sc, "max_r": b_rad, "color": "#FF6B35", "life": 10})
                    for nb in birds:
                        if nb is not b and math.hypot(nb["x"] * W - bx, nb["y"] * horizon_y - by) < b_rad:
                            _kill_bird_hit(nb, owner_p, nb["x"] * W, nb["y"] * horizon_y, sc, is_duel)
                if not pr["pierce"]:
                    hit = True
                    break

        if not hit and is_duel:
            for cr in duel_crates[:]:
                cx_c = cr["x"] * W
                cy_c = cr["y"] * horizon_y + math.sin(t * 1.6 + cr["p"]) * 6 * sc
                if math.hypot(pr["x"] - cx_c, pr["y"] - cy_c) < 26 * sc:
                    ckind = cr["kind"]
                    duel_crates.remove(cr)
                    if ckind == "rapid":
                        owner_p["rapid_timer"] = 7.0
                        msg_t, msg_c = "ШКВАЛ 7с!", "#4CC9F0"
                    elif ckind == "fire":
                        owner_p["fire_timer"] = 8.0
                        msg_t, msg_c = "ОГОНЬ +50% 8с!", "#FF6B35"
                    elif ckind == "heal":
                        owner_p["hp"] = min(owner_p["max_hp"], owner_p["hp"] + 35)
                        owner_p["shield_timer"] = max(owner_p["shield_timer"], 4.0)
                        msg_t, msg_c = "+35 HP + ЩИТ!", "#7AE582"
                    else:
                        owner_p["coins"] += 15
                        msg_t, msg_c = "+$15 БОНУС!", "#FFD166"
                    play_sfx("coin")
                    floating_texts.append({"x": cx_c, "y": cy_c - 14 * sc, "text": msg_t, "color": msg_c, "life": 28})
                    for _ in range(10):
                        ang = random.uniform(0, 6.28)
                        spd = random.uniform(2, 5) * sc
                        feathers.append({"x": cx_c, "y": cy_c, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - sc, "color": msg_c, "life": 18})
                    if pr["kind"] == "rocket" or not pr["pierce"]:
                        hit = True
                    break

        if not hit and is_duel:
            sd_mult = 2 if duel_round_time >= 45.0 else 1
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
                        dmg_pvp = pr["dmg"] * (10 if is_crit else 5) * sd_mult
                        if is_crit:
                            floating_texts.append({"x": tex, "y": t_cy - 70 * t_esc, "text": "КРИТ!", "color": get_crit_color(owner_p), "life": 18})
                        _damage_player(tgt, dmg_pvp, tex, t_cy - 50 * t_esc, sc, t_esc, 12)
                        _advance_gungame(owner_p)
                    hit = True
                    break

        if not hit and invasion is not None:
            ivx = invasion["x"] * W
            ivy = invasion["y"] * horizon_y if invasion["kind"] == "airship" else ground_y - 36 * sc
            if math.hypot(pr["x"] - ivx, pr["y"] - ivy) < 48 * sc:
                if pr["kind"] == "rocket":
                    _explode_area(pr["x"], pr["y"], pr["dmg"], owner_p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc, crit=pr.get("crit", False))
                else:
                    is_c = pr.get("crit", False)
                    _damage_invasion(pr["dmg"] * (2 if is_c else 1), ivx, ivy, sc, owner_p)
                if not pr["pierce"]:
                    hit = True

        if not hit:
            for obs in obstacles:
                if obs["kind"] == "barrel" and not obs["broken"] and not obs["hit"]:
                    ox_b = obs["x"] * W
                    if abs(pr["x"] - ox_b) < 32 * sc and abs(pr["y"] - (ground_y - 20 * sc)) < 32 * sc:
                        obs["broken"] = True
                        _explode_area(ox_b, ground_y - 20 * sc, max(4, pr["dmg"] + 2), owner_p, sc, ground_y, horizon_y, is_duel, active_players, n_pl, W, H, esc, crit=True)
                        for o2 in obstacles:
                            if not o2["broken"] and abs(o2["x"] * W - ox_b) < 95 * sc:
                                o2["broken"] = True
                        if not pr["pierce"]:
                            hit = True
                        break

        if not hit:
            grab_r = 56 * sc if pr["kind"] == "harpoon" else 26 * sc
            for st in shield_targets[:]:
                sx = st["x"] * W
                sy = st["y"] * horizon_y + math.sin(t * 1.4 + st["p"]) * 8 * sc
                if math.hypot(pr["x"] - sx, pr["y"] - sy) < grab_r:
                    tkind = st.get("kind", "shield")
                    shield_targets.remove(st)
                    if tkind == "med":
                        heal = min(25, owner_p["max_hp"] - owner_p["hp"])
                        owner_p["hp"] += heal
                        msg_t, msg_c = f"+{heal} HP!" if heal > 0 else "ПОЛНОЕ HP!", "#7AE582"
                        play_sfx("coin")
                    elif tkind == "fruit":
                        heal = min(15, owner_p["max_hp"] - owner_p["hp"])
                        owner_p["hp"] += heal
                        owner_p["coins"] += 3
                        msg_t, msg_c = f"+{heal} HP +$3!" if heal > 0 else "+$3 ФРУКТ!", "#FF6B6B"
                        play_sfx("coin")
                    elif tkind == "x2":
                        owner_p["x2_timer"] = 10.0
                        msg_t, msg_c = "x2 МОНЕТЫ 10с!", "#FFD166"
                        play_sfx("coin")
                    elif tkind == "chest":
                        owner_p["coins"] += 20
                        owner_p["shield_timer"] = max(owner_p["shield_timer"], 5.0)
                        heal = min(20, owner_p["max_hp"] - owner_p["hp"])
                        owner_p["hp"] += heal
                        msg_t, msg_c = "СУНДУК +$20 +ЩИТ!", "#FFD700"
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
                    base_d = pr["dmg"] + (2 if pr["kind"] == "harpoon" else 0)
                    hdmg = base_d * (2 if is_crit else 1)
                    boss["hp"] -= hdmg
                    boss["hit_flash"] = 4
                    boss["last_team"] = owner_p.get("team", 0)
                    if room_mode == "race" and net_mode != "solo":
                        race_score[owner_p.get("team", 0) % 2] += min(5, hdmg)
                        _check_race_win()
                    if pr.get("burn"):
                        boss["burn_timer"] = 4.0
                    pr["hit_boss"] = True
                    c_col = get_crit_color(owner_p)
                    floating_texts.append({"x": pr["x"], "y": pr["y"] - 12 * sc, "text": f"КРИТ! -{hdmg}" if is_crit else f"-{hdmg}", "color": c_col if is_crit else "#FFD166", "life": 16})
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


def draw_invasion(surf, W, horizon_y, ground_y, sc):
    if invasion is None:
        return
    flash = invasion.get("hit_flash", 0) > 0
    ow = max(1.5, 2.2 * sc)
    if invasion["kind"] == "airship":
        ax = invasion["x"] * W
        ay = invasion["y"] * horizon_y + math.sin(invasion.get("phase", 0.0)) * 5 * sc
        col = "#FF8FA3" if flash else "#8D5524"
        draw_oval(surf, ax - 48 * sc, ay - 22 * sc, ax + 48 * sc, ay + 14 * sc, fill=col, outline="#FFD166", width=ow)
        draw_rect(surf, ax - 18 * sc, ay - 24 * sc, 36 * sc, 40 * sc, outline="#FFD166", width=1.4)
        draw_rect(surf, ax - 16 * sc, ay + 14 * sc, 32 * sc, 14 * sc, fill="#495057", outline="#FFFFFF", width=1.2)
        draw_rect(surf, ax - 28 * sc, ay - 34 * sc, 56 * sc, 6 * sc, fill="#241812")
        hp_r = max(0.0, invasion["hp"] / max(1, invasion["max_hp"]))
        draw_rect(surf, ax - 28 * sc, ay - 34 * sc, 56 * sc * hp_r, 6 * sc, fill="#4CC9F0")
    else:
        bx = invasion["x"] * W
        by = ground_y - 36 * sc
        col = "#FF8FA3" if flash else "#5C677D"
        draw_oval(surf, bx - 38 * sc, by - 38 * sc, bx + 38 * sc, by + 38 * sc, fill=col, outline="#FF6B35", width=ow)
        rot = invasion.get("phase", 0.0) * 1.5
        draw_line_seg(surf, bx + math.cos(rot) * 26 * sc, by + math.sin(rot) * 26 * sc, bx - math.cos(rot) * 26 * sc, by - math.sin(rot) * 26 * sc, 2.5 * sc, "#FFD166")
        draw_rect(surf, bx - 26 * sc, by - 48 * sc, 52 * sc, 6 * sc, fill="#241812")
        hp_r = max(0.0, invasion["hp"] / max(1, invasion["max_hp"]))
        draw_rect(surf, bx - 26 * sc, by - 48 * sc, 52 * sc * hp_r, 6 * sc, fill="#FF6B35")


def get_crit_color(p=None):
    cf = p.get("crit_fx") if p is not None else progress_data.get("equipped_crit_fx", "gold")
    if cf == "rainbow":
        return ["#FF4D6D", "#FFD166", "#7AE582", "#4CC9F0", "#C77DFF"][int(t * 4) % 5]
    return CRIT_FX_BY_ID.get(cf or "gold", {}).get("col", "#FFD700")


def draw_crosshair(surf, W, H, sc):
    if menu_open or game_over or shop_open or paused:
        return
    ch = progress_data.get("equipped_crosshair", "default")
    if ch == "default":
        return
    p = get_local_player()
    ang = p.get("aim_angle", -0.35)
    gx, gy = p.get("gun_x", W * 0.25), p.get("gun_y", H * 0.5)
    tx, ty = mouse_x, mouse_y
    if ch == "laser":
        lx2 = gx + math.cos(ang) * 420 * sc
        ly2 = gy + math.sin(ang) * 420 * sc
        draw_line_seg(surf, gx, gy, lx2, ly2, max(1.2, 1.8 * sc), "#FF4D6D")
        draw_oval(surf, tx - 6 * sc, ty - 6 * sc, tx + 6 * sc, ty + 6 * sc, outline="#FF4D6D", width=1.6)
    elif ch == "dot":
        draw_oval(surf, tx - 8 * sc, ty - 8 * sc, tx + 8 * sc, ty + 8 * sc, outline="#00F5D4", width=1.8)
        draw_oval(surf, tx - 2.5 * sc, ty - 2.5 * sc, tx + 2.5 * sc, ty + 2.5 * sc, fill="#00F5D4")
    elif ch == "sniper":
        draw_oval(surf, tx - 11 * sc, ty - 11 * sc, tx + 11 * sc, ty + 11 * sc, outline="#FFD166", width=1.6)
        draw_line_seg(surf, tx - 15 * sc, ty, tx + 15 * sc, ty, max(1.2, 1.5 * sc), "#FFD166")
        draw_line_seg(surf, tx, ty - 15 * sc, tx, ty + 15 * sc, max(1.2, 1.5 * sc), "#FFD166")
    elif ch == "star":
        pts = []
        for si in range(4):
            a_s = t * 0.4 + si * math.pi / 2
            pts.append((tx + math.cos(a_s) * 12 * sc, ty + math.sin(a_s) * 12 * sc))
        draw_line_seg(surf, pts[0][0], pts[0][1], pts[2][0], pts[2][1], max(1.4, 2 * sc), "#C77DFF")
        draw_line_seg(surf, pts[1][0], pts[1][1], pts[3][0], pts[3][1], max(1.4, 2 * sc), "#C77DFF")
        draw_oval(surf, tx - 3 * sc, ty - 3 * sc, tx + 3 * sc, ty + 3 * sc, fill="#FFD700")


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

    for bar in duel_barriers:
        bx_bar = bar["x"] * W
        bcol = "#2A9D8F" if bar["team"] == 0 else "#E63946"
        w_b, h_b = 16 * sc, 62 * sc
        draw_rounded_rect(surf, bx_bar - w_b, ground_y - h_b, bx_bar + w_b, ground_y + 4 * sc, 6 * sc, fill="#5C4D42", outline=bcol, width=max(2, 2.4 * sc))
        draw_rect(surf, bx_bar - w_b * 0.6, ground_y - h_b + 8 * sc, w_b * 1.2, 6 * sc, fill=bcol)
        if bar["hp"] < bar["max_hp"] * 0.6:
            draw_line_seg(surf, bx_bar - 7 * sc, ground_y - h_b + 14 * sc, bx_bar + 4 * sc, ground_y - 26 * sc, max(1.5, 2 * sc), "#241812")
            draw_line_seg(surf, bx_bar + 4 * sc, ground_y - 26 * sc, bx_bar - 4 * sc, ground_y - 8 * sc, max(1.5, 2 * sc), "#241812")
        hp_br = max(0.0, bar["hp"] / max(1, bar["max_hp"]))
        draw_rect(surf, bx_bar - w_b, ground_y - h_b - 9 * sc, w_b * 2, 5 * sc, fill="#241812")
        draw_rect(surf, bx_bar - w_b, ground_y - h_b - 9 * sc, w_b * 2 * hp_br, 5 * sc, fill=bcol)

    for cr in duel_crates:
        cx_c = cr["x"] * W
        cy_c = cr["y"] * horizon_y + math.sin(t * 1.6 + cr["p"]) * 6 * sc
        ck = cr["kind"]
        # Парашют + деревянный ящик
        draw_arc_shape(surf, cx_c - 18 * sc, cy_c - 38 * sc, cx_c + 18 * sc, cy_c - 14 * sc, 0, 180, fill="#FFF8E7", outline="#E63946", width=1.4)
        draw_line_seg(surf, cx_c - 14 * sc, cy_c - 24 * sc, cx_c - 8 * sc, cy_c - 10 * sc, 1.2 * sc, "#D8C3A5")
        draw_line_seg(surf, cx_c + 14 * sc, cy_c - 24 * sc, cx_c + 8 * sc, cy_c - 10 * sc, 1.2 * sc, "#D8C3A5")
        ccol = "#4CC9F0" if ck == "rapid" else ("#FF6B35" if ck == "fire" else ("#7AE582" if ck == "heal" else "#FFD166"))
        clbl = "КД" if ck == "rapid" else ("ОГН" if ck == "fire" else ("+HP" if ck == "heal" else "$$"))
        draw_rounded_rect(surf, cx_c - 14 * sc, cy_c - 12 * sc, cx_c + 14 * sc, cy_c + 14 * sc, 4 * sc, fill="#6F4E37", outline=ccol, width=2.0)
        draw_text(surf, cx_c, cy_c + 1 * sc, clbl, max(8.5, int(9.5 * sc)), ccol)

    with net_lock:
        draw_list = list(players)
    n_pl = len(draw_list)
    slots = []
    for idx, pl in enumerate(draw_list):
        ex, egy = get_elephant_slot(idx, n_pl, W, H, sc, p=pl)
        d_f = -1 if (is_pvp_room() and net_mode != "solo" and not menu_open and pl.get("team", 0) == 1) else 1
        slots.append((egy, pl, ex, d_f))
    slots.sort(key=lambda item: item[0])
    for egy, pl, ex, d_f in slots:
        draw_elephant(surf, ex, egy, t, sc, pl, show_label=(n_pl > 1), facing=d_f)

    for b in birds:
        draw_bird(surf, b["x"] * W, b["y"] * horizon_y, b, sc)

    for st in shield_targets:
        draw_shield_target(surf, st["x"] * W, st["y"] * horizon_y + math.sin(t * 1.4 + st["p"]) * 8 * sc, sc, st.get("kind", "shield"))

    draw_boss(surf, W, horizon_y, ground_y, sc)
    draw_invasion(surf, W, horizon_y, ground_y, sc)
    draw_boss_projectiles(surf, sc)

    if cur_level == "winter":
        for sf in snowflakes:
            sx, sy, sr = sf["x"] * W, sf["y"] * H, sf["r"] * sc
            draw_oval(surf, sx - sr, sy - sr, sx + sr, sy + sr, fill="#FFFFFF")

    if lightning_timer > 0 and cur_level == "swamp":
        draw_rect(surf, 0, 0, W, H, fill="#DCEBF7")
    w_lim = len(weather_particles) if (event_timer > 0 and event_kind == "weather_surge") else 32
    for wp_p in weather_particles[:w_lim]:
        wx_p, wy_p = wp_p["x"] * W, wp_p["y"] * H
        wl = wp_p["l"] * sc
        if cur_level == "jungle":
            draw_line_seg(surf, wx_p, wy_p, wx_p - 4 * wl, wy_p + 12 * wl, max(1.0, 1.4 * sc), "#90E0EF")
        elif cur_level == "volcano":
            draw_oval(surf, wx_p - 2 * wl, wy_p - 2 * wl, wx_p + 2 * wl, wy_p + 2 * wl, fill="#FF9F1C")
        elif cur_level in ("savanna", "steppe", "desert"):
            draw_line_seg(surf, wx_p, wy_p, wx_p - 12 * wl, wy_p + 1.5 * wl, max(1.0, 1.3 * sc), "#E9C46A")
        elif cur_level == "moon":
            draw_oval(surf, wx_p - 1.5 * wl, wy_p - 1.5 * wl, wx_p + 1.5 * wl, wy_p + 1.5 * wl, fill="#90E0EF")
        elif cur_level == "swamp":
            draw_oval(surf, wx_p - 4 * wl, wy_p - 2 * wl, wx_p + 4 * wl, wy_p + 2 * wl, fill="#74C69D")
        elif cur_level == "mountains":
            draw_line_seg(surf, wx_p, wy_p, wx_p - 9 * wl, wy_p + 3 * wl, max(1.0, 1.2 * sc), "#DCEBF7")
        elif cur_level == "cyber":
            draw_line_seg(surf, wx_p, wy_p, wx_p, wy_p + 10 * wl, max(1.0, 1.5 * sc), "#00F5D4")
        elif cur_level == "reef":
            draw_oval(surf, wx_p - 2.5 * wl, wy_p - 2.5 * wl, wx_p + 2.5 * wl, wy_p + 2.5 * wl, outline="#CAF0F8", width=1.1)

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
        elif pr["kind"] == "tesla":
            r = 5.5 * sc
            draw_smooth_line(surf, [(pr["x"] - pr["vx"] * 0.65, pr["y"] - pr["vy"] * 0.65), (pr["x"], pr["y"])], max(2, 4 * sc), "#4CC9F0")
            draw_oval(surf, pr["x"] - r, pr["y"] - r, pr["x"] + r, pr["y"] + r, fill="#00F5D4", outline="#FFFFFF", width=1.5)
        elif pr["kind"] == "harpoon":
            x1, y1 = pr["x"] - ca * 22 * sc, pr["y"] - sa * 22 * sc
            x2, y2 = pr["x"] + ca * 12 * sc, pr["y"] + sa * 12 * sc
            tx, ty = pr["x"] + ca * 22 * sc, pr["y"] + sa * 22 * sc
            px, py = -sa * 5 * sc, ca * 5 * sc
            draw_line_seg(surf, x1 - ca * 14 * sc, y1 - sa * 14 * sc, x1, y1, max(1.2, 2 * sc), "#E9C46A")
            draw_smooth_line(surf, [(x1, y1), (x2, y2)], max(2, 3.5 * sc), "#495057")
            draw_poly(surf, [(x2 + px, y2 + py), (tx, ty), (x2 - px, y2 - py)], fill="#90E0EF", outline="#1D3557")
        else:
            r = 3.5 * sc
            tr_id = pr.get("trail", "default")
            tr_c = TRAIL_BY_ID.get(tr_id, {}).get("col", "#FFF3B0") if tr_id != "rainbow" else "#FFD166"
            draw_smooth_line(surf, [(pr["x"] - pr["vx"] * 0.5, pr["y"] - pr["vy"] * 0.5), (pr["x"], pr["y"])], max(2, 3 * sc), tr_c)
            draw_oval(surf, pr["x"] - r, pr["y"] - r, pr["x"] + r, pr["y"] + r, fill="#222222", outline=tr_c)

    for la in lightning_arcs:
        mx = (la["x1"] + la["x2"]) / 2 + random.uniform(-10, 10) * sc
        my = (la["y1"] + la["y2"]) / 2 + random.uniform(-10, 10) * sc
        draw_smooth_line(surf, [(la["x1"], la["y1"]), (mx, my), (la["x2"], la["y2"])], max(2, 3.5 * sc), "#00F5D4")
        draw_smooth_line(surf, [(la["x1"], la["y1"]), (mx, my), (la["x2"], la["y2"])], max(1, 1.5 * sc), "#FFFFFF")

    for f in feathers:
        r = 4 * sc
        draw_oval(surf, f["x"] - r, f["y"] - r * 0.6, f["x"] + r, f["y"] + r * 0.6, fill=f["color"])

    for ft in floating_texts:
        draw_text(surf, ft["x"], ft["y"], ft["text"], max(12, int(14 * sc)), ft["color"])

    draw_crosshair(surf, W, H, sc)
    _cam_dx, _cam_dy = 0.0, 0.0
    draw_hud(surf, W, H, sc)


_RU_KEY_MAP = {
    "ц": "w", "а": "f", "к": "r", "й": "q",
    "у": "e", "и": "b", "ь": "m", "з": "p",
    "ы": "s", "с": "c",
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
    274: "down",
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

    def on_touch_up(self, touch):
        btn = getattr(touch, "button", None)
        if btn in (None, "left"):
            handle_pointer_up(touch.x, self.height - touch.y)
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
        global last_tick, _running_app
        _running_app = self
        load_progress()
        _sync_loaded_profile_to_player()
        last_tick = time.monotonic()
        gw = GameWidget()
        Clock.schedule_interval(gw.update, 1.0 / 33.0)
        return gw

    def on_pause(self):
        save_progress()
        return True

    def on_resume(self):
        global last_tick
        last_tick = time.monotonic()

    def on_stop(self):
        save_progress()
        lan_stop()


def main():
    ElephantSavannaApp().run()


if __name__ == "__main__":
    main()
