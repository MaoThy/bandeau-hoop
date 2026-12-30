"""Récupère les logos postés dans le salon Discord des logos d'équipes.

Chaque message suit le modèle « Nom de l'équipe (TAG) » avec une image.
Écrit logos/discord/<id>.png et logos/discord.js (tag -> logos, du plus ancien au plus récent).
Le bot ne fait que lire. En cas d'erreur, la liste existante n'est pas modifiée.

Réglages (GitHub : Settings > Secrets and variables > Actions) :
  DISCORD_TOKEN : token du bot
  DISCORD_SALON : identifiant du salon des logos
"""
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from PIL import Image

from maj_logos import preparer

API = os.environ.get("DISCORD_API", "https://discord.com/api/v10")
HOTES = set(os.environ.get("DISCORD_HOTES", "cdn.discordapp.com media.discordapp.net images-ext-1.discordapp.net images-ext-2.discordapp.net").split())
AGENT = "DiscordBot (https://github.com/MaoThy/bandeau-hoop, 1.0)"
RACINE = Path(__file__).resolve().parent.parent / "logos"
DOSSIER = RACINE / "discord"
LISTE = RACINE / "discord.js"
TAILLE_MAX = 25_000_000
LIGNE = re.compile(r"^(.*?)\s*[(（]\s*([^()（）]+?)\s*[)）]\W*$")


class Erreur(Exception):
    pass


def appeler(url, token=None):
    en_tetes = {"User-Agent": AGENT}
    if token:
        en_tetes["Authorization"] = f"Bot {token}"
    for _ in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=en_tetes), timeout=30) as r:
                donnees = r.read(TAILLE_MAX + 1)
            if len(donnees) > TAILLE_MAX:
                raise ValueError("image trop lourde")
            return donnees
        except urllib.error.HTTPError as err:
            if err.code != 429:
                raise
            time.sleep(min(float(err.headers.get("Retry-After") or 2), 60) + 0.2)
    raise Erreur("Discord demande de ralentir, nouvel essai au prochain passage.")


def lire_salon(salon, token):
    messages, avant = [], ""
    while True:
        try:
            page = json.loads(appeler(f"{API}/channels/{salon}/messages?limit=100{avant}", token))
        except urllib.error.HTTPError as err:
            raise Erreur({
                401: "token refusé : vérifiez le secret DISCORD_TOKEN.",
                403: "le bot n'a pas accès au salon : donnez-lui « Voir le salon » et « Voir les anciens messages ».",
                404: "salon introuvable : vérifiez le secret DISCORD_SALON.",
            }.get(err.code, f"réponse inattendue de Discord ({err.code}).")) from None
        messages += page
        if len(page) < 100:
            return messages[::-1]  # du plus ancien au plus récent
        avant = f"&before={page[-1]['id']}"


def equipes_du_texte(texte):
    texte = re.sub(r"<a?:\w+:\d+>", "", texte)              # émojis du serveur
    texte = re.sub(r"\\([^\w\s])", r"\1", texte)            # \* -> *
    trouvees = []
    for ligne in texte.splitlines():
        ligne = re.sub(r"^\s*(?:#{1,3}|>|-)\s+", "", ligne)
        for marque in ("**", "__", "`", "~~"):
            if ligne.count(marque) >= 2:
                ligne = ligne.replace(marque, "")
        m = LIGNE.match(ligne.strip())
        if m:
            trouvees.append((m[1].strip() or m[2], m[2]))
    return trouvees


def images_du_message(msg):
    images = [(p["id"], p["url"]) for p in msg.get("attachments", [])
              if (p.get("content_type") or "").startswith("image/") or re.search(r"\.(png|jpe?g|webp|gif)$", p.get("filename", ""), re.I)]
    if not images:
        for i, e in enumerate(msg.get("embeds", [])):        # image postée sous forme de lien
            vue = e.get("image") or e.get("thumbnail") or {}
            if vue.get("proxy_url"):
                images.append((f"{msg['id']}{i}", vue["proxy_url"]))
    return images


def associer(messages):
    """Renvoie [(nom, tag, id image, url)] dans l'ordre du salon."""
    resultat, attente = [], None
    for msg in messages:
        equipes, images = equipes_du_texte(msg.get("content", "")), images_du_message(msg)
        auteur, date = msg["author"]["id"], datetime.fromisoformat(msg["timestamp"])
        if equipes and not images:                           # texte seul : l'image est peut-être dans le message suivant
            attente = (equipes, auteur, date)
            continue
        if images and not equipes and not msg.get("content", "").strip() and attente and attente[1] == auteur and (date - attente[2]).total_seconds() < 600:
            equipes = attente[0]
        attente = None
        if not equipes or not images:
            if images:
                print(f"Ignoré, pas de tag entre parenthèses : {msg.get('content', '')[:60]!r}")
            continue
        if len(images) not in (1, len(equipes)) and len(equipes) > 1:
            print(f"Ignoré, {len(equipes)} équipes pour {len(images)} images : {msg['content'][:60]!r}")
            continue
        for i, (nom, tag) in enumerate(equipes):
            resultat.append((nom, tag, *images[i if len(equipes) > 1 and len(images) > 1 else 0]))
    return resultat


def main():
    token, salon = os.environ.get("DISCORD_TOKEN", "").strip(), os.environ.get("DISCORD_SALON", "").strip()
    if not token or not salon:
        print("Salon Discord pas encore configuré : étape ignorée.")
        return
    if not re.fullmatch(r"\d{5,25}", salon):
        raise Erreur("DISCORD_SALON doit contenir uniquement l'identifiant du salon (des chiffres).")
    messages = lire_salon(salon, token)
    if not messages:
        raise Erreur("aucun message lu : donnez au bot le droit « Voir les anciens messages ».")
    if not any(m.get("content") or m.get("attachments") for m in messages):
        raise Erreur("messages vides : activez « Message Content Intent » sur le portail Discord.")

    connus = {}
    if LISTE.exists():
        m = re.search(r"window\.LOGOS_DISCORD = (.*);\s*$", LISTE.read_text("utf-8"), re.S)
        for entrees in json.loads(m[1])["tags"].values() if m else []:
            for x in entrees:
                connus[x["image"]] = x["transparent"]

    DOSSIER.mkdir(parents=True, exist_ok=True)
    tags, gardes, nouveaux = {}, set(), 0
    for nom, tag, ident, url in associer(messages):
        image = f"discord/{int(ident)}.png"
        if image not in connus or not (RACINE / image).exists():
            try:
                adresse = urllib.parse.urlsplit(url)
                if adresse.hostname not in HOTES:
                    raise ValueError("image hébergée hors de Discord")
                img, connus[image] = preparer(appeler(url))
                tampon = io.BytesIO()
                img.save(tampon, "PNG", optimize=True)
                (RACINE / image).write_bytes(tampon.getvalue())
                nouveaux += 1
            except (OSError, ValueError, Image.DecompressionBombError) as err:
                print(f"{nom} ({tag}) : image ignorée ({err})")
                continue
        gardes.add(image)
        tags.setdefault(tag, []).append({"nom": nom, "image": image, "transparent": connus[image]})
    if not tags:
        raise Erreur("aucun logo reconnu dans le salon : modèle attendu « Nom (TAG) » avec une image.")

    contenu = json.dumps({"tags": dict(sorted(tags.items()))}, ensure_ascii=False, indent=1)
    LISTE.write_text(f"/* Fichier rempli automatiquement depuis Discord, ne pas modifier. */\nwindow.LOGOS_DISCORD = {contenu};\n", "utf-8")
    for f in DOSSIER.glob("*.png"):
        if f"discord/{f.name}" not in gardes:
            f.unlink()
    print(f"{len(messages)} messages, {len(gardes)} logos dont {nouveaux} nouveaux, {len(tags)} tags.")
    print("Tags partagés :", ", ".join(f"{t} ({len(x)})" for t, x in sorted(tags.items()) if len(x) > 1) or "aucun")


if __name__ == "__main__":
    try:
        main()
    except (Erreur, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
        print(f"::error title=Logos Discord::{err} La liste existante est conservée.")
        sys.exit(1)
