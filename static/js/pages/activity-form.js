(function() {
  var form = document.currentScript.previousElementSibling;
  var toggles = form.querySelectorAll('[data-financial-toggle]');
  var fields = form.querySelectorAll('.financial-field');

  function update() {
    var selected = Array.from(toggles).find(function(input) {
      return input.checked;
    });
    var show = selected && selected.value === 'SIM';
    fields.forEach(function(field) {
      field.hidden = !show;
    });
  }
  toggles.forEach(function(input) {
    input.addEventListener('change', update);
  });
  update();
}());
