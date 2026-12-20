<div align="center">

# jellyfin-iptv-fr

**Auto-updated French-speaking IPTV playlist (HD/SD, deduplicated) & XMLTV TV guide for Jellyfin**

[![Python](https://img.shields.io/badge/Python-3.8%2B%20Stdlib-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![GitHub Actions](https://img.shields.io/badge/Auto%20Update-Daily%2004:00%20UTC-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/Emellane/jellyfin-iptv-fr/actions)
[![Jellyfin](https://img.shields.io/badge/Jellyfin-Live%20TV%20Ready-00A4DC?style=for-the-badge&logo=jellyfin&logoColor=white)](https://jellyfin.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/Emellane/jellyfin-iptv-fr?style=for-the-badge&color=1e293b)](https://github.com/Emellane/jellyfin-iptv-fr/stargazers)

</div>

---

## Jellyfin Setup URLs

In **Jellyfin Dashboard → Live TV**, add:

- **M3U Tuner URL**
  ```text
  https://raw.githubusercontent.com/Emellane/jellyfin-iptv-fr/main/sortie/merged.m3u
  ```
- **XMLTV Guide Provider URL**
  ```text
  https://raw.githubusercontent.com/Emellane/jellyfin-iptv-fr/main/sortie/merged.xml.gz
  ```

---

## Key Features (`fusion_iptv.py`)

- **Multi-Source Aggregation** — Merges public French, Belgian, and Swiss M3U sources (`Free-TV`, `iptv-org`, `Pluto FR`, etc.).
- **Smart Stream Deduplication** — Tests streams concurrently and keeps the working feed with the highest resolution.
- **Automatic `[HD]` / `[SD]` Tagging** — Detects stream resolution from HLS (`.m3u8`) manifests and metadata.
- **XMLTV EPG Matching** — Associates each channel with the most complete XMLTV guide via `tvg-id`, aliases, and normalized names.
- **Zero External Dependencies** — Pure Python 3.8+ standard library (`ThreadPoolExecutor`, `urllib`, `xml.etree.ElementTree`, `gzip`).

---

## Output Files & Local Usage

| File | Purpose |
| :--- | :--- |
| `sortie/merged.m3u` | Cleaned & deduplicated M3U playlist |
| `sortie/merged.xml.gz` | Compressed XMLTV TV guide |
| `sortie/doublons_supprimes.txt` | Log of removed duplicate channels |

Run locally without installing any packages:

```bash
python3 fusion_iptv.py
```
