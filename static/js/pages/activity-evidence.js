(function() {
  document.querySelectorAll('#evidencias form.activity-form').forEach(function(form) {
    var type = form.querySelector('select[name$="-evidence_type"]');
    var url = form.querySelector('[name$="-url"]');
    var attachment = form.querySelector('[name$="-attachment"]');
    var reference = form.querySelector('[name$="-reference"]');
    var operation = form.querySelector('[name="operation"]');
    if (!type || !url || !attachment) {
      return;
    }
    var urlField = url.closest('.form-field');
    var attachmentField = attachment.closest('.form-field');
    var referenceField = reference && reference.closest('.form-field');

    function update() {
      var usesUrl = type.value === 'LINK' || type.value === 'SEI';
      urlField.hidden = !usesUrl;
      attachmentField.hidden = usesUrl;
      if (referenceField) {
        referenceField.hidden = type.value !== 'SEI';
      }
      url.required = usesUrl;
      attachment.required = !usesUrl && operation && operation.value === 'add_evidence';
    }
    type.addEventListener('change', update);
    update();
  });
}());
