(function() {
  var form = document.getElementById('report-edit-form'),
    dialog = document.getElementById('report-reconsolidation-dialog');
  document.querySelector('[data-open-reconsolidation]').addEventListener('click', function() {
    dialog.showModal();
  });
  dialog.querySelectorAll('[data-close-reconsolidation]').forEach(function(button) {
    button.addEventListener('click', function() {
      dialog.close();
    });
  });
  dialog.querySelector('[data-confirm-reconsolidation]').addEventListener('click', function() {
    dialog.close();
    HTMLFormElement.prototype.submit.call(form);
  });
}());
