(function() {
  const note = document.querySelector('[data-activity-period-target]');
  if (!note) return;
  const { indicator, measurement_date: dateField } = note.closest('form').elements;
  const label = note.querySelector('[data-period-label]');
  const output = note.querySelector('[data-period-value]');
  let requestNumber = 0;

  async function update() {
    const current = ++requestNumber;
    const [year, month] = dateField.value.split('-');
    label.textContent = dateField.value ? '(' + Math.ceil(Number(month) / 3) + 'º trimestre de ' + year + ')' : '';
    if (!indicator.value || !dateField.value) {
      output.textContent = 'Selecione o indicador e a data';
      return;
    }
    output.textContent = 'Consultando…';
    let text = 'Indisponível';
    try {
      const url = output.dataset.urlTemplate.replace('/0/', '/' + indicator.value + '/');
      const response = await fetch(url + '?preview_measurement=' + encodeURIComponent(dateField.value));
      if (response.ok) {
        const data = await response.json();
        const unit = data.unit === '%' || !data.unit ? data.unit || '' : ' ' + data.unit;
        text = data.expected === null ? 'Sem meta prevista para esta data' : data.expected + unit;
      }
    } catch (error) {
      // Mantém “Indisponível”: a meta é apenas informativa e não impede o cadastro.
    }
    if (current === requestNumber) output.textContent = text;
  }

  indicator.addEventListener('change', update);
  dateField.addEventListener('input', update);
  update();
}());
