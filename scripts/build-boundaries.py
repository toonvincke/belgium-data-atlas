"""Rebuild the municipality boundary files used by the map.

Input:  the 2025 export of Opendatasoft's "georef-belgium-municipality" dataset (GeoJSON):
        https://public.opendatasoft.com/explore/dataset/georef-belgium-municipality/
Output: public/data/municipalities.geojson   simplified shapes, one feature per NIS code
        src/data/generated/municipalities.json   names, province, region and centre point

Usage:  python3 scripts/build-boundaries.py <downloaded.geojson>   (needs `bunx mapshaper`)
"""
import json, subprocess, sys, tempfile, os

PROVINCES = {"10000": "Antwerp", "20001": "Flemish Brabant", "20002": "Walloon Brabant", "30000": "West Flanders",
             "40000": "East Flanders", "50000": "Hainaut", "60000": "Liège", "70000": "Limburg",
             "80000": "Luxembourg", "90000": "Namur"}
REGIONS = {"02000": "Flanders", "03000": "Wallonia", "04000": "Brussels"}

data = json.load(open(sys.argv[1]))
meta = []
for f in data["features"]:
    p = f["properties"]
    lang = (p.get("mun_off_language") or ["FR"])[0]
    name = lambda k: (p.get("mun_name_" + k) or [""])[0]
    if lang == "NL-FR":  # bilingual Brussels municipalities
        label = name("nl") if name("nl") == name("fr") else f"{name('nl')} / {name('fr')}"
    else:
        label = name(lang.split("-")[0].lower())
    nis = p["mun_code"][0]
    meta.append({"id": nis, "name": label,
                 "province": PROVINCES.get((p.get("prov_code") or [None])[0], "Brussels-Capital Region"),
                 "region": REGIONS[p["reg_code"][0]],
                 "lon": round(p["geo_point_2d"]["lon"], 4), "lat": round(p["geo_point_2d"]["lat"], 4)})
    f["properties"] = {"id": nis}
meta.sort(key=lambda m: m["id"])

with tempfile.TemporaryDirectory() as tmp:
    slim = os.path.join(tmp, "slim.geojson")
    json.dump(data, open(slim, "w"))
    subprocess.run(["bunx", "mapshaper", slim, "-simplify", "5%", "keep-shapes", "-clean",
                    "-o", "precision=0.0001", "public/data/municipalities.geojson"], check=True)
json.dump(meta, open("src/data/generated/municipalities.json", "w"), ensure_ascii=False, indent=0)
print(len(meta), "municipalities")
