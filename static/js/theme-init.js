try {
  if (localStorage.getItem('gepei:theme') === 'dark') document.documentElement.dataset.theme = 'dark';
} catch (error) {}
