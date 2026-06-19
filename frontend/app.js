/* =====================================================
   ProjectFlow — Vanilla JavaScript Application
   Communicates with the FastAPI backend via REST API
   ===================================================== */

const API_BASE = 'http://localhost:8000';

// ─── State ───────────────────────────────────────────
let authToken = localStorage.getItem('pf_token') || null;
let currentUser = null;
let selectedProjectId = null;
let selectedProjectName = '';
let deleteCallback = null;

// Bootstrap modal instances
let projectModal, taskModal, confirmModal;

// ─── Init ─────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  projectModal = new bootstrap.Modal(document.getElementById('projectModal'));
  taskModal    = new bootstrap.Modal(document.getElementById('taskModal'));
  confirmModal = new bootstrap.Modal(document.getElementById('confirmModal'));

  if (authToken) {
    fetchCurrentUser().then(ok => { if (ok) showDashboard(); else showAuth(); });
  } else {
    showAuth();
  }
});

// ─── HTTP Helpers ─────────────────────────────────────
async function apiRequest(method, path, body = null, requireAuth = true) {
  const headers = { 'Content-Type': 'application/json' };
  if (requireAuth && authToken) headers['Authorization'] = `Bearer ${authToken}`;

  const opts = { method, headers };
  if (body) opts.body = JSON.stringify(body);

  const res = await fetch(`${API_BASE}${path}`, opts);
  if (res.status === 204) return null;

  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw { status: res.status, detail: data.detail || 'An error occurred' };
  return data;
}

// ─── Auth ─────────────────────────────────────────────
function showTab(tab) {
  document.getElementById('login-form').classList.toggle('d-none', tab !== 'login');
  document.getElementById('register-form').classList.toggle('d-none', tab !== 'register');
  document.getElementById('login-tab').classList.toggle('active', tab === 'login');
  document.getElementById('register-tab').classList.toggle('active', tab === 'register');
  clearAuthAlert();
}

async function handleLogin(e) {
  e.preventDefault();
  const btn = document.getElementById('login-btn');
  setButtonLoading(btn, true);
  clearAuthAlert();

  try {
    const data = await apiRequest('POST', '/api/auth/login', {
      email: document.getElementById('login-email').value,
      password: document.getElementById('login-password').value,
    }, false);

    authToken = data.access_token;
    localStorage.setItem('pf_token', authToken);
    await fetchCurrentUser();
    showDashboard();
  } catch (err) {
    showAuthAlert(err.detail || 'Login failed', 'danger');
  } finally {
    setButtonLoading(btn, false);
  }
}

async function handleRegister(e) {
  e.preventDefault();
  const btn = document.getElementById('register-btn');
  setButtonLoading(btn, true);
  clearAuthAlert();

  try {
    await apiRequest('POST', '/api/auth/register', {
      email: document.getElementById('reg-email').value,
      password: document.getElementById('reg-password').value,
    }, false);

    showAuthAlert('Account created! Please login.', 'success');
    setTimeout(() => showTab('login'), 1200);
  } catch (err) {
    showAuthAlert(err.detail || 'Registration failed', 'danger');
  } finally {
    setButtonLoading(btn, false);
  }
}

async function fetchCurrentUser() {
  try {
    currentUser = await apiRequest('GET', '/api/users/me');
    return true;
  } catch {
    authToken = null;
    localStorage.removeItem('pf_token');
    return false;
  }
}

function logout() {
  authToken = null;
  currentUser = null;
  selectedProjectId = null;
  localStorage.removeItem('pf_token');
  showAuth();
}

// ─── Section Transitions ──────────────────────────────
function showAuth() {
  document.getElementById('auth-section').classList.remove('d-none');
  document.getElementById('dashboard-section').classList.add('d-none');
  document.getElementById('nav-user-email').classList.add('d-none');
  document.getElementById('nav-logout-btn').classList.add('d-none');
}

function showDashboard() {
  document.getElementById('auth-section').classList.add('d-none');
  document.getElementById('dashboard-section').classList.remove('d-none');
  document.getElementById('nav-user-email').textContent = currentUser?.email || '';
  document.getElementById('nav-user-email').classList.remove('d-none');
  document.getElementById('nav-logout-btn').classList.remove('d-none');
  loadProjects();
}

// ─── Projects ─────────────────────────────────────────
async function loadProjects() {
  const list = document.getElementById('projects-list');
  const loading = document.getElementById('projects-loading');
  loading.classList.remove('d-none');
  list.innerHTML = '';

  try {
    const data = await apiRequest('GET', '/api/projects');
    loading.classList.add('d-none');

    document.getElementById('stat-projects').textContent = data.total;

    if (data.items.length === 0) {
      list.innerHTML = `<div class="empty-state text-center py-4">
        <i class="bi bi-folder-plus empty-icon"></i>
        <p class="text-muted mt-2 small">No projects yet. Create one!</p>
      </div>`;
      return;
    }

    data.items.forEach(p => list.appendChild(buildProjectItem(p)));

    // Auto-select first project
    if (!selectedProjectId && data.items.length > 0) {
      selectProject(data.items[0].id, data.items[0].name);
    } else if (selectedProjectId) {
      selectProject(selectedProjectId, selectedProjectName);
    }
  } catch (err) {
    loading.classList.add('d-none');
    list.innerHTML = `<div class="alert alert-danger">${err.detail}</div>`;
  }
}

function buildProjectItem(project) {
  const div = document.createElement('div');
  div.className = 'project-item' + (project.id === selectedProjectId ? ' active' : '');
  div.id = `proj-item-${project.id}`;
  div.innerHTML = `
    <div class="project-item-icon"><i class="bi bi-folder2"></i></div>
    <div class="project-item-info" onclick="selectProject(${project.id}, '${escHtml(project.name)}')">
      <div class="project-item-name">${escHtml(project.name)}</div>
      <div class="project-item-desc">${escHtml(project.description || 'No description')}</div>
    </div>
    <div class="project-actions">
      <button class="btn-icon btn-icon-edit" title="Edit" onclick="openEditProjectModal(${project.id}, '${escHtml(project.name)}', '${escHtml(project.description || '')}')">
        <i class="bi bi-pencil"></i>
      </button>
      <button class="btn-icon btn-icon-delete" title="Delete" onclick="confirmDelete('Delete project \"${escHtml(project.name)}\"?', () => deleteProject(${project.id}))">
        <i class="bi bi-trash"></i>
      </button>
    </div>`;
  return div;
}

function selectProject(id, name) {
  selectedProjectId = id;
  selectedProjectName = name;

  // Update active state
  document.querySelectorAll('.project-item').forEach(el => el.classList.remove('active'));
  const el = document.getElementById(`proj-item-${id}`);
  if (el) el.classList.add('active');

  document.getElementById('tasks-project-label').textContent = `Project: ${name}`;
  document.getElementById('add-task-btn').classList.remove('d-none');
  loadTasks(id);
}

// ─── Project CRUD ─────────────────────────────────────
function openCreateProjectModal() {
  document.getElementById('project-modal-title').textContent = 'New Project';
  document.getElementById('project-id').value = '';
  document.getElementById('project-name').value = '';
  document.getElementById('project-desc').value = '';
  document.getElementById('project-submit-btn').innerHTML = '<i class="bi bi-check-lg me-1"></i>Create Project';
  clearModalAlert('project-modal-alert');
  projectModal.show();
}

function openEditProjectModal(id, name, desc) {
  document.getElementById('project-modal-title').textContent = 'Edit Project';
  document.getElementById('project-id').value = id;
  document.getElementById('project-name').value = name;
  document.getElementById('project-desc').value = desc;
  document.getElementById('project-submit-btn').innerHTML = '<i class="bi bi-check-lg me-1"></i>Update Project';
  clearModalAlert('project-modal-alert');
  projectModal.show();
}

async function handleProjectSubmit(e) {
  e.preventDefault();
  const id = document.getElementById('project-id').value;
  const body = {
    name: document.getElementById('project-name').value,
    description: document.getElementById('project-desc').value || null,
  };

  try {
    if (id) {
      await apiRequest('PUT', `/api/projects/${id}`, body);
      showToast('Project updated!', 'success');
    } else {
      await apiRequest('POST', '/api/projects', body);
      showToast('Project created!', 'success');
    }
    projectModal.hide();
    loadProjects();
  } catch (err) {
    showModalAlert('project-modal-alert', err.detail, 'danger');
  }
}

async function deleteProject(id) {
  try {
    await apiRequest('DELETE', `/api/projects/${id}`);
    if (selectedProjectId === id) {
      selectedProjectId = null;
      document.getElementById('tasks-list').innerHTML = `<div class="empty-state text-center py-5">
        <i class="bi bi-cursor-fill empty-icon"></i>
        <p class="text-muted mt-2">Select a project to view its tasks</p>
      </div>`;
      document.getElementById('add-task-btn').classList.add('d-none');
      document.getElementById('tasks-project-label').textContent = 'Select a project to view tasks';
    }
    showToast('Project deleted.', 'info');
    loadProjects();
  } catch (err) {
    showToast(err.detail, 'danger');
  }
}

// ─── Tasks ────────────────────────────────────────────
async function loadTasks(projectId) {
  const list = document.getElementById('tasks-list');
  const loading = document.getElementById('tasks-loading');
  loading.classList.remove('d-none');
  list.innerHTML = '';

  try {
    const data = await apiRequest('GET', `/api/projects/${projectId}/tasks`);
    loading.classList.add('d-none');

    // Update stats
    const done = data.items.filter(t => t.status === 'DONE').length;
    const inProgress = data.items.filter(t => t.status === 'IN_PROGRESS').length;
    const todo = data.items.filter(t => t.status === 'TODO').length;
    document.getElementById('stat-done').textContent = done;
    document.getElementById('stat-inprogress').textContent = inProgress;
    document.getElementById('stat-todo').textContent = todo;

    if (data.items.length === 0) {
      list.innerHTML = `<div class="empty-state text-center py-5">
        <i class="bi bi-plus-circle empty-icon"></i>
        <p class="text-muted mt-2">No tasks yet. Add one!</p>
      </div>`;
      return;
    }

    data.items.forEach(t => list.appendChild(buildTaskCard(t)));
  } catch (err) {
    loading.classList.add('d-none');
    list.innerHTML = `<div class="alert alert-danger">${err.detail}</div>`;
  }
}

function buildTaskCard(task) {
  const statusMap = {
    'TODO': { cls: 'badge-todo', label: '📋 Todo' },
    'IN_PROGRESS': { cls: 'badge-inprogress', label: '⚡ In Progress' },
    'DONE': { cls: 'badge-done', label: '✅ Done' },
  };
  const s = statusMap[task.status] || statusMap['TODO'];
  const dueDateHtml = task.due_date
    ? `<span class="due-date-badge"><i class="bi bi-calendar3"></i>${new Date(task.due_date).toLocaleDateString()}</span>`
    : '';

  const div = document.createElement('div');
  div.className = 'task-card';
  div.id = `task-card-${task.id}`;
  div.innerHTML = `
    <div class="task-header">
      <div class="flex-1">
        <div class="task-title-text">${escHtml(task.title)}</div>
        ${task.description ? `<div class="task-desc">${escHtml(task.description)}</div>` : ''}
      </div>
      <div class="task-actions">
        <button class="btn-icon btn-icon-edit" title="Edit" onclick="openEditTaskModal(${task.id}, '${escHtml(task.title)}', '${escHtml(task.description || '')}', '${task.status}', '${task.due_date || ''}')">
          <i class="bi bi-pencil"></i>
        </button>
        <button class="btn-icon btn-icon-delete" title="Delete" onclick="confirmDelete('Delete task \"${escHtml(task.title)}\"?', () => deleteTask(${task.id}))">
          <i class="bi bi-trash"></i>
        </button>
      </div>
    </div>
    <div class="task-footer">
      <span class="badge-status ${s.cls}">${s.label}</span>
      ${dueDateHtml}
    </div>`;
  return div;
}

// ─── Task CRUD ────────────────────────────────────────
function openCreateTaskModal() {
  document.getElementById('task-modal-title').textContent = 'New Task';
  document.getElementById('task-id').value = '';
  document.getElementById('task-title').value = '';
  document.getElementById('task-description').value = '';
  document.getElementById('task-status').value = 'TODO';
  document.getElementById('task-due-date').value = '';
  document.getElementById('task-submit-btn').innerHTML = '<i class="bi bi-check-lg me-1"></i>Create Task';
  clearModalAlert('task-modal-alert');
  taskModal.show();
}

function openEditTaskModal(id, title, description, status, dueDate) {
  document.getElementById('task-modal-title').textContent = 'Edit Task';
  document.getElementById('task-id').value = id;
  document.getElementById('task-title').value = title;
  document.getElementById('task-description').value = description;
  document.getElementById('task-status').value = status;
  document.getElementById('task-due-date').value = dueDate ? dueDate.replace('Z','').substring(0,16) : '';
  document.getElementById('task-submit-btn').innerHTML = '<i class="bi bi-check-lg me-1"></i>Update Task';
  clearModalAlert('task-modal-alert');
  taskModal.show();
}

async function handleTaskSubmit(e) {
  e.preventDefault();
  const id = document.getElementById('task-id').value;
  const dueDateVal = document.getElementById('task-due-date').value;
  const body = {
    title: document.getElementById('task-title').value,
    description: document.getElementById('task-description').value || null,
    status: document.getElementById('task-status').value,
    due_date: dueDateVal ? new Date(dueDateVal).toISOString() : null,
  };

  try {
    if (id) {
      await apiRequest('PUT', `/api/tasks/${id}`, body);
      showToast('Task updated!', 'success');
    } else {
      await apiRequest('POST', `/api/projects/${selectedProjectId}/tasks`, body);
      showToast('Task created!', 'success');
    }
    taskModal.hide();
    loadTasks(selectedProjectId);
  } catch (err) {
    showModalAlert('task-modal-alert', err.detail, 'danger');
  }
}

async function deleteTask(id) {
  try {
    await apiRequest('DELETE', `/api/tasks/${id}`);
    showToast('Task deleted.', 'info');
    loadTasks(selectedProjectId);
  } catch (err) {
    showToast(err.detail, 'danger');
  }
}

// ─── Confirm Dialog ───────────────────────────────────
function confirmDelete(message, callback) {
  document.getElementById('confirm-message').textContent = message;
  deleteCallback = callback;
  const btn = document.getElementById('confirm-delete-btn');
  btn.onclick = () => { confirmModal.hide(); if (deleteCallback) deleteCallback(); };
  confirmModal.show();
}

// ─── UI Utilities ─────────────────────────────────────
function setButtonLoading(btn, loading) {
  btn.querySelector('.btn-text').classList.toggle('d-none', loading);
  btn.querySelector('.spinner-border').classList.toggle('d-none', !loading);
  btn.disabled = loading;
}

function showAuthAlert(msg, type) {
  const el = document.getElementById('auth-alert');
  el.className = `alert alert-${type}`;
  el.textContent = msg;
  el.classList.remove('d-none');
}
function clearAuthAlert() {
  document.getElementById('auth-alert').classList.add('d-none');
}

function showModalAlert(id, msg, type) {
  const el = document.getElementById(id);
  el.className = `alert alert-${type} mb-3`;
  el.textContent = msg;
  el.classList.remove('d-none');
}
function clearModalAlert(id) {
  document.getElementById(id).classList.add('d-none');
}

function showToast(message, type = 'success') {
  const toast = document.getElementById('app-toast');
  const toastMsg = document.getElementById('toast-message');
  toast.className = `toast align-items-center border-0 text-white bg-${type}`;
  toastMsg.textContent = message;
  new bootstrap.Toast(toast, { delay: 3000 }).show();
}

function togglePassword(inputId, btn) {
  const input = document.getElementById(inputId);
  const icon = btn.querySelector('i');
  if (input.type === 'password') {
    input.type = 'text';
    icon.className = 'bi bi-eye-slash';
  } else {
    input.type = 'password';
    icon.className = 'bi bi-eye';
  }
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
