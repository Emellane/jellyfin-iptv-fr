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

## Overview

**jellyfin-iptv-fr** aggregates public French-speaking IPTV playlists (France, Belgium, Switzerland) and XMLTV EPG guides into a single, clean, deduplicated playlist (`merged.m3u`) and compressed TV guide (`merged.xml.gz`) ready to plug directly into **Jellyfin Live TV**. Written in pure Python 3.8+ with **zero external dependencies**.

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

- **Multi-Source Aggregation** — Merges public French, Belgian, and Swiss M3U playlists (`Free-TV`, `iptv-org`, `Pluto FR`, `apsattv`, etc.).
- **Smart Stream Deduplication** — Checks streams concurrently via `ThreadPoolExecutor` and retains the working feed with the highest resolution.
- **Automatic `[HD]` / `[SD]` Detection** — Inspects HLS (`.m3u8`) manifests and metadata to tag stream quality automatically.
- **XMLTV EPG Matching** — Matches each channel to the richest available XMLTV guide using `tvg-id`, aliases, and normalized channel names.
- **Zero External Dependencies** — Uses only the Python 3.8+ standard library (`concurrent.futures`, `urllib.request`, `xml.etree.ElementTree`, `gzip`, `unicodedata`).
- **Automated Daily Updates** — Runs automatically every day at `04:00 UTC` via `.github/workflows/update.yml`.

---

## Project Structure & Output

```text
├── .github/workflows/update.yml  # Daily cron job (04:00 UTC)
├── fusion_iptv.py                # Main M3U + XMLTV merger & quality checker
└── sortie/
    ├── merged.m3u                # Cleaned & deduplicated M3U playlist
    ├── merged.xml.gz             # Compressed XMLTV TV guide
    └── doublons_supprimes.txt    # Log of removed duplicate streams
```

---

## Quick Start (Local Run)

1. **Clone the repository**
   ```bash
   git clone https://github.com/Emellane/jellyfin-iptv-fr.git
   cd jellyfin-iptv-fr
   ```
2. **Run the merger** (Python 3.8+, no `pip install` required)
   ```bash
   python3 fusion_iptv.py
   ```
3. Generated files will appear in `./sortie/`.

---

## Contributing

Contributions, new public French M3U/XMLTV sources, and bug reports are welcome!
See [CONTRIBUTING.md](CONTRIBUTING.md) and check the [good first issues](https://github.com/Emellane/jellyfin-iptv-fr/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) to get started.

---

## License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for details.
