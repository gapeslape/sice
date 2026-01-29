# SICE: Self-Improving Crawler Engine

SICE is an AI-powered job crawler designed for Avature-based career portals. It leverages a self-improving mechanism that automatically generates page extraction code on the fly using AI when existing parsers fail.

## Core Concept

The engine automatically applies existing parsers for a domain. If no working parser is found, it uses AI to analyze the page structure and generate a custom parser, which is then saved for future use.

NOTE: You must have gemini installed and configured to use self-improvement features.

## Installation

```bash
git clone git@github.com:gapeslape/sice.git && cd sice
pyenv virtualenv sice
pyenv activate sice
pip install -e .
```
### Download and explore parsed data

Download the parsed data archive from Google Drive:
https://drive.google.com/file/d/1NqG4cSYp5KfVfUC8aoZDPOIHBS1NIAk5/view

1) Save it as `sites.tar.gz` in the repository root (same folder as `pyproject.toml`).
2) Extract it:

```bash
tar -xzf sites.tar.gz
```

3) Explore it:

```bash
explore
```

## Commands

All commands support the `--help` flag for detailed parameter information.

- **`discover`**: Finds portal domain names.
  - Searches `crt.sh`, search indices, and any provided input files.
  - Validates findings by checking for an active HTTP server.
  - Example: `discover --input-file domains.txt -o valid_domains.txt`

- **`crawl`**: Crawls domains based on a provided list.
  - If `--self-improve` is enabled, it generates extraction code on the fly for new or broken domains.
  - Example: `crawl --self-improve domains.txt`

- **`generate`**: Manually triggers the generation of data extraction code for a specific domain.
  - Example: `generate clinicianjobs.advocatehealth.org`

- **`explore`**: Launches a simple HTTP server to review the parsed results.
  - Once running, open your browser to the provided local URL (default: `http://localhost:8000`).
  - Example: `explore`

## System Architecture

### Components

- **Web Cache**: All crawled webpage data is stored in a file cache based on MD5 hashes of URLs. We store both the crawl status (cache/<cache_key>.json) and the raw HTML (cache/<cache_key>.html).
- **Auto-Generated Parsers**: Parsers created by the AI are stored in `src/sice/crawl/parsers/<domain>/`.
- **Data Storage**: Parsed data is organized in the `./sites/` directory:
  - `sites/index.html`: A single-page viewer for browsing all parsed data.
  - `sites/index.json`: A global list of all parsed domains.
  - `sites/<domain_name>/`:
    - `index.json`: List of all parsed jobs on this domain.
    - `job_<url_hash>.json`: The specific parsed data for a single job.

### Reviewing Results

Use the `explore` command and open your browser to explore the `./sites/` directory structure and view individual job details through the interactive dashboard.