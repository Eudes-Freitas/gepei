(function() {
  var section = document.currentScript.closest('[data-activity-risk-section]');
  var list = section.querySelector('[data-activity-risk-list]');
  var total = section.querySelector('[name="activity-risks-TOTAL_FORMS"]');
  var add = section.querySelector('[data-add-activity-risk]');

  function activeDrafts() {
    return Array.from(list.querySelectorAll('[data-risk-draft]')).filter(function(d) {
      return !d.hidden;
    });
  }

  function updateButton() {
    var drafts = activeDrafts();
    add.textContent = drafts.length ? 'Cadastrar outro risco' : 'Cadastrar risco';
    add.disabled = Number(total.value) >= 20;
  }

  function bind(draft) {
    var title = draft.querySelector('input[name$="-title"]');
    title.addEventListener('input', function() {
      draft.querySelector('[data-risk-draft-title]').textContent = title.value || 'Cadastrar risco';
    });
    var deleted = draft.querySelector('input[name$="-DELETE"]');
    if (deleted.checked) {
      draft.hidden = true;
      draft.querySelectorAll('input,select,textarea').forEach(function(f) {
        if (f !== deleted) {
          f.disabled = true;
        }
      });
    }
  }
  list.querySelectorAll('[data-risk-draft]').forEach(bind);
  add.addEventListener('click', function() {
    activeDrafts().forEach(function(d) {
      d.open = false;
    });
    var html = section.querySelector('[data-empty-activity-risk]').innerHTML.replace(/__prefix__/g, total.value);
    list.insertAdjacentHTML('beforeend', html);
    total.value = Number(total.value) + 1;
    var draft = list.lastElementChild;
    draft.open = true;
    bind(draft);
    updateButton();
    draft.scrollIntoView({
      block: 'nearest'
    });
    draft.querySelector('input[name$="-title"]').focus();
  });
  section.closest('form').addEventListener('invalid', function(event) {
    var draft = event.target.closest('[data-risk-draft]');
    if (draft) {
      draft.open = true;
    }
  }, true);
  updateButton();
}());
