import json, re, html, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone, timedelta

# (zemlja, izvor, RSS adresa, stalna rubrika ili None)
IZVORI = [
 ("BiH","Klix","https://www.klix.ba/rss/svevijesti",None),
 ("BiH","N1 BiH","https://n1info.ba/feed/",None),
 ("BiH","Nezavisne","https://www.nezavisne.com/rss",None),
 ("Srbija","N1 Srbija","https://n1info.rs/feed/",None),
 ("Srbija","Danas","https://www.danas.rs/feed/",None),
 ("Hrvatska","Index","https://www.index.hr/rss",None),
 ("Hrvatska","N1 Hrvatska","https://n1info.hr/feed/",None),
 ("Hrvatska","Bug","https://www.bug.hr/rss","Tehnologija"),
 ("Hrvatska","Netokracija","https://www.netokracija.com/feed","Tehnologija"),
 ("Crna Gora","Vijesti","https://www.vijesti.me/rss",None),
 ("Crna Gora","CdM","https://www.cdm.me/feed/",None),
]
RUBRIKE = {
 "Sport": r"sport|fudbal|nogomet|ko[sš]ark|tenis|rukomet",
 "Tehnologija": r"tehno|tech|nauka|znanost|digital",
 "Zabava i kultura": r"zabav|kultur|magazin|showbiz|film|muzik|glazb|lifestyle|scena",
 "Politika i ekonomija": r"politik|ekonom|biznis|business|privred|gospodar|vijesti|vesti|svijet|svet|region|dru[sš]tvo",
}

def rubrika(tekst):
    for ime, uzorak in RUBRIKE.items():
        if re.search(uzorak, tekst, re.I): return ime
    return "Ostalo"

def cisti(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())

def slika(it):
    for e in it.iter():
        tag = e.tag.split("}")[-1]; u = e.get("url", "")
        if tag in ("enclosure","content","thumbnail") and u.startswith("https") and ("image" in e.get("type","")+e.get("medium","") or re.search(r"\.(jpe?g|png|webp)", u, re.I)):
            return u
    for e in it.iter():
        m = re.search(r'<img[^>]+src=["\'](https://[^"\']+)', e.text or "")
        if m: return html.unescape(m.group(1))
    return ""

def parsiraj(xml, zemlja, izvor, stalna):
    out = []
    for it in ET.fromstring(xml).iter("item"):
        naslov = cisti(it.findtext("title")); link = (it.findtext("link") or "").strip()
        if not naslov or not link.startswith("http"): continue
        try:
            d = parsedate_to_datetime(it.findtext("pubDate").strip())
            if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
        except Exception: continue
        opis = cisti(it.findtext("description"))
        if len(opis) > 140: opis = opis[:140].rsplit(" ",1)[0] + "…"
        kat = " ".join(c.text or "" for c in it.findall("category"))
        r = stalna or rubrika(kat + " " + link.split("/",3)[-1].rsplit("/",1)[0])
        out.append(dict(s=slika(it), z=zemlja, i=izvor, n=naslov, o=opis, l=link, r=r, d=d.isoformat()))
    return out[:30]

def main():
    sve = []
    for z, i, url, r in IZVORI:
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 KomsilukRSS"})
            n = parsiraj(urllib.request.urlopen(req, timeout=20).read(), z, i, r)
            print("OK" if n else "PRAZNO", i, len(n)); sve += n
        except Exception as e:
            print("GRESKA", i, e)
    if not sve: raise SystemExit("Nijedan izvor nije radio")
    granica = datetime.now(timezone.utc) - timedelta(days=3)
    sve = [v for v in sve if datetime.fromisoformat(v["d"]) > granica]
    sve.sort(key=lambda v: datetime.fromisoformat(v["d"]), reverse=True)
    json.dump(sve, open("vijesti.json","w",encoding="utf-8"), ensure_ascii=False)

if __name__ == "__main__": main()
