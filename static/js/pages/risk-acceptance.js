(function() {
  var form = document.currentScript.previousElementSibling;
  var decision = form.querySelector('#id_acceptance-decision');
  var fields = form.querySelectorAll('.acceptance-reservation-field');

  function update() {
    var show = decision.value === 'ACEITO_RESSALVAS';
    fields.forEach(function(field) {
      field.hidden = !show;
    });
  }
  decision.addEventListener('change', update);
  update();
}());
