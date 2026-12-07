/* Rapport FOGX – interactions */
(function () {
  "use strict";

  // Barre de progression et bouton "haut de page"
  var bar = document.getElementById("progress");
  var top = document.querySelector(".to-top");
  function onScroll() {
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    bar.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
    top.classList.toggle("show", h.scrollTop > 800);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Sommaire : chapitre actif et sous-parties ouvertes
  var toc = document.getElementById("toc");
  var links = Array.prototype.slice.call(toc.querySelectorAll("a[href^='#']"));
  var byId = {};
  links.forEach(function (a) { byId[decodeURIComponent(a.getAttribute("href").slice(1))] = a; });
  var targets = links
    .map(function (a) { return document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1))); })
    .filter(Boolean);

  function setActive(id) {
    links.forEach(function (a) { a.classList.remove("active"); });
    toc.querySelectorAll("li.open").forEach(function (li) { li.classList.remove("open"); });
    var a = byId[id];
    if (!a) return;
    a.classList.add("active");
    var li = a.closest("ol > li");
    if (li) {
      li.classList.add("open");
      li.querySelector(".lvl1").classList.add("active");
    }
  }

  if ("IntersectionObserver" in window) {
    var visible = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { visible[e.target.id] = e.isIntersecting; });
      for (var i = targets.length - 1; i >= 0; i--) {
        var r = targets[i].getBoundingClientRect();
        if (r.top < window.innerHeight * 0.35) { setActive(targets[i].id); return; }
      }
    }, { rootMargin: "-64px 0px -55% 0px", threshold: [0, 1] });
    targets.forEach(function (t) { io.observe(t); });
  }

  // Sommaire mobile
  var toggle = document.getElementById("toc-toggle");
  toggle.addEventListener("click", function () {
    var open = toc.classList.toggle("open");
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  });
  links.forEach(function (a) {
    a.addEventListener("click", function () {
      toc.classList.remove("open");
      toggle.setAttribute("aria-expanded", "false");
    });
  });

  // Visionneuse d'images
  var lb = document.getElementById("lightbox");
  var lbImg = lb.querySelector("img");
  var lbCap = lb.querySelector(".lb-cap");
  document.querySelectorAll("a.zoom").forEach(function (a) {
    a.addEventListener("click", function (ev) {
      ev.preventDefault();
      lbImg.src = a.getAttribute("href");
      lbImg.alt = a.dataset.caption || "";
      lbCap.textContent = a.dataset.caption || "";
      lb.hidden = false;
      document.body.style.overflow = "hidden";
    });
  });
  function closeLb() { lb.hidden = true; lbImg.src = ""; document.body.style.overflow = ""; }
  lb.addEventListener("click", function (ev) { if (ev.target !== lbImg) closeLb(); });
  document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && !lb.hidden) closeLb(); });

  // Inventaire : recherche et filtre par statut
  var inv = document.getElementById("inventaire");
  if (inv) {
    var input = document.getElementById("inv-search");
    var count = document.getElementById("inv-count");
    var chips = inv.querySelectorAll(".chip");
    var rows = Array.prototype.slice.call(inv.querySelectorAll("tbody tr"));
    var filter = "";
    var norm = function (s) { return s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); };
    function apply() {
      var q = norm(input.value.trim());
      var n = 0;
      rows.forEach(function (tr) {
        var ok = (!filter || tr.dataset.statut === filter) && (!q || norm(tr.textContent).indexOf(q) !== -1);
        tr.hidden = !ok;
        if (ok) n++;
      });
      count.textContent = n + " / " + rows.length + " obstacles";
    }
    input.addEventListener("input", apply);
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        chips.forEach(function (x) { x.classList.remove("active"); });
        c.classList.add("active");
        filter = c.dataset.f;
        apply();
      });
    });
    apply();
  }
})();

/* ==== Onglets des chapitres (ajout v2) ==== */
(function () {
  "use strict";
  var courts = {
    "1": "Introduction", "2": "Référentiels", "3": "Méthodologie", "4": "Géodésie",
    "5": "Emprise du levé", "6": "Produits cartographiques", "7": "Inventaire",
    "8": "Cartographie VSS", "9": "Fiches obstacles", "10": "Comparaison 2014",
    "11": "Pentes de piste", "12": "Synthèse", "13": "Recommandations"
  };
  var src = document.querySelectorAll("#toc a.lvl1");
  var topbar = document.querySelector(".topbar");
  if (!src.length || !topbar) return;

  var nav = document.createElement("nav");
  nav.className = "chapter-tabs";
  nav.setAttribute("aria-label", "Chapitres");
  var ol = document.createElement("ol");
  var tabs = [];
  src.forEach(function (a) {
    var n = (a.querySelector(".n") || {}).textContent || "";
    n = n.trim();
    var full = a.textContent.replace(n, "").trim();
    var li = document.createElement("li");
    var t = document.createElement("a");
    t.href = a.getAttribute("href");
    t.title = full;
    t.innerHTML = '<span class="n">' + (n === "·" || !n ? "A" : n) + "</span>" +
      (courts[n] || (n === "·" ? "Annexes" : full));
    li.appendChild(t);
    ol.appendChild(li);
    tabs.push(t);
  });
  nav.appendChild(ol);
  topbar.insertAdjacentElement("afterend", nav);

  var sections = tabs.map(function (t) {
    return document.getElementById(decodeURIComponent(t.getAttribute("href").slice(1)));
  });
  var current = -1;
  function update() {
    var y = window.innerHeight * 0.3, idx = -1;
    sections.forEach(function (s, i) { if (s && s.getBoundingClientRect().top < y) idx = i; });
    if (idx === current) return;
    current = idx;
    tabs.forEach(function (t, i) { t.classList.toggle("active", i === idx); });
    if (idx >= 0) {
      var t = tabs[idx], box = ol.getBoundingClientRect(), r = t.getBoundingClientRect();
      if (r.left < box.left + 30 || r.right > box.right - 30) {
        ol.scrollLeft += r.left - box.left - box.width / 2 + r.width / 2;
      }
    }
  }
  window.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
})();
