# Gunluk yama kontrolu (kaynak: mlbbhub) -> yama.json
# Sayfa okunamazsa dosyaya dokunmaz; eski bilgi ve eski kontrol tarihi kalir.
import datetime, json, re, urllib.request

def surum(v):   # "2.2.38a" -> karsilastirilabilir
    m = re.fullmatch(r"([\d.]+)([a-z]?)", v or "")
    return ([int(x) for x in m.group(1).strip(".").split(".")], m.group(2)) if m else ([0], "")

def coz(html):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", html))
    m = re.search(r"In Patch ([\d.]+[a-z]?),", t)
    if not m:
        return None
    def liste(kelime):
        x = re.search(r"hero(?:es)? (?:was|were) " + kelime + r" \(([^)]+)\)", t[m.start():])
        return [a.strip() for a in re.split(r",| and ", x.group(1)) if a.strip()] if x else []
    return {"yama": m.group(1), "guclenen": liste("buffed"), "zayiflayan": liste("nerfed")}

def main():
    try:
        istek = urllib.request.Request("https://mlbbhub.com/patch-notes", headers={"user-agent": "Mozilla/5.0"})
        with urllib.request.urlopen(istek, timeout=60) as r:
            yeni = coz(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return print("yama okunamadi:", e)
    if not yeni:
        return print("yama okunamadi: sayfa degismis olabilir")
    try:
        eski = json.load(open("yama.json", encoding="utf-8"))
    except Exception:
        eski = {}
    if surum(yeni["yama"]) < surum(eski.get("yama")):
        return print("daha eski surum geldi, atlandi:", yeni["yama"])
    yeni["kontrol"] = datetime.date.today().isoformat()
    json.dump(yeni, open("yama.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("yama.json:", yeni)

if __name__ == "__main__":
    main()
