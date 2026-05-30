document.querySelectorAll('.reveal').forEach((el) => el.classList.add('visible'));

const params = new URLSearchParams(window.location.search);
const projectSelect = document.getElementById('projectSelect');
const proofDisplay = document.getElementById('proofDisplay');
const photoInput = document.getElementById('photoInput');
const previewWrap = document.getElementById('previewWrap');
const previewImg = document.getElementById('previewImg');
const embedBtn = document.getElementById('embedBtn');
const embedStatus = document.getElementById('embedStatus');
const themeToggle = document.getElementById('themeToggle');
const backToApp = document.getElementById('backToApp');

let projects = [];

const storedTheme = localStorage.getItem('tmt-theme');
if (storedTheme === 'light') {
  document.body.classList.add('light');
  if (themeToggle) themeToggle.textContent = 'Dark Mode';
}

if (themeToggle) {
  themeToggle.addEventListener('click', () => {
    const isLight = document.body.classList.toggle('light');
    localStorage.setItem('tmt-theme', isLight ? 'light' : 'dark');
    themeToggle.textContent = isLight ? 'Dark Mode' : 'Light Mode';
  });
}

const selectedProject = () => projects.find((p) => String(p.id) === projectSelect.value);

const updateProofDisplay = () => {
  const p = selectedProject();
  proofDisplay.textContent = p?.proof_token || '—';
  embedBtn.disabled = !p || !photoInput.files.length;
  if (p && backToApp) {
    backToApp.href = `index.html#app`;
  }
};

const loadProjects = async () => {
  try {
    const res = await fetch('/api/projects');
    const data = await res.json();
    projects = data.projects || [];
    projectSelect.innerHTML = projects
      .map(
        (p) =>
          `<option value="${p.id}">#${p.id} — ${p.name}${p.frozen ? ' (frozen)' : ''}</option>`
      )
      .join('');

    const preselect = params.get('project_id');
    if (preselect && projects.some((p) => String(p.id) === preselect)) {
      projectSelect.value = preselect;
    }
    updateProofDisplay();
  } catch {
    projectSelect.innerHTML = '<option value="">Could not load projects</option>';
    embedStatus.textContent = 'Start Flask server (python server.py) and refresh.';
  }
};

projectSelect?.addEventListener('change', updateProofDisplay);

photoInput?.addEventListener('change', () => {
  const file = photoInput.files[0];
  if (!file) {
    previewWrap.hidden = true;
    embedBtn.disabled = true;
    return;
  }
  previewImg.src = URL.createObjectURL(file);
  previewWrap.hidden = false;
  updateProofDisplay();
});

embedBtn?.addEventListener('click', async () => {
  const p = selectedProject();
  const file = photoInput.files[0];
  if (!p || !file) return;

  embedStatus.textContent = 'Embedding proof (visible watermark + hidden fingerprint)…';
  embedBtn.disabled = true;

  const formData = new FormData();
  formData.append('project_id', p.id);
  formData.append('file', file);

  try {
    const res = await fetch('/api/embed-proof', { method: 'POST', body: formData });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      if (res.status === 405) {
        throw new Error('Server blocked embed (restart Flask: python server.py)');
      }
      throw new Error(err.error || `Embed failed (${res.status})`);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `tmt-proof-project-${p.id}.png`;
    a.click();
    URL.revokeObjectURL(url);
    embedStatus.textContent =
      'Done! Upload the downloaded PNG on the dashboard and click Verify (no need to paste Proof ID).';
  } catch (error) {
    embedStatus.textContent = error.message;
  } finally {
    embedBtn.disabled = false;
    updateProofDisplay();
  }
});

loadProjects();
