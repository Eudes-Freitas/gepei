(function() {
  var button = document.getElementById('save-activity-cards');
  var operations = ['add_blocker', 'edit_blocker', 'add_evidence', 'edit_evidence'];
  var changed = new Set();
  document.querySelectorAll('.follow-up-grid form').forEach(function(form) {
    var operation = form.querySelector('[name="operation"]');
    if (!operation || !operations.includes(operation.value)) return;
    form.addEventListener('input', function() {
      changed.add(form);
    });
    form.addEventListener('change', function() {
      changed.add(form);
    });
  });
  button.addEventListener('click', async function(event) {
    var forms = Array.from(changed).filter(function(form) {
      return form.isConnected && form.querySelector('[name="operation"]');
    }).sort(function(a, b) {
      return operations.indexOf(a.querySelector('[name="operation"]').value) - operations.indexOf(b.querySelector('[name="operation"]').value);
    });
    event.preventDefault();
    if (!forms.length) return;
    button.disabled = true;
    try {
      for (var form of forms.slice(0, -1)) {
        if (form.hasAttribute('data-blocker-form') && !form.querySelector('[data-blocker-choice]').value) continue;
        if (!form.reportValidity()) return;
        var response = await fetch(form.action || location.href, {
          method: 'POST',
          body: new FormData(form),
          credentials: 'same-origin'
        });
        if (!response.ok || !response.redirected) {
          document.open();
          document.write(await response.text());
          document.close();
          return;
        }
      }
      var finalForm = forms[forms.length - 1];
      if (finalForm.hasAttribute('data-blocker-form') && !finalForm.querySelector('[data-blocker-choice]').value) return;
      if (!finalForm.reportValidity()) return;
      finalForm.requestSubmit();
    } finally {
      button.disabled = false;
    }
  });
}());
