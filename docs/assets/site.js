// Small enhancements: product gallery, collection sort/filter, search.
(function () {
  // product gallery thumbnails
  var main = document.querySelector('[data-gallery]');
  if (main) {
    var thumbs = document.querySelectorAll('[data-thumb]');
    var mark = function (i) {
      thumbs.forEach(function (t) {
        if (+t.dataset.thumb === i) t.setAttribute('aria-current', 'true'); else t.removeAttribute('aria-current');
      });
    };
    thumbs.forEach(function (t) {
      t.addEventListener('click', function () {
        var i = +t.dataset.thumb;
        main.scrollTo({ left: main.clientWidth * i, behavior: 'smooth' });
        mark(i);
      });
    });
    main.addEventListener('scroll', function () { mark(Math.round(main.scrollLeft / main.clientWidth)); }, { passive: true });
    mark(0);
  }

  // collection sort + in-stock filter
  var col = document.querySelector('[data-collection]');
  if (col) {
    var grid = col.querySelector('.grid');
    var cards = Array.prototype.slice.call(grid.children);
    var original = cards.slice();
    var sortSel = col.querySelector('[data-sort]');
    var instock = col.querySelector('[data-instock]');
    var count = col.querySelector('[data-count]');
    var apply = function () {
      var list = original.slice();
      var by = {
        az: function (a, b) { return a.dataset.title.localeCompare(b.dataset.title); },
        za: function (a, b) { return b.dataset.title.localeCompare(a.dataset.title); },
        plh: function (a, b) { return a.dataset.price - b.dataset.price; },
        phl: function (a, b) { return b.dataset.price - a.dataset.price; },
        new: function (a, b) { return b.dataset.date.localeCompare(a.dataset.date); },
        old: function (a, b) { return a.dataset.date.localeCompare(b.dataset.date); }
      }[sortSel.value];
      if (by) list.sort(by);
      var shown = 0;
      list.forEach(function (c) {
        var hide = instock.checked && c.dataset.available === '0';
        c.hidden = hide;
        if (!hide) shown++;
        grid.appendChild(c);
      });
      count.textContent = shown;
    };
    sortSel.addEventListener('change', apply);
    instock.addEventListener('change', apply);
  }

  // search
  var input = document.querySelector('[data-search]');
  if (input) {
    var results = document.querySelector('[data-results]');
    var none = document.querySelector('[data-noresults]');
    var index = [];
    var esc = function (s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; };
    var render = function () {
      var q = input.value.trim().toLowerCase();
      var words = q.split(/\s+/).filter(Boolean);
      var hits = words.length ? index.filter(function (p) { return words.every(function (w) { return p.k.indexOf(w) !== -1; }); }) : [];
      results.innerHTML = hits.map(function (p) {
        return '<a class="card" href="../products/' + p.h + '/"><div class="card__media"><img class="card__img" src="../' + p.i + '" alt="" loading="lazy"></div>' +
          '<div class="card__title">' + esc(p.t) + '</div><div class="card__price">' + p.p + '</div></a>';
      }).join('');
      none.hidden = !(words.length && !hits.length);
      history.replaceState(null, '', q ? '?q=' + encodeURIComponent(q) : location.pathname);
    };
    fetch('../assets/search.json').then(function (r) { return r.json(); }).then(function (d) {
      index = d;
      var q = new URLSearchParams(location.search).get('q');
      if (q) input.value = q;
      render();
    });
    input.addEventListener('input', render);
  }
})();
