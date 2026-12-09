// "Find a school" box: filters the list in school-search.json in the browser.
(function () {
  var MAX = 8;

  function norm(text) {
    return text
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .replace(/[^a-z0-9]+/g, " ")
      .trim();
  }

  function setUp(box) {
    var input = box.querySelector("input");
    var list = box.querySelector(".school-search-results");
    var base = box.getAttribute("data-base") || "./";
    var rows = null;
    var loading = null;
    var active = -1;

    function load() {
      if (!loading) {
        loading = fetch(base + "school-search.json")
          .then(function (response) {
            return response.json();
          })
          .then(function (data) {
            rows = data.map(function (row) {
              row.words = norm(row.n + " " + row.s + " " + row.p).split(" ");
              row.short = norm(row.s);
              return row;
            });
          })
          .catch(function () {
            rows = [];
          });
      }
      return loading;
    }

    // Every word typed must start some word of the school's name, short name or place.
    function search(query) {
      var terms = norm(query).split(" ").filter(Boolean);
      if (!terms.length) return [];
      var joined = terms.join(" ");
      return rows
        .filter(function (row) {
          return terms.every(function (term) {
            return row.words.some(function (word) {
              return word.indexOf(term) === 0;
            });
          });
        })
        .map(function (row) {
          var score = row.short === joined ? 0 : row.short.indexOf(joined) === 0 ? 1 : 2;
          return { row: row, score: score };
        })
        .sort(function (a, b) {
          return a.score - b.score || a.row.t.localeCompare(b.row.t) || a.row.n.localeCompare(b.row.n);
        })
        .slice(0, MAX)
        .map(function (item) {
          return item.row;
        });
    }

    function close() {
      list.hidden = true;
      list.textContent = "";
      active = -1;
      input.setAttribute("aria-expanded", "false");
    }

    function render() {
      var query = input.value;
      list.textContent = "";
      active = -1;
      if (!norm(query)) {
        close();
        return;
      }
      var found = search(query);
      found.forEach(function (row) {
        var item = document.createElement("li");
        item.setAttribute("role", "option");
        var link = document.createElement("a");
        link.href = base + row.u;
        var name = document.createElement("strong");
        name.textContent = row.n;
        var detail = document.createElement("span");
        detail.textContent = row.t + " · " + row.v;
        link.appendChild(name);
        if (row.l) {
          var badge = document.createElement("em");
          badge.textContent = "Sample letter";
          link.appendChild(badge);
        }
        link.appendChild(detail);
        item.appendChild(link);
        list.appendChild(item);
      });
      if (!found.length) {
        var none = document.createElement("li");
        none.className = "school-search-empty";
        none.appendChild(document.createTextNode("No guide for that school yet. Browse "));
        var colleges = document.createElement("a");
        colleges.href = base + "schools/";
        colleges.textContent = "all colleges";
        none.appendChild(colleges);
        none.appendChild(document.createTextNode(" or "));
        var medical = document.createElement("a");
        medical.href = base + "medical-schools/";
        medical.textContent = "all medical schools";
        none.appendChild(medical);
        none.appendChild(document.createTextNode("."));
        list.appendChild(none);
      }
      list.hidden = false;
      input.setAttribute("aria-expanded", "true");
    }

    function update() {
      load().then(render);
    }

    function move(step) {
      var links = list.querySelectorAll("li[role=option] a");
      if (!links.length) return;
      active = (active + step + links.length) % links.length;
      Array.prototype.forEach.call(links, function (link, index) {
        link.parentNode.classList.toggle("is-active", index === active);
      });
      links[active].scrollIntoView({ block: "nearest" });
    }

    input.addEventListener("focus", load);
    input.addEventListener("input", update);
    input.addEventListener("keydown", function (event) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        move(1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        move(-1);
      } else if (event.key === "Enter") {
        var links = list.querySelectorAll("li[role=option] a");
        if (links.length) {
          event.preventDefault();
          window.location.href = links[active < 0 ? 0 : active].href;
        }
      } else if (event.key === "Escape") {
        close();
      }
    });
    document.addEventListener("click", function (event) {
      if (!box.contains(event.target)) close();
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll("[data-school-search]"), setUp);
})();
