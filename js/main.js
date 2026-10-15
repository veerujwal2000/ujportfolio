/* =====================================================================
   Ujwal Jain - Marriage Biodata
   Menu, scroll effects, auto age, photo album (mosaic) and photo viewer.
   ===================================================================== */

(function () {
  "use strict";

  document.documentElement.classList.remove("no-js");

  var BIRTH_DATE = new Date(2000, 8, 8); // 08 September 2000 (months start at 0)

  // How often a photo gets a big tile. These numbers make the rows come out even:
  // 3 columns (laptop) -> photos 1, 7, 13, ... (big tile alternates left / right)
  // 2 columns (phone)  -> photos 1, 8, 15, ...
  var BIG_TILE_EVERY = { 3: 6, 2: 7 };

  /* --------------------------- Age (always up to date) --------------------------- */
  function updateAge() {
    var today = new Date();
    var age = today.getFullYear() - BIRTH_DATE.getFullYear();
    var hadBirthday =
      today.getMonth() > BIRTH_DATE.getMonth() ||
      (today.getMonth() === BIRTH_DATE.getMonth() && today.getDate() >= BIRTH_DATE.getDate());
    if (!hadBirthday) age -= 1;

    document.querySelectorAll("[data-age]").forEach(function (el) {
      el.textContent = age;
    });

    var year = document.getElementById("year");
    if (year) year.textContent = today.getFullYear();
  }

  /* --------------------------- Top bar & menu --------------------------- */
  function initTopbar() {
    var topbar = document.getElementById("topbar");
    var toggle = document.getElementById("navToggle");
    var nav = document.getElementById("siteNav");

    function onScroll() {
      topbar.classList.toggle("is-scrolled", window.scrollY > 20);
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();

    function setMenu(open) {
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      nav.classList.toggle("is-open", open);
      topbar.classList.toggle("is-menu-open", open);
    }

    toggle.addEventListener("click", function () {
      setMenu(toggle.getAttribute("aria-expanded") !== "true");
    });

    nav.addEventListener("click", function (e) {
      if (e.target.closest("a")) setMenu(false);
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") setMenu(false);
    });

    // Highlight the menu link of the section currently on screen
    var links = nav.querySelectorAll('a[href^="#"]');
    if (!("IntersectionObserver" in window)) return;
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        links.forEach(function (link) {
          link.classList.toggle("is-active", link.getAttribute("href") === "#" + entry.target.id);
        });
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    links.forEach(function (link) {
      var section = document.querySelector(link.getAttribute("href"));
      if (section) spy.observe(section);
    });
  }

  /* --------------------------- Fade-in on scroll --------------------------- */
  var revealObserver = null;

  function reveal(el) {
    if (revealObserver) revealObserver.observe(el);
    else el.classList.add("is-visible");
  }

  function initReveal() {
    if ("IntersectionObserver" in window) {
      revealObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            revealObserver.unobserve(entry.target);
          }
        });
      }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    }
    document.querySelectorAll(".reveal").forEach(reveal);
  }

  /* --------------------------- Album (mosaic) --------------------------- */
  var album = [];
  var mosaic = null;
  var layoutCols = 0;

  function isLandscape(photo) {
    return photo.w && photo.h && photo.w > photo.h * 1.15;
  }

  // Give each tile its size for the current number of columns
  function layoutMosaic() {
    var cols = parseInt(getComputedStyle(mosaic).getPropertyValue("--cols"), 10) || 3;
    if (cols === layoutCols) return;
    layoutCols = cols;

    var every = BIG_TILE_EVERY[cols] || 7;
    var tiles = mosaic.querySelectorAll(".mosaic__item");
    tiles.forEach(function (tile, i) {
      var block = i / every;
      tile.className = "mosaic__item" + (tile.classList.contains("is-visible") ? " is-visible" : "");
      if (i % every === 0) {
        tile.classList.add("mosaic__item--big");
        if (cols === 3 && block % 2 === 1) tile.classList.add("mosaic__item--big-right");
      } else if (isLandscape(album[i])) {
        tile.classList.add("mosaic__item--wide");
      }
    });
    fixLastRow(tiles, cols);
  }

  // If the last row isn't full, stretch its photos (2 photos share the row)
  // or centre a single photo, so the album never ends with an empty gap.
  function fixLastRow(tiles, cols) {
    // offset* values ignore the fade-in movement, so tiles line up exactly
    var box = { width: mosaic.clientWidth };
    var rects = Array.prototype.map.call(tiles, function (t) {
      return { bottom: t.offsetTop + t.offsetHeight, width: t.offsetWidth };
    });
    var bottom = Math.max.apply(null, rects.map(function (r) { return r.bottom; }));

    var lastRow = [];
    var used = 0;
    rects.forEach(function (r, i) {
      if (Math.abs(r.bottom - bottom) < 2) {
        lastRow.push(i);
        used += r.width;
      }
    });
    var gap = parseFloat(getComputedStyle(mosaic).columnGap) || 0;
    if (used + (lastRow.length - 1) * gap >= box.width - 4) return; // row is already full

    var onlyNormal = lastRow.every(function (i) {
      return !/--(big|wide)/.test(tiles[i].className);
    });
    if (!onlyNormal) return;

    if (lastRow.length === 1) {
      tiles[lastRow[0]].classList.add("mosaic__item--center");
    } else if (lastRow.length === 2 && cols === 3) {
      lastRow.forEach(function (i) { tiles[i].classList.add("mosaic__item--half"); });
    }
  }

  function initAlbum() {
    var data = window.PHOTOS || {};
    mosaic = document.getElementById("mosaic");
    album = data.album || [];

    if (data.main && data.main.src) {
      document.getElementById("heroPhoto").src = data.main.src;
    }

    if (!album.length) {
      document.getElementById("mosaicEmpty").hidden = false;
      return;
    }

    var fragment = document.createDocumentFragment();
    album.forEach(function (photo, i) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "mosaic__item";
      button.setAttribute("aria-label", "Open photo " + (i + 1) + " of " + album.length);
      button.dataset.index = i;

      var img = document.createElement("img");
      img.src = photo.src;
      img.alt = "Ujwal Jain - photo " + (i + 1);
      img.loading = "lazy";
      img.decoding = "async";
      if (photo.w && photo.h) {
        img.width = photo.w;
        img.height = photo.h;
      }

      button.appendChild(img);
      fragment.appendChild(button);
    });
    mosaic.appendChild(fragment);
    layoutMosaic();

    // Re-arrange when the screen switches between phone and laptop layout
    var resizeTimer;
    window.addEventListener("resize", function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(layoutMosaic, 150);
    });

    mosaic.querySelectorAll(".mosaic__item").forEach(reveal);

    mosaic.addEventListener("click", function (e) {
      var tile = e.target.closest(".mosaic__item");
      if (tile) openLightbox(Number(tile.dataset.index));
    });
  }

  /* --------------------------- Photo viewer --------------------------- */
  var lb = {};
  var current = 0;
  var lastFocus = null;

  function showPhoto(index) {
    current = (index + album.length) % album.length;
    lb.img.src = album[current].src;
    lb.img.alt = "Ujwal Jain - photo " + (current + 1);
    lb.count.textContent = (current + 1) + " / " + album.length;

    // Load the neighbours in advance so swiping feels instant
    [current + 1, current - 1].forEach(function (n) {
      var p = album[(n + album.length) % album.length];
      if (p) new Image().src = p.src;
    });
  }

  function openLightbox(index) {
    lastFocus = document.activeElement;
    showPhoto(index);
    lb.root.hidden = false;
    document.body.classList.add("is-locked");
    lb.close.focus();
  }

  function closeLightbox() {
    lb.root.hidden = true;
    document.body.classList.remove("is-locked");
    if (lastFocus) lastFocus.focus();
  }

  function initLightbox() {
    lb.root = document.getElementById("lightbox");
    lb.img = document.getElementById("lbImg");
    lb.count = document.getElementById("lbCount");
    lb.close = document.getElementById("lbClose");

    lb.close.addEventListener("click", closeLightbox);
    document.getElementById("lbPrev").addEventListener("click", function () { showPhoto(current - 1); });
    document.getElementById("lbNext").addEventListener("click", function () { showPhoto(current + 1); });

    // Tap on the dark background closes the viewer
    lb.root.addEventListener("click", function (e) {
      if (e.target === lb.root) closeLightbox();
    });

    document.addEventListener("keydown", function (e) {
      if (lb.root.hidden) return;
      if (e.key === "Escape") closeLightbox();
      if (e.key === "ArrowRight") showPhoto(current + 1);
      if (e.key === "ArrowLeft") showPhoto(current - 1);
    });

    // Swipe left / right on phones
    var startX = 0;
    var startY = 0;
    lb.root.addEventListener("touchstart", function (e) {
      startX = e.changedTouches[0].clientX;
      startY = e.changedTouches[0].clientY;
    }, { passive: true });
    lb.root.addEventListener("touchend", function (e) {
      var dx = e.changedTouches[0].clientX - startX;
      var dy = e.changedTouches[0].clientY - startY;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) {
        showPhoto(dx < 0 ? current + 1 : current - 1);
      }
    }, { passive: true });
  }

  /* --------------------------- Start --------------------------- */
  updateAge();
  initTopbar();
  initReveal();
  initAlbum();
  initLightbox();
})();
