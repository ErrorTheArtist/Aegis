SKILLS = {
    "infinity": {"title": "Infinity", "kanji": "\u7121\u9650", "note": "Nothing reaches you while your energy lasts", "cost": 10, "cool": 2,
                 "long": 0.7, "beats": {"open": 0.25}},
    "blue_step": {"title": "Blue Step", "kanji": "\u77ac\u79fb", "note": "Step through space to where you look", "cost": 12, "cool": 3,
                  "long": 0.55, "beats": {"leave": 0.15}},
    "lapse_blue": {"title": "Lapse: Blue", "kanji": "\u8853\u5f0f\u9806\u8ee2 \u84bc", "note": "A star that pulls everything in. Steer it with your eyes", "cost": 30, "cool": 10,
                   "long": 3.85, "beats": {"born": 0.3, "crush": 3.3}},
    "reversal_red": {"title": "Reversal: Red", "kanji": "\u8853\u5f0f\u53cd\u8ee2 \u8d6b", "note": "A bolt that throws everything away", "cost": 25, "cool": 6,
                     "long": 1.2, "beats": {"born": 0.15, "fire": 0.6}},
    "hollow_purple": {"title": "Hollow Purple", "kanji": "\u865a\u5f0f \u8308", "note": "Blue and Red become one, and what they touch is gone", "cost": 60, "cool": 30,
                      "long": 3.1, "beats": {"blue": 0.2, "red": 0.6, "join": 1.1, "one": 1.7, "fire": 2.2}},
    "unlimited_void": {"title": "Unlimited Void", "kanji": "\u7121\u91cf\u7a7a\u51e6", "note": "Your domain. Everyone inside knows everything and can do nothing", "cost": 80, "cool": 90,
                       "long": 2.0, "beats": {"sign": 0.3, "open": 1.0}},
}
DRAIN, STOP, STOP_MOST = 4, 2, 25
EYES = {"cost": 0.5, "pace": 1.25, "odds": 10}


def ticks(secs):
    return round(secs * 20)
