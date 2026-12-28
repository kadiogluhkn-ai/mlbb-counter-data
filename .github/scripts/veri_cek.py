# Resmi veri adresinden oranlari ve counter/uyum listelerini ceker -> guncel.json
# Sorun olursa hicbir sey yazmaz; sitede son degerler kalir.
import json, re, sys, time, datetime, urllib.request

YOL = "https://api.gms.moontontech.com/api/gms/source/2669606/2756569"   # son 7 gun
BASLIK = {"content-type": "application/json", "x-appid": "2669606", "x-actid": "2669607",
          "x-lang": "en", "user-agent": "mlbb-counter-data"}
ALAN = ["main_hero", "main_hero_appearance_rate", "main_hero_ban_rate", "main_hero_win_rate", "main_heroid"] + [
    f"data.{l}.{a}" for l in ("sub_hero", "sub_hero_last") for a in ("hero", "heroid", "increase_win_rate", "hero_win_rate")]
nk = lambda x: re.sub("[^a-z]", "", str(x).lower())

def cek(tur):   # "0" rakip, "1" takim
    govde = {"pageSize": 200, "pageIndex": 1, "fields": ALAN,
             "filters": [{"field": "bigrank", "operator": "eq", "value": "101"},   # tum kademeler
                         {"field": "match_type", "operator": "eq", "value": tur}],
             "sorts": [{"data": {"field": "main_hero_win_rate", "order": "desc"}, "type": "sequence"}]}
    for deneme in range(3):
        try:
            istek = urllib.request.Request(YOL, data=json.dumps(govde).encode(), headers=dict(BASLIK))
            with urllib.request.urlopen(istek, timeout=60) as r:
                c = json.load(r)
            kayit = (c.get("data") or {}).get("records") or []
            if c.get("code") == 0 and kayit:
                return [k["data"] for k in kayit]
            print("cevap", c.get("code"), c.get("message"))
        except Exception as e:
            print("deneme", deneme + 1, "olmadi:", e)
        time.sleep(20)
    sys.exit("veri gelmedi")

html = open("skills.html", encoding="utf-8").read()
V = json.loads(re.search(r'id="veri"[^>]*>(.*?)</script>', html, re.S).group(1))
SITE = {nk(n): n for n in V["kahramanlar"]}   # sitedeki yazilis

rakip, takim = cek("0"), cek("1")
adlar = {d["main_heroid"]: d["main_hero"]["data"]["name"] for d in rakip}
ad = lambda i: SITE.get(nk(adlar.get(i, "")))
def liste(x):
    return [{"h": ad(h["heroid"]), "ad": "", "puan": f"{float(h.get('increase_win_rate') or 0) * 100:.2f}"}
            for h in (x or []) if ad(h.get("heroid"))]
yuzde = lambda d, a: f"{float(d.get(a) or 0) * 100:.2f}%"

# Listelerin ustundeki karsilastirma kutusu: {ben: kahramanin orani, h: listenin ilki, o: onun orani}
ORANLAR = {ad(d["main_heroid"]): yuzde(d, "main_hero_win_rate") for d in rakip}
def kutu(d, x):
    for h in x or []:
        n = ad(h.get("heroid"))
        if n:
            o = f"{float(h['hero_win_rate']) * 100:.2f}%" if h.get("hero_win_rate") else ORANLAR.get(n)
            return {"ben": yuzde(d, "main_hero_win_rate"), "o": o, "h": n} if o else None
    return None

H = {}
for d in rakip:
    n = ad(d["main_heroid"])
    if n:
        H[n] = {"kazanma": yuzde(d, "main_hero_win_rate"), "secim": yuzde(d, "main_hero_appearance_rate"),
                "ban": yuzde(d, "main_hero_ban_rate"),
                "enCokZorlayan": liste(d.get("sub_hero")), "enZorlayan": liste(d.get("sub_hero_last")),
                "ban1": kutu(d, d.get("sub_hero")), "banZ": kutu(d, d.get("sub_hero_last"))}
for d in takim:
    n = ad(d["main_heroid"])
    if n in H:
        H[n].update(enIyiTakim=liste(d.get("sub_hero")), uyumsuz=liste(d.get("sub_hero_last")),
                    ban2=kutu(d, d.get("sub_hero")), banU=kutu(d, d.get("sub_hero_last")))

tam = [n for n, v in H.items() if 20 < float(v["kazanma"][:-1]) < 80 and
       all(v.get(a) for a in ("enCokZorlayan", "enZorlayan", "enIyiTakim", "uyumsuz"))]
if len(tam) < 125:
    sys.exit(f"veri eksik gorunuyor ({len(tam)} kahraman), dosya degistirilmedi")
H = {n: H[n] for n in sorted(tam)}

try:
    eski = json.load(open("guncel.json", encoding="utf-8")).get("h")
except Exception:
    eski = None
if eski == H:
    print("degisiklik yok")
else:
    json.dump({"tarih": datetime.date.today().isoformat(), "gun": 7, "kademe": "tum", "h": H},
              open("guncel.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("guncel.json yazildi:", len(H), "kahraman")
