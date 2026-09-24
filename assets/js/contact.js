/* =========================================================================
   Contact form

   FORMSPREE_ID: paste your Formspree form ID here (the part after /f/ in the
   endpoint Formspree gives you, e.g. "xyzabcde" for https://formspree.io/f/xyzabcde).

   While it is empty, "Send message" opens the visitor's email app with the
   message already filled in, addressed to FALLBACK_EMAIL, so nothing is lost.
   ========================================================================= */
var FORMSPREE_ID = "";
var FALLBACK_EMAIL = "brendanbennett31@gmail.com";

(function () {
  "use strict";
  var form = document.getElementById("contact-form");
  if (!form) return;
  form.noValidate = true; // we show our own messages (native validation still works without JS)
  var status = document.getElementById("form-status");
  var button = form.querySelector('button[type="submit"]');
  var fields = {
    name: form.elements.name,
    email: form.elements.email,
    subject: form.elements.subject,
    message: form.elements.message,
    honeypot: form.elements._gotcha
  };

  // Pre-fill the subject from ?subject=... (used by "Request the script" buttons).
  try {
    var pre = new URLSearchParams(window.location.search).get("subject");
    if (pre && !fields.subject.value) fields.subject.value = pre.slice(0, 200);
  } catch (err) { /* old browser: ignore */ }

  status.setAttribute("tabindex", "-1");

  function setStatus(text, kind) {
    status.textContent = text;
    status.className = "form-status" + (kind ? " is-" + kind : "");
  }

  // Move focus to the result message (the submit button may be disabled while sending,
  // which would otherwise drop keyboard focus to the top of the page).
  function announce(text, kind) {
    setStatus(text, kind);
    status.focus();
  }

  function clearError(input) {
    input.removeAttribute("aria-invalid");
    var err = document.getElementById(input.id + "-error");
    if (err) err.remove();
    input.removeAttribute("aria-describedby");
  }

  function showError(input, text) {
    clearError(input);
    input.setAttribute("aria-invalid", "true");
    var p = document.createElement("p");
    p.className = "field-error";
    p.id = input.id + "-error";
    p.textContent = text;
    input.insertAdjacentElement("afterend", p);
    input.setAttribute("aria-describedby", p.id);
  }

  function validate() {
    var firstBad = null;
    var emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(fields.email.value.trim());
    [
      [fields.name, fields.name.value.trim() !== "", "Please enter your name."],
      [fields.email, emailOk, "Please enter a valid email address."],
      [fields.message, fields.message.value.trim() !== "", "Please enter a message."]
    ].forEach(function (check) {
      if (check[1]) { clearError(check[0]); }
      else { showError(check[0], check[2]); firstBad = firstBad || check[0]; }
    });
    if (firstBad) firstBad.focus();
    return !firstBad;
  }

  [fields.name, fields.email, fields.message].forEach(function (input) {
    input.addEventListener("input", function () {
      if (input.getAttribute("aria-invalid") === "true") clearError(input);
    });
  });

  function data() {
    return {
      name: fields.name.value.trim(),
      email: fields.email.value.trim(),
      subject: fields.subject.value.trim() || "Website enquiry",
      message: fields.message.value.trim()
    };
  }

  function openMailto(d) {
    var body = d.message + "\n\n— " + d.name + " (" + d.email + ")";
    var href = "mailto:" + FALLBACK_EMAIL +
      "?subject=" + encodeURIComponent(d.subject) +
      "&body=" + encodeURIComponent(body);
    window.location.href = href;
    announce("Your email app should open with your message ready to send. If it didn't, email " +
      FALLBACK_EMAIL + " directly.", "success");
  }

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    setStatus("", "");
    if (!validate()) {
      setStatus("Please fix the highlighted fields.", "error");
      return;
    }
    // Bots fill in the hidden field; quietly pretend it worked.
    if (fields.honeypot && fields.honeypot.value) {
      form.reset();
      announce("Thanks, your message has been sent.", "success");
      return;
    }
    var d = data();
    if (!FORMSPREE_ID) {
      openMailto(d);
      return;
    }
    announce("Sending…", "");
    button.disabled = true;
    fetch("https://formspree.io/f/" + encodeURIComponent(FORMSPREE_ID), {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ name: d.name, email: d.email, _replyto: d.email, _subject: d.subject,
                             subject: d.subject, message: d.message })
    }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      form.reset();
      button.disabled = false;
      announce("Thanks, your message has been sent.", "success");
    }).catch(function () {
      button.disabled = false;
      announce("Sorry, your message couldn't be sent. Please try again, or email " +
        FALLBACK_EMAIL + " directly.", "error");
    });
  });
})();
