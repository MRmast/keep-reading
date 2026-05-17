import { useState, useEffect } from 'react';
import {
  Cpu, Loader2, Activity, Pause, Play, Trash2, X,
  Terminal, Clock, Zap, ArrowRight,
} from 'lucide-react';
import {
  getAgents, getAgent, killAgent, pauseAgent, resumeAgent, getHarnessStats,
} from '../services/api';

interface AgentItem {
  id: string;
  name: string;
  type: string;
  status: 'running' | 'paused' | 'completed' | 'failed' | 'idle';
  createdAt?: string;
  updatedAt?: string;
  currentTask?: string;
}

interface HarnessStats {
  totalAgents?: number;
  activeAgents?: number;
  completedExecutions?: number;
  failedExecutions?: number;
  averageExecutionTimeMs?: number;
}

export default function AgentsPage() {
  const [agents, setAgents] = useState<AgentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState<HarnessStats>({});
  const [selectedAgent, setSelectedAgent] = useState<AgentItem | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 5000);
    return () => clearInterval(interval);
  }, []);

  const loadData = async () => {
    try {
      const [agentsRes, statsRes] = await Promise.allSettled([
        getAgents(),
        getHarnessStats(),
      ]);
      if (agentsRes.status === 'fulfilled') {
        const items = agentsRes.value.data || [];
        setAgents(items.map((a: any) => ({
          id: a.id,
          name: a.name || a.type || 'Unknown',
          type: a.type || 'agent',
          status: a.status || 'idle',
          createdAt: a.createdAt,
          updatedAt: a.updatedAt,
          currentTask: a.currentTask,
        })));
      }
      if (statsRes.status === 'fulfilled') {
        setStats(statsRes.value.data || {});
      }
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const openDetail = async (agent: AgentItem) => {
    setSelectedAgent(agent);
    setDetailOpen(true);
    setDetailLoading(true);
    try {
      const res = await getAgent(agent.id);
      const data = res.data;
      setSelectedAgent({
        id: data.id,
        name: data.name || data.type || 'Unknown',
        type: data.type || 'agent',
        status: data.status || 'idle',
        createdAt: data.createdAt,
        updatedAt: data.updatedAt,
        currentTask: data.currentTask,
      });
    } catch {
      // keep existing
    } finally {
      setDetailLoading(false);
    }
  };

  const handleKill = async (id: string) => {
    try {
      await killAgent(id);
      await loadData();
      if (selectedAgent?.id === id) setDetailOpen(false);
    } catch {
      // ignore
    }
  };

  const handlePause = async (id: string) => {
    try {
      await pauseAgent(id);
      await loadData();
    } catch {
      // ignore
    }
  };

  const handleResume = async (id: string) => {
    try {
      await resumeAgent(id);
      await loadData();
    } catch {
      // ignore
    }
  };

  const statusBadge = (status: string) => {
    const map: Record<string, string> = {
      running: 'badge-green',
      paused: 'badge-amber',
      completed: 'badge-blue',
      failed: 'badge-red',
      idle: 'badge-gray',
    };
    return (
      <span className={map[status] || 'badge-gray'}>
        <span className={`w-1.5 h-1.5 rounded-full inline-block mr-1 ${
          status === 'running' ? 'bg-emerald-500' :
          status === 'paused' ? 'bg-amber-500' :
          status === 'failed' ? 'bg-red-500' :
          status === 'completed' ? 'bg-blue-500' : 'bg-slate-400'
        }`} />
        {status}
      </span>
    );
  };

  return (
    <div className="p-8 max-w-6xl mx-auto animate-fade-in">
      <div className="page-header">
        <div>
          <h2 className="page-title flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-600 flex items-center justify-center shadow-glow">
              <Cpu className="w-5 h-5 text-white" />
            </div>
            Agents
          </h2>
          <p className="text-slate-500 mt-1">Monitor and manage active AI agents.</p>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-8">
        <StatCard icon={<Cpu className="w-5 h-5 text-primary-600" />} label="Total Agents" value={stats.totalAgents || agents.length} />
        <StatCard icon={<Activity className="w-5 h-5 text-emerald-600" />} label="Active" value={stats.activeAgents || agents.filter(a => a.status === 'running').length} />
        <StatCard icon={<Zap className="w-5 h-5 text-blue-600" />} label="Completed" value={stats.completedExecutions || 0} />
        <StatCard icon={<Terminal className="w-5 h-5 text-red-600" />} label="Failed" value={stats.failedExecutions || 0} />
      </div>

      {/* Agent List */}
      <div className="card">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <h3 className="section-title">Active Agents</h3>
          <span className="text-xs text-slate-400 font-medium">Auto-refresh every 5s</span>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
          </div>
        ) : agents.length === 0 ? (
          <div className="empty-state py-16">
            <Cpu className="w-12 h-12 mb-3 text-slate-300" />
            <p className="text-slate-500">No agents running.</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {agents.map((agent) => (
              <div
                key={agent.id}
                className="px-6 py-4 flex items-center justify-between hover:bg-slate-50 transition-colors cursor-pointer group"
                onClick={() => openDetail(agent)}
              >
                <div className="flex items-center gap-4">
                  <div className="w-9 h-9 rounded-lg bg-slate-100 flex items-center justify-center">
                    <Cpu className="w-4 h-4 text-slate-500" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-slate-900">{agent.name}</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className="text-xs text-slate-400">{agent.type}</span>
                      {agent.currentTask && (
                        <>
                          <span className="text-slate-300">·</span>
                          <span className="text-xs text-slate-500 truncate max-w-[200px]">{agent.currentTask}</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  {statusBadge(agent.status)}
                  <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    {agent.status === 'running' ? (
                      <button
                        onClick={(e) => { e.stopPropagation(); handlePause(agent.id); }}
                        className="p-1.5 rounded-lg hover:bg-amber-50 text-slate-400 hover:text-amber-600 transition-colors"
                        title="Pause"
                      >
                        <Pause className="w-4 h-4" />
                      </button>
                    ) : agent.status === 'paused' ? (
                      <button
                        onClick={(e) => { e.stopPropagation(); handleResume(agent.id); }}
                        className="p-1.5 rounded-lg hover:bg-emerald-50 text-slate-400 hover:text-emerald-600 transition-colors"
                        title="Resume"
                      >
                        <Play className="w-4 h-4" />
                      </button>
                    ) : null}
                    <button
                      onClick={(e) => { e.stopPropagation(); handleKill(agent.id); }}
                      className="p-1.5 rounded-lg hover:bg-red-50 text-slate-400 hover:text-red-600 transition-colors"
                      title="Kill"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                  <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-primary-500 transition-colors" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Detail Modal */}
      {detailOpen && selectedAgent && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg animate-slide-up">
            <div className="p-6">
              <div className="flex items-start justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-emerald-50 flex items-center justify-center">
                    <Cpu className="w-5 h-5 text-emerald-600" />
                  </div>
                  <div>
                    <h3 className="section-title">{selectedAgent.name}</h3>
                    <div className="mt-1">{statusBadge(selectedAgent.status)}</div>
                  </div>
                </div>
                <button onClick={() => setDetailOpen(false)} className="btn-ghost p-2">
                  <X className="w-4 h-4" />
                </button>
              </div>

              {detailLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-6 h-6 animate-spin text-primary-600" />
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-slate-50 rounded-xl p-4">
                      <p className="text-xs text-slate-400 mb-1">ID</p>
                      <p className="text-sm font-mono text-slate-700 truncate">{selectedAgent.id}</p>
                    </div>
                    <div className="bg-slate-50 rounded-xl p-4">
                      <p className="text-xs text-slate-400 mb-1">Type</p>
                      <p className="text-sm font-medium text-slate-700">{selectedAgent.type}</p>
                    </div>
                  </div>
                  {selectedAgent.currentTask && (
                    <div className="bg-slate-50 rounded-xl p-4">
                      <p className="text-xs text-slate-400 mb-1">Current Task</p>
                      <p className="text-sm text-slate-700">{selectedAgent.currentTask}</p>
                    </div>
                  )}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-slate-50 rounded-xl p-4 flex items-center gap-3">
                      <Clock className="w-4 h-4 text-slate-400" />
                      <div>
                        <p className="text-xs text-slate-400">Created</p>
                        <p className="text-sm text-slate-700">{selectedAgent.createdAt ? new Date(selectedAgent.createdAt).toLocaleString() : '-'}</p>
                      </div>
                    </div>
                    <div className="bg-slate-50 rounded-xl p-4 flex items-center gap-3">
                      <Activity className="w-4 h-4 text-slate-400" />
                      <div>
                        <p className="text-xs text-slate-400">Updated</p>
                        <p className="text-sm text-slate-700">{selectedAgent.updatedAt ? new Date(selectedAgent.updatedAt).toLocaleString() : '-'}</p>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              <div className="flex items-center justify-end gap-3 mt-6 pt-4 border-t border-slate-100">
                <button onClick={() => setDetailOpen(false)} className="btn-ghost">Close</button>
                {selectedAgent.status === 'running' ? (
                  <button onClick={() => handlePause(selectedAgent.id)} className="btn-secondary gap-2">
                    <Pause className="w-4 h-4" /> Pause
                  </button>
                ) : selectedAgent.status === 'paused' ? (
                  <button onClick={() => handleResume(selectedAgent.id)} className="btn-primary gap-2">
                    <Play className="w-4 h-4" /> Resume
                  </button>
                ) : null}
                <button onClick={() => handleKill(selectedAgent.id)} className="btn-danger gap-2">
                  <Trash2 className="w-4 h-4" /> Kill Agent
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) {
  return (
    <div className="card-hover p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-medium text-slate-500">{label}</span>
        <div className="p-2 rounded-lg bg-slate-100">{icon}</div>
      </div>
      <span className="text-2xl font-bold text-slate-900">{value}</span>
    </div>
  );
}
