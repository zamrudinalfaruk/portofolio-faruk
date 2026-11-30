(function () {
  document.querySelectorAll('form[data-confirm]').forEach(function (f) {
    f.addEventListener('submit', function (e) {
      if (!window.confirm(f.dataset.confirm)) e.preventDefault();
    });
  });

  // tutup menu mobile setelah link diklik
  document.querySelectorAll('.navbar-collapse .nav-link').forEach(function (a) {
    a.addEventListener('click', function () {
      var c = document.querySelector('.navbar-collapse.show');
      if (c && window.bootstrap) window.bootstrap.Collapse.getOrCreateInstance(c).hide();
    });
  });
})();
