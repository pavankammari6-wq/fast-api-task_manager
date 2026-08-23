from contextlib import asynccontextmanager
from typing import List
from fastapi import Depends, FastAPI, HTTPException, Path, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import Base, engine, get_db
import models
import crud
import schemas

# Ensure tables exist (essential for serverless where lifespan may not fire)
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="FastAPI Task Manager",
    description="Full CRUD REST API configured for Visual Studio Code and Vercel",
    version="1.0.0",
    lifespan=lifespan,
)


# Enable CORS for frontend clients and development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from fastapi.responses import HTMLResponse, RedirectResponse

HTML_FRONTEND = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FastAPI Task Manager</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    body { font-family: 'Inter', sans-serif; }
    .task-enter { animation: slideIn 0.25s ease-out forwards; }
    @keyframes slideIn {
      from { opacity: 0; transform: translateY(-10px); }
      to { opacity: 1; transform: translateY(0); }
    }
  </style>
</head>
<body class="bg-slate-900 text-slate-100 min-h-screen flex flex-col items-center py-8 px-4 sm:px-6">

  <!-- Main Container -->
  <div class="w-full max-w-3xl space-y-6">
    
    <!-- Top Header -->
    <header class="bg-slate-800/80 backdrop-blur border border-slate-700/60 rounded-2xl p-6 shadow-xl flex flex-col sm:flex-row justify-between items-center gap-4">
      <div class="flex items-center gap-3">
        <div class="w-12 h-12 bg-gradient-to-tr from-indigo-500 to-emerald-400 rounded-xl flex items-center justify-center shadow-lg shadow-indigo-500/20">
          <i class="fa-solid fa-list-check text-2xl text-white"></i>
        </div>
        <div>
          <h1 class="text-2xl font-bold tracking-tight bg-gradient-to-r from-white to-slate-300 bg-clip-text text-transparent">TaskFlow Manager</h1>
          <div class="flex items-center gap-2 mt-0.5">
            <span class="inline-block w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span class="text-xs text-slate-400 font-medium">FastAPI Backend Live</span>
          </div>
        </div>
      </div>
      <div class="flex items-center gap-2.5">
        <a href="/docs" target="_blank" class="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-700/80 hover:bg-slate-700 text-slate-200 border border-slate-600/60 transition shadow-sm">
          <i class="fa-solid fa-code text-indigo-400"></i> API Docs (/docs)
        </a>
      </div>
    </header>

    <!-- Stats Card -->
    <div class="grid grid-cols-3 gap-3">
      <div class="bg-slate-800/50 border border-slate-700/40 rounded-xl p-4 text-center">
        <p class="text-xs font-medium text-slate-400 uppercase tracking-wider">Total Tasks</p>
        <p id="stat-total" class="text-2xl font-bold text-white mt-1">0</p>
      </div>
      <div class="bg-slate-800/50 border border-slate-700/40 rounded-xl p-4 text-center">
        <p class="text-xs font-medium text-amber-400/80 uppercase tracking-wider">Pending</p>
        <p id="stat-pending" class="text-2xl font-bold text-amber-300 mt-1">0</p>
      </div>
      <div class="bg-slate-800/50 border border-slate-700/40 rounded-xl p-4 text-center">
        <p class="text-xs font-medium text-emerald-400/80 uppercase tracking-wider">Completed</p>
        <p id="stat-completed" class="text-2xl font-bold text-emerald-300 mt-1">0</p>
      </div>
    </div>

    <!-- Create Task Section -->
    <section class="bg-slate-800/80 border border-slate-700/60 rounded-2xl p-6 shadow-xl">
      <h2 class="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2">
        <i class="fa-solid fa-plus-circle text-indigo-400"></i> Create New Task
      </h2>
      <form id="task-form" class="space-y-3" onsubmit="handleCreateTask(event)">
        <div>
          <input 
            type="text" 
            id="task-title" 
            placeholder="What needs to be done? (e.g. Build REST API)" 
            required 
            class="w-full px-4 py-3 bg-slate-900/90 border border-slate-700 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition text-sm"
          />
        </div>
        <div>
          <input 
            type="text" 
            id="task-desc" 
            placeholder="Add description or notes (optional)" 
            class="w-full px-4 py-2.5 bg-slate-900/90 border border-slate-700 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition text-sm"
          />
        </div>
        <button 
          type="submit" 
          id="submit-btn" 
          class="w-full py-3 px-4 bg-gradient-to-r from-indigo-500 to-indigo-600 hover:from-indigo-600 hover:to-indigo-700 text-white font-semibold rounded-xl text-sm transition duration-200 flex items-center justify-center gap-2 shadow-lg shadow-indigo-500/25 active:scale-[0.99]"
        >
          <i class="fa-solid fa-plus"></i> Add Task
        </button>
      </form>
    </section>

    <!-- Filters & Search -->
    <div class="flex flex-col sm:flex-row justify-between items-center gap-3">
      <div class="flex bg-slate-800/90 p-1 rounded-xl border border-slate-700/60 w-full sm:w-auto">
        <button onclick="setFilter('all')" id="tab-all" class="flex-1 sm:flex-none px-4 py-1.5 rounded-lg text-xs font-semibold transition bg-indigo-600 text-white shadow-sm">All</button>
        <button onclick="setFilter('pending')" id="tab-pending" class="flex-1 sm:flex-none px-4 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:text-slate-200 transition">Pending</button>
        <button onclick="setFilter('completed')" id="tab-completed" class="flex-1 sm:flex-none px-4 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:text-slate-200 transition">Completed</button>
      </div>
      <div class="relative w-full sm:w-64">
        <i class="fa-solid fa-magnifying-glass absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500 text-xs"></i>
        <input 
          type="text" 
          id="search-input" 
          placeholder="Search tasks..." 
          oninput="handleSearch()" 
          class="w-full pl-9 pr-3 py-1.5 bg-slate-800/90 border border-slate-700/60 rounded-xl text-slate-200 placeholder-slate-500 text-xs focus:outline-none focus:ring-1 focus:ring-indigo-500"
        />
      </div>
    </div>

    <!-- Task List -->
    <div id="task-list" class="space-y-2.5">
      <div class="text-center py-12 text-slate-500 bg-slate-800/30 rounded-2xl border border-slate-800">
        <i class="fa-solid fa-spinner fa-spin text-2xl mb-2 text-indigo-400"></i>
        <p class="text-sm">Loading tasks...</p>
      </div>
    </div>

  </div>

  <!-- Toast Notification Container -->
  <div id="toast-container" class="fixed bottom-6 right-6 z-50 space-y-2"></div>

  <!-- Edit Modal -->
  <div id="edit-modal" class="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">
    <div class="bg-slate-800 border border-slate-700 rounded-2xl p-6 w-full max-w-md shadow-2xl space-y-4">
      <div class="flex justify-between items-center">
        <h3 class="text-lg font-bold text-white flex items-center gap-2">
          <i class="fa-solid fa-pen-to-square text-indigo-400"></i> Edit Task
        </h3>
        <button onclick="closeEditModal()" class="text-slate-400 hover:text-slate-200 text-sm">
          <i class="fa-solid fa-xmark text-lg"></i>
        </button>
      </div>
      <form onsubmit="handleSaveEdit(event)" class="space-y-3">
        <input type="hidden" id="edit-task-id" />
        <div>
          <label class="block text-xs font-semibold text-slate-400 mb-1">Title</label>
          <input type="text" id="edit-task-title" required class="w-full px-3.5 py-2 bg-slate-900 border border-slate-700 rounded-xl text-slate-100 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
        </div>
        <div>
          <label class="block text-xs font-semibold text-slate-400 mb-1">Description</label>
          <textarea id="edit-task-desc" rows="3" class="w-full px-3.5 py-2 bg-slate-900 border border-slate-700 rounded-xl text-slate-100 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"></textarea>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <button type="button" onclick="closeEditModal()" class="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-slate-200 rounded-xl text-xs font-semibold transition">Cancel</button>
          <button type="submit" class="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold shadow-lg shadow-indigo-500/25 transition">Save Changes</button>
        </div>
      </form>
    </div>
  </div>

  <script>
    let allTasks = [];
    let currentFilter = 'all';
    let searchQuery = '';

    // Fetch all tasks on load
    async function loadTasks() {
      try {
        const res = await fetch('/tasks/');
        if (!res.ok) throw new Error('Failed to load tasks');
        allTasks = await res.json();
        renderTasks();
      } catch (err) {
        showToast('Error loading tasks: ' + err.message, 'error');
      }
    }

    function renderTasks() {
      const container = document.getElementById('task-list');
      
      // Update statistics
      const total = allTasks.length;
      const completed = allTasks.filter(t => t.completed).length;
      const pending = total - completed;
      document.getElementById('stat-total').innerText = total;
      document.getElementById('stat-pending').innerText = pending;
      document.getElementById('stat-completed').innerText = completed;

      // Filter tasks
      let filtered = allTasks.filter(t => {
        if (currentFilter === 'pending') return !t.completed;
        if (currentFilter === 'completed') return t.completed;
        return true;
      });

      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        filtered = filtered.filter(t => 
          t.title.toLowerCase().includes(q) || 
          (t.description && t.description.toLowerCase().includes(q))
        );
      }

      if (filtered.length === 0) {
        container.innerHTML = `
          <div class="text-center py-12 text-slate-500 bg-slate-800/30 rounded-2xl border border-slate-800">
            <i class="fa-solid fa-clipboard-list text-3xl mb-2 text-slate-600"></i>
            <p class="text-sm font-medium">No tasks found</p>
            <p class="text-xs text-slate-600 mt-0.5">${searchQuery ? 'Try modifying your search' : 'Add your first task above!'}</p>
          </div>
        `;
        return;
      }

      container.innerHTML = filtered.map(t => `
        <div class="task-enter bg-slate-800/80 border ${t.completed ? 'border-slate-800 bg-slate-800/40' : 'border-slate-700/60'} rounded-2xl p-4 transition-all duration-200 hover:border-slate-600 flex items-center justify-between gap-3 shadow-md">
          <div class="flex items-start gap-3.5 min-w-0 flex-1">
            <button onclick="toggleComplete(${t.id}, ${t.completed})" class="mt-0.5 w-5 h-5 rounded-lg border flex items-center justify-center transition ${t.completed ? 'bg-emerald-500 border-emerald-500 text-white' : 'border-slate-600 hover:border-indigo-400'}">
              ${t.completed ? '<i class="fa-solid fa-check text-xs"></i>' : ''}
            </button>
            <div class="min-w-0 flex-1">
              <h3 class="text-sm font-semibold text-slate-100 truncate ${t.completed ? 'line-through text-slate-500' : ''}">${escapeHtml(t.title)}</h3>
              ${t.description ? `<p class="text-xs text-slate-400 mt-0.5 line-clamp-2 ${t.completed ? 'line-through text-slate-600' : ''}">${escapeHtml(t.description)}</p>` : ''}
              <span class="inline-block text-[10px] font-medium text-slate-500 mt-1.5">
                <i class="fa-regular fa-clock"></i> ${new Date(t.created_at).toLocaleDateString()}
              </span>
            </div>
          </div>
          <div class="flex items-center gap-1.5">
            <button onclick="openEditModal(${t.id})" title="Edit Task" class="p-2 text-slate-400 hover:text-indigo-300 hover:bg-slate-700/60 rounded-xl transition text-xs">
              <i class="fa-solid fa-pen"></i>
            </button>
            <button onclick="deleteTask(${t.id})" title="Delete Task" class="p-2 text-slate-400 hover:text-rose-400 hover:bg-slate-700/60 rounded-xl transition text-xs">
              <i class="fa-solid fa-trash-can"></i>
            </button>
          </div>
        </div>
      `).join('');
    }

    async function handleCreateTask(e) {
      e.preventDefault();
      const titleInput = document.getElementById('task-title');
      const descInput = document.getElementById('task-desc');
      const btn = document.getElementById('submit-btn');

      const title = titleInput.value.trim();
      const description = descInput.value.trim();
      if (!title) return;

      btn.disabled = true;
      btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Adding...';

      try {
        const res = await fetch('/tasks/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ title, description })
        });
        if (!res.ok) throw new Error('Failed to create task');
        const created = await res.json();
        allTasks.unshift(created);
        titleInput.value = '';
        descInput.value = '';
        renderTasks();
        showToast('Task added successfully!', 'success');
      } catch (err) {
        showToast(err.message, 'error');
      } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-plus"></i> Add Task';
      }
    }

    async function toggleComplete(id, currentStatus) {
      try {
        const res = await fetch(`/tasks/${id}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ completed: !currentStatus })
        });
        if (!res.ok) throw new Error('Failed to update task');
        const updated = await res.json();
        const idx = allTasks.findIndex(t => t.id === id);
        if (idx !== -1) allTasks[idx] = updated;
        renderTasks();
        showToast(!currentStatus ? 'Task completed! 🎉' : 'Task marked pending', 'info');
      } catch (err) {
        showToast(err.message, 'error');
      }
    }

    async function deleteTask(id) {
      if (!confirm('Are you sure you want to delete this task?')) return;
      try {
        const res = await fetch(`/tasks/${id}`, { method: 'DELETE' });
        if (!res.ok) throw new Error('Failed to delete task');
        allTasks = allTasks.filter(t => t.id !== id);
        renderTasks();
        showToast('Task deleted', 'info');
      } catch (err) {
        showToast(err.message, 'error');
      }
    }

    function openEditModal(id) {
      const task = allTasks.find(t => t.id === id);
      if (!task) return;
      document.getElementById('edit-task-id').value = task.id;
      document.getElementById('edit-task-title').value = task.title;
      document.getElementById('edit-task-desc').value = task.description || '';
      document.getElementById('edit-modal').classList.remove('hidden');
    }

    function closeEditModal() {
      document.getElementById('edit-modal').classList.add('hidden');
    }

    async function handleSaveEdit(e) {
      e.preventDefault();
      const id = parseInt(document.getElementById('edit-task-id').value);
      const title = document.getElementById('edit-task-title').value.trim();
      const description = document.getElementById('edit-task-desc').value.trim();

      try {
        const res = await fetch(`/tasks/${id}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ title, description })
        });
        if (!res.ok) throw new Error('Failed to update task');
        const updated = await res.json();
        const idx = allTasks.findIndex(t => t.id === id);
        if (idx !== -1) allTasks[idx] = updated;
        closeEditModal();
        renderTasks();
        showToast('Task updated successfully!', 'success');
      } catch (err) {
        showToast(err.message, 'error');
      }
    }

    function setFilter(filter) {
      currentFilter = filter;
      ['all', 'pending', 'completed'].forEach(f => {
        const el = document.getElementById('tab-' + f);
        if (f === filter) {
          el.className = 'flex-1 sm:flex-none px-4 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 text-white shadow-sm transition';
        } else {
          el.className = 'flex-1 sm:flex-none px-4 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:text-slate-200 transition';
        }
      });
      renderTasks();
    }

    function handleSearch() {
      searchQuery = document.getElementById('search-input').value;
      renderTasks();
    }

    function showToast(msg, type = 'info') {
      const container = document.getElementById('toast-container');
      const toast = document.createElement('div');
      const colors = {
        success: 'bg-emerald-500/90 text-white border-emerald-400',
        error: 'bg-rose-500/90 text-white border-rose-400',
        info: 'bg-indigo-600/90 text-white border-indigo-400'
      };
      toast.className = `px-4 py-2.5 rounded-xl border backdrop-blur text-xs font-semibold shadow-2xl transition duration-300 transform translate-y-2 opacity-0 flex items-center gap-2 ${colors[type] || colors.info}`;
      toast.innerHTML = `<i class="fa-solid ${type === 'success' ? 'fa-check-circle' : type === 'error' ? 'fa-triangle-exclamation' : 'fa-circle-info'}"></i> ${escapeHtml(msg)}`;
      container.appendChild(toast);

      requestAnimationFrame(() => {
        toast.classList.remove('translate-y-2', 'opacity-0');
      });

      setTimeout(() => {
        toast.classList.add('opacity-0', 'translate-y-2');
        setTimeout(() => toast.remove(), 300);
      }, 3000);
    }

    function escapeHtml(str) {
      if (!str) return '';
      return str.replace(/[&<>'"]/g, tag => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
      }[tag] || tag));
    }

    // Initialize
    loadTasks();
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def serve_frontend():
    """Serves the interactive Task Manager Web UI"""
    return HTMLResponse(content=HTML_FRONTEND)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "message": "FastAPI is running successfully in VS Code!"}




@app.post(
    "/tasks/",
    response_model=schemas.TaskResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tasks"],
)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.create_task(db=db, task=task)


@app.get("/tasks/", response_model=List[schemas.TaskResponse], tags=["Tasks"])
def read_tasks(
    skip: int = Query(default=0, ge=0, description="Number of items to skip"),
    limit: int = Query(default=100, ge=1, le=100, description="Max items to retrieve"),
    db: Session = Depends(get_db),
):
    return crud.get_tasks(db=db, skip=skip, limit=limit)


@app.get("/tasks/{task_id}", response_model=schemas.TaskResponse, tags=["Tasks"])
def read_task(
    task_id: int = Path(..., gt=0, description="Task ID to retrieve"),
    db: Session = Depends(get_db),
):
    task = crud.get_task(db=db, task_id=task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return task


@app.patch("/tasks/{task_id}", response_model=schemas.TaskResponse, tags=["Tasks"])
def update_task(
    task_update: schemas.TaskUpdate,
    task_id: int = Path(..., gt=0, description="Task ID to update"),
    db: Session = Depends(get_db),
):
    task = crud.update_task(db=db, task_id=task_id, task_update=task_update)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return task


@app.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Tasks"],
)
def delete_task(
    task_id: int = Path(..., gt=0, description="Task ID to delete"),
    db: Session = Depends(get_db),
):
    deleted = crud.delete_task(db=db, task_id=task_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return None

