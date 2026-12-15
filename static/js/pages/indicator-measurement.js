(function() {
  var dialog = document.querySelector('dialog.indicator-measurement-panel');
  var open = document.querySelector('[data-open-measurement-form]');
  var definitionToggle = document.querySelector('[data-toggle-definition]');
  if (definitionToggle) {
    var definitionContent = document.getElementById('indicator-definition-content');
    definitionToggle.addEventListener('click', function() {
      var expanded = definitionToggle.getAttribute('aria-expanded') === 'true';
      definitionToggle.setAttribute('aria-expanded', String(!expanded));
      definitionToggle.textContent = expanded ? 'Expandir' : 'Recolher';
      definitionContent.hidden = expanded;
    });
  }
  var view = document.getElementById('measurement-view');
  if (view) {
    var empty = 'Não informado';
    var setText = function(name, value) {
      view.querySelector('[data-field="' + name + '"]').textContent = value || empty;
    };
    document.querySelectorAll('[data-view-measurement]').forEach(function(button) {
      button.addEventListener('click', function() {
        var d = button.dataset;
        ['description', 'period', 'baseline', 'baselineDate', 'measured', 'expected', 'source', 'note', 'by', 'unit', 'at'].forEach(function(name) {
          setText(name, d[name]);
        });
        var fileCell = view.querySelector('[data-field="file"]');
        fileCell.textContent = '';
        if (d.file) {
          var name = d.fileName ? d.fileName.split('/').pop() : 'arquivo';
          var label = document.createElement('span');
          label.textContent = name + ' ';
          var download = document.createElement('a');
          download.href = d.file;
          download.download = name;
          download.className = 'button button-secondary';
          download.textContent = 'Baixar arquivo';
          var openLink = document.createElement('a');
          openLink.href = d.file;
          openLink.target = '_blank';
          openLink.rel = 'noopener';
          openLink.className = 'text-button';
          openLink.textContent = 'Abrir em nova aba';
          fileCell.appendChild(label);
          fileCell.appendChild(download);
          fileCell.appendChild(document.createTextNode(' '));
          fileCell.appendChild(openLink);
        } else {
          fileCell.textContent = 'Nenhum arquivo anexado';
        }
        view.showModal();
      });
    });
    view.querySelector('[data-close-measurement-view]').addEventListener('click', function() {
      view.close();
    });
  }
  if (!dialog) {
    return;
  }
  if (open) {
    open.addEventListener('click', function() {
      dialog.showModal();
    });
  }
  dialog.querySelector('[data-close-measurement-form]').addEventListener('click', function() {
    dialog.close();
  });
  if (dialog.hasAttribute('data-open-on-load')) {
    dialog.showModal();
  }
}());
