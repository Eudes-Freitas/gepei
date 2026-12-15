document.addEventListener('click', function(event) {
  var riskButton = event.target.closest('[data-toggle-risk-legend]');
  if (riskButton) {
    event.preventDefault();
    var section = riskButton.closest('.risk-legend');
    var content = section && section.querySelector('#risk-legend-content');
    if (!content) return;
    var expanded = riskButton.getAttribute('aria-expanded') !== 'true';
    content.hidden = !expanded;
    riskButton.setAttribute('aria-expanded', String(expanded));
    var label = riskButton.querySelector('.risk-legend-toggle-label');
    if (label) label.textContent = expanded ? '− Recolher' : '+ Expandir';
    return;
  }
  var resultsSummary = event.target.closest('.results-status-legend > summary');
  if (resultsSummary) {
    event.preventDefault();
    var details = resultsSummary.parentElement;
    details.open = !details.open;
  }
});
document.querySelectorAll('select[name$="treatment_decision"], select[name$="treatment"], select[name$="decision"]').forEach(function(decision) {
  var form = decision.form;
  if (!form) return;
  var prefix = decision.name.includes('-') ? decision.name.slice(0, decision.name.lastIndexOf('-') + 1) : '';
  var measures = ['preventive_measure', 'contingency_measure'].map(function(name) {
    return Array.from(form.querySelectorAll('textarea')).find(function(field) {
      return field.name === prefix + name;
    });
  }).filter(Boolean);

  function updateRequiredMeasures() {
    var required = Boolean(decision.value) && decision.value !== 'ACEITAR' && decision.value !== 'Aceitar';
    measures.forEach(function(measure) {
      measure.required = required;
    });
  }
  decision.addEventListener('change', updateRequiredMeasures);
  updateRequiredMeasures();
});
