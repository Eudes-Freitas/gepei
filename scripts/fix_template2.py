import re

with open('/home/gepei/templates/core/activity_follow_up.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 5. Replace progress section with 'Concluir atividade' button
old_progress = '''      {% if perms.core.change_activity and activity.status != 'CONCLUIDA' %}<form method="post" class="activity-form" id="activity-progress-form">{% csrf_token %}
        <input type="hidden" name="operation" value="update_progress">
        <div class="form-field">{{ progress_form.progress.label_tag }}{{ progress_form.progress }}{% if progress_form.progress.errors %}<small class="field-error">{{ progress_form.progress.errors|striptags }}</small>{% endif %}</div>
        <p class="form-hint{% if request.GET.missing_attachment %} field-error{% endif %}">O plano de ação precisa ter ao menos uma evidência com anexo em uma atividade para chegar a 100%.</p>
      </form>{% elif activity.status == 'CONCLUIDA' %}<p class="form-hint">Atividade concluída \xb7 {{ activity.progress|floatformat:"-1" }}% de execução.</p>{% endif %}'''

new_progress = '''      {% if activity.status == 'CONCLUIDA' %}
        <p class="form-hint">Atividade concluída \xb7 {{ activity.progress|floatformat:"-1" }}% de execução.</p>
      {% elif perms.core.change_activity %}
        <form method="post" id="complete-activity-form">{% csrf_token %}<input type="hidden" name="operation" value="complete_activity"></form>
        <button class="button button-primary" type="submit" form="complete-activity-form" {% if not has_attachment_evidence %}disabled title="Adicione uma evidência com anexo para concluir a atividade"{% endif %}>Concluir atividade</button>
        {% if not has_attachment_evidence %}<p class="form-hint">Para concluir a atividade, adicione uma evidência com arquivo anexado.</p>{% endif %}
        {% if not activity.blocker_checked and not blockers %}<p class="form-hint">Informe também se houve impedimento.</p>{% endif %}
      {% endif %}'''

# Try a simpler find using markers
start = content.find('      {% if perms.core.change_activity and activity.status != \'CONCLUIDA\' %}<form method="post" class="activity-form" id="activity-progress-form">')
end = content.find('</form>{% elif activity.status == \'CONCLUIDA\' %}<p class="form-hint">Atividade concluída')
end2 = content.find('% de execução.</p>{% endif %}\n    </article>', end)

if start != -1 and end2 != -1:
    end_pos = end2 + len('% de execução.</p>{% endif %}')
    content = content[:start] + new_progress + content[end_pos:]
    print('Progress section replaced')
else:
    print('Could not find progress section, start:', start, 'end:', end, 'end2:', end2)

# 6. Fix evidence form - remove 'open' and 'hidden'
content = content.replace(
    '<details class="entry-form" open>\n        <summary aria-controls="new-evidence-fields" aria-expanded="{% if evidence_form.is_bound %}true{% else %}false{% endif %}">Adicionar evidência</summary>',
    '<details class="entry-form" {% if evidence_form.is_bound %}open{% endif %}>\n        <summary>Adicionar evidência</summary>'
)
content = content.replace(
    '<form id="new-evidence-fields"{% if not evidence_form.is_bound %} hidden{% endif %} method="post"',
    '<form method="post"'
)

# 7. Remove risks article
start_risks = content.find('\n    <article class="panel follow-up-panel" id="riscos"')
end_risks = content.find('\n  </section>\n  <div class="form-buttons activity-save-actions">')
if start_risks != -1 and end_risks != -1:
    content = content[:start_risks] + content[end_risks:]
    print('Risks article removed')
else:
    print('Could not find risks article, start:', start_risks, 'end:', end_risks)

# 8. Update 'Salvar' button
old_btn = '''<div class="form-buttons activity-save-actions"><button class="button button-primary" type="{% if perms.core.change_activity and activity.status != 'CONCLUIDA' %}submit{% else %}button{% endif %}" {% if perms.core.change_activity and activity.status != 'CONCLUIDA' %}form="activity-progress-form"{% endif %} id="save-activity-cards">Salvar alterações da atividade</button></div>'''
new_btn = '<div class="form-buttons activity-save-actions"><button class="button button-primary" type="button" id="save-activity-cards">Salvar alterações da atividade</button></div>'
if old_btn in content:
    content = content.replace(old_btn, new_btn)
    print('Save button updated')
else:
    print('Save button not found')

# 9. Update JS operations list
content = content.replace(
    "var operations=['add_blocker','edit_blocker','create_risk','report_risk','add_evidence','edit_evidence','update_progress'];",
    "var operations=['add_blocker','edit_blocker','add_evidence','edit_evidence'];"
)
content = content.replace(
    "      if(forms.length===1&&forms[0].querySelector('[name="operation"]').value==='update_progress'&&button.type==='submit')return;",
    ''
)

# 10. Remove invalidMeasurement logic from nav JS
content = content.replace(
    '    var invalidMeasurement = document.querySelector(\'[data-measurement-errors]\');\n    show(invalidMeasurement ? \'metas-indicadores\' : (document.getElementById(initial)?.dataset.activitySection || \'execucao\'));\n    if (invalidMeasurement) invalidMeasurement.showModal();\n    document.querySelectorAll(\'[data-open-measurement]\').forEach(function (button) {\n      button.addEventListener(\'click\', function () {\n        document.getElementById(button.dataset.openMeasurement).showModal();\n      });\n    });',
    '    show(document.getElementById(initial)?.dataset.activitySection || \'execucao\');'
)

print('Final checks:')
print('  Concluir button:', 'complete_activity' in content)
print('  Evidence form fixed:', 'entry-form" {% if evidence_form.is_bound %}open' in content)
print('  Risks removed:', 'id="riscos"' not in content)
print('  Save button updated:', 'form="activity-progress-form"' not in content)

with open('/home/gepei/templates/core/activity_follow_up.html', 'w', encoding='utf-8') as f:
    f.write(content)
print('Phase 2 done, size:', len(content))
