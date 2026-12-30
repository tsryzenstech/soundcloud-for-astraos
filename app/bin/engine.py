#!/usr/bin/env python3
"""The engine of SoundCloud (for astraOS): asked and answered in lines of JSON over a pipe.

{"id": 1, "do": "search", "q": "…"} comes in, {"id": 1, "is": …} or {"id": 1, "wrong": "…"} goes out.
It finds its way to SoundCloud with yt-dlp, as a visitor without an account, and keeps nothing on the disk but
the number that SoundCloud gives to visitors.
"""
import json, os, re, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "yt-dlp"))
import yt_dlp

lock, way = threading.Lock(), threading.Lock()


class Quiet:
    def debug(self, s): pass
    info = debug
    def warning(self, s): pass
    def error(self, s): pass


KEEP = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "soundcloud-for-astraos")
ytdl = yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "cachedir": KEEP, "logger": Quiet(), "socket_timeout": 15, "retries": 1, "extractor_retries": 1})
ie = ytdl.get_info_extractor("Soundcloud"); ready = False


def tell(o):
    with lock: sys.stdout.write(json.dumps(o, ensure_ascii=False) + "\n"); sys.stdout.flush()


def api(p, full=False, **q):
    global ready
    with way:
        if not ready: ie.initialize(); ready = True
    return ie._call_api(p if full else "https://api-v2.soundcloud.com/" + p, p, query=q, headers=ie._HEADERS)


def art(u, z=300): return re.sub(r"-(large|t\d+x\d+|original)\.", f"-t{z}x{z}.", u or "")


def user(u): return {"kind": "user", "id": u["id"], "who": u.get("username") or "", "face": art(u.get("avatar_url"), 200) if "default_avatar" not in (u.get("avatar_url") or "") else "", "fans": u.get("followers_count") or 0, "songs": u.get("track_count") or 0, "sure": bool(u.get("verified")), "place": ", ".join(x for x in (u.get("city"), u.get("country_code")) if x), "url": u.get("permalink_url")}


def track(t):
    u = t.get("user") or {}; m = t.get("publisher_metadata") or {}
    return {"kind": "track", "id": t["id"], "title": t.get("title") or "", "who": u.get("username") or "", "whoId": u.get("id"), "by": m.get("artist") or "", "pic": art(t.get("artwork_url") or u.get("avatar_url")), "long": (t.get("full_duration") or t.get("duration") or 0) / 1000, "plays": t.get("playback_count") or 0, "likes": t.get("likes_count") or 0, "words": t.get("comment_count") or 0, "wave": t.get("waveform_url") or "", "genre": t.get("genre") or "", "at": t.get("display_date") or t.get("created_at"), "part": t.get("policy") == "SNIP", "shut": t.get("policy") == "BLOCK" or t.get("streamable") is False, "url": t.get("permalink_url") or ""}


def batch(p):
    u = p.get("user") or {}; t = p.get("tracks") or []; pic = p.get("artwork_url") or p.get("calculated_artwork_url") or next((x.get("artwork_url") for x in t if x.get("artwork_url")), "") or u.get("avatar_url")
    return {"kind": "list", "id": str(p.get("id") or p.get("urn") or ""), "title": p.get("title") or p.get("short_title") or "", "who": u.get("username") or "", "whoId": u.get("id"), "pic": art(pic), "count": p.get("track_count") or len(t), "long": (p.get("duration") or 0) / 1000, "album": bool(p.get("is_album")), "likes": p.get("likes_count") or 0, "about": p.get("description") or "", "url": p.get("permalink_url") or ""}


def any_(x):
    k = x.get("kind")
    if k == "track": return track(x)
    if k == "user": return user(x)
    if k in ("playlist", "system-playlist"): return batch(x)
    if k in ("like", "track-repost", "playlist-repost", "playlist-like", "track-like"): return any_(x.get("track") or x.get("playlist") or {})
    return any_(x["track"]) if x.get("track") else any_(x["playlist"]) if x.get("playlist") else None


def all_(l): return [y for y in map(any_, l or []) if y]


def full(l):
    """Playlists come with only the first songs written out; the others by their numbers."""
    need = [t["id"] for t in l if "title" not in t]; got = {t["id"]: t for t in l if "title" in t}
    for i in range(0, len(need), 50):
        for t in api("tracks", ids=",".join(map(str, need[i:i + 50]))): got[t["id"]] = t
    return [track(got[t["id"]]) for t in l if t["id"] in got]


def home():
    def sets():
        o = []
        for s in api("mixed-selections", limit=12).get("collection") or []:
            l = all_((s.get("items") or {}).get("collection"))
            if l: o.append({"title": s.get("title") or "", "about": s.get("description") or "", "list": l})
        return o
    def songs(k): return [track(x["track"]) for x in api("charts", kind=k, genre="soundcloud:genres:all-music", limit=30).get("collection") or [] if x.get("track")]
    with ThreadPoolExecutor(3) as p:
        a, b, c = p.submit(sets), p.submit(songs, "trending"), p.submit(songs, "top"); r = {}
        for k, f in (("sets", a), ("new", b), ("top", c)):
            try: r[k] = f.result()
            except Exception as e:
                if k == "sets": bad = e
                r[k] = []
    if not any(r.values()): raise bad
    return r


def search(q, k="", next_=""):
    r = api(next_, True) if next_ else api("search" + (f"/{k}" if k else ""), q=q, limit=30)
    return {"list": all_(r.get("collection")), "next": r.get("next_href"), "total": r.get("total_results")}


def of(i, k, next_=""):
    p = {"tracks": f"users/{i}/tracks", "top": f"users/{i}/toptracks", "albums": f"users/{i}/albums", "lists": f"users/{i}/playlists_without_albums", "again": f"stream/users/{i}/reposts", "likes": f"users/{i}/likes"}[k]
    r = api(next_, True) if next_ else api(p, limit=30); return {"list": all_(r.get("collection")), "next": r.get("next_href")}


def who(i):
    u = api(f"users/{i}"); v = (((u.get("visuals") or {}).get("visuals")) or [{}])[0].get("visual_url") or ""
    links = []
    try: links = [{"name": l.get("title") or l.get("network"), "url": l["url"]} for l in api(f"users/soundcloud:users:{i}/web-profiles") if l.get("url", "").startswith("https://")]
    except Exception: pass
    return {**user(u), "face": art(u.get("avatar_url"), 500), "wide": v, "about": u.get("description") or "", "follows": u.get("followings_count") or 0, "links": links}


def list_(i):
    p = api(("system-playlists/" if i.startswith("soundcloud:") else "playlists/") + i); return {**batch(p), "list": full(p.get("tracks") or []), "genre": p.get("genre") or "", "at": p.get("display_date") or p.get("created_at")}


def look(u):
    """An address of SoundCloud that was put where one searches."""
    return any_(api("resolve", url=u))


def wave(u, n=150):
    if not re.match(r"https://wave\.sndcdn\.com/", u): return []
    r = json.loads(urllib.request.urlopen(urllib.request.Request(u.replace(".png", ".json"), headers={"User-Agent": "soundcloud-for-astraos/1.0"}), timeout=12).read()); s = r["samples"]; top = max(s) or 1; k = len(s) / n
    return [round((sum(p) / len(p) / top) ** 1.7, 3) for p in (s[int(i * k):max(int(i * k) + 1, int((i + 1) * k))] for i in range(n))]


def said(i): return [{"id": c["id"], "at": (c.get("timestamp") or 0) / 1000, "text": c.get("body") or "", "when": c.get("created_at"), "who": c["user"].get("username") or "", "whoId": c["user"]["id"], "face": "" if "default_avatar" in (c["user"].get("avatar_url") or "") else art(c["user"].get("avatar_url"), 120)} for c in api(f"tracks/{i}/comments", threaded=0, filter_replies=0, limit=100).get("collection") or [] if c.get("user")]


def play(i):
    t = api(f"tracks/{i}"); l = [c for c in (t.get("media") or {}).get("transcodings") or [] if c["format"]["protocol"] in ("progressive", "hls")]
    if not l: raise ValueError("SoundCloud plays this only on its own site")
    l.sort(key=lambda c: (c.get("quality") != "hq", "aac" not in c["preset"], c["format"]["protocol"] != "progressive", "opus" in c["preset"]))
    for c in l[:3]:
        try: r = api(c["url"], True, track_authorization=t.get("track_authorization") or "")
        except Exception as e: bad = e; continue
        if r and r.get("url"): return {"url": r["url"], "part": bool(c.get("snipped")), "how": c["preset"], "track": track(t), "about": t.get("description") or "", "tags": tags(t.get("tag_list") or "")}
    raise bad


def tags(s): return [a or b for a, b in re.findall(r'"([^"]+)"|(\S+)', s)][:12]


DO = {"home": lambda q: home(), "search": lambda q: search(q.get("q"), q.get("k") or "", q.get("next") or ""), "words": lambda q: [x["output"] for x in api("search/queries", q=q["q"], limit=8).get("collection") or []], "of": lambda q: of(q["i"], q["k"], q.get("next") or ""), "who": lambda q: who(q["i"]), "list": lambda q: list_(q["i"]), "look": lambda q: look(q["u"]), "wave": lambda q: wave(q["u"], q.get("n") or 150), "said": lambda q: said(q["i"]), "play": lambda q: play(q["i"]), "like": lambda q: all_(api(f"tracks/{q['i']}/related", limit=20).get("collection"))}


def answer(q):
    try: tell({"id": q.get("id"), "is": DO[q["do"]](q)})
    except Exception as e: tell({"id": q.get("id"), "wrong": re.sub(r"\x1b\[[0-9;]*m|^ERROR: |\[[\w:]+\] ", "", str(e)).split("; please report")[0][:300] or type(e).__name__})


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as p:
        for l in sys.stdin:
            try: q = json.loads(l)
            except ValueError: continue
            p.submit(answer, q)
        p.shutdown(wait=False, cancel_futures=True); os._exit(0)
