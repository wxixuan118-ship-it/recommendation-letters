// Copy button and download tracking for model letters on school pages.
(function () {
  function track(name) {
    if (typeof window.gtag === "function") {
      window.gtag("event", name, { page_path: window.location.pathname });
    }
  }

  function copyFallback(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    try {
      document.execCommand("copy");
    } catch (error) {
      /* nothing else to try */
    }
    area.remove();
  }

  document.addEventListener("click", function (event) {
    var download = event.target.closest("[data-letter] a[download]");
    if (download) {
      track("download_model_letter");
      return;
    }
    var button = event.target.closest("[data-copy-letter]");
    if (!button) return;
    var box = button.closest("[data-letter]");
    if (!box) return;
    // Notes ("Why this works") are left out: only the letter's own paragraphs are copied.
    var text = Array.prototype.map
      .call(box.querySelectorAll("[data-letter-line]"), function (line) {
        return line.innerText.trim();
      })
      .join("\n\n");
    var label = button.textContent;
    function done() {
      button.textContent = "Copied";
      window.setTimeout(function () {
        button.textContent = label;
      }, 1800);
      track("copy_model_letter");
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () {
        copyFallback(text);
        done();
      });
    } else {
      copyFallback(text);
      done();
    }
  });
})();
