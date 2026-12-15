(function() {
  var form = document.querySelector('[data-blocker-form]');
  if (!form) return;
  var choice = form.querySelector('[data-blocker-choice]'),
    details = form.querySelector('[data-blocker-details]'),
    submit = form.querySelector('[data-blocker-submit]');

  function update() {
    var yes = choice.value === 'sim';
    details.hidden = !yes;
    submit.hidden = !yes;
    details.querySelectorAll('input,select,textarea').forEach(function(field) {
      field.disabled = !yes;
    });
  }
  choice.addEventListener('change', update);
  update();
  form.addEventListener('submit', function(event) {
    if (!choice.value) {
      event.preventDefault();
    }
  });
}());
