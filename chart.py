# SPDX-License-Identifier: AGPL-3.0-only
"""Harita motoru. Girdi: stdin'den JSON. Çıktı: stdout'a JSON.

Doğum bilgisi komut satırına yazılmaz; süreç listesinde görünmemesi için stdin kullanılır.
"""
import json
import sys
from datetime import date, datetime, timedelta, timezone

from kerykeion import AstrologicalSubjectFactory, ChartDataFactory, ChartDrawer, PlanetaryReturnFactory
from kerykeion.settings.config_constants import DEFAULT_ACTIVE_POINTS

SIGNS = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
HOUSES = ["First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth",
          "Ninth", "Tenth", "Eleventh", "Twelfth"]
PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus",
           "Neptune", "Pluto", "Chiron"]
ANGLES = ["Ascendant", "Medium_Coeli"]
DEFAULTS = {"houses": "P", "zodiac": "Tropical", "sidereal": "LAHIRI", "node": "True"}


def options(b):
    """Hesaplama ayarları: ev sistemi, zodyak ve Ay düğümü."""
    c = {**DEFAULTS, **(b.get("config") or {})}
    points = [p.replace("True_", c["node"] + "_") if "Lunar_Node" in p else p for p in DEFAULT_ACTIVE_POINTS]
    kw = {"houses_system_identifier": c["houses"], "zodiac_type": c["zodiac"],
          "active_points": points}
    if c["zodiac"] == "Sidereal":
        kw["sidereal_mode"] = c["sidereal"]
    return c, kw


def subject(b, hour, minute, is_dst=None):
    return AstrologicalSubjectFactory.from_birth_data(
        "", b["year"], b["month"], b["day"], hour, minute,
        city=b["name"], nation=b["country"],
        lng=b["lng"], lat=b["lat"], tz_str=b["tz"], online=False, is_dst=is_dst, **options(b)[1])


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
    return {"name": name, "sign": p.sign_num, "pos": round(p.position, 6),
            "house": house, "retro": bool(p.retrograde)}


def cusps(s):
    out = []
    for h in HOUSES:
        c = getattr(s, h.lower() + "_house")
        out.append({"sign": c.sign_num, "pos": round(c.position, 6)})
    return out


def house_of(lon, table):
    """Bir konumun, başka bir haritanın kaçıncı evine düştüğü."""
    starts = [c["sign"] * 30 + c["pos"] for c in table]
    for i, a in enumerate(starts):
        if (lon - a) % 360 < (starts[(i + 1) % 12] - a) % 360:
            return i + 1
    return None


def aspects(data, keep):
    return [{"a": x.p1_name, "b": x.p2_name, "type": x.aspect, "orb": round(abs(x.orbit), 2)}
            for x in data.aspects if x.p1_name in keep and x.p2_name in keep]


def solar(b, s, names):
    """Güneş'in doğum anındaki derecesine döndüğü anın haritası; verilen yıl ve yer için."""
    r = b["return"]
    day = min(b["day"], 28) if b["month"] == 2 else b["day"]
    start = date(r["year"], b["month"], day) - timedelta(days=3)
    f = PlanetaryReturnFactory(s, city=r["name"], nation=r["country"], lng=r["lng"], lat=r["lat"],
                               tz_str=r["tz"], online=False)
    t = f.next_return_from_date(start.year, start.month, start.day, return_type="Solar")
    single = ChartDataFactory.create_single_wheel_return_chart_data(t)
    table = cusps(s)
    points = [point(t, n) for n in names]
    for p in points:
        p["natal_house"] = house_of(p["sign"] * 30 + p["pos"], table)
    return {"known": True, "points": points, "houses": cusps(t), "aspects": aspects(single, set(names)),
            "local": t.iso_formatted_local_datetime, "utc": t.iso_formatted_utc_datetime,
            "svg": draw(single), "wheel": draw(single, wheel=True),
            "both": draw(ChartDataFactory.create_return_chart_data(s, t))}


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
            lng=b["lng"], lat=b["lat"], tz_str="UTC", online=False, **options(b)[1])
        return {"svg": draw(ChartDataFactory.create_transit_chart_data(s, t))}

    config = options(b)[0]
    names = PLANETS[:10] + [f"{config['node']}_North_Lunar_Node", "Chiron"] + (ANGLES if known else [])
    if mode == "solar":
        if not known:
            return {"error": "time"}
        return {**solar(b, s, names), "config": config}
    out = {"known": known, "ambiguous": ambiguous, "config": config,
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
        out["aspects"] = aspects(data, set(names))
        if known:
            e = data.element_distribution
            out["elements"] = {"fire": e.fire_percentage, "earth": e.earth_percentage,
                               "air": e.air_percentage, "water": e.water_percentage}
            out["houses"] = cusps(s)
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
