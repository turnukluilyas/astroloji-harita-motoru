# SPDX-License-Identifier: AGPL-3.0-only
"""Harita motoru. Girdi: stdin'den JSON. Çıktı: stdout'a JSON.

Doğum bilgisi komut satırına yazılmaz; süreç listesinde görünmemesi için stdin kullanılır.
"""
import json
import sys
from datetime import datetime, timezone

from kerykeion import AstrologicalSubjectFactory, ChartDataFactory, ChartDrawer

SIGNS = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
HOUSES = ["First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth",
          "Ninth", "Tenth", "Eleventh", "Twelfth"]
PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus",
           "Neptune", "Pluto", "True_North_Lunar_Node", "Chiron"]
ANGLES = ["Ascendant", "Medium_Coeli"]


def subject(b, hour, minute, is_dst=None):
    return AstrologicalSubjectFactory.from_birth_data(
        "", b["year"], b["month"], b["day"], hour, minute,
        city=b["name"], nation=b["country"],
        lng=b["lng"], lat=b["lat"], tz_str=b["tz"], online=False, is_dst=is_dst)


def cast(b):
    """Haritayı ve saat iki kez yaşandıysa True döndürür."""
    try:
        return subject(b, b["hour"], b["minute"]), False
    except Exception as exc:
        if "Ambiguous time" not in str(exc):
            raise
        return subject(b, b["hour"], b["minute"], is_dst=b.get("is_dst", True)), True


def point(s, name, houses=True):
    p = getattr(s, name.lower())
    house = None
    if houses and p.house:
        house = HOUSES.index(p.house.replace("_House", "")) + 1
    return {"name": name, "sign": p.sign_num, "pos": round(p.position, 4),
            "house": house, "retro": bool(p.retrograde)}


def draw(data, wheel=False):
    d = ChartDrawer(data, theme="dark", chart_language="TR", transparent_background=True, custom_title=" ")
    make = d.generate_wheel_only_svg_string if wheel else d.generate_svg_string
    return make(minify=True, remove_css_variables=True)


def main():
    b = json.load(sys.stdin)
    mode = b.get("mode", "natal")
    known = b.get("hour") is not None
    if not known:
        b["hour"], b["minute"] = 12, 0
    s, ambiguous = cast(b)

    if mode == "transit":
        now = datetime.now(timezone.utc)
        t = AstrologicalSubjectFactory.from_birth_data(
            "", now.year, now.month, now.day, now.hour, now.minute,
            city=b["name"], nation=b["country"],
            lng=b["lng"], lat=b["lat"], tz_str="UTC", online=False)
        return {"svg": draw(ChartDataFactory.create_transit_chart_data(s, t))}

    names = PLANETS + (ANGLES if known else [])
    out = {"known": known, "ambiguous": ambiguous,
           "points": [point(s, n, known) for n in names]}
    if not known:
        # Saat bilinmiyorsa Ay gün içinde burç değiştirmiş olabilir: iki ucu da ver.
        moons = []
        for h, m in ((0, 1), (23, 59)):
            try:
                moons.append(subject(b, h, m).moon.sign_num)
            except Exception:
                pass
        out["moon_options"] = sorted(set(moons)) or [s.moon.sign_num]
    if mode == "natal":
        data = ChartDataFactory.create_natal_chart_data(s)
        keep = set(names)
        out["aspects"] = [{"a": x.p1_name, "b": x.p2_name, "type": x.aspect, "orb": round(abs(x.orbit), 2)}
                          for x in data.aspects if x.p1_name in keep and x.p2_name in keep]
        if known:
            e = data.element_distribution
            out["elements"] = {"fire": e.fire_percentage, "earth": e.earth_percentage,
                               "air": e.air_percentage, "water": e.water_percentage}
            out["svg"] = draw(data)
            out["wheel"] = draw(data, wheel=True)
    return out


if __name__ == "__main__":
    try:
        result = main()
    except Exception as exc:
        code = "nonexistent" if "Non-existent time" in str(exc) else "failed"
        result = {"error": code}
        if code == "failed":
            print(type(exc).__name__, file=sys.stderr)
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))
