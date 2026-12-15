(function() {
  var dialog = document.getElementById('quarterly-consolidation');
  document.querySelectorAll('[data-consolidate-unit]').forEach(function(button) {
    button.addEventListener('click', function() {
      dialog.querySelector('[name="unit"]').value = button.dataset.consolidateUnit;
      dialog.showModal();
    });
  });
  dialog.querySelectorAll('[data-close-consolidation]').forEach(function(button) {
    button.addEventListener('click', function() {
      dialog.close();
    });
  });
  if (dialog.hasAttribute('data-open-on-load')) {
    dialog.showModal();
  }
  window.addEventListener('pageshow', function(event) {
    if (event.persisted) {
      window.location.reload();
      return;
    }
    if (dialog.open && !dialog.hasAttribute('data-open-on-load')) {
      dialog.close();
    }
  });
}());
