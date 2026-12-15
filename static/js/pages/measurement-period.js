(function() {
  var form = document.currentScript.closest('form');
  var dateField = form.querySelector('[name$="measurement_date"]');
  var period = form.querySelector('[data-measurement-quarter]');
  var expected = form.querySelector('[data-period-target-url]');
  var requestNumber = 0;
  async function updateQuarter() {
    var currentRequest = ++requestNumber;
    var parts = dateField.value.split('-');
    period.textContent = parts.length === 3 ?
      Math.ceil(Number(parts[1]) / 3) + 'º trimestre de ' + parts[0] :
      '';
    expected.textContent = '—';
    if (parts.length !== 3) return;
    var url = new URL(expected.dataset.periodTargetUrl, window.location.href);
    url.searchParams.set('preview_measurement', dateField.value);
    var measurementId = form.elements.namedItem('measurement_id');
    if (measurementId) url.searchParams.set('measurement_id', measurementId.value);
    try {
      var response = await fetch(url);
      if (!response.ok) return;
      var data = await response.json();
      if (currentRequest === requestNumber) expected.textContent = data.expected ?? '—';
    } catch (error) {
      if (currentRequest === requestNumber) expected.textContent = 'Indisponível';
    }
  }
  dateField.addEventListener('input', updateQuarter);
  updateQuarter();
}());
