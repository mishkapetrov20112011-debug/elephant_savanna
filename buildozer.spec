[app]

title = Elephant Savanna 2D
package.name = elephantsavanna
package.domain = org.savanna

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf

version = 1.0

icon.filename = %(source.dir)s/icon.png

requirements = python3,kivy

orientation = landscape
fullscreen = 1

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a

p4a.bootstrap = sdl2
p4a.branch = release-2024.01.21

[buildozer]

log_level = 2
warn_on_root = 1
