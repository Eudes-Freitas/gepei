(function() {
  const config = document.currentScript.dataset;
  var inline = document.querySelector('.risk-timing-inline'),
    form = document.querySelector('#identificacao form');
  if (inline && form) {
    var field = document.createElement('div');
    field.className = 'form-field risk-timing-form-field';
    field.innerHTML = '<label>Momento em que pode ocorrer</label><div class="readonly-risk-field"></div>';
    field.querySelector('.readonly-risk-field').textContent = inline.textContent.trim();
    var submit = form.querySelector('button[type="submit"]');
    form.insertBefore(field, submit);
    inline.hidden = true;
  }
  var materializationForm = document.querySelector('[data-risk-materialization-form]');
  if (!materializationForm) {
    return;
  }
  var choice = document.getElementById('risk-materialized-choice');
  var details = materializationForm.querySelector('[data-materialization-details]');
  var source = materializationForm.querySelector('[name="materialization-measure_source"]');
  var actions = materializationForm.querySelector('[name="materialization-actions_taken"]');
  if (!choice || !details) {
    return;
  }
  if (source) {
    var sourceBox = source.closest('.form-field');
    if (sourceBox) {
      sourceBox.classList.add('activity-measure-choice');
      var planned = document.createElement('p');
      planned.className = 'form-hint';
      planned.innerHTML = '<strong>Providência prevista:</strong> ' + (materializationForm.dataset.preventiveMeasure || materializationForm.dataset.contingencyMeasure || 'Nenhuma providência cadastrada.');
      sourceBox.insertBefore(planned, source);
    }
  }

  function toggle() {
    var yes = choice.value === 'SIM';
    var container = materializationForm.closest('details');
    if (container) {
      container.open = true;
    }
    details.hidden = !yes;
    details.style.display = yes ? 'block' : 'none';
    details.querySelectorAll('input,select,textarea').forEach(function(field) {
      field.disabled = !yes;
    });
  }

  function fillProvision() {
    if (!source || !actions || source.value !== 'PREVISTA') {
      return;
    }
    actions.value = materializationForm.dataset.preventiveMeasure || materializationForm.dataset.contingencyMeasure || '';
  }
  choice.addEventListener('change', function(event) {
    event.stopPropagation();
    var container = materializationForm.closest('details');
    if (container) {
      container.open = true;
    }
    toggle();
  });
  if (source) {
    source.addEventListener('change', fillProvision);
  }
  toggle();
  var date = materializationForm.querySelector('[name$="occurred_on"]');
  if (date && !date.value) {
    date.value = config.date;
  }
}());
