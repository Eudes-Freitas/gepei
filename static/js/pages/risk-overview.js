(function() {
  var form = document.getElementById('risk-create-form');
  var dialog = form.closest('dialog');
  document.querySelector('[data-open-risk-form]').addEventListener('click', function() {
    dialog.showModal();
  });
  dialog.querySelector('[data-close-risk-form]').addEventListener('click', function() {
    dialog.close();
  });
  if (dialog.hasAttribute('data-open-on-load')) {
    dialog.showModal();
    var next = dialog.querySelector('[data-next-risk]');
    if (next) {
      next.scrollIntoView({
        block: 'start'
      });
      next.focus({
        preventScroll: true
      });
    }
  }
  var data = JSON.parse(document.getElementById('risk-activities-data').textContent);
  var action = form.querySelector('[name=action]');
  var activity = form.querySelector('[name=activity]');
  var selected = activity.value;

  function updateActivities() {
    activity.innerHTML = '';
    var empty = document.createElement('option');
    empty.value = '';
    empty.textContent = 'Selecione a atividade';
    activity.appendChild(empty);
    (data[action.value] || []).forEach(function(item) {
      var o = document.createElement('option');
      o.value = item[0];
      o.textContent = item[1];
      if (String(item[0]) === selected) {
        o.selected = true;
      }
      activity.appendChild(o);
    });
    selected = '';
  }
  action.addEventListener('change', updateActivities);
  updateActivities();
}());
