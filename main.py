"""Cronnable or interactive bbc sounds downloader - keep up wtih your series' without having to use a stupid app"""

import argparse
import csv
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup


DEFAULT_OUTPUT_DIR = "/mnt/audiobooks"
DEFAULT_SHOWS_FILE = "shows.yaml"
DEFAULT_LOG_FILE = "downloads.csv"


def sounds_to_programmes(url: str) -> str:
    pid = url.rstrip("/").split("/")[-1]
    return f"https://www.bbc.co.uk/programmes/{pid}"


def get_episodes(show_url: str) -> list[tuple[str, str, str]]:
    episodes = []
    page = 1
    while True:
        response = requests.get(f"{show_url}?page={page}")
        if response.status_code != 200:
            break
        soup = BeautifulSoup(response.text, "html.parser")
        cards = soup.find_all("div", {"data-testid": "playableListCard"})
        if not cards:
            break
        for card in cards:
            a_tag = card.find("a", attrs={"aria-label": True})
            if not a_tag:
                continue
            href = str(a_tag.get("href", ""))
            if href.startswith("/"):
                href = "https://www.bbc.co.uk" + href
            aria_label = str(a_tag.get("aria-label", ""))
            parts = aria_label.split(",")
            series = parts[0].strip() if len(parts) >= 2 else "Unknown Series"
            episode = parts[1].strip() if len(parts) >= 2 else "Unknown Episode"
            episodes.append((series, episode, href))
        page += 1
    return episodes


def load_log(log_file: str) -> set[str]:
    """Return set of already-downloaded episode URLs."""
    path = Path(log_file)
    if not path.exists():
        return set()
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        return {row["url"] for row in reader}


def log_download(
    log_file: str, show_title: str, series: str, episode: str, url: str
) -> None:
    path = Path(log_file)
    write_header = not path.exists()
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["timestamp", "show", "series", "episode", "url"]
        )
        if write_header:
            writer.writeheader()
        writer.writerow(
            {
                "timestamp": datetime.now().isoformat(),
                "show": show_title,
                "series": series,
                "episode": episode,
                "url": url,
            }
        )


def download_episode(
    href: str,
    show_title: str,
    series_name: str,
    output_dir: str,
    log_file: str,
    series_ep: str,
    already_downloaded: set[str],
    media_type: str = "audio",
) -> None:
    if href in already_downloaded:
        print(f"  Skipping (already downloaded): {series_ep}")
        return
    target = Path(output_dir) / media_type / show_title / series_name
    target.mkdir(parents=True, exist_ok=True)
    dl_url = sounds_to_programmes(href)
    cmd = [
        "yt-dlp",
        "--newline",
        "--extract-audio",
        "--audio-format",
        "mp3",
        "--audio-quality",
        "0",
        "-o",
        str(target / "%(title)s.%(ext)s"),
        dl_url,
    ]
    result = subprocess.run(cmd)
    if result.returncode == 0:
        log_download(log_file, show_title, series_name, series_ep, href)


def load_shows(shows_file: str) -> list[dict]:
    with open(shows_file) as f:
        return yaml.safe_load(f)


def run_interactive(show_url: str, output_dir: str, log_file: str) -> None:
    show_title = show_url.rstrip("/").split("/")[-1]
    print("Fetching episodes...")
    episodes = get_episodes(show_url)
    if not episodes:
        print("No episodes found.")
        sys.exit(1)
    already_downloaded = load_log(log_file)
    for i, (series, episode, href) in enumerate(episodes):
        marker = " [downloaded]" if href in already_downloaded else ""
        print(f"[{i}] {series} - {episode}{marker}")
    choice = input("\nEnter episode number, or 'all': ").strip()
    if choice == "all":
        for series, episode, href in episodes:
            print(f"\nDownloading: {series} - {episode}")
            download_episode(
                href,
                show_title,
                series,
                output_dir,
                log_file,
                episode,
                already_downloaded,
            )
    else:
        idx = int(choice)
        series, episode, href = episodes[idx]
        print(f"\nDownloading: {series} - {episode}")
        download_episode(
            href, show_title, series, output_dir, log_file, episode, already_downloaded
        )


def run_cron(shows_file: str, output_dir: str, log_file: str) -> None:
    shows = load_shows(shows_file)
    already_downloaded = load_log(log_file)
    for show in shows:
        media_type = show["media"]
        title = show["title"]
        url = show["url"]
        print(f"\nChecking: {title}")
        episodes = get_episodes(url)
        new_episodes = [
            (s, e, h) for s, e, h in episodes if h not in already_downloaded
        ]
        if not new_episodes:
            print("  No new episodes.")
            continue
        for series, episode, href in new_episodes:
            print(f"  Downloading: {series} - {episode}")
            download_episode(
                href,
                title,
                series,
                output_dir,
                log_file,
                episode,
                already_downloaded,
                media_type,
            )
            already_downloaded.add(href)  # avoid re-downloading within same run


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BBC Sounds downloader")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "-i",
        "--interactive",
        metavar="SHOW_URL",
        help="Interactive mode for a single show",
    )
    mode.add_argument(
        "-c",
        "--cron",
        action="store_true",
        help="Cron mode: check all shows in shows.yaml for new episodes",
    )
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--shows-file", default=DEFAULT_SHOWS_FILE)
    parser.add_argument("--log-file", default=DEFAULT_LOG_FILE)
    args = parser.parse_args()

    if args.interactive:
        run_interactive(args.interactive, args.output_dir, args.log_file)
    else:
        run_cron(args.shows_file, args.output_dir, args.log_file)
