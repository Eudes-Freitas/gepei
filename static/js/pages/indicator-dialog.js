(function() {
  var target = document.getElementById('target-form'),
    indicator = document.getElementById('indicator-create-form');
  if (indicator) {
    var openIndicator = document.querySelector('[data-open-indicator-create]');
    if (openIndicator) {
      openIndicator.addEventListener('click', function() {
        if (target) {
          target.close();
        }
        indicator.showModal();
      });
    }
    var close = indicator.querySelector('[data-close-indicator-create]');
    if (close) {
      close.addEventListener('click', function() {
        indicator.close();
      });
    }
    if (indicator.hasAttribute('data-open-on-load')) {
      indicator.showModal();
    }
  }
}());
