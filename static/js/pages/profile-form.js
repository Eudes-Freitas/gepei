const toggle = document.getElementById('dark-theme-toggle');
toggle.checked = document.documentElement.dataset.theme === 'dark';
toggle.addEventListener('change', function() {
  const theme = toggle.checked ? 'dark' : 'light';
  document.documentElement.dataset.theme = theme;
  try {
    localStorage.setItem('gepei:theme', theme);
  } catch (error) {}
});
