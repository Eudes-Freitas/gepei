(function() {
  function revealSelection() {
    var target = document.getElementById(window.location.hash.slice(1));
    if (!target) {
      return;
    }
    for (var node = target; node; node = node.parentElement) {
      if (node.tagName === 'DETAILS') {
        node.open = true;
      }
    }
    target.scrollIntoView({
      block: 'center'
    });
    target.focus({
      preventScroll: true
    });
  }
  revealSelection();
  window.addEventListener('hashchange', revealSelection);
}());
