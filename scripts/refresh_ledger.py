"""Refresh the camp ledger counts from GitHub's public API.

python scripts/refresh_ledger.py
Writes assets/profile/ledger.json; then run build_profile.py to redraw the artwork.
No token is needed: it reads only public profile data (unauthenticated limit: 60 requests an hour).
"""

from pathlib import Path
import datetime
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "assets" / "profile" / "ledger.json"
USER = "MadhurSikarwar"
MARKUP = {"HTML", "CSS", "SCSS", "Jupyter Notebook", "Batchfile", "PowerShell", "Shell", "Dockerfile"}


def get(url):
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-ledger"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    user = get(f"https://api.github.com/users/{USER}")
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    counts = {}
    for repo in repos:
        if not repo["fork"] and repo["language"] and repo["language"] not in MARKUP:
            counts[repo["language"]] = counts.get(repo["language"], 0) + 1
    # The profile repository itself is left out: its own daily commits would always make it the latest.
    work = [r for r in repos if not r["fork"] and r["name"] != USER]
    latest = max(work, key=lambda r: r["pushed_at"])
    newest = max(work, key=lambda r: r["created_at"])
    today = datetime.date.today()
    days = (today - datetime.date.fromisoformat(latest["pushed_at"][:10])).days
    when = "Today" if days <= 0 else "Yesterday" if days == 1 else f"{days} days ago"
    ledger = {"public_repos": user["public_repos"], "followers": user["followers"], "since": int(user["created_at"][:4]),
              "languages": [name for name, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]],
              "last_seen": {"repo": latest["name"], "when": when}, "newest": newest["name"],
              "updated": today.strftime("%d %b %Y").lstrip("0")}
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    print("Ledger:", ledger)


if __name__ == "__main__":
    main()
