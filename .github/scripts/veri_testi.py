# Sadece deneme: resmi sitenin veri adresinden oran geliyor mu? Hiçbir dosyayı değiştirmez.
import json, os, sys, urllib.request, urllib.error

YOL = "https://api.gms.moontontech.com/api/gms/source/2669606/2756569"   # son 7 gün
govde = {
    "pageSize": 200, "pageIndex": 1,
    "filters": [{"field": "bigrank", "operator": "eq", "value": "101"},      # tüm kademeler
                {"field": "match_type", "operator": "eq", "value": "0"}],
    "sorts": [{"data": {"field": "main_hero_win_rate", "order": "desc"}, "type": "sequence"}],
    "fields": ["main_hero", "main_hero_appearance_rate", "main_hero_ban_rate",
               "main_hero_win_rate", "main_heroid"],
}
istek = urllib.request.Request(YOL, data=json.dumps(govde).encode(), headers={
    "content-type": "application/json", "x-appid": "2669606", "x-actid": "2669607",
    "x-lang": "en", "user-agent": "mlbb-counter-data-test"})

def yaz(s):
    print(s)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(s + "\n")

try:
    with urllib.request.urlopen(istek, timeout=30) as r:
        cevap = json.load(r)
except urllib.error.HTTPError as e:
    yaz(f"SONUC: GELMEDI (HTTP {e.code})"); sys.exit(1)
except Exception as e:
    yaz(f"SONUC: GELMEDI ({type(e).__name__}: {e})"); sys.exit(1)

kayit = (cevap.get("data") or {}).get("records") or []
if cevap.get("code") != 0 or not kayit:
    yaz(f"SONUC: GELMEDI (code={cevap.get('code')} message={cevap.get('message')})"); sys.exit(1)

yaz(f"SONUC: GELDI - {len(kayit)} kahraman")
yaz("")
yaz("| Kahraman | Win % | Ban % | Secim % |")
yaz("|---|---|---|---|")
for k in kayit:
    d = k.get("data", {})
    ad = ((d.get("main_hero") or {}).get("data") or {}).get("name")
    y = lambda a: f"{float(d.get(a) or 0) * 100:.2f}"
    yaz(f"| {ad} | {y('main_hero_win_rate')} | {y('main_hero_ban_rate')} | {y('main_hero_appearance_rate')} |")

# Counter ve uyum listeleri (0 = rakip, 1 = takim)
adlar = {k["data"]["main_heroid"]: k["data"]["main_hero"]["data"]["name"] for k in kayit}
def liste(x):
    return [[adlar.get(h.get("heroid"), h.get("heroid")), round(float(h.get("increase_win_rate") or 0) * 100, 2)] for h in (x or [])]
ALAN = ["main_heroid"] + [f"data.{l}.{a}" for l in ("sub_hero", "sub_hero_last") for a in ("heroid", "increase_win_rate")]
def cek(g):
    for deneme in range(3):
        try:
            ist = urllib.request.Request(YOL, data=json.dumps(g).encode(), headers=dict(istek.header_items()))
            with urllib.request.urlopen(ist, timeout=60) as r:
                return (json.load(r).get("data") or {}).get("records") or []
        except Exception as e:
            print(f"deneme {deneme + 1} olmadi: {e}")
    return []
for tur in ("0", "1"):
    satir = []
    for sayfa in range(1, 8):   # 20'ser 20'ser
        g = dict(govde, pageSize=20, pageIndex=sayfa, fields=ALAN,
                 filters=[govde["filters"][0], {"field": "match_type", "operator": "eq", "value": tur}])
        parca = cek(g)
        satir += parca
        if len(parca) < 20:
            break
    print(f"TUR {tur}: {len(satir)} kayit")
    for k in satir:
        d = k.get("data", {})
        print("ILISKI " + json.dumps({"t": tur, "h": adlar.get(d.get("main_heroid")), "iyi": liste(d.get("sub_hero")), "kotu": liste(d.get("sub_hero_last"))}, ensure_ascii=False))
