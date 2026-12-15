// Guarda a URL exata de origem ao entrar em outra tela.
document.addEventListener('click', function(event) {
  var link = event.target.closest('a[href]');
  if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || link.target || link.hasAttribute('download')) return;
  var destination;
  try {
    destination = new URL(link.href);
  } catch (error) {
    return;
  }
  if (destination.origin !== location.origin) return;
  var key = 'gepei:return:' + location.pathname;
  if (link.classList.contains('back-link')) {
    var previous;
    try {
      previous = sessionStorage.getItem(key);
    } catch (error) {
      previous = null;
    }
    if (!previous && document.referrer) {
      try {
        var referrer = new URL(document.referrer);
        if (referrer.origin === location.origin && referrer.pathname !== location.pathname) previous = referrer.href;
      } catch (error) {}
    }
    if (previous) {
      event.preventDefault();
      location.assign(previous);
    }
    return;
  }
  if (destination.pathname !== location.pathname) {
    try {
      sessionStorage.setItem('gepei:return:' + destination.pathname, location.href);
    } catch (error) {}
  }
});
var sidebarToggle = document.querySelector('.sidebar-toggle');
if (sidebarToggle) {
  var mainContent = document.querySelector('main');
  var compactLayout = window.matchMedia('(max-width: 900px)');

  function setSidebarOpen(open) {
    sidebarToggle.setAttribute('aria-expanded', String(open));
    sidebarToggle.textContent = open ? 'Fechar menu' : 'Menu';
    mainContent.inert = open;
  }
  sidebarToggle.addEventListener('click', function() {
    setSidebarOpen(sidebarToggle.getAttribute('aria-expanded') !== 'true');
  });
  document.querySelector('.sidebar-backdrop').addEventListener('click', function() {
    setSidebarOpen(false);
    sidebarToggle.focus();
  });
  compactLayout.addEventListener('change', function() {
    setSidebarOpen(false);
  });
  document.addEventListener('keydown', function(event) {
    if (event.key !== 'Escape' || event.defaultPrevented) return;
    if (sidebarToggle.getAttribute('aria-expanded') === 'true') {
      setSidebarOpen(false);
      sidebarToggle.focus();
      return;
    }
    var group = event.target.closest('.sidebar-nav .nav-group[open]');
    if (group) {
      group.open = false;
      group.querySelector('summary').focus();
    }
  });
}
