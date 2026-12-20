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

## Table of Contents

- [Overview](#overview)
- [Jellyfin Setup URLs](#jellyfin-setup-urls)
- [Features & Pipeline](#features--pipeline)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Local Usage](#local-usage)
- [Status & Missing Information](#status--missing-information)
- [Contributing & License](#contributing--license)

---

## Overview

**jellyfin-iptv-fr** aggregates public French-speaking IPTV playlists (France, Belgium, Switzerland) and XMLTV EPG guides into a clean, deduplicated M3U playlist (`sortie/merged.m3u`) and compressed TV guide (`sortie/merged.xml.gz`) ready to plug directly into **Jellyfin Live TV**. Written in pure **Python 3.8+** using only the standard library (**zero external dependencies**).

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

## Features & Pipeline

Implemented in `fusion_iptv.py`:

- **Multi-Source M3U Aggregation** — Fetches playlists from `Free-TV` (France, Belgium, Switzerland), `iptv-org` (`fr.m3u`, `fra.m3u`), `apsattv`, and `Pluto FR`.
- **Channel Name & Group Normalization** — Strips accents, cleans raw names (`clean_channel_name`), and normalizes `group-title` metadata (`normalize_group_title`).
- **Concurrent Stream Probing & Deduplication** — Probes streams via `ThreadPoolExecutor` (`probe_stream_resolution`), keeps working feeds, and prioritizes the highest resolution.
- **Automatic `[HD]` / `[SD]` Quality Tagging** — Inspects HLS (`.m3u8`) manifests and `EXTINF` hints (`extract_quality_hint`).
- **XMLTV EPG Matching** — Builds an EPG index (`load_epg_index`) and matches each channel (`match_epg_id`) via `tvg-id`, aliases, and normalized names.
- **Automated Daily Refresh** — Scheduled daily at `04:00 UTC` via `.github/workflows/update.yml` (Python 3.12).

---

## Architecture

```mermaid
flowchart LR
    Sources["Public M3U & XMLTV Sources"] --> Download["download() + parse_m3u()"]
    Download --> Probe["Concurrent Probe (probe_stream_resolution)"]
    Probe --> Dedup["Deduplicate & Tag [HD]/[SD] (collect_and_dedup_m3u)"]
    Sources --> EPG["load_epg_index()"]
    Dedup --> Match["match_epg_id()"]
    EPG --> Match
    Match --> Out1["sortie/merged.m3u"]
    Match --> Out2["sortie/merged.xml.gz"]
    Dedup --> Out3["sortie/doublons_supprimes.txt"]
```

---

## Project Structure

```text
├── .github/workflows/update.yml  # Daily GitHub Actions cron (04:00 UTC)
├── fusion_iptv.py                # Pure Python 3.8+ M3U/XMLTV merger & stream prober
└── sortie/
    ├── merged.m3u                # Cleaned & deduplicated M3U playlist
    ├── merged.xml.gz             # Gzip-compressed XMLTV TV guide
    └── doublons_supprimes.txt    # Log of removed duplicate streams
```

---

## Local Usage

### Prerequisites
- **Python 3.8+** (no `pip install` required; uses standard library only)

### Run

```bash
git clone https://github.com/Emellane/jellyfin-iptv-fr.git
cd jellyfin-iptv-fr
python3 fusion_iptv.py
```

Generated files are written to `./sortie/`.

---

## Status & Missing Information

- **Automated Tests:** No unit test suite is currently included in the repository.
- **Environment Variables:** None required (`fusion_iptv.py` reads public HTTP/HTTPS sources directly).

---

## Contributing & License

Contributions, new public French M3U/XMLTV sources, and bug reports are welcome!
See [CONTRIBUTING.md](CONTRIBUTING.md) and [good first issues](https://github.com/Emellane/jellyfin-iptv-fr/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).
Licensed under the **MIT License** — see [LICENSE](LICENSE).
