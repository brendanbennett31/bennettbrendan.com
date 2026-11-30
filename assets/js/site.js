/* bennettbrendan.com: mobile menu + click-to-load video embeds. No dependencies. */
(function () {
  "use strict";

  /* ---- Mobile menu ---- */
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    var setOpen = function (open, returnFocus) {
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      nav.classList.toggle("is-open", open);
      document.body.classList.toggle("nav-open", open);
      if (open) {
        var first = nav.querySelector("a");
        if (first) first.focus();
      } else if (returnFocus) {
        toggle.focus();
      }
    };
    toggle.addEventListener("click", function () {
      setOpen(toggle.getAttribute("aria-expanded") !== "true", false);
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") setOpen(false, true);
    });
    nav.addEventListener("click", function (ev) {
      if (ev.target.closest("a")) setOpen(false, false);
    });
    // Close the menu if keyboard focus moves outside it (e.g. tabbing past the last link).
    document.addEventListener("focusin", function (ev) {
      if (toggle.getAttribute("aria-expanded") === "true" &&
          !nav.contains(ev.target) && ev.target !== toggle) {
        setOpen(false, false);
      }
    });
    window.matchMedia("(min-width: 960px)").addEventListener("change", function (mq) {
      if (mq.matches) setOpen(false, false);
    });
  }

  /* ---- Video facades: swap the poster for the player only when clicked ---- */
  document.addEventListener("click", function (ev) {
    var link = ev.target.closest(".video-facade");
    if (!link || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    ev.preventDefault();
    var frame = document.createElement("div");
    frame.className = "video-frame";
    var iframe = document.createElement("iframe");
    iframe.src = link.getAttribute("data-embed");
    iframe.title = link.getAttribute("data-title") || "Video";
    iframe.allow = "autoplay; fullscreen; picture-in-picture; encrypted-media";
    iframe.allowFullscreen = true;
    frame.appendChild(iframe);
    link.replaceWith(frame);
    iframe.focus();
  });
  /* ---- Film grain ----
     Real grain is different in every frame, so instead of moving one noise image around
     (which the eye reads as a sliding pattern), we draw a handful of independent noise
     frames once and swap between them at film speed, each at a random offset.
     Each speck is one device pixel (fine and sharp, like the original site's grain), and
     the layer uses an overlay blend so it shows most in the mid-tones, like film.
     With reduced motion we show one still frame; without JS, CSS shows a static PNG. */
  (function () {
    var SIZE = 256, FRAMES = 12, FPS = 24;
    var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var dpr = Math.min(window.devicePixelRatio || 1, 3);

    function makeFrame() {
      var c = document.createElement("canvas");
      c.width = c.height = SIZE;
      var ctx = c.getContext("2d"), img = ctx.createImageData(SIZE, SIZE), d = img.data;
      for (var i = 0; i < SIZE * SIZE; i++) {
        // roughly Gaussian: the sum of three uniform randoms
        var n = Math.random() + Math.random() + Math.random() - 1.5;
        var g = Math.max(0, Math.min(255, 128 + n * 90));
        d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = g;
        d[i * 4 + 3] = 255;
      }
      ctx.putImageData(img, 0, 0);
      return c;
    }

    var layer = document.createElement("div");
    layer.className = "grain";
    layer.setAttribute("aria-hidden", "true");
    layer.style.backgroundSize = (SIZE / dpr) + "px " + (SIZE / dpr) + "px";
    var urls = [];
    var count = still ? 1 : FRAMES;
    // Draw one frame per idle moment so the page never stalls while the grain is made.
    var idle = window.requestIdleCallback || function (fn) { return setTimeout(fn, 50); };
    function addFrame() {
      makeFrame().toBlob(function (blob) {
        if (blob) {
          urls.push(URL.createObjectURL(blob));
          if (urls.length === 1) {
            layer.style.backgroundImage = "url(" + urls[0] + ")";
            document.body.appendChild(layer);
            if (!still) requestAnimationFrame(tick);
          }
        }
        if (urls.length < count) idle(addFrame);
      });
    }
    idle(addFrame);

    var last = 0, current = 0;
    function tick(now) {
      if (now - last >= 1000 / FPS && urls.length > 1) {
        last = now;
        var next = Math.floor(Math.random() * (urls.length - 1));
        if (next >= current) next++;  // never show the same frame twice in a row
        current = next;
        layer.style.backgroundImage = "url(" + urls[current] + ")";
        layer.style.backgroundPosition =
          Math.floor(Math.random() * SIZE / dpr) + "px " + Math.floor(Math.random() * SIZE / dpr) + "px";
      }
      requestAnimationFrame(tick);
    }
  })();
})();
