import time
import requests

# MusicBrainz asks for a descriptive User-Agent with contact info
HEADERS = {
    "User-Agent": "MyMusicHub/0.1 (nicholaskim.1010@gmail.com)"
}

BASE = "https://musicbrainz.org/ws/2"

def get(path, retries=4, **params):
    params["fmt"] = "json"
    for attempt in range(retries):
        r = requests.get(f"{BASE}/{path}", params=params, headers=HEADERS)
        if r.status_code in (503, 429):
            wait = 2 ** attempt * 2  # 2s, 4s, 8s, 16s
            print(f"Got {r.status_code}, retrying in {wait}s...")
            time.sleep(wait)
            continue
        r.raise_for_status()
        time.sleep(1)  # normal rate limit
        return r.json()
    raise RuntimeError(f"Still failing after {retries} attempts: {path}")


def get_tracklist(title, artist):
    # 1. Find the release group (the album itself)
    rg = get(
        "release-group",
        query=f'releasegroup:"{title}" AND artist:"{artist}" AND primarytype:album',
        limit=1,
    )["release-groups"][0]

    # 2. List its official releases and pick the earliest dated one
    releases = get(
        "release", **{"release-group": rg["id"], "status": "official", "limit": 100}
    )["releases"]
    dated = [r for r in releases if r.get("date")]
    release = min(dated or releases, key=lambda r: r.get("date", "9999"))

    # 3. Fetch that release with its recordings and artist credits
    full = get("release/" + release["id"], inc="recordings+artist-credits")

    tracks = []
    for medium in full["media"]:
        for t in medium["tracks"]:
            tracks.append({
                "number": t["position"],
                "title": t["title"],
                "length_sec": t["length"] // 1000 if t.get("length") else None,
                "recording_mbid": t["recording"]["id"],
                "artist": "".join(
                    c["name"] + c.get("joinphrase", "") for c in t["artist-credit"]
                ),
            })
    return rg, full, tracks

def get_cover_url(release_group_id):
    """Ask the Cover Art Archive for the front cover. Returns a URL or None."""
    url = f"https://coverartarchive.org/release-group/{release_group_id}/front-500"
    r = requests.get(url, headers=HEADERS, allow_redirects=True)
    return r.url if r.status_code == 200 else None


albums_target = [['OK Computer','Radiohead'],['Этажи','Молчат Дома']]

if __name__ == "__main__":
    for album, artist in albums_target:

        rg, release, tracks = get_tracklist(album,artist)
        print(f"{rg['title']} ({release.get('date')}) - release ID {release['id']}\n")
        print(f"  Cover:   {get_cover_url(rg['id'])}")
        for t in tracks:
            mins, secs = divmod(t["length_sec"] or 0, 60)
            print(f"{t['number']:>2}  {t['title']}  ({mins}:{secs:02d})")
