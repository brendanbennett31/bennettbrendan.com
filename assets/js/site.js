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
     frames once and paint a random one, at a random offset, every other screen refresh.
     Each speck is one device pixel (fine and sharp, like the original site's grain), and
     the layers are blended (see site.css) so the grain reads on photos and on cream alike.
     With reduced motion we show one still frame; without JS, CSS shows a static PNG. */
  (function () {
    var SIZE = 256, FRAMES = 16;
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

    // Two canvases share the same noise, redrawn every other screen refresh (30 fps on a 60 Hz
    // screen) with a random frame at a random offset. Steady timing and no image swapping keep
    // the motion smooth.
    //  - .grain sits over the photos with an overlay blend: gentle in shadows, so dark areas
    //    don't sparkle.
    //  - .grain--paper sits under the photos, so it only shows on the cream background, with a
    //    stronger blend that stays visible on a light colour.
    var layers = ["grain", "grain grain--paper"].map(function (cls) {
      var cv = document.createElement("canvas");
      cv.className = cls;
      cv.setAttribute("aria-hidden", "true");
      return cv;
    });
    var ctx = layers[0].getContext("2d");
    var patterns = [], count = still ? 1 : FRAMES, current = -1, last = 0;

    function size() {
      layers.forEach(function (cv) {
        cv.width = Math.ceil(window.innerWidth * dpr);
        cv.height = Math.ceil(window.innerHeight * dpr);
      });
      draw();
    }
    function draw() {
      if (!patterns.length) return;
      var next = Math.floor(Math.random() * patterns.length);
      if (patterns.length > 1 && next === current) next = (next + 1) % patterns.length;
      current = next;
      var ox = Math.floor(Math.random() * SIZE), oy = Math.floor(Math.random() * SIZE);
      layers.forEach(function (cv) {
        var c2 = cv.getContext("2d");
        c2.setTransform(1, 0, 0, 1, ox, oy);
        c2.fillStyle = patterns[current];
        c2.fillRect(-ox, -oy, cv.width, cv.height);
      });
    }
    function tick(now) {
      // 30 ms: every 2nd refresh at 60 Hz, every 4th at 120 Hz. An even cadence avoids judder,
      // and half the refresh rate keeps the grain lively without flickering on the cream.
      if (now - last >= 30) { last = now; draw(); }
      requestAnimationFrame(tick);
    }

    // Draw one noise frame per idle moment so the page never stalls while the grain is made.
    var idle = window.requestIdleCallback || function (fn) { return setTimeout(fn, 50); };
    function addFrame() {
      patterns.push(ctx.createPattern(makeFrame(), "repeat"));
      if (patterns.length === 1) {
        layers.forEach(function (cv) { document.body.appendChild(cv); });
        size();
        window.addEventListener("resize", size);
        if (!still) requestAnimationFrame(tick);
      }
      if (patterns.length < count) idle(addFrame);
    }
    idle(addFrame);
  })();
})();
