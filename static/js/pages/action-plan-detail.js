(function() {
  var dialog = document.currentScript.closest('dialog');
  var form = dialog.querySelector('form');
  document.querySelector('[data-open-activity-form]').addEventListener('click', function() {
    dialog.showModal();
  });
  dialog.querySelector('[data-close-activity-form]').addEventListener('click', function() {
    dialog.close();
  });
  dialog.addEventListener('cancel', function(event) {
    event.preventDefault();
  });
  if (dialog.hasAttribute('data-open-on-load')) {
    dialog.showModal();
  }
  var toggles = form.querySelectorAll('[data-financial-toggle]');
  var fields = form.querySelectorAll('.financial-field');

  function update() {
    var selected = Array.from(toggles).find(function(input) {
      return input.checked;
    });
    var show = selected && selected.value === 'SIM';
    fields.forEach(function(field) {
      field.hidden = !show;
    });
  }
  toggles.forEach(function(input) {
    input.addEventListener('change', update);
  });
  update();
  var weight = form.querySelector('[name="weight"]');
  var preview = form.querySelector('#weight-preview');
  var allocated = Number(form.dataset.allocatedWeight.replace(',', '.'));

  function updateWeight() {
    var value = Number(weight.value.replace(',', '.'));
    if (!weight.value || !Number.isFinite(value)) {
      preview.textContent = 'Peso já distribuído: ' + allocated.toLocaleString('pt-BR') + '%.';
      weight.setCustomValidity('');
      return;
    }
    if (value > 100) {
      preview.textContent = 'O peso de uma atividade não pode ultrapassar 100%.';
      weight.setCustomValidity('Informe um peso de até 100%.');
      return;
    }
    weight.setCustomValidity('');
    var total = allocated + value;
    preview.textContent = total > 100 ? 'Total previsto: 100%. Os pesos das atividades existentes serão redistribuídos.' : 'Total previsto após cadastro: ' + total.toLocaleString('pt-BR') + '%.';
  }
  weight.addEventListener('input', updateWeight);
  updateWeight();
  var confirmDialog = dialog.querySelector('[data-weight-confirm]');
  var confirmInput = form.querySelector('[name="confirm_rebalance"]');
  weight.addEventListener('input', function() {
    confirmInput.value = '';
  });
  form.addEventListener('submit', function(event) {
    var value = Number(weight.value.replace(',', '.'));
    var total = allocated + value;
    if (confirmInput.value === '1' || !Number.isFinite(value) || total <= 100) {
      return;
    }
    event.preventDefault();
    confirmDialog.querySelector('[data-weight-confirm-text]').textContent = 'Já estão distribuídos ' + allocated.toLocaleString('pt-BR') + '%. Com esta atividade (' + value.toLocaleString('pt-BR') + '%), o total seria ' + total.toLocaleString('pt-BR') + '%.';
    confirmDialog.showModal();
  });
  confirmDialog.querySelector('[data-weight-redistribute]').addEventListener('click', function() {
    confirmInput.value = '1';
    confirmDialog.close();
    form.requestSubmit();
  });
  confirmDialog.querySelector('[data-weight-cancel]').addEventListener('click', function() {
    confirmDialog.close();
    weight.focus();
    weight.select();
  });
}());
