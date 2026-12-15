(function() {
  document.addEventListener('change', function(event) {
    if (event.target.id !== 'risk-materialized-choice') {
      return;
    }
    var select = event.target;
    var form = select.closest('form');
    var details = form && form.querySelector('[data-materialization-details]');
    var panel = select.closest('details');
    if (panel) {
      panel.open = true;
    }
    if (!details) {
      return;
    }
    var show = select.value === 'SIM';
    details.hidden = !show;
    details.style.display = show ? 'block' : 'none';
    details.querySelectorAll('input,select,textarea').forEach(function(field) {
      field.disabled = !show;
    });
  });
}());
