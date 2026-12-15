(function() {
  var links = document.querySelectorAll('.activity-workspace-nav a');
  var sections = document.querySelectorAll('[data-activity-section]');

  function show(name) {
    sections.forEach(function(section) {
      section.hidden = section.dataset.activitySection !== name;
    });
    var selected = document.querySelector('.activity-workspace-nav a[href=\"#' + name + '\"]');
    links.forEach(function(link) {
      if (link === selected) {
        link.setAttribute('aria-current', 'true');
      } else {
        link.removeAttribute('aria-current');
      }
    });
    var section = document.getElementById(name);
    if (section && section.tagName === 'DETAILS') {
      section.open = true;
    }
  }
  links.forEach(function(link) {
    link.addEventListener('click', function(event) {
      event.preventDefault();
      var name = link.getAttribute('href').slice(1);
      history.replaceState(null, '', '#' + name);
      show(name);
      window.scrollTo({
        top: 0,
        behavior: 'smooth'
      });
    });
  });
  var initial = location.hash ? location.hash.slice(1) : 'execucao';
  show(document.getElementById(initial)?.dataset.activitySection || 'execucao');
}());
