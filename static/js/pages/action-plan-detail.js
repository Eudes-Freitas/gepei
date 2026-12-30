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
  var unit = form.querySelector('[name="execution_unit"]');
  var quotas = JSON.parse(document.getElementById('sector-quotas').textContent);

  function updateWeight() {
    var value = Number(weight.value.replace(',', '.'));
    var sector = quotas[unit.value];
    weight.max = sector.quota;
    weight.setCustomValidity('');
    var status = 'Cota do setor: ' + sector.quota + '%. Já distribuído: ' + sector.allocated + '%.';
    if (!weight.value || !Number.isFinite(value)) {
      preview.textContent = status;
      return;
    }
    if (!Number.isInteger(value) || value < 1 || value > sector.quota) {
      preview.textContent = 'Informe um peso inteiro entre 1% e ' + sector.quota + '%, que é a cota do setor.';
      weight.setCustomValidity(preview.textContent);
      return;
    }
    var total = sector.allocated + value;
    preview.textContent = status + (total > sector.quota ? ' Os pesos das outras atividades deste setor serão redistribuídos.' : ' Total previsto no setor após o cadastro: ' + total + '%.');
  }
  weight.addEventListener('input', updateWeight);
  unit.addEventListener('change', updateWeight);
  updateWeight();
  var confirmDialog = dialog.querySelector('[data-weight-confirm]');
  var confirmInput = form.querySelector('[name="confirm_rebalance"]');
  [weight, unit].forEach(function(field) {
    field.addEventListener('input', function() {
      confirmInput.value = '';
    });
  });
  form.addEventListener('submit', function(event) {
    var value = Number(weight.value.replace(',', '.'));
    var sector = quotas[unit.value];
    var total = sector.allocated + value;
    if (confirmInput.value === '1' || !Number.isFinite(value) || total <= sector.quota) {
      return;
    }
    event.preventDefault();
    confirmDialog.querySelector('[data-weight-confirm-text]').textContent = 'A cota do setor é de ' + sector.quota + '% e já estão distribuídos ' + sector.allocated + '%. Com esta atividade (' + value + '%), o total do setor seria ' + total + '%.';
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
