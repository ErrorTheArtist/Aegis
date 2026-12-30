T = 4
W = 114
ROW_X = 10
ROW_W = W - ROW_X
SIGN_H = 28
BAR_Y = 29
BAR_H = 11
ROW_Y = 43
PITCH = 14
ROW_H = 13
PICK_H = 19
PICK_UP = (PICK_H - ROW_H) // 2
GLOW = 4
SPACES = (8, 4, 2, 1)
BITS = (64, 32, 16, 8, 4, 2, 1)
SLOTS = 9
H = ROW_Y + PITCH * (SLOTS + 1) + 8
XP_BOX = (ROW_X + 3, BAR_Y + 3, ROW_W - 6, BAR_H - 6)
XP_STEPS = XP_BOX[2]

MENU = {
    "seiryu:": dict(title="Uo Uo no Mi", sub="Model: Seiryu", theme="azure", skills={
        "seiryu_bolo": 1, "seiryu_kaifu": 1, "seiryu_clouds": 10, "seiryu_thunder": 20, "seiryu_tatsumaki": 30, "seiryu_hybrid": 40, "seiryu_dragon": 60}),
    "seiryu:hybrid": dict(title="Hybrid Form", sub="Uo Uo no Mi", theme="azure", skills={
        "hybrid_ragnaraku": 40, "hybrid_kamaitachi": 45, "hybrid_tail": 50, "seiryu_hybrid": 40}),
    "seiryu:dragon": dict(title="Dragon Form", sub="Uo Uo no Mi", theme="storm", skills={
        "dragon_bolo": 60, "dragon_rajin": 70, "dragon_twister": 80, "seiryu_dragon": 60}),
    "hito:": dict(title="Hito Hito no Mi", sub="Model: Human", theme="rose", skills={
        "hito_cross": 1, "hito_guard": 1, "hito_jump": 10, "hito_horn": 20, "hito_scope": 30, "hito_heavy": 40, "hito_rumble": 50, "hito_walk": 60, "hito_monster": 85}),
    "hito:heavy": dict(title="Heavy Point", sub="Hito Hito no Mi", theme="rose", skills={
        "heavy_gong": 40, "heavy_roseo": 45, "heavy_palme": 50, "hito_heavy": 40}),
    "hito:walk": dict(title="Walk Point", sub="Hito Hito no Mi", theme="earth", skills={
        "walk_stampede": 60, "walk_quake": 70, "walk_toss": 80, "hito_walk": 60}),
    "hito:monster": dict(title="Monster Point", sub="Hito Hito no Mi", theme="flame", skills={
        "monster_smash": 85, "monster_roar": 90, "monster_rampage": 95, "hito_monster": 85}),
    "nika:": dict(title="Hito Hito no Mi", sub="Model: Nika", theme="rubber", skills={
        "nika_pistol": 1, "nika_gatling": 1, "nika_rocket": 10, "nika_bazooka": 20, "nika_gear2": 30, "nika_elephant": 40, "nika_gear4": 50, "nika_gear5": 75}),
    "nika:bound": dict(title="Boundman", sub="Gear Fourth", theme="haki", skills={
        "bound_kong": 50, "bound_culverin": 55, "bound_leo": 60, "nika_gear4": 50}),
    "nika:sun": dict(title="Gear Fifth", sub="The Sun God", theme="sun", skills={
        "nika_bajrang": 75, "nika_thunder": 80, "nika_toon": 85, "nika_gear5": 75}),
    "daibutsu:": dict(title="Hito Hito no Mi", sub="Model: Daibutsu", theme="gold", skills={
        "dai_palm": 1, "dai_clap": 1, "dai_drop": 10, "dai_wave": 20, "dai_lotus": 30, "dai_golden": 40, "dai_great": 70}),
    "daibutsu:golden": dict(title="Golden Buddha", sub="Hito Hito no Mi", theme="gold", skills={
        "golden_palm": 40, "golden_barrage": 45, "golden_roar": 50, "dai_golden": 40}),
    "daibutsu:great": dict(title="Great Buddha", sub="Hito Hito no Mi", theme="gold", skills={
        "great_palm": 70, "great_clap": 75, "great_press": 80, "dai_great": 70}),
    "pika:": dict(title="Pika Pika no Mi", sub="Logia", theme="light", skills={
        "pika_beam": 1, "pika_kick": 1, "pika_mirror": 5, "pika_jewels": 10, "pika_flash": 20, "pika_light": 50}),
    "pika:light": dict(title="Pure Light", sub="Pika Pika no Mi", theme="light", skills={
        "light_sword": 50, "light_flight": 55, "light_sun": 60, "pika_light": 50}),
    "wado_ichimonji:": dict(title="Wado Ichimonji", sub="Ō Wazamono · Great Grade", theme="blade", skills={
        "wado_lion": 0, "wado_phoenix": 0, "wado_blaze": 0}),
    "gryphon:": dict(title="Gryphon", sub="Saijō Ō Wazamono", theme="haki", skills={
        "gryphon_kamusari": 0, "gryphon_haoshoku": 0, "gryphon_heaven": 0}),
    "gura:": dict(title="Gura Gura no Mi", sub="Paramecia", theme="quake", skills={
        "gura_punch": 1, "gura_crack": 1, "gura_stomp": 10, "gura_kabuto": 20, "gura_shima": 35, "gura_kaishin": 50, "gura_world": 75}),
}

ORDER = list(dict.fromkeys(s for m in MENU.values() for s in m["skills"]))
LEVEL = {s: lv for m in MENU.values() for s, lv in m["skills"].items()}


def letters(i):
    return chr(97 + i // 26) + chr(97 + i % 26)


def spaces(n):
    return "".join("y" if n & b else "n" for b in SPACES)


def list_name(key):
    return key.replace(":", "_").strip("_")


HEADS = {k: letters(i) for i, k in enumerate(MENU)}
PICKS = {s: letters(i) for i, s in enumerate(ORDER)}
THEMES = ("azure", "storm", "flame", "rose", "earth", "rubber", "haki", "sun", "gold", "light", "blade", "quake")
TINT = {t: chr(97 + i) for i, t in enumerate(THEMES)}
HINTS = {"t": ("Crouch", "next", "Hold screen", "use"), "k": ("Shift", "next", "Right-click", "use"), "g": ("Crouch", "next", "Left trigger", "use")}
STATES = {"ready": "r", "locked": "l", "wait": "c", "active": "a"}
MARKS = ("locked", "wait", "active")
OFF = "o"
SPOT = (22, 3)
DOCK = 38
SECS = (ROW_W - 24, 2, 21, 9)
PICK_SECS = (W - 26, 2, 21, 9)
COST = (W - 45, 10, 40, 8)
MASTERY = (ROW_X + 5, BAR_Y + 2, 46, 8)
AMOUNT = (ROW_X + ROW_W - 65, BAR_Y + 2, 60, 8)

FIELDS = [("mh", 2), ("mp", 2), ("mr", len(SPACES)), ("mn", len(SPACES)), ("md", 1), ("mi", 1), ("mt", 1), ("ms", 1), ("mw", 4), ("me", 1), ("mc", 7), ("mm", 10), ("mq", 12), ("mb", len(BITS) + 1)]
for _k in range(SLOTS):
    FIELDS += [(f"t{_k}", 1), (f"c{_k}", 4)]
