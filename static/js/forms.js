document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('input[required], select[required], textarea[required]').forEach(function(field) {
    if (!field.id) return;
    var label = document.querySelector('label[for="' + CSS.escape(field.id) + '"]');
    if (!label || label.querySelector('.required-marker')) return;
    var marker = document.createElement('span');
    marker.className = 'required-marker';
    marker.textContent = ' *';
    marker.setAttribute('aria-hidden', 'true');
    label.appendChild(marker);
  });
});
// Cancelamento nativo (Esc) não deve descartar um modal aberto.
document.addEventListener('cancel', function(event) {
  if (event.target instanceof HTMLDialogElement) {
    event.preventDefault();
  }
}, true);
// Destaca filtros preenchidos, tanto após carregar uma URL filtrada quanto
// enquanto o usuário altera os campos antes de aplicar.
function updateActiveFilter(field) {
  var label = field.closest('.dashboard-filters label');
  if (!label || field.type === 'hidden') return;
  label.classList.toggle('filter-active', field.type === 'checkbox' ? field.checked : Boolean(field.value));
}
document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('.dashboard-filters select, .dashboard-filters input').forEach(function(field) {
    updateActiveFilter(field);
    field.addEventListener('change', function() {
      updateActiveFilter(field);
    });
    field.addEventListener('input', function() {
      updateActiveFilter(field);
    });
  });
});
document.addEventListener('change', function(event) {
  var form = event.target.closest('form.dashboard-filters:not([data-manual-submit])');
  const field = event.target;
  if (field.dataset.clearFields) {
    const names = [field.dataset.clearFields, !field.value && field.dataset.clearWhenEmpty].filter(Boolean);
    names.join(' ').split(' ').forEach(function(name) {
      const dependent = field.form.elements.namedItem(name);
      if (dependent) dependent.value = '';
    });
  }
  if (form && event.target.matches('select, input')) form.requestSubmit();
});

document.addEventListener('submit', function(event) {
  const message = event.target.dataset.confirmSubmit;
  if (message && !window.confirm(message)) event.preventDefault();
}, true);

document.addEventListener('click', function(event) {
  const button = event.target.closest('[data-open-dialog], [data-close-dialog], [data-confirm-operation]');
  if (!button) return;
  if (button.dataset.openDialog) {
    document.getElementById(button.dataset.openDialog).showModal();
  } else if (button.hasAttribute('data-close-dialog')) {
    button.closest('dialog').close();
  } else if (window.confirm(button.dataset.confirmMessage)) {
    button.form.elements.operation.value = button.dataset.confirmOperation;
  } else {
    event.preventDefault();
  }
});
