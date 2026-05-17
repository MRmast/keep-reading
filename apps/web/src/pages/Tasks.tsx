import { useState, useEffect } from 'react';
import {
  ListTodo, Plus, Loader2, Trash2, X, CheckCircle2, Clock,
  AlertCircle, Play, ArrowRight,
} from 'lucide-react';
import {
  getTasks, getTask, createTask, deleteTask,
} from '../services/api';

interface TaskItem {
  id: string;
  title: string;
  description?: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  priority?: number;
  createdAt?: string;
  completedAt?: string;
  agentType?: string;
}

export default function TasksPage() {
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'pending' | 'running' | 'completed' | 'failed'>('all');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [detailTask, setDetailTask] = useState<TaskItem | null>(null);
  const [showDetail, setShowDetail] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);

  // Form
  const [formTitle, setFormTitle] = useState('');
  const [formDesc, setFormDesc] = useState('');
  const [formAgent, setFormAgent] = useState('analyzer');
  const [formPriority, setFormPriority] = useState(5);
  const [formLoading, setFormLoading] = useState(false);

  useEffect(() => {
    loadTasks();
  }, []);

  const loadTasks = async () => {
    setLoading(true);
    try {
      const res = await getTasks();
      const items = res.data.items || [];
      setTasks(items.map((t: any) => ({
        id: t.id,
        title: t.title || t.name || 'Untitled',
        description: t.description,
        status: t.status || 'pending',
        priority: t.priority || 0,
        createdAt: t.createdAt,
        completedAt: t.completedAt,
        agentType: t.agentType || t.agent_type,
      })));
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!formTitle.trim()) return;
    setFormLoading(true);
    try {
      await createTask({
        title: formTitle.trim(),
        description: formDesc.trim() || undefined,
        agentType: formAgent,
        priority: formPriority,
      });
      setShowCreateModal(false);
      setFormTitle('');
      setFormDesc('');
      setFormAgent('analyzer');
      setFormPriority(5);
      await loadTasks();
    } catch {
      // ignore
    } finally {
      setFormLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this task?')) return;
    try {
      await deleteTask(id);
      await loadTasks();
      if (detailTask?.id === id) setShowDetail(false);
    } catch {
      // ignore
    }
  };

  const openDetail = async (task: TaskItem) => {
    setDetailTask(task);
    setShowDetail(true);
    setDetailLoading(true);
    try {
      const res = await getTask(task.id);
      const data = res.data;
      setDetailTask({
        id: data.id,
        title: data.title || data.name || 'Untitled',
        description: data.description,
        status: data.status || 'pending',
        priority: data.priority || 0,
        createdAt: data.createdAt,
        completedAt: data.completedAt,
        agentType: data.agentType || data.agent_type,
      });
    } catch {
      // keep existing
    } finally {
      setDetailLoading(false);
    }
  };

  const filteredTasks = filter === 'all'
    ? tasks
    : tasks.filter((t) => t.status === filter);

  const statusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircle2 className="w-4 h-4 text-emerald-500" />;
      case 'running': return <Play className="w-4 h-4 text-primary-500" />;
      case 'failed': return <AlertCircle className="w-4 h-4 text-red-500" />;
      default: return <Clock className="w-4 h-4 text-amber-500" />;
    }
  };

  const statusBadge = (status: string) => {
    const map: Record<string, string> = {
      pending: 'badge-amber',
      running: 'badge-blue',
      completed: 'badge-green',
      failed: 'badge-red',
    };
    return <span className={map[status] || 'badge-gray'}>{status}</span>;
  };

  return (
    <div className="p-8 max-w-5xl mx-auto animate-fade-in">
      <div className="page-header">
        <div>
          <h2 className="page-title flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center shadow-glow">
              <ListTodo className="w-5 h-5 text-white" />
            </div>
            Tasks
          </h2>
          <p className="text-slate-500 mt-1">Manage research tasks and agent assignments.</p>
        </div>
        <button onClick={() => setShowCreateModal(true)} className="btn-primary gap-2">
          <Plus className="w-4 h-4" />
          New Task
        </button>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-2 mb-6">
        {(['all', 'pending', 'running', 'completed', 'failed'] as const).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
              filter === f
                ? 'bg-primary-600 text-white shadow-sm'
                : 'bg-white text-slate-600 border border-slate-200 hover:border-primary-300 hover:text-primary-700'
            }`}
          >
            {f.charAt(0).toUpperCase() + f.slice(1)}
            <span className={`ml-1.5 text-xs ${filter === f ? 'text-primary-200' : 'text-slate-400'}`}>
              {f === 'all' ? tasks.length : tasks.filter((t) => t.status === f).length}
            </span>
          </button>
        ))}
      </div>

      {/* Task List */}
      <div className="card">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
          </div>
        ) : filteredTasks.length === 0 ? (
          <div className="empty-state py-16">
            <ListTodo className="w-12 h-12 mb-3 text-slate-300" />
            <p className="text-slate-500">No tasks found.</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {filteredTasks.map((task) => (
              <div
                key={task.id}
                onClick={() => openDetail(task)}
                className="px-6 py-4 flex items-center justify-between hover:bg-slate-50 transition-colors cursor-pointer group"
              >
                <div className="flex items-center gap-4">
                  <div className="w-9 h-9 rounded-lg bg-slate-100 flex items-center justify-center">
                    {statusIcon(task.status)}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-slate-900">{task.title}</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      {statusBadge(task.status)}
                      {task.agentType && (
                        <>
                          <span className="text-slate-300">·</span>
                          <span className="text-xs text-slate-400">{task.agentType}</span>
                        </>
                      )}
                      {task.priority && task.priority > 0 && (
                        <>
                          <span className="text-slate-300">·</span>
                          <span className="text-xs text-slate-400">P{task.priority}</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDelete(task.id); }}
                    className="p-1.5 rounded-lg hover:bg-red-50 text-slate-300 hover:text-red-600 transition-colors opacity-0 group-hover:opacity-100"
                    title="Delete"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-primary-500 transition-colors" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md animate-slide-up">
            <div className="p-6">
              <h3 className="section-title mb-4">New Task</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1.5">Title</label>
                  <input
                    type="text"
                    value={formTitle}
                    onChange={(e) => setFormTitle(e.target.value)}
                    className="input"
                    placeholder="e.g., Analyze new transformer paper"
                    autoFocus
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1.5">Description</label>
                  <textarea
                    value={formDesc}
                    onChange={(e) => setFormDesc(e.target.value)}
                    className="textarea"
                    rows={3}
                    placeholder="Optional details"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1.5">Agent Type</label>
                    <select
                      value={formAgent}
                      onChange={(e) => setFormAgent(e.target.value)}
                      className="input"
                    >
                      <option value="analyzer">Analyzer</option>
                      <option value="crawler">Crawler</option>
                      <option value="reviewer">Reviewer</option>
                      <option value="translator">Translator</option>
                      <option value="summarizer">Summarizer</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1.5">Priority (1-10)</label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={formPriority}
                      onChange={(e) => setFormPriority(Number(e.target.value))}
                      className="input"
                    />
                  </div>
                </div>
              </div>
              <div className="flex items-center justify-end gap-3 mt-6">
                <button onClick={() => setShowCreateModal(false)} className="btn-ghost">Cancel</button>
                <button onClick={handleCreate} disabled={formLoading || !formTitle.trim()} className="btn-primary">
                  {formLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Create Task'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Detail Modal */}
      {showDetail && detailTask && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg animate-slide-up">
            <div className="p-6">
              <div className="flex items-start justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center">
                    {statusIcon(detailTask.status)}
                  </div>
                  <div>
                    <h3 className="section-title">{detailTask.title}</h3>
                    <div className="mt-1">{statusBadge(detailTask.status)}</div>
                  </div>
                </div>
                <button onClick={() => setShowDetail(false)} className="btn-ghost p-2">
                  <X className="w-4 h-4" />
                </button>
              </div>

              {detailLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-6 h-6 animate-spin text-primary-600" />
                </div>
              ) : (
                <div className="space-y-4">
                  {detailTask.description && (
                    <div className="bg-slate-50 rounded-xl p-4">
                      <p className="text-xs text-slate-400 mb-1">Description</p>
                      <p className="text-sm text-slate-700">{detailTask.description}</p>
                    </div>
                  )}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-slate-50 rounded-xl p-4">
                      <p className="text-xs text-slate-400 mb-1">ID</p>
                      <p className="text-sm font-mono text-slate-700 truncate">{detailTask.id}</p>
                    </div>
                    <div className="bg-slate-50 rounded-xl p-4">
                      <p className="text-xs text-slate-400 mb-1">Agent Type</p>
                      <p className="text-sm font-medium text-slate-700">{detailTask.agentType || '-'}</p>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-slate-50 rounded-xl p-4 flex items-center gap-3">
                      <Clock className="w-4 h-4 text-slate-400" />
                      <div>
                        <p className="text-xs text-slate-400">Created</p>
                        <p className="text-sm text-slate-700">{detailTask.createdAt ? new Date(detailTask.createdAt).toLocaleString() : '-'}</p>
                      </div>
                    </div>
                    {detailTask.completedAt && (
                      <div className="bg-slate-50 rounded-xl p-4 flex items-center gap-3">
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                        <div>
                          <p className="text-xs text-slate-400">Completed</p>
                          <p className="text-sm text-slate-700">{new Date(detailTask.completedAt).toLocaleString()}</p>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              <div className="flex items-center justify-end gap-3 mt-6 pt-4 border-t border-slate-100">
                <button onClick={() => setShowDetail(false)} className="btn-ghost">Close</button>
                <button onClick={() => handleDelete(detailTask.id)} className="btn-danger gap-2">
                  <Trash2 className="w-4 h-4" /> Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
