/* Calendar subscription page: fill in the feed URL from the visible origin and copy it. */
(function () {
  "use strict";
  var input = document.getElementById("calendar-feed-url");
  if (!input) return;
  var copy = document.getElementById("copy-calendar-feed");
  var open = document.getElementById("webcal-calendar-feed");
  var status = document.getElementById("copy-calendar-status");
  var path = input.dataset.feedPath;
  // The browser's origin, never an internal reverse-proxy host.
  var url = window.location.origin + path;
  input.value = url;
  open.href = "webcal://" + window.location.host + path;

  function done() { status.textContent = status.dataset.copied; }
  function fallback() { input.focus(); input.select(); document.execCommand("copy"); done(); }
  copy.addEventListener("click", function () {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(url).then(done).catch(fallback);
    } else {
      fallback();
    }
  });
}());
