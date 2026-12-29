# Yayınlanan release'ten surum.json üretir. APK yoksa ya da sürümü tutmuyorsa dosyaya dokunmaz.
import io, json, os, re, sys, urllib.request, zipfile

repo, tag, deneme = os.environ["REPO"], os.environ["TAG"].strip(), os.environ.get("DENEME") == "true"
EK = "https://github.com/%s/releases/download/" % repo

def dur(mesaj, kod=1):
    print(("::error::" if kod else "::notice::") + mesaj)
    sys.exit(kod)

def sayi(v):
    return tuple(int(x) for x in v.split("."))

if not re.fullmatch(r"\d+\.\d+\.\d+", tag):
    dur("'%s' bir sürüm etiketi değil, atlandı." % tag, 0)

istek = urllib.request.Request("https://api.github.com/repos/%s/releases/tags/%s" % (repo, tag),
                               headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
rel = json.load(urllib.request.urlopen(istek))
if rel["draft"] or rel["prerelease"]:
    dur("Taslak ya da ön sürüm, atlandı.", 0)

eski = json.load(open("surum.json", encoding="utf-8"))
if not deneme and sayi(tag) <= sayi(eski["surum"]):
    dur("surum.json zaten %s, %s gönderilmedi." % (eski["surum"], tag), 0)

apkler = [a for a in rel["assets"] if a["name"].endswith(".apk") and a["state"] == "uploaded"]
if len(apkler) != 1:
    dur("Release'te tam olarak bir APK olmalı, %d tane var. Güncelleme gönderilmedi." % len(apkler))
url = apkler[0]["browser_download_url"]
if not url.startswith(EK):
    dur("APK adresi beklenen yerde değil: " + url)

veri = urllib.request.urlopen(url).read()
with zipfile.ZipFile(io.BytesIO(veri)) as z:
    if z.testzip():
        dur("APK bozuk.")
    m = re.search(r'SURUM="([0-9.]+)"', z.read("assets/index.html").decode("utf-8", "replace"))
icteki = m.group(1) if m else "?"
if icteki != tag:
    dur("APK'nın içindeki sürüm %s, etiket %s. Yanlış dosya, güncelleme gönderilmedi." % (icteki, tag))

# Release açıklamasındaki her satır bir yenilik maddesi (en çok 12, her biri en çok 90 harf).
maddeler = []
for satir in (rel.get("body") or "").splitlines():
    s = re.sub(r"^\s*([-*•]|\d+[.)])\s+", "", satir).replace("**", "").strip()
    if s and not s.startswith(("#", "<!--", "Full Changelog")):
        maddeler.append(s[:90])
maddeler = maddeler[:12] or ["Hata düzeltmeleri ve iyileştirmeler"]

yeni = {"surum": tag, "yavas": False, "hataTesti": False, "apk": url, "yenilikler": maddeler}
metin = json.dumps(yeni, ensure_ascii=False, separators=(",", ":")) + "\n"
print(metin)
if deneme:
    dur("Deneme: kontroller geçti, dosya yazılmadı.", 0)
open("surum.json", "w", encoding="utf-8").write(metin)
