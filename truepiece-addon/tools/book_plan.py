import skill_plan as S

T = 3
CANVAS = (400, 240)
BOOK = (12, 9, 376, 222)
LEFT = (22, 18, 177, 204)
RIGHT = (201, 18, 177, 204)
SPINE = 200

PLATE = (33, 26, 152, 100)
FRAME = (27, 20, 164, 112)
PLATE_T = 2.5
NAMED_AT = (39, 104, 140, 12)
FACT = (79, 21)
FACT_AT = ((29, 134), (110, 134), (29, 156), (110, 156))
VALUE_AT = (20, 10, 57, 10)
BAR = (29, 179, 160, 11)
BACK = (28, 193, 60, 22)
ACT = (91, 193, 98, 22)
AREA = (210, 24, 164, 192)
ROW = (154, 26)
PITCH = 28
NOTE_AT = (8, 15, 104, 9)
ICON_AT = (5, 3, 20, 20)
PLAIN_AT = (30, 4, 118, 19)
TEXT_W = 150
CLOSE = (370, 5, 23, 23)

POSTER = (29, 22, 160, 196)
WINDOW = (43, 51, 132, 86)
WHO = (37, 141, 144, 12)
ABOUT = (37, 154, 144, 48)
HEADING = (208, 21, 166, 25)
TILE = (80, 28)
TILE_X = (209, 293)
TILE_Y = 48
TILE_PITCH = 30
TILE_NOTE = (6, 17, 60, 8)
WIDE = (164, 20)

BOARD = (250, 226)
FORM = (14, 30, 222, 184)

FLAG = "§"
MAGIC = "tpb"
COVER = "1"
SPREAD = "2"
BOARDS = "9"
HIDE = {"facts": "a", "act": "c", "bar": "d", "name": "e", "admin": "f", "ahead": "g", "behind": "h"}
NAME = 48
SLOTS = {"plate": 0, "back": 1, "facts": 2, "act": 6, "bar": 7}
FACTS = 4
BAR_STEPS = 20

FOLDER = "textures/ui/truepiece/book"
FIXED = "book/fix/"
DRAWN = "book/row/"

TILES = ("fruit", "skills", "swords", "ships", "stats", "dex", "records", "players", "guide", "settings", "admin")
TILE_NAMES = {"fruit": "Devil Fruit", "skills": "Skill Book", "swords": "Swords", "ships": "Ships", "stats": "My Stats", "dex": "Encyclopedia", "records": "Records",
              "players": "Crew", "guide": "Guide", "settings": "Settings", "admin": "Admin Panel"}
CAPTIONS = {"energy": "Energy", "recharge": "Recharge", "mastery": "Mastery", "level": "Level", "health": "HP", "power": "Power", "damage": "Damage", "grade": "Grade", "form": "Form",
            "clock": "Lasts", "seats": "Seats", "speed": "Speed", "fruit": "Devil Fruit", "skills": "Skills", "foes": "Defeated", "regen": "Recovery", "state": "Right now",
            "deaths": "Deaths", "played": "Played", "best": "Best mastery", "users": "Users", "online": "Online", "found": "Found", "carried": "Carried", "sea": "At sea"}
ICONS = {"state": "skills", "foes": "damage", "deaths": "foes", "played": "clock", "best": "mastery", "users": "fruit", "online": "seats", "found": "fruit", "carried": "damage", "sea": "place"}
ACTS = {"pick": "Pick this skill", "picked": "Picked", "transform": "Transform", "leave": "Leave the form", "power": "Get my power back", "take": "Take one", "pack": "Pack it up", "bars": "Show the bars",
        "nobars": "Hide the bars", "manage": "Manage this player"}
STATES = {"locked": "Unlocks", "wait": "Recharging", "active": "Active"}

PAGES = {
    "fruit": ("Devil Fruits", "One fruit, one power"),
    "skills": ("Skill Book", "Every skill of your fruit"),
    "swords": ("Swords", "Graded blades"),
    "ships": ("Ships", "A crew of five"),
    "stats": ("Level and Stats", "HP, energy and power"),
    "dex": ("Encyclopedia", "Every fruit you have found"),
    "records": ("Records", "Your journey so far"),
    "players": ("The Crew", "Everyone in the world"),
    "guide": ("The Guide", "How everything works"),
    "settings": ("Settings", "Your own options"),
    "admin": ("Admin Panel", "Run this world"),
    "panel": ("", ""),
    "card": ("", ""),
}
TOPICS = {
    "start": ("Getting Started", "Your first day at sea"),
    "menu": ("The Skill Menu", "Pick it, then use it"),
    "mastery": ("Mastery", "Grow with every fight"),
    "forms": ("Transformations", "Become something else"),
    "kizaru": ("Admiral Kizaru", "The light itself"),
    "kaido": ("Kaido", "King of the Beasts"),
    "sea": ("The Sea", "It hates fruit users"),
    "pvp": ("Fighting Players", "Skills against skills"),
    "commands": ("Commands", "For quick hands"),
}
THEME = {"fruit": "rose", "skills": "storm", "swords": "blade", "ships": "azure", "stats": "flame", "dex": "gold", "records": "sun", "players": "azure", "guide": "earth", "settings": "earth",
         "admin": "haki", "panel": "haki", "card": "earth", "start": "gold", "menu": "storm", "mastery": "gold", "forms": "rose", "kizaru": "light", "kaido": "azure", "sea": "azure", "pvp": "flame",
         "commands": "quake"}


def mark(*chars):
    return "".join(FLAG + c for c in "".join(chars))


def hide(part):
    return mark("q", HIDE[part])


def ours(layout):
    return mark(MAGIC, layout)


def tile_at(i):
    if TILES[i] == "admin":
        return (TILE_X[0], TILE_Y + TILE_PITCH * 5, *WIDE)
    return (TILE_X[i % 2], TILE_Y + TILE_PITCH * (i // 2), *TILE)


SKILLS = S.ORDER
