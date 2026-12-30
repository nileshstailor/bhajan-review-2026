/* Bhajan Sangrah 2026 performances. Loaded from customizations/BhajanPerformances.js. */
(function () {
  "use strict";

  if (window.BS2026_CUSTOMIZATION) return;
  window.BS2026_CUSTOMIZATION = true;

  var DATA_URL = window.BS2026_DATA || "https://nileshstailor.github.io/bhajan-review-2026/performances/data.json";
  var DATA_PAGE = "2026 song performances data";
  var LOGIN = "/index.php?title=Special:UserLogin&returnto=2026_song_performances";

  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }

  function mount() {
    return document.getElementById("bs-2026-performances");
  }

  function loggedIn() {
    return Boolean(window.mw && mw.config && mw.config.get("wgUserName"));
  }

  function esc(value) {
    return String(value || "").replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  function fmtTime(sec) {
    sec = Math.max(0, sec | 0);
    var h = Math.floor(sec / 3600);
    var m = Math.floor((sec % 3600) / 60);
    var s = sec % 60;
    if (h) return h + ":" + String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
    return m + ":" + String(s).padStart(2, "0");
  }

  function yt(play) {
    var base = "https://www.youtube.com/watch?v=" + encodeURIComponent(play.video);
    return play.t == null ? base : base + "&t=" + play.t + "s";
  }

  function render(root, data) {
    var filter = "all";
    var church = "";
    var q = "";
    var churches = {};
    data.catalog.forEach(function (song) {
      song.plays.forEach(function (play) { churches[play.church] = true; });
    });
    var churchNames = Object.keys(churches).sort();

    root.innerHTML =
      '<div class="bs26">' +
        "<style>" +
          ".bs26{font:15px/1.4 Segoe UI,system-ui,sans-serif;color:#1d1a17}" +
          ".bs26 .bar{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 10px}" +
          ".bs26 button,.bs26 input,.bs26 select{font:inherit;border:1px solid #e4ddd4;background:#fff;border-radius:8px;padding:6px 10px}" +
          ".bs26 button.on{background:#1d1a17;color:#fff}" +
          ".bs26 details{border-bottom:1px solid #e4ddd4;background:#fff}" +
          ".bs26 summary{cursor:pointer;display:grid;grid-template-columns:3rem 1fr auto;gap:8px;padding:10px 4px;list-style:none}" +
          ".bs26 summary::-webkit-details-marker{display:none}" +
          ".bs26 .gu,.bs26 .meta{color:#6d665e;font-weight:400}" +
          ".bs26 .plays{padding:0 4px 12px 3.2rem}" +
          ".bs26 a{color:#1d1a17}" +
          ".bs26 a.num{font-weight:700;text-decoration:underline}" +
        "</style>" +
        '<p class="meta" id="bs26-sum"></p>' +
        '<div class="bar">' +
          '<button type="button" data-filter="all" class="on">All</button>' +
          '<button type="button" data-filter="sung">Sung</button>' +
          '<button type="button" data-filter="unsung">Not sung</button>' +
          '<select id="bs26-church"><option value="">All churches</option>' +
            churchNames.map(function (name) { return '<option value="' + esc(name) + '">' + esc(name) + "</option>"; }).join("") +
          "</select>" +
          '<input id="bs26-q" type="search" placeholder="Song number or title"/>' +
        "</div>" +
        '<div id="bs26-list"></div>' +
        '<p class="meta">Sung means a distinctive Bhajan Sangrah line was heard in the service audio. The announced number alone is not enough. A time marked ~ is a close lyric match.</p>' +
      "</div>";

    function draw() {
      var list = root.querySelector("#bs26-list");
      var rows = data.catalog.filter(function (song) {
        if (filter === "sung" && !song.sung) return false;
        if (filter === "unsung" && song.sung) return false;
        if (church && !song.plays.some(function (p) { return p.church === church; })) return false;
        if (q) {
          if (/^\d+$/.test(q)) {
            var num = String(song.n);
            if (num !== q && num.indexOf(q) !== 0) return false;
          } else {
            var hay = [song.n, song.title, song.gu, song.first].join(" ").toLowerCase();
            if (hay.indexOf(q) === -1) return false;
          }
        }
        return true;
      });
      root.querySelector("#bs26-sum").textContent =
        data.sung + " sung · " + data.unsung + " not identified · showing " + rows.length;
      list.innerHTML = rows.map(function (song) {
        var plays = church ? song.plays.filter(function (p) { return p.church === church; }) : song.plays;
        var body;
        if (!song.sung) {
          body = '<div class="meta">Not identified in the 2026 service audio.</div>';
        } else {
          body = plays.map(function (play) {
            var stamp = play.t == null ? "Watch" : ((play.precision === "approx" ? "~" : "") + fmtTime(play.t));
            return "<div><div>" + esc(play.church) + " · " + esc(play.date || "Date not in title") + "</div>" +
              '<div class="meta">' + esc(play.title) + "</div>" +
              '<div><a href="' + yt(play) + '" target="_blank" rel="noopener">' + stamp + " · YouTube</a></div></div>";
          }).join("");
        }
        return "<details><summary><a class=\"num\" href=\"/index.php?title=" + song.n + "\">" + song.n + "</a><span>" + esc(song.title) +
          '<div class="gu">' + esc(song.gu) + "</div></span><span>" +
          (song.sung ? plays.length : "Not sung") + "</span></summary><div class=\"plays\">" + body + "</div></details>";
      }).join("") || '<p class="meta">No songs match this filter.</p>';
      list.querySelectorAll("a.num").forEach(function (link) {
        link.addEventListener("click", function (event) { event.stopPropagation(); });
      });
    }

    root.querySelectorAll("button[data-filter]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        filter = btn.getAttribute("data-filter");
        root.querySelectorAll("button[data-filter]").forEach(function (other) {
          other.classList.toggle("on", other === btn);
        });
        draw();
      });
    });
    root.querySelector("#bs26-church").addEventListener("change", function (e) {
      church = e.target.value;
      draw();
    });
    root.querySelector("#bs26-q").addEventListener("input", function (e) {
      q = e.target.value.trim().toLowerCase();
      draw();
    });
    draw();
  }

  function boot() {
    var root = mount();
    if (!root) return;
    if (!loggedIn()) {
      root.innerHTML = 'Log in to see the 2026 song list. <a href="' + LOGIN + '">Log in</a>';
      return;
    }
    var dataRequest;
    if (location.hostname.indexOf("bhajansangrah.com") !== -1) {
      var api = "/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&formatversion=2&titles=" +
        encodeURIComponent(DATA_PAGE);
      dataRequest = fetch(api, { credentials: "same-origin" })
        .then(function (res) { return res.json(); })
        .then(function (payload) {
          var page = payload.query && payload.query.pages && payload.query.pages[0];
          var text = page && page.revisions && page.revisions[0] && page.revisions[0].slots.main.content;
          if (!text) throw new Error("missing data");
          text = text.replace(/^\s*<nowiki>/i, "").replace(/<\/nowiki>\s*$/i, "");
          return JSON.parse(text);
        });
    } else {
      dataRequest = fetch(DATA_URL, { credentials: "omit" }).then(function (res) { return res.json(); });
    }
    dataRequest
      .then(function (data) { render(root, data); })
      .catch(function () {
        root.textContent = "The 2026 song list could not be loaded.";
      });
  }

  ready(boot);
  // Common.js may still contain the older song-list script. Re-apply if that
  // older script renders after this one and replaces the song-number links.
  setTimeout(function () {
    var root = mount();
    if (root && loggedIn() && !root.querySelector("a.num")) boot();
  }, 1200);
})();
