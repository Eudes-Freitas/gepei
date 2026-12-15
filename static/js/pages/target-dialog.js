(function() {
  var dialog = document.getElementById('target-form');
  var open = document.querySelector('[data-open-target-form]');
  if (open) {
    open.addEventListener('click', function() {
      dialog.showModal();
    });
  }
  dialog.querySelectorAll('[data-close-target-form]').forEach(function(b) {
    b.addEventListener('click', function() {
      dialog.close();
    });
  });
  if (dialog.hasAttribute('data-open-on-load')) {
    dialog.showModal();
  }
}());
