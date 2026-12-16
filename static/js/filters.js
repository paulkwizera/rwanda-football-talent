// On phones the filter panel starts closed so the players come first.
// Without JavaScript it simply stays open.
(function () {
  var panel = document.querySelector(".filters-panel");
  if (panel && window.matchMedia("(max-width: 899px)").matches) panel.open = false;
})();
