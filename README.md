# bbc-sounds-downloader

Download BBC Sounds episodes to a local directory without using the app so you may listen at your leisure offline. Intended for personal, licence-fee-paid use - works great as a cron job feeding a local media server.

## Installation

**With uv (recommended):**

```bash
uv sync
```

**With pip:**

```bash
pip install requests beautifulsoup4 yt-dlp pyyaml
```

You also need `ffmpeg` installed and on your PATH.

## Usage

### Interactive mode

Browse and download episodes from a single show:

```bash
uv run main.py -i https://www.bbc.co.uk/sounds/brand/m0010x7c
```

Lists all available episodes with `[downloaded]` markers for anything already in the log. Enter an episode number or `all` to download everything.

### Cron mode

Checks all shows in `shows.yaml` for new episodes and downloads anything not already logged:

```bash
uv run main.py -c
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--output-dir` | `/mnt/audiobooks` | Root directory for downloads |
| `--shows-file` | `shows.yaml` | Shows list for cron mode |
| `--log-file` | `downloads.csv` | Download log |

## shows.yaml

Example yaml:

```yaml
- title: uncanny
  url: https://www.bbc.co.uk/sounds/brand/m0010x7c
  media: radio

- title: in-our-time
  url: https://www.bbc.co.uk/sounds/brand/b006qykl
  media: podcast
```

`title` becomes the folder name under `output-dir` and should match how your media server identifies the show.

## Cron setup

To keep your shows up-to-date, create a cron job:

```bash
crontab -e
```

`0 6 * * * cd /home/ed/bbc-sounds-downloader && uv run main.py -c`

Downloads are logged to `downloads.csv` with timestamp, show, series, episode, and URL. Any media server reading this log can use the timestamp to surface a NEW badge for recently downloaded shows.

## File layout

{output-dir}/{media-type}/{show-title}/{series}/Episode Title.mp3

