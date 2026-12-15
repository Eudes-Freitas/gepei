(function() {
  var map = document.querySelector('.report-section-map');
  if (!map) {
    return;
  }
  var objectives = Array.from(map.querySelectorAll('.report-map-objectives > li'));
  var targets = Array.from(map.querySelectorAll('.report-map-subitems > li')).filter(function(entry) {
    return entry.querySelector('a');
  });
}());
