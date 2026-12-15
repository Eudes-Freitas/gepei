(function() {
  const config = document.currentScript.dataset;
  var input = document.querySelector('[data-unit-input]');
  var list = document.querySelector('[data-unit-suggestions]');
  var status = document.querySelector('[data-unit-status]');
  var endpoint = config.endpoint;
  var timer = null;
  var request = 0;
  var selected = '';

  function normalize(text) {
    return text.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
  }

  function render(results, typed) {
    list.innerHTML = '';
    results.forEach(function(unit) {
      var item = document.createElement('li');
      var button = document.createElement('button');
      button.type = 'button';
      button.textContent = unit.name + (unit.acronym ? ' · ' + unit.acronym : '');
      button.addEventListener('click', function() {
        input.value = unit.name;
        selected = unit.name;
        request += 1;
        list.hidden = true;
        status.hidden = false;
        status.textContent = 'Setor selecionado: ' + unit.name + '.';
        input.focus();
      });
      item.appendChild(button);
      list.appendChild(item);
    });
    list.hidden = results.length === 0;
    showStatus(results, typed);
  }

  function showStatus(results, typed) {
    if (!typed.trim()) {
      status.hidden = true;
      return;
    }
    status.hidden = false;
    if (results.length) {
      var exact = results.some(function(unit) {
        return normalize(unit.name) === normalize(typed) || (unit.acronym && normalize(unit.acronym) === normalize(typed));
      });
      status.textContent = exact ? 'Setor encontrado. Selecione o nome completo na lista.' : 'Selecione um setor semelhante na lista ou continue digitando para cadastrar outro.';
    } else {
      status.textContent = 'Setor não encontrado: ele será cadastrado como “' + typed.trim() + '”.';
    }
  }

  function search() {
    var typed = input.value;
    if (!typed.trim()) {
      list.hidden = true;
      status.hidden = true;
      return;
    }
    var current = ++request;
    fetch(endpoint + '?q=' + encodeURIComponent(typed), {
        headers: {
          'X-Requested-With': 'XMLHttpRequest'
        }
      })
      .then(function(response) {
        return response.json();
      })
      .then(function(data) {
        if (current !== request) {
          return;
        }
        render(data.results, typed);
        if (document.activeElement !== input) {
          list.hidden = true;
        }
      })
      .catch(function() {});
  }
  input.addEventListener('input', function() {
    selected = '';
    clearTimeout(timer);
    timer = setTimeout(search, 200);
  });
  input.addEventListener('focus', function() {
    if (input.value.trim() && normalize(input.value) !== normalize(selected)) {
      search();
    }
  });
  input.closest('.unit-input-wrap').addEventListener('focusout', function(event) {
    if (!event.currentTarget.contains(event.relatedTarget)) {
      list.hidden = true;
    }
  });
  input.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') {
      request += 1;
      list.hidden = true;
    }
    if (event.key === 'ArrowDown' && !list.hidden) {
      event.preventDefault();
      list.querySelector('button').focus();
    }
  });
  list.addEventListener('keydown', function(event) {
    var buttons = Array.from(list.querySelectorAll('button'));
    var index = buttons.indexOf(document.activeElement);
    if (event.key === 'ArrowDown' && index < buttons.length - 1) {
      event.preventDefault();
      buttons[index + 1].focus();
    }
    if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (index > 0) {
        buttons[index - 1].focus();
      } else {
        input.focus();
      }
    }
    if (event.key === 'Escape') {
      event.preventDefault();
      list.hidden = true;
      input.focus();
    }
  });
  list.hidden = true;
}());
