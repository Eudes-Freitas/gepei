(function() {
  var form = document.currentScript.previousElementSibling;
  var dialog = form.closest('dialog');
  document.querySelector('[data-open-risk-form]').addEventListener('click', function() {
    dialog.showModal();
  });
  dialog.querySelector('[data-close-risk-form]').addEventListener('click', function() {
    dialog.close();
  });
  if (dialog.hasAttribute('data-open-on-load')) {
    dialog.showModal();
    var next = dialog.querySelector('[data-next-risk]');
    if (next) {
      next.scrollIntoView({
        block: 'start'
      });
      next.focus({
        preventScroll: true
      });
    }
  }
}());
