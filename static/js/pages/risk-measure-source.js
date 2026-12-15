(function() {
  document.addEventListener('change', function(event) {
    var source = event.target;
    if (!source.name || source.name.indexOf('measure_source') === -1) {
      return;
    }
    var form = source.closest('[data-risk-materialization-form]');
    if (!form || source.value !== 'PREVISTA') {
      return;
    }
    var actions = form.querySelector('[name$="actions_taken"]');
    if (actions) {
      actions.value = form.dataset.preventiveMeasure || form.dataset.contingencyMeasure || '';
      actions.focus();
    }
  });
}());
