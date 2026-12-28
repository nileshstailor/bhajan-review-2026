# Put the 2026 song list on bhajansangrah.com

The wiki is public to read. A normal wiki page cannot be hidden from logged-out visitors unless the wiki itself requires login. The page below still asks a logged-out visitor to log in, and the list is drawn by JavaScript after that check. Someone who opens the page source can still see the data.

You need an administrator account, because the list has to load from site JavaScript. MediaWiki blocks scripts pasted into an ordinary page.

## Files

- `performances/index.html` and `performances/data.json` are the page.
- `performances/wiki/BhajanPerformances.js` is the wiki script.

## Install

1. Upload `data.json` on the wiki, or keep it on the published copy of this folder.
2. Edit `MediaWiki:Common.js` and `MediaWiki:Mobile.js`.
3. Append the contents of `BhajanPerformances.js`.
4. If the data file is not at the default URL in that script, set `window.BS2026_DATA` to the file URL before the script runs.
5. Create the wiki page `2026 song performances` with this text:

```
<div id="bs-2026-performances">Loading the 2026 song list…</div>
```

6. Open the page while logged out. It should ask you to log in.
7. Log in, reload, and check that song 12 on 27 December 2026 at CNI Rajkot opens YouTube at 2:37.

The same list can be opened from `performances/index.html` without the wiki login check.
