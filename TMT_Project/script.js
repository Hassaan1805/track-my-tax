const nav = document.querySelector('[data-nav]');
const toggle = document.querySelector('.menu-toggle');
const themeToggle = document.getElementById('themeToggle');

if (toggle && nav) {
  toggle.addEventListener('click', () => {
    const isOpen = nav.classList.toggle('open');
    toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  });
}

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

const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
      }
    });
  },
  { threshold: 0.2 }
);

document.querySelectorAll('.reveal').forEach((el) => observer.observe(el));

const walletInput = document.getElementById('walletInput');
const loadWalletBtn = document.getElementById('loadWallet');
const balanceDisplay = document.getElementById('balanceDisplay');
const mintAmount = document.getElementById('mintAmount');
const mintCreditsBtn = document.getElementById('mintCredits');
const mintStatus = document.getElementById('mintStatus');
const projectsGrid = document.getElementById('projectsGrid');
const galleryGrid = document.getElementById('galleryGrid');
const createProjectBtn = document.getElementById('createProject');
const createProjectStatus = document.getElementById('createProjectStatus');
const projectName = document.getElementById('projectName');
const projectBudget = document.getElementById('projectBudget');
const projectContractor = document.getElementById('projectContractor');
const projectLat = document.getElementById('projectLat');
const projectLon = document.getElementById('projectLon');

const state = {
  address: '',
  projects: [],
};

const apiFetch = async (url, options = {}) => {
  const response = await fetch(url, options);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const message = payload.details?.hint || payload.error || 'Request failed';
    throw new Error(message);
  }
  return response.json();
};

const statusText = (project) => {
  if (project.frozen) return 'Red (Frozen)';
  if (project.verified) return 'Green (Verified & Ready)';
  return 'Yellow (In Progress)';
};

const statusClass = (project) => {
  if (project.frozen) return 'red';
  if (project.verified) return 'green';
  return 'yellow';
};

const riskClass = (project) => {
  const risk = (project.risk || 'LOW').toLowerCase();
  return `risk-${risk}`;
};

const renderProjects = () => {
  if (!projectsGrid) return;
  projectsGrid.innerHTML = state.projects
    .map(
      (project) => `
      <div class="project-card" data-project-id="${project.id}">
        <span class="status-pill ${statusClass(project)}">${statusText(project)}</span>
        <span class="risk-pill ${riskClass(project)}">Risk: ${project.risk || 'LOW'} (${project.risk_confidence || 0}%)</span>
        <h4>Project ${project.id}: ${project.name}</h4>
        <p class="muted">Budget: ${project.budget}, Escrow: ${project.escrow}, Verified: ${project.verified}, Frozen: ${project.frozen}</p>
        <p class="muted proof-id-line"><strong>Proof ID:</strong> <code class="proof-token">${project.proof_token || '—'}</code></p>
        <p class="muted">Send this ID to your contractor abroad. They include it in the photo or you paste it below.</p>
        <a class="ghost-link embed-link" href="embed-proof.html?project_id=${project.id}">Embed Proof ID in photo (recommended)</a>
        <a class="ghost-link marker-link" href="/api/projects/${project.id}/marker.png" download>Download blank marker image</a>
        <div class="project-actions">
          <button class="danger-btn delete-btn" type="button">Remove Project</button>
          <label>Allocate Credits</label>
          <input type="number" min="0" value="0" class="alloc-input" />
          <button class="ghost-btn alloc-btn" type="button">Allocate</button>
          <label>Upload completion photo (from contractor)</label>
          <input type="file" accept=".jpg,.jpeg,.png" class="verify-file" />
          <label>Proof ID (only if you did not use embed-proof.html)</label>
          <input type="text" class="proof-code" placeholder="Leave blank if photo was embedded" />
          <button class="cta-btn verify-btn" type="button">Verify Project</button>
          <p class="muted status-line"></p>
        </div>
      </div>
    `
    )
    .join('');

  projectsGrid.querySelectorAll('.alloc-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const card = btn.closest('.project-card');
      const projectId = card.dataset.projectId;
      const amount = card.querySelector('.alloc-input').value;
      const statusLine = card.querySelector('.status-line');
      statusLine.textContent = '';
      if (!state.address) {
        statusLine.textContent = 'Load a wallet first.';
        return;
      }

      try {
        await apiFetch('/api/allocate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            address: state.address,
            amount: Number(amount),
            project_id: Number(projectId),
          }),
        });
        await refreshProjects();
        await refreshBalance();
        statusLine.textContent = 'Credits allocated to escrow.';
      } catch (error) {
        statusLine.textContent = error.message;
      }
    });
  });

  projectsGrid.querySelectorAll('.verify-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const card = btn.closest('.project-card');
      const projectId = card.dataset.projectId;
      const fileInput = card.querySelector('.verify-file');
      const statusLine = card.querySelector('.status-line');
      statusLine.textContent = '';

      if (!fileInput.files.length) {
        statusLine.textContent = 'Please upload an image first.';
        return;
      }

      const proofInput = card.querySelector('.proof-code');
      const formData = new FormData();
      formData.append('project_id', projectId);
      formData.append('file', fileInput.files[0]);
      if (proofInput?.value.trim()) {
        formData.append('proof_code', proofInput.value.trim());
      }

      try {
        const result = await apiFetch('/api/verify', {
          method: 'POST',
          body: formData,
        });
        await refreshProjects();
        if (result.forensic_ok) {
          const strength = result.details?.proof_strength === 'strong' ? 'Embedded proof verified.' : 'Manual Proof ID accepted (weak).';
          statusLine.textContent = `${strength} Funds released.`;
        } else {
          const hint = result.details?.hint || result.error || result.reason || 'unknown';
          statusLine.textContent = `Verification failed (not frozen — fix and retry). ${hint}`;
        }
      } catch (error) {
        statusLine.textContent = error.message;
      }
    });
  });

  projectsGrid.querySelectorAll('.delete-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const card = btn.closest('.project-card');
      const projectId = card.dataset.projectId;
      const statusLine = card.querySelector('.status-line');
      const confirmed = window.confirm('Remove this project from the dashboard?');
      if (!confirmed) return;

      try {
        await apiFetch('/api/projects/delete', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ project_id: Number(projectId) }),
        });
        await refreshProjects();
      } catch (error) {
        if (statusLine) statusLine.textContent = error.message;
      }
    });
  });
};

const galleryTag = (project) => {
  if (project.frozen) return 'Frozen';
  if (project.verified) return 'Verified';
  if (project.escrow > 0) return 'In Review';
  return 'Live';
};

const gallerySummary = (project) => {
  if (project.frozen) return 'Verification failed. Funds locked.';
  if (project.verified) return 'Verified and ready to release.';
  if (project.escrow > 0) return 'Escrow funded, evidence pending.';
  return 'Proof upload active for final release.';
};

const renderGallery = () => {
  if (!galleryGrid) return;
  galleryGrid.innerHTML = state.projects
    .map(
      (project) => `
      <div class="gallery-item reveal">
        <div class="gallery-body">
          <span class="tag">${galleryTag(project)}</span>
          <h3>${project.name}</h3>
          <p>${gallerySummary(project)}</p>
        </div>
        <div class="gallery-overlay">
          <h3>${project.name}</h3>
          <p>Budget: ${project.budget}, Escrow: ${project.escrow}, Risk: ${project.risk}</p>
        </div>
      </div>
    `
    )
    .join('');

  galleryGrid.querySelectorAll('.reveal').forEach((el) => observer.observe(el));
};

const refreshProjects = async () => {
  try {
    const payload = await apiFetch('/api/projects');
    state.projects = payload.projects || [];
    renderProjects();
    renderGallery();
  } catch (error) {
    if (projectsGrid) {
      projectsGrid.innerHTML = `<p class="muted">${error.message}</p>`;
    }
    if (galleryGrid) {
      galleryGrid.innerHTML = `<p class="muted">${error.message}</p>`;
    }
  }
};

const refreshBalance = async () => {
  if (!state.address) return;
  const payload = await apiFetch('/api/balance', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ address: state.address }),
  });
  if (balanceDisplay) {
    balanceDisplay.textContent = `Citizen Credits: ${payload.balance}`;
  }
};

if (loadWalletBtn) {
  loadWalletBtn.addEventListener('click', async () => {
    state.address = walletInput ? walletInput.value.trim() : '';
    if (!state.address) {
      if (balanceDisplay) balanceDisplay.textContent = 'Citizen Credits: --';
      return;
    }

    try {
      await refreshBalance();
      if (mintStatus) mintStatus.textContent = '';
    } catch (error) {
      if (balanceDisplay) balanceDisplay.textContent = 'Citizen Credits: --';
      if (mintStatus) mintStatus.textContent = error.message;
    }
  });
}

if (mintCreditsBtn) {
  mintCreditsBtn.addEventListener('click', async () => {
    if (!state.address) {
      if (mintStatus) mintStatus.textContent = 'Load a wallet first.';
      return;
    }
    if (!mintAmount) return;

    try {
      const payload = await apiFetch('/api/mint', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          address: state.address,
          amount: Number(mintAmount.value),
        }),
      });
      if (balanceDisplay) {
        balanceDisplay.textContent = `Citizen Credits: ${payload.balance}`;
      }
      if (mintStatus) mintStatus.textContent = 'Credits minted on blockchain.';
    } catch (error) {
      if (mintStatus) mintStatus.textContent = error.message;
    }
  });
}

if (projectsGrid) {
  refreshProjects();
}

if (createProjectBtn) {
  createProjectBtn.addEventListener('click', async () => {
    if (!projectName || !projectBudget || !projectContractor) return;
    if (createProjectStatus) createProjectStatus.textContent = '';

    try {
      await apiFetch('/api/projects/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: projectName.value.trim(),
          budget: Number(projectBudget.value),
          contractor: projectContractor.value.trim(),
          target_lat: projectLat ? Number(projectLat.value) : undefined,
          target_lon: projectLon ? Number(projectLon.value) : undefined,
        }),
      });
      await refreshProjects();
      if (createProjectStatus) {
        createProjectStatus.textContent = 'Project created successfully.';
      }
    } catch (error) {
      if (createProjectStatus) createProjectStatus.textContent = error.message;
    }
  });
}
