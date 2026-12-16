import re

with open('/home/gepei/templates/core/activity_follow_up.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Remove Riscos metric card
content = content.replace(
    '\n    <article class="metric-card metric-danger"><span>Riscos</span><strong>{% if can_view.risks %}{{ risks|length }}{% else %}\U0001f512{% endif %}</strong></article>',
    ''
)

# 2. Remove nav links for Riscos and Aferição
old_nav = '    <a href="#riscos">Riscos</a>\n    {% if perms.core.view_strategictarget %}<a href="#metas-indicadores">Aferição da meta</a>{% endif %}\n  </nav>'
new_nav = '  </nav>'
content = content.replace(old_nav, new_nav)

# 3. Remove metas-indicadores block
start = content.find('\n  {% if perms.core.view_strategictarget %}\n  <details class="panel activity-related-results"')
end = content.find('\n  {% endif %}\n\n  {% for row in measurement_dialogs %}')
if start != -1 and end != -1:
    content = content[:start] + content[end:]

# 4. Remove measurement dialogs block  
start2 = content.find('\n  {% for row in measurement_dialogs %}')
end2 = content.find('\n  {% endfor %}\n\n  <section class="follow-up-grid">')
if start2 != -1 and end2 != -1:
    content = content[:start2] + content[end2 + len('\n  {% endfor %}'):]

print('Checks:')
print('  riscos metric removed:', 'metric-danger' not in content)
print('  riscos nav removed:', '#riscos' not in content)
print('  aferição section removed:', 'metas-indicadores' not in content)
print('  measurement dialogs removed:', 'measurement_dialogs' not in content)

with open('/home/gepei/templates/core/activity_follow_up.html', 'w', encoding='utf-8') as f:
    f.write(content)
print('Phase 1 done, size:', len(content))
