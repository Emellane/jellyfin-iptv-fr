# jellyfin-iptv-fr

Auto-updated **French-speaking IPTV playlist** (HD/SD, deduplicated) and **XMLTV TV guide (EPG)** designed for **Jellyfin** Live TV.

Updated daily at `04:00 UTC` via GitHub Actions (`fusion_iptv.py`).

## Jellyfin Setup URLs

In **Jellyfin Dashboard → Live TV**:

- **M3U Tuner URL:**
  ```text
  https://raw.githubusercontent.com/Emellane/jellyfin-iptv-fr/main/sortie/merged.m3u
  ```
- **XMLTV Guide Provider URL:**
  ```text
  https://raw.githubusercontent.com/Emellane/jellyfin-iptv-fr/main/sortie/merged.xml.gz
  ```

## Features (`fusion_iptv.py`)

- **Multi-Source Aggregation** — Merges multiple public French, Belgian, and Swiss M3U sources (`Free-TV`, `iptv-org`, `Pluto FR`, etc.).
- **Smart Deduplication** — Tests streams and keeps the working feed with the highest resolution.
- **Automatic `[HD]` / `[SD]` Tagging** — Detects stream quality from HLS (`.m3u8`) manifests and metadata.
- **XMLTV EPG Matching** — Matches each channel to the most complete XMLTV guide via `tvg-id`, aliases, and normalized names.
- **Zero External Dependencies** — Pure Python 3.8+ standard library (`ThreadPoolExecutor`, `urllib`, `xml.etree.ElementTree`, `gzip`).

## Output Files

- `sortie/merged.m3u` — Cleaned & deduplicated M3U playlist
- `sortie/merged.xml.gz` — Compressed XMLTV TV guide
- `sortie/doublons_supprimes.txt` — Log of removed duplicate channels

## Local Usage

```bash
python3 fusion_iptv.py
```
