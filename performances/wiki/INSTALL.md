# Put the 2026 song list on bhajansangrah.com

The wiki is public to read. A normal wiki page cannot be hidden from logged-out visitors unless the wiki itself requires login. The page below still asks a logged-out visitor to log in, and the list is drawn by JavaScript after that check. Someone who opens the page source can still see the data.

You need an administrator account, because the list has to load from site JavaScript. MediaWiki blocks scripts pasted into an ordinary page.

## Files

- `performances/index.html` and `performances/data.json` are the page.
- `performances/wiki/BhajanPerformances.js` is the wiki script.

## Install

1. Save `data.json` as the wiki page `2026 song performances data`. The page text is the JSON only.
2. Upload `BhajanPerformances.js` to the wiki `customizations/` folder.
3. Add `BhajanPerformances.js` to the `bs.customizations2` scripts list in `LocalSettings.php`. Do not paste the script into `MediaWiki:Common.js` or `MediaWiki:Mobile.js`. Those pages are blocked by the host.
4. Create the wiki page `2026 song performances` with this text:

```
<div id="bs-2026-performances">Loading the 2026 song list…</div>
```

6. Open the page while logged out. It should ask you to log in.
7. Log in, reload, and check that song 11 is not marked sung, and that a song 120 YouTube link opens at the listed time.

The same list can be opened from `performances/index.html` without the wiki login check.
