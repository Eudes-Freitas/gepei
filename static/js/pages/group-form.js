(function() {
  var modules = Array.from(document.querySelectorAll('[data-module]'));
  var filter = document.querySelector('[data-permission-filter]');
  var empty = document.querySelector('[data-no-results]');

  function normalize(text) {
    return text.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
  }

  function boxes(module) {
    return Array.from(module.querySelectorAll('input[name="permissions"]'));
  }

  function syncCheckAll(module) {
    var all = boxes(module);
    var toggle = module.querySelector('[data-check-all]');
    toggle.checked = all.length > 0 && all.every(function(box) {
      return box.checked;
    });
  }
  modules.forEach(function(module) {
    var toggle = module.querySelector('[data-check-all]');
    toggle.addEventListener('change', function() {
      boxes(module).forEach(function(box) {
        box.checked = toggle.checked;
      });
    });
    module.addEventListener('change', function(event) {
      if (event.target.name === 'permissions') {
        syncCheckAll(module);
      }
    });
    syncCheckAll(module);
  });
  filter.addEventListener('input', function() {
    var term = normalize(filter.value);
    var visibleModules = 0;
    modules.forEach(function(module) {
      var visible = 0;
      module.querySelectorAll('[data-entity]').forEach(function(entity) {
        var match = !term || normalize(entity.dataset.search).indexOf(term) !== -1;
        entity.hidden = !match;
        if (match) {
          visible += 1;
        }
      });
      module.hidden = visible === 0;
      if (visible) {
        visibleModules += 1;
      }
    });
    empty.hidden = visibleModules !== 0;
  });
}());
