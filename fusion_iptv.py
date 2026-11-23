#!/usr/bin/env python3
"""
Fusionne plusieurs playlists M3U et plusieurs guides XMLTV en :
- nettoyant et améliorant les noms des chaînes
- supprimant les doublons (en conservant le meilleur flux : fonctionnel + plus haute résolution)
- détectant automatiquement la qualité [HD] ou [SD] via les manifestes HLS (.m3u8) et métadonnées
- associant chaque chaîne au guide XMLTV le plus complet possible (par tvg-id, alias et nom)

Aucune dépendance externe (Python 3.8+).

Usage :
    python3 fusion_iptv.py
Résultat dans le dossier ./sortie :
    merged.m3u
    merged.xml.gz
    doublons_supprimes.txt
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import io
import os
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET

# L'ordre = la priorité par défaut à qualité égale.
M3U_SOURCES = [
    "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_france.m3u8",
    "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_belgium.m3u8",
    "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_switzerland.m3u8",
    "https://iptv-org.github.io/iptv/countries/fr.m3u",
    "https://iptv-org.github.io/iptv/languages/fra.m3u",
    "https://www.apsattv.com/frlg.m3u",
    "https://raw.githubusercontent.com/BuddyChewChew/plu"
    "to/refs/heads/main/pluto_fr.m3u",
]

XMLTV_SOURCES = [
    "https://xmltvfr.fr/xmltv/xmltv_fr.xml.gz",
    "https://github.com/matthuisman/i.mjh.nz/raw/refs/heads/master/PlutoTV/fr.xml.gz",
    "https://github.com/matthuisman/i.mjh.nz/raw/refs/heads/master/SamsungTVPlus/fr.xml.gz",
    "https://github.com/matthuisman/i.mjh.nz/raw/refs/heads/master/Plex/fr.xml.gz",
    "https://www.open-epg.com/files/france1.xml.gz",
    "https://www.open-epg.com/files/france2.xml.gz",
    "https://www.open-epg.com/files/france3.xml.gz",
    "https://www.open-epg.com/files/belgium1.xml.gz",
    "https://www.open-epg.com/files/switzerland1.xml.gz",
]

OUT_DIR = "sortie"
FILTER_XMLTV_ON_M3U = True
DROP_DEAD_STREAMS = True
PROBE_WORKERS = 32
PROBE_TIMEOUT = 5

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# Corrections manuelles de noms connus (clé = nom normalisé)
NAME_FIXES = {
    "ter": "6ter",
    "minutestv": "20 Minutes TV",
    "arte": "Arte",
    "cstar": "CStar",
    "bfmtv": "BFM TV",
    "bfmbusiness": "BFM Business",
    "franceinfo": "Franceinfo",
    "lequipe": "L'Équipe",
    "lachainelequipe": "L'Équipe",
    "zenith": "Zenith",
    "euronewsfrench": "Euronews",
    "museumtvfrench": "Museum TV",
    "tv5mondefrancebelgiumswitzerlandmonaco": "TV5Monde",
}

# Alias de tvg-id pour maximiser la correspondance avec XMLTV
TVG_ID_ALIASES = {
    "arte.be": ["Arte.fr", "ARTE.fr"],
    "disneyjr.fr": ["DisneyJunior.fr"],
    "lequipe.fr": ["LEquipe21.fr", "LEquipe.fr"],
    "lefigarotviledefrance.fr": ["LeFigaroTV.fr", "FigaroTV.fr"],
    "tivi5monde.fr": ["Tivi5Monde.fr", "TiVi5Monde.fr"],
    "idf1.fr": ["IDF1.fr", "20MinutesTV.fr"],
    "euronewsfrench.fr": ["Euronews.fr", "EuronewsFrench.fr"],
    "museumtvfrench.fr": ["MuseumTV.fr", "Museum.fr"],
    "chassepeche.fr": ["ChasseEtPeche.fr", "ChasseetPeche.fr"],
    "tv5mondefrancebelgiumswitzerlandmonaco.fr": ["TV5Monde.fr", "TV5MONDE.fr", "TV5MondeFBS.fr"],
    "investigationdiscovery.fr": ["ID.fr", "InvestigationDiscovery.fr"],
}

# Numérotation TNT officielle (clé = nom alphanumérique sans accents) pour placer les chaînes nationales en tête de guide
TNT_CHANNELS = {
    "tf1": 1,
    "france2": 2,
    "france3": 3,
    "france4": 4,
    "france5": 5,
    "m6": 6,
    "arte": 7,
    "lcp": 8,
    "lachaineparlementaire": 8,
    "w9": 9,
    "tmc": 10,
    "tfx": 11,
    "gulli": 12,
    "bfmtv": 13,
    "cnews": 14,
    "lci": 15,
    "franceinfo": 16,
    "cstar": 17,
    "publicsenat": 18,
    "tf1seriesfilms": 20,
    "lequipe": 21,
    "6ter": 22,
    "rmcstory": 23,
    "rmcdecouverte": 24,
    "cherie25": 25,
}


def download(url: str, timeout: int = 120) -> bytes:
    print(f"Téléchargement : {url}")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data


# ---------------------------------------------------------------- M3U & Noms
def strip_accents(s: str) -> str:
    n = unicodedata.normalize("NFKD", s)
    return "".join(c for c in n if not unicodedata.combining(c))


def normalize_name(name: str) -> str:
    n = strip_accents(name).lower()
    n = re.sub(r"[\u24b6-\u24e9]", " ", n)             # symboles Free-TV (Ⓖ, Ⓨ...)
    n = re.sub(r"^\d{3,4}\s+", "", n)                   # numéros de chaîne (apsattv: 205, 940...)
    n = re.sub(r"[\[\(].*?[\]\)]", " ", n)             # [Geo-blocked], (1080p), [HD]...
    n = re.sub(r"\bby\s+pluto\s+tv\b", " ", n)
    n = re.sub(r"\b(hd|fhd|uhd|sd|4k|hevc|fr|france|tv)\b", " ", n)
    n = re.sub(r"[^a-z0-9]+", "", n)
    return n


def extract_quality_hint(extinf: str, raw_name: str) -> tuple[str | None, int]:
    """Retourne (label 'HD'|'SD'|None, hauteur_estimée)."""
    tid = attr(extinf, "tvg-id")
    combined = f"{raw_name} {tid}"
    m = re.search(r"\b(2160|1080|720|576|540|480|360|240)p\b", combined, re.I)
    if m:
        h = int(m.group(1))
        return ("HD" if h >= 720 else "SD"), h
    if re.search(r"(@|\b)(4k|uhd|fhd|hd)\b", combined, re.I):
        return "HD", 720
    if re.search(r"(@|\b)sd\b", combined, re.I):
        return "SD", 480
    return None, 0


def clean_channel_name(raw_name: str, tvg_id: str = "") -> str:
    name = raw_name.strip()
    # Supprime les symboles cerclés Free-TV (ex: Ⓖ, Ⓨ)
    name = re.sub(r"\s*[\u24b6-\u24e9]+\s*", " ", name)
    # Supprime les préfixes de numérotation 3-4 chiffres (ex: "205 Sony One") sans toucher à 6ter, 20 Minutes TV, 13ème Rue
    name = re.sub(r"^\d{3,4}\s+", "", name)
    # Supprime les tags entre crochets/parenthèses de résolution/geo/statut
    name = re.sub(r"\s*[\[\(]\s*(?:Geo-blocked|Not 24/7|HD|FHD|UHD|SD|4K|HEVC|FR|\d{3,4}p)\s*[\]\)]", "", name, flags=re.I)
    # Supprime les mentions isolées HD/FHD/SD/UHD/4K en fin de nom
    name = re.sub(r"\s+\b(?:FHD|UHD|HD|SD|4K)\b$", "", name, flags=re.I)
    # Remplace les séparateurs " | " par " - "
    name = re.sub(r"\s*\|\s*", " - ", name)
    # Nettoie les espaces multiples et séparateurs en bordure
    name = re.sub(r"\s{2,}", " ", name).strip(" -:|")

    # Corrections connues
    key = re.sub(r"[^a-z0-9]+", "", strip_accents(name).lower())
    if key in NAME_FIXES:
        name = NAME_FIXES[key]
    elif tvg_id.lower().startswith("6ter."):
        name = "6ter"
    elif tvg_id.lower().startswith("20minutestv."):
        name = "20 Minutes TV"

    return name or raw_name.strip()


def parse_m3u(text: str):
    """Retourne une liste de (extinf, [lignes_options], url)."""
    entries, extinf, opts = [], None, []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#EXTM3U"):
            continue
        if line.startswith("#EXTINF"):
            extinf, opts = line, []
        elif line.startswith("#"):
            opts.append(line)
        elif extinf:
            entries.append((extinf, opts, line))
            extinf, opts = None, []
    return entries


def attr(extinf: str, key: str) -> str:
    m = re.search(rf'{key}="([^"]*)"', extinf)
    return m.group(1) if m else ""


def set_attr(extinf: str, key: str, value: str) -> str:
    if re.search(rf'{key}="[^"]*"', extinf):
        return re.sub(rf'{key}="[^"]*"', f'{key}="{value}"', extinf, count=1)
    head, tail = extinf.rsplit(",", 1)
    return f'{head} {key}="{value}",{tail}'


def set_channel_name(extinf: str, new_name: str) -> str:
    head, _ = extinf.rsplit(",", 1)
    return f"{head},{new_name}"


def channel_name(extinf: str) -> str:
    return extinf.rsplit(",", 1)[-1].strip()


def normalize_group_title(group: str, name: str) -> str:
    g = (group or "").lower()
    n = strip_accents(name).lower()
    if any(k in g for k in ("news", "info", "business")) or any(k in n for k in ("bfm", "lci", "cnews", "franceinfo", "france 24", "euronews", "africa 24", "rt france")):
        return "Info"
    if any(k in g for k in ("sport",)) or any(k in n for k in ("sport", "lequipe", "l'equipe", "equidia", "automoto", "beinsport", "fifa")):
        return "Sport"
    if any(k in g for k in ("movie", "cinema", "cinéma", "film")) or any(k in n for k in ("cine", "film", "action", "horreur", "thriller", "western", "comedie", "romance", "drame")):
        return "Cinéma"
    if any(k in g for k in ("series", "séries", "drama", "comedy")) or any(k in n for k in ("series", "série", "polar", "alerte", "plus belle la vie", "blacklist")):
        return "Séries"
    if any(k in g for k in ("kid", "animation", "jeunesse", "family", "children")) or any(k in n for k in ("gulli", "tiji", "disney", "nickelodeon", "boing", "cartoon", "toons", "bob l'eponge", "one piece", "tortues ninja", "caillou", "adn")):
        return "Jeunesse"
    if any(k in g for k in ("documentary", "science", "nature", "history", "culture", "education")) or any(k in n for k in ("arte", "rmc decouverte", "histoire", "museum", "national geographic", "planete", "ushuaia", "chasse")):
        return "Documentaire & Culture"
    if any(k in g for k in ("music", "musique")) or any(k in n for k in ("trace", "mcm", "mtv", "nrj", "cherie", "rfm", "mezzo", "melody", "clubbing", "qwest")):
        return "Musique"
    if any(k in g for k in ("general", "entertainment", "divertissement")):
        return "Généraliste & Divertissement"
    if any(k in g for k in ("lifestyle", "cooking", "travel", "auto", "outdoor")):
        return "Découverte & Lifestyle"
    if any(k in g for k in ("religious", "religieux")):
        return "Religion"
    return "Autres"


def build_probe_headers(extinf: str, opts: list[str]) -> dict[str, str]:
    headers = dict(UA)
    ua = attr(extinf, "http-user-agent")
    ref = attr(extinf, "http-referrer")
    for o in opts:
        if o.lower().startswith("#extvlcopt:http-user-agent="):
            ua = ua or o.split("=", 1)[1].strip()
        elif o.lower().startswith("#extvlcopt:http-referrer="):
            ref = ref or o.split("=", 1)[1].strip()
    if ua:
        headers["User-Agent"] = ua
    if ref:
        headers["Referer"] = ref
    return headers


def probe_stream_resolution(url: str, headers: dict[str, str] | None = None) -> tuple[bool, bool, int]:
    """
    Sonde un flux (notamment .m3u8) pour savoir s'il répond, s'il est mort (404/410/DNS) et sa hauteur max.
    Retourne (is_alive, is_dead, max_height).
    """
    try:
        req = urllib.request.Request(url, headers=headers or UA)
        with urllib.request.urlopen(req, timeout=PROBE_TIMEOUT) as r:
            if r.status >= 400:
                return False, (r.status in (404, 410)), 0
            ctype = (r.headers.get("Content-Type") or "").lower()
            if ".m3u8" in url.lower() or "mpegurl" in ctype or "text" in ctype:
                body = r.read(262144).decode("utf-8", errors="replace")
                heights = [int(m.group(2)) for m in re.finditer(r"RESOLUTION=(\d+)x(\d+)", body)]
                if heights:
                    return True, False, max(heights)
                bws = [int(m.group(1)) for m in re.finditer(r"BANDWIDTH=(\d+)", body)]
                if bws:
                    return True, False, (720 if max(bws) >= 2_000_000 else 480)
                if "#EXTM3U" in body:
                    return True, False, 0
            return True, False, 0
    except urllib.error.HTTPError as e:
        # 403/451 peuvent être des blocages géo/UA (ex: runner GitHub US vs lecteur en France)
        return False, (e.code in (404, 410)), 0
    except Exception:
        return False, False, 0


def collect_and_dedup_m3u():
    """Télécharge toutes les sources, sonde les flux et déduplique intelligemment."""
    raw_items = []
    for src_idx, src in enumerate(M3U_SOURCES):
        try:
            text = download(src, timeout=30).decode("utf-8", errors="replace")
        except Exception as e:
            print(f"  !! échec : {e}")
            continue
        for extinf, opts, url in parse_m3u(text):
            raw_name = channel_name(extinf)
            tid = attr(extinf, "tvg-id")
            clean_name = clean_channel_name(raw_name, tid)
            hint_q, hint_h = extract_quality_hint(extinf, raw_name)
            raw_items.append({
                "src": src,
                "src_idx": src_idx,
                "extinf": extinf,
                "opts": opts,
                "url": url,
                "raw_name": raw_name,
                "clean_name": clean_name,
                "tvg_id": tid,
                "logo": attr(extinf, "tvg-logo"),
                "hint_q": hint_q,
                "hint_h": hint_h,
                "alive": None,
                "dead": False,
                "probe_h": 0,
            })

    print(f"Sonde de {len(raw_items)} flux ({PROBE_WORKERS} threads)...")
    with ThreadPoolExecutor(max_workers=PROBE_WORKERS) as ex:
        fut_map = {
            ex.submit(probe_stream_resolution, item["url"], build_probe_headers(item["extinf"], item["opts"])): item
            for item in raw_items
        }
        for fut in as_completed(fut_map):
            item = fut_map[fut]
            alive, dead, ph = fut.result()
            item["alive"] = alive
            item["dead"] = dead
            item["probe_h"] = ph

    # Regroupement des doublons par URL, tvg-id canonique ou nom normalisé
    groups = []
    url_to_grp = {}
    tid_to_grp = {}
    name_to_grp = {}

    for item in raw_items:
        u_key = item["url"]
        t_key = item["tvg_id"].split("@")[0].lower() if item["tvg_id"] else ""
        n_key = normalize_name(item["clean_name"])

        grp_idx = None
        for k, mp in ((u_key, url_to_grp), (t_key, tid_to_grp), (n_key, name_to_grp)):
            if k and k in mp:
                grp_idx = mp[k]
                break

        if grp_idx is None:
            grp_idx = len(groups)
            groups.append([])

        groups[grp_idx].append(item)
        if u_key:
            url_to_grp[u_key] = grp_idx
        if t_key:
            tid_to_grp[t_key] = grp_idx
        if n_key:
            name_to_grp[n_key] = grp_idx

    def score(it):
        h = it["probe_h"] or it["hint_h"]
        return (
            0 if it["dead"] else 1,
            1 if it["alive"] else 0,
            h,
            1 if it["logo"] else 0,
            1 if it["tvg_id"] else 0,
            -it["src_idx"],
        )

    kept, removed = [], []
    for grp in groups:
        grp_sorted = sorted(grp, key=score, reverse=True)
        winner = grp_sorted[0]
        if DROP_DEAD_STREAMS and winner["dead"]:
            removed.append(f"{winner['raw_name']} ({winner['src']}) ~ flux mort (404/410)")
            continue

        # Catégorie française propre
        clean_grp = normalize_group_title(attr(winner["extinf"], "group-title"), winner["clean_name"])
        winner["extinf"] = set_attr(winner["extinf"], "group-title", clean_grp)

        # Numéro TNT officiel si applicable + repli HD pour les chaînes TNT nationales
        tnt_key = re.sub(r"[^a-z0-9]+", "", strip_accents(winner["clean_name"]).lower())
        chno = TNT_CHANNELS.get(tnt_key)
        if chno:
            winner["extinf"] = set_attr(winner["extinf"], "tvg-chno", str(chno))
        winner["chno"] = chno

        # Détermine HD / SD final
        best_h = winner["probe_h"] or winner["hint_h"]
        if best_h >= 720:
            q_label = "HD"
        elif best_h > 0:
            q_label = "SD"
        elif winner["hint_q"]:
            q_label = winner["hint_q"]
        elif chno:
            q_label = "HD"
        else:
            q_label = None

        winner["quality"] = q_label
        # Hérite d'un logo ou tvg-id d'un doublon si le gagnant n'en avait pas
        for loser in grp_sorted[1:]:
            if not winner["logo"] and loser["logo"]:
                winner["logo"] = loser["logo"]
                winner["extinf"] = set_attr(winner["extinf"], "tvg-logo", loser["logo"])
            if not winner["tvg_id"] and loser["tvg_id"]:
                winner["tvg_id"] = loser["tvg_id"]
                winner["extinf"] = set_attr(winner["extinf"], "tvg-id", loser["tvg_id"])
            removed.append(
                f"{loser['raw_name']} ({loser['src']}) ~ doublon de : {winner['clean_name']} ({winner['src']})"
            )

        kept.append(winner)

    # Chaînes TNT en tête (par numéro officiel), puis tri alphabétique propre
    kept.sort(key=lambda x: (0, x["chno"], "") if x["chno"] else (1, 9999, strip_accents(x["clean_name"]).lower()))
    return kept, removed


# -------------------------------------------------------------- XMLTV
def load_epg_index():
    """Télécharge les sources XMLTV et indexe les chaînes qui ont des programmes."""
    root = ET.Element("tv", {"generator-info-name": "fusion_iptv"})
    seen_channels, seen_progs = set(), set()
    channels_by_id = {}
    progs_by_cid = {}
    id_lookup = {}
    name_lookup = {}

    for src in XMLTV_SOURCES:
        try:
            data = download(src, timeout=60)
        except Exception as e:
            print(f"  !! échec XMLTV : {e}")
            continue

        cur_progs = {}
        cur_chs = {}
        for _, el in ET.iterparse(io.BytesIO(data), events=("end",)):
            if el.tag == "channel":
                cid = el.get("id")
                if cid and cid not in seen_channels:
                    seen_channels.add(cid)
                    cur_chs[cid] = el
                else:
                    el.clear()
            elif el.tag == "programme":
                cid = el.get("channel")
                key = (cid, el.get("start"))
                if cid and key not in seen_progs:
                    seen_progs.add(key)
                    cur_progs.setdefault(cid, []).append(el)
                else:
                    el.clear()

        for cid, el in cur_chs.items():
            has_prog = bool(cur_progs.get(cid))
            channels_by_id[cid] = el
            progs_by_cid[cid] = cur_progs.get(cid, [])
            # Priorité aux chaînes qui ont réellement des programmes
            if cid.lower() not in id_lookup or has_prog:
                id_lookup[cid.lower()] = cid
            for dn in el.findall("display-name"):
                if dn.text:
                    nk = normalize_name(dn.text)
                    if nk and (nk not in name_lookup or has_prog):
                        name_lookup[nk] = cid

    return root, channels_by_id, progs_by_cid, id_lookup, name_lookup


def match_epg_id(item, id_lookup, name_lookup, progs_by_cid) -> str | None:
    tid = item["tvg_id"]
    candidates = []
    if tid:
        candidates.append(tid)
        base = tid.split("@")[0]
        candidates.append(base)
        candidates.extend(TVG_ID_ALIASES.get(tid.lower(), []))
        candidates.extend(TVG_ID_ALIASES.get(base.lower(), []))

    for c in candidates:
        real_id = id_lookup.get(c.lower())
        if real_id and progs_by_cid.get(real_id):
            return real_id

    nk = normalize_name(item["clean_name"])
    real_id = name_lookup.get(nk)
    if real_id and progs_by_cid.get(real_id):
        return real_id

    # Fallback sans vérifier progs_by_cid
    for c in candidates:
        if c.lower() in id_lookup:
            return id_lookup[c.lower()]
    return name_lookup.get(nk)


# --------------------------------------------------------------- main
def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    kept, removed = collect_and_dedup_m3u()
    root, channels_by_id, progs_by_cid, id_lookup, name_lookup = load_epg_index()

    used_epg_ids = set()
    epg_matched = 0
    hd_count = sd_count = unk_count = 0

    for item in kept:
        epg_id = match_epg_id(item, id_lookup, name_lookup, progs_by_cid)
        if epg_id:
            item["extinf"] = set_attr(item["extinf"], "tvg-id", epg_id)
            used_epg_ids.add(epg_id)
            if progs_by_cid.get(epg_id):
                epg_matched += 1

        q = item["quality"]
        if q == "HD":
            hd_count += 1
            final_name = f"{item['clean_name']} [HD]"
        elif q == "SD":
            sd_count += 1
            final_name = f"{item['clean_name']} [SD]"
        else:
            unk_count += 1
            final_name = item["clean_name"]

        item["extinf"] = set_channel_name(item["extinf"], final_name)

    with open(os.path.join(OUT_DIR, "merged.m3u"), "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for item in kept:
            f.write(item["extinf"] + "\n")
            for o in item["opts"]:
                f.write(o + "\n")
            f.write(item["url"] + "\n")

    with open(os.path.join(OUT_DIR, "doublons_supprimes.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(removed))

    print(
        f"M3U : {len(kept)} chaînes gardées ({hd_count} HD, {sd_count} SD, {unk_count} non détectées), "
        f"{len(removed)} doublons supprimés, {epg_matched}/{len(kept)} avec guide TV"
    )

    target_ids = used_epg_ids if FILTER_XMLTV_ON_M3U else set(channels_by_id.keys())
    n_ch = n_pr = 0
    for cid in sorted(target_ids):
        ch_el = channels_by_id.get(cid)
        if ch_el is not None:
            root.append(ch_el)
            n_ch += 1
    for cid in sorted(target_ids):
        for pr_el in progs_by_cid.get(cid, []):
            root.append(pr_el)
            n_pr += 1

    ET.indent(root)
    with gzip.open(os.path.join(OUT_DIR, "merged.xml.gz"), "wb") as f:
        ET.ElementTree(root).write(f, encoding="utf-8", xml_declaration=True)

    print(f"XMLTV : {n_ch} chaînes, {n_pr} programmes")
    print(f"\nTerminé -> dossier '{OUT_DIR}'")


if __name__ == "__main__":
    main()
