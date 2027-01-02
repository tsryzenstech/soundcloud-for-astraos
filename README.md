<img src="app/icon.png" width="96" alt="">

# SoundCloud (for astraOS)

SoundCloud on [astraOS](https://github.com/tnuproject/astraos), drawn by astraOS itself: an app in Lyra with
**Bubble Motion**, no web page and no browser inside.

> **Not affiliated with SoundCloud.** This is an unofficial app. SoundCloud neither made, approves nor supports it.
> SoundCloud and its logo are trademarks of SoundCloud Global Limited & Co. KG; they are used here only to say which
> service the app shows.

## What it does

- Search with suggestions, by song, artist, album and playlist; an address pasted into the field opens at once.
- What is new and in demand, the playlists of SoundCloud's editors, profiles with their songs, albums and reposts.
- The **waves** of every song, with what listeners wrote at their second.
- A queue, shuffle, repeat, similar songs when the list ends, the media keys and the Control Center of astraOS.
- **Likes, playlists of your own, a library, following and history**, kept on this device; on phones one can sign in instead.

## Good to know

- SoundCloud gives its interface for other programs only to paying artists. This app reads what the site gives to
  every visitor, with [yt-dlp](https://github.com/yt-dlp/yt-dlp). SoundCloud's terms do not provide for that.
- Of some songs SoundCloud gives only thirty seconds to those without a subscription. The app says so and gets around
  none of it. It saves no music.

## What it is made with

`app/bin/yt-dlp` is **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** 2026.12.12, unchanged, as its makers publish it (The
Unlicense). [mpv](https://mpv.io), which astraOS brings along, plays the music.

## On phones

The phone version is written in Lyra too (`app/phone/src`), without yt-dlp and without Python: it asks what soundcloud.com asks
for every visitor. Songs go on while the phone is locked, with the player of the lock screen and the Control Center.
Of songs that SoundCloud gives only as previews, it plays the preview and says so.
There [ExoPlayer](https://developer.android.com/media/media3) (AndroidX Media3, Apache-2.0) plays, as part of the player that astraOS
puts around the app.

Since 1.2: a feed of what those one follows put there last, music by its genre, the last searches, a sleep timer, and a cover
that is moved to the side for another song and down to close it.

Since 1.3 one can sign in, on the page of SoundCloud itself within the app: then the feed, the likes, the playlists and whom one
follows are those of the account, comments and reposts go there, and songs of a subscription play whole. Notices, messages,
uploading and following are pages of SoundCloud in the app. The app never sees the password; SoundCloud's terms do not provide
for other apps doing this. Without an account everything stays on the phone, as before.

## Links

Addresses of `soundcloud.com` that are tapped in another app open here: a song plays, a playlist or a profile opens.

## Building

    bash pack.sh OUT.apkg KEY

## Licence

GNU GPL, version 3 or later; yt-dlp under The Unlicense. The icon belongs to SoundCloud and is not covered by it.
