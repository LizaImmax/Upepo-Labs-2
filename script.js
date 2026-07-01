const menuButton = document.querySelector('[data-menu-toggle]');
const siteNav = document.querySelector('[data-site-nav]');
const downloadDocsButton = document.querySelector('[data-download-docs]');

if (menuButton && siteNav) {
  const closeMenu = () => {
    siteNav.classList.remove('is-open');
    menuButton.setAttribute('aria-expanded', 'false');
  };

  menuButton.addEventListener('click', () => {
    const isOpen = siteNav.classList.toggle('is-open');
    menuButton.setAttribute('aria-expanded', String(isOpen));
  });

  siteNav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', closeMenu);
  });

  document.addEventListener('click', (event) => {
    if (!siteNav.contains(event.target) && !menuButton.contains(event.target)) {
      closeMenu();
    }
  });
}

const textareas = Array.from(document.querySelectorAll('textarea[data-doc-title]'));

if (textareas.length) {
  const storageKey = 'upepo-labs-notes';

  const loadNotes = () => {
    try {
      return JSON.parse(localStorage.getItem(storageKey) || '{}');
    } catch {
      return {};
    }
  };

  const saveNotes = (notes) => {
    localStorage.setItem(storageKey, JSON.stringify(notes));
  };

  const existingNotes = loadNotes();

  textareas.forEach((textarea) => {
    const title = textarea.dataset.docTitle || '';
    textarea.value = existingNotes[title] || '';

    textarea.addEventListener('input', () => {
      const notes = loadNotes();
      notes[title] = textarea.value;
      saveNotes(notes);
    });
  });

  if (downloadDocsButton) {
    downloadDocsButton.addEventListener('click', () => {
      const notes = loadNotes();
      const sections = textareas.map((textarea) => {
        const title = textarea.dataset.docTitle || 'Lab';
        const note = notes[title] || textarea.value || 'No notes added yet.';
        return `## ${title}\n${note}`;
      });

      const fileContent = [
        'Upepo Labs Learning Documentation',
        `Generated: ${new Date().toLocaleString()}`,
        '',
        ...sections,
      ].join('\n\n');

      const blob = new Blob([fileContent], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');

      link.href = url;
      link.download = 'upepo-labs-learning-documentation.txt';
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }
}