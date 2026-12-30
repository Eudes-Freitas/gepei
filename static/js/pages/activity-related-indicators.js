(function() {
  const dialog = document.querySelector('[data-related-indicators]');
  if (!dialog) return;
  const field = dialog.parentElement;
  const summary = field.querySelector('[data-related-summary]');
  const search = dialog.querySelector('[data-related-search]');
  const empty = dialog.querySelector('[data-related-empty]');
  const boxes = Array.from(dialog.querySelectorAll('input[type="checkbox"]'));
  const labelOf = box => box.closest('label').textContent.trim();
  const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

  function updateSummary() {
    const selected = boxes.filter(box => box.checked).map(labelOf);
    summary.hidden = !selected.length;
    summary.textContent = 'A aferição também entrará em: ' + selected.join('; ');
  }

  function filter() {
    const term = normalize(search.value.trim());
    boxes.forEach(function(box) {
      box.closest('label').hidden = !normalize(labelOf(box)).includes(term);
    });
    empty.hidden = boxes.some(box => !box.closest('label').hidden);
  }

  field.querySelector('[data-open-related-indicators]').addEventListener('click', function() {
    search.value = '';
    filter();
    dialog.showModal();
  });
  dialog.querySelectorAll('[data-close-related-indicators]').forEach(function(button) {
    button.addEventListener('click', () => dialog.close());
  });
  search.addEventListener('input', filter);
  // O modal fica dentro do formulário: Enter na busca não pode enviar a atividade.
  search.addEventListener('keydown', function(event) {
    if (event.key === 'Enter') event.preventDefault();
  });
  dialog.addEventListener('change', updateSummary);
  updateSummary();
}());
