(function() {
  const config = document.currentScript.dataset;
  var objectivePanel = document.getElementById('objetivos');
  var indicatorPanel = document.getElementById('metas');
  if (!objectivePanel || !indicatorPanel) {
    return;
  }
  var cards = Array.from(indicatorPanel.querySelectorAll(':scope > .unified-result-section'));
  if (!cards.length) {
    return;
  }
  var objectives = {};
  cards.forEach(function(card) {
    var ref = card.querySelector('.report-objective-reference');
    var code = ref ? ref.textContent.trim() : 'Objetivo não identificado';
    var key = code || 'Objetivo não identificado';
    (objectives[key] || (objectives[key] = [])).push(card);
  });
  var panel = document.createElement('section');
  panel.className = 'panel quarterly-report-block report-theme-indicators unified-objectives-panel';
  panel.id = 'objetivos-metas';
  var heading = document.createElement('h2');
  heading.textContent = config.heading;
  panel.replaceChildren(heading);
  Object.keys(objectives).forEach(function(name) {
    var group = document.createElement('section');
    group.className = 'objective-meta-group';
    group.innerHTML = '<h3 class="objective-group-title">' + name + '</h3>';
    objectives[name].forEach(function(card) {
      var details = document.createElement('details');
      details.className = 'objective-meta-item ' + Array.from(card.classList).filter(function(name) {
        return name.indexOf('indicator-status-') === 0;
      }).join(' ');
      details.open = true;
      var title = card.querySelector('.indicator-result-title');
      var summary = document.createElement('summary');
      summary.textContent = title ? title.textContent.trim() : 'Meta e indicador';
      details.appendChild(summary);
      details.appendChild(card);
      group.appendChild(details);
    });
    panel.appendChild(group);
  });
  indicatorPanel.parentNode.insertBefore(panel, indicatorPanel);
  objectivePanel.hidden = true;
  indicatorPanel.hidden = true;
}());
