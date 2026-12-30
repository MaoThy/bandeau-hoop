"""Récupère les logos des équipes Mario Kart World sur MKCentral.

Écrit logos/auto/<id>.png et logos/auto.js (tag -> logo).
En cas d'erreur, le script s'arrête sans toucher à la liste existante.
"""
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

SITE = os.environ.get("MKC_SITE", "https://mkcentral.com")
PAUSE = float(os.environ.get("MKC_PAUSE", "0.3"))  # secondes entre deux demandes, pour ménager le site
RACINE = Path(__file__).resolve().parent.parent / "logos"
DOSSIER = RACINE / "auto"
EN_TETES = {"User-Agent": "bandeau-hoop (overlay OBS, mise a jour quotidienne des logos)"}
TAILLE_MAX = 5_000_000


def telecharger(chemin):
    time.sleep(PAUSE)
    with urllib.request.urlopen(urllib.request.Request(SITE + chemin, headers=EN_TETES), timeout=30) as r:
        donnees = r.read(TAILLE_MAX + 1)
    if len(donnees) > TAILLE_MAX:
        raise ValueError("fichier trop lourd")
    return donnees


def lister_equipes():
    equipes, page, pages = {}, 1, 1
    while page <= min(pages, 100):
        d = json.loads(telecharger(f"/api/registry/teams?game=mkworld&is_active=true&is_historical=false&page={page}"))
        pages = d["page_count"]
        for e in d["teams"]:
            equipes[e["id"]] = e
        page += 1
    return list(equipes.values())


def preparer(donnees):
    """Réduit l'image et dit si le logo est détouré (fond transparent, hors logo déjà rond)."""
    img = Image.open(io.BytesIO(donnees)).convert("RGBA")
    alpha = img.getchannel("A")
    cadre = alpha.point(lambda a: 255 if a > 16 else 0).getbbox()
    if not cadre:
        raise ValueError("image vide")
    img = img.crop(cadre)
    img.thumbnail((200, 200), Image.LANCZOS)
    w, h = img.size
    alpha = img.getchannel("A")
    coins = [alpha.getpixel(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    transparent = sum(c < 16 for c in coins) >= 2
    if transparent and 0.9 < w / h < 1.1:
        disque = Image.new("L", (w, h), 0)
        ImageDraw.Draw(disque).ellipse((2, 2, w - 3, h - 3), fill=255)
        dedans = [a for a, m in zip(alpha.tobytes(), disque.tobytes()) if m]
        if sum(a > 200 for a in dedans) / len(dedans) > 0.97:
            transparent = False  # logo rond : il va dans le rond du bandeau
    return img, transparent


def main():
    equipes = lister_equipes()
    if not equipes:
        sys.exit("MKCentral n'a renvoyé aucune équipe : rien n'est modifié.")
    ancien = {}
    if (RACINE / "auto.js").exists():
        m = re.search(r"window\.LOGOS_AUTO = (.*);\s*$", (RACINE / "auto.js").read_text("utf-8"), re.S)
        for liste in json.loads(m.group(1))["tags"].values() if m else []:
            for x in liste:
                ancien[x["image"]] = x
    DOSSIER.mkdir(parents=True, exist_ok=True)
    tags, gardes, echecs = {}, set(), 0
    for e in sorted(equipes, key=lambda e: e["id"]):
        chemin = e.get("logo")
        if not chemin or not re.fullmatch(r"/img/[\w./-]+", chemin) or ".." in chemin:
            continue
        nom = f"auto/{int(e['id'])}.png"
        try:
            img, transparent = preparer(telecharger(chemin))
            tampon = io.BytesIO()
            img.save(tampon, "PNG", optimize=True)
            fichier = RACINE / nom
            if not fichier.exists() or fichier.read_bytes() != tampon.getvalue():
                fichier.write_bytes(tampon.getvalue())
        except (OSError, ValueError, Image.DecompressionBombError) as err:
            print(f"{e['name']} : logo ignoré ({err})")
            echecs += 1
            if nom not in ancien or not (RACINE / nom).exists():
                continue
            transparent = ancien[nom]["transparent"]  # on garde le logo précédent
        gardes.add(nom)
        siens = {r["tag"] for r in e.get("rosters", []) if r.get("game") == "mkworld" and r.get("is_active") and r.get("tag")}
        for tag in sorted(siens or {e["tag"]}):
            tags.setdefault(tag, []).append({"nom": e["name"], "image": nom, "transparent": transparent})
    if not tags:
        sys.exit("Aucun logo récupéré : rien n'est modifié.")
    contenu = json.dumps({"tags": dict(sorted(tags.items()))}, ensure_ascii=False, indent=1)
    (RACINE / "auto.js").write_text(f"/* Fichier rempli automatiquement, ne pas modifier. */\nwindow.LOGOS_AUTO = {contenu};\n", "utf-8")
    if not echecs:
        for f in DOSSIER.glob("*.png"):
            if f"auto/{f.name}" not in gardes:
                f.unlink()
    doublons = [t for t, x in tags.items() if len(x) > 1]
    print(f"{len(equipes)} équipes, {len(gardes)} logos, {echecs} échecs. Tags en double : {', '.join(doublons) or 'aucun'}")


if __name__ == "__main__":
    try:
        main()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as err:
        sys.exit(f"MKCentral injoignable ou réponse inattendue ({err}) : rien n'est modifié.")
