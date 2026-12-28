W, H = 372, 222
S = 4
FLAG = "\u00a7"
MAGIC = "ce"

BOOK = (0, 4, 350, 214)
LEFT = (10, 12, 163, 194)
RIGHT = (177, 12, 163, 194)
SPINE = 175
HEAD = (182, 14, 154, 31)
AREA = (182, 48, 156, 154)
PLATE = (17, 21, 150, 101)
FRAME = (11, 15, 162, 113)
WHEEL = (32, 15, 120, 120)
TITLE = (28, 133, 128, 50)
PORTRAIT = (46, 14, 92, 113)
STAMP = (40, 24, 104, 104)
FACTS = (18, 130, 148, 58)
BACK = (15, 188, 46, 14)
CLOSE = (350, 0, 21, 21)
TABS = (339, 31, 29, 161)
TAB = (29, 22)
CARD = (150, 28)
HERO = (150, 56)
TILE = (74, 30)
SEAL = (36, 47)
STRIP = (256, 172, 16)
DIAL = (256, 256, 16)

LAYOUTS = {"cover": "1", "print": "2", "still": "3", "portrait": "4", "stamp": "5"}
ZONES = {"tab": "1", "here": "2", "back": "3", "hero": "4", "tile1": "5", "tile2": "6", "tile3": "7", "card": "8", "act": "9",
         "seal1": "b", "seal2": "c", "seal3": "d", "fact": "e", "row": "f"}
NAMED, VALUE = 42, 24

HEADS = {
    "contents": ("\u76ee\u6b21", "Contents"),
    "mahoraga": ("\u9b54\u865a\u7f85", "Mahoraga"),
    "extermination": ("\u9000\u9b54\u306e\u5263", "Sword of|Extermination"),
    "severance": ("\u4e16\u754c\u65ad\u3061", "World-Severing|Slash"),
    "whirl": ("\u65cb\u5203", "Revolving Blade"),
    "descent": ("\u5929\u589c", "Heaven's Fall"),
    "uproot": ("\u629c\u5c71", "Uproot"),
    "judgement": ("\u6cd5\u8f2a\u306e\u88c1\u304d", "Judgement|of the Wheel"),
    "adapt": ("\u9069\u5fdc", "Adaptation"),
    "record": ("\u6226\u7e3e", "My Record"),
    "seals": ("\u5370", "Seals"),
    "sorcerers": ("\u8853\u5e2b", "Sorcerers"),
    "guide": ("\u5fc3\u5f97", "Guide"),
    "settings": ("\u8a2d\u5b9a", "Settings"),
    "operator": ("\u7ba1\u7406", "Operator"),
    "credits": ("\u8457\u8005", "Credits"),
    "path": ("\u9053", "Your Path"),
    "gojo": ("\u4e94\u6761\u5bb6", "Gojo Clan"),
    "limitless": ("\u7121\u4e0b\u9650", "Limitless"),
    "infinity": ("\u7121\u9650", "Infinity"),
    "blue_step": ("\u77ac\u79fb", "Blue Step"),
    "lapse_blue": ("\u84bc", "Cursed Technique|Lapse: Blue"),
    "reversal_red": ("\u8d6b", "Cursed Technique|Reversal: Red"),
    "hollow_purple": ("\u8308", "Hollow Technique:|Purple"),
    "unlimited_void": ("\u7121\u91cf\u7a7a\u51e6", "Domain Expansion:|Unlimited Void"),
    "six_eyes": ("\u516d\u773c", "The Six Eyes"),
}
PLATES = ["mahoraga", "extermination", "severance", "whirl", "descent", "uproot", "judgement", "adapt",
          "infinity", "blue_step", "lapse_blue", "reversal_red", "hollow_purple", "unlimited_void"]
STILLS = ["seals", "sorcerers", "guide", "settings", "operator", "sorcerer", "curse", "gojo"]
SEALS = {
    "meeting": ("\u9047", "First Meeting"),
    "blood": ("\u50b7", "First Blood"),
    "turn": ("\u8f2a", "The Wheel Turns"),
    "relearn": ("\u7834", "Breaker"),
    "sever": ("\u65ad", "Unsevered"),
    "sky": ("\u5929", "Clear Sky"),
    "verdict": ("\u88c1", "Verdict"),
    "witness": ("\u516d", "Six Witnessed"),
    "victory": ("\u52dd", "Subjugation"),
    "alone": ("\u72ec", "Alone"),
    "swift": ("\u901f", "Swift Blade"),
    "power": ("\u529b", "Ten Thousand"),
}
CHAPTERS = ["mahoraga", "record", "seals", "sorcerers", "guide", "settings", "operator"]
CLAN = "\u4e94\u6761\u5bb6\u7121\u4e0b\u9650\u546a\u8853\u84bc\u8d6b\u8308\u77ac\u9593\u79fb\u52d5\u91cf\u7a7a\u51e6\u9818\u57df\u5c55\u958b\u9806\u8ee2\u53cd\u865a\u5f0f\u516d\u773c\u6c0f\u65cf\u8840\u7b4b\u751f\u7985\u9662\u52a0\u8302\u5341\u7a2e\u5f71\u6cd5\u6295\u5c04\u8d64\u64cd\u7e26"
EXTRA = "\u5c90\u8def\u9053\u8a93\u7d04\u970a\u5e2b\u9078\u546a\u8853\u9332\u7ae0\u9801\u6249\u8868\u7d19\u8fd4\u9589\u53f0\u5f71\u6211\u6bba\u5f0f\u5370\u8f2a\u76ee\u5c01"


def codes(names):
    return {n: f"{i + 1:02x}" for i, n in enumerate(names)}


HEAD_CODE = codes(HEADS)
PLATE_CODE = codes(PLATES)
STILL_CODE = codes(STILLS)
SEAL_CODE = codes(SEALS)


def letters():
    out = set(EXTRA) | set(CLAN) | {chr(c) for c in range(32, 127)}
    for a, b in (*HEADS.values(), *SEALS.values()):
        out |= set(a) | set(b)
    return "".join(sorted(out))
