(function() {
  const config = document.currentScript.dataset;
  document.querySelectorAll('[data-edit-record]').forEach(function(button) {
    var editor = document.getElementById(button.dataset.editRecord);
    button.setAttribute('aria-expanded', String(!editor.hidden));
    button.addEventListener('click', function() {
      editor.hidden = !editor.hidden;
      button.setAttribute('aria-expanded', String(!editor.hidden));
      if (!editor.hidden) {
        var field = editor.querySelector('input:not([type=hidden]),select,textarea');
        if (field) {
          field.focus();
        }
      }
    });
  });
  var links = document.querySelectorAll('[data-section-link]');
  var alias = {
    identificacao: 'dados',
    exposicao: 'dados'
  };
  var byOperation = {
    update_identity: 'dados',
    update_timing: 'dados',
    add_assessment: 'analise',
    edit_assessment: 'analise',
    edit_materialization: 'ocorrencia',
    add_treatment: 'tratamento',
    materialize: 'ocorrencia',
    accept: 'alcada',
    submit_remediation: 'alcada'
  };

  function find(name) {
    return document.querySelector('[data-section="' + name + '"]');
  }

  function reveal(name) {
    var section = find(name);
    if (!section) {
      return;
    }
    sections.forEach(function(item) {
      item.hidden = item !== section;
    });
    if (section.tagName === 'DETAILS') {
      section.open = true;
    } else {
      var toggle = section.querySelector('[data-locked-toggle]');
      var notice = section.querySelector('.risk-lock-notice');
      toggle.setAttribute('aria-expanded', 'true');
      notice.hidden = false;
    }
    links.forEach(function(l) {
      if (l.dataset.sectionLink === name) {
        l.setAttribute('aria-current', 'true');
      } else {
        l.removeAttribute('aria-current');
      }
    });
    section.scrollIntoView({
      behavior: 'smooth',
      block: 'start'
    });
  }
  links.forEach(function(l) {
    l.addEventListener('click', function(e) {
      e.preventDefault();
      var name = l.dataset.sectionLink;
      history.replaceState(null, '', '#' + name);
      reveal(name);
    });
  });
  document.querySelectorAll('[data-locked-toggle]').forEach(function(btn) {
    btn.addEventListener('click', function() {
      var notice = document.getElementById(btn.getAttribute('aria-controls'));
      var open = btn.getAttribute('aria-expanded') === 'true';
      btn.setAttribute('aria-expanded', open ? 'false' : 'true');
      notice.hidden = open;
    });
  });
  var sections = document.querySelectorAll('[data-section]');
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function(entries) {
      var visible = entries.filter(function(entry) {
        return entry.isIntersecting;
      }).sort(function(a, b) {
        return b.intersectionRatio - a.intersectionRatio;
      })[0];
      if (visible) {
        links.forEach(function(l) {
          if (l.dataset.sectionLink === visible.target.dataset.section) {
            l.setAttribute('aria-current', 'true');
          } else {
            l.removeAttribute('aria-current');
          }
        });
      }
    }, {
      rootMargin: '-18% 0px -65% 0px',
      threshold: [0, .25, .5]
    });
    sections.forEach(function(section) {
      observer.observe(section);
    });
  }
  var hash = location.hash.slice(1);
  var start = alias[hash] || (find(hash) ? hash : '') || byOperation[config.operation] || 'dados';
  if (start) {
    reveal(start);
  }
}());
