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
  }
  const catalog = JSON.parse(document.getElementById('risk-target-catalog').textContent);
  const { objective, action, target } = form.elements;
  const selects = { objective, action, target };
  const names = Object.keys(selects);
  const allOptions = {};
  // Campos escolhidos pela pessoa; os demais podem ser preenchidos pelo filtro.
  const chosen = new Set();
  names.forEach(function(name) {
    allOptions[name] = Array.from(selects[name].options);
    if (selects[name].value) chosen.add(name);
  });

  function isCompatible(values) {
    const { objective: obj, action: ae, target: goal } = values;
    if (obj && ae && !catalog.actions[ae].includes(obj)) return false;
    const goals = goal ? [catalog.targets[goal]] : Object.values(catalog.targets);
    return goals.some(function(entry) {
      return entry && (!obj || entry.objectives.includes(obj)) && (!ae || entry.actions.includes(ae));
    });
  }

  function updateFilters() {
    const values = {};
    names.forEach(function(name) {
      values[name] = chosen.has(name) ? Number(selects[name].value) : 0;
    });
    names.forEach(function(name) {
      const select = selects[name];
      const available = allOptions[name].filter(function(option) {
        return !option.value || isCompatible({ ...values, [name]: Number(option.value) });
      });
      const real = available.filter(option => option.value);
      select.replaceChildren(...available);
      if (chosen.has(name)) select.value = String(values[name]);
      else select.value = chosen.size && real.length === 1 ? real[0].value : '';
    });
  }

  names.forEach(function(name) {
    selects[name].addEventListener('change', function() {
      if (selects[name].value) chosen.add(name);
      else chosen.delete(name);
      updateFilters();
    });
  });
  updateFilters();
}());
