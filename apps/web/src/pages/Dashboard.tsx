import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText, Sparkles, TrendingUp, BookOpen, ArrowRight,
  Library, FolderHeart, MessageSquare, Brain, Loader2,
  Zap, HardDrive, Database,
} from 'lucide-react';
import { getPapers, getCollections, getMemoryStats, getTasks, getAgents } from '../services/api';

interface Stats {
  totalPapers: number;
  analyzedPapers: number;
  totalCollections: number;
  totalTasks: number;
  activeAgents: number;
  memoryStats: any;
  recentPapers: any[];
}

export default function Dashboard() {
  const [stats, setStats] = useState<Stats>({
    totalPapers: 0,
    analyzedPapers: 0,
    totalCollections: 0,
    totalTasks: 0,
    activeAgents: 0,
    memoryStats: null,
    recentPapers: [],
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    setLoading(true);
    try {
      const [papersRes, collectionsRes, memoryRes, tasksRes, agentsRes] = await Promise.allSettled([
        getPapers({ pageSize: 5 }),
        getCollections(),
        getMemoryStats(),
        getTasks(),
        getAgents(),
      ]);

      const papers = papersRes.status === 'fulfilled' ? papersRes.value.data.items || [] : [];
      const analyzed = papers.filter((p: any) => p.status === 'analyzed').length;
      const collections = collectionsRes.status === 'fulfilled' ? collectionsRes.value.data.items || [] : [];
      const memory = memoryRes.status === 'fulfilled' ? memoryRes.value.data : null;
      const tasks = tasksRes.status === 'fulfilled' ? tasksRes.value.data.items || [] : [];
      const agents = agentsRes.status === 'fulfilled' ? agentsRes.value.data || [] : [];

      setStats({
        totalPapers: papers.length,
        analyzedPapers: analyzed,
        totalCollections: collections.length,
        totalTasks: tasks.length,
        activeAgents: agents.filter((a: any) => a.status === 'running').length,
        memoryStats: memory,
        recentPapers: papers.slice(0, 5),
      });
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[60vh]">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl mx-auto animate-fade-in">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight">Dashboard</h1>
        <p className="text-slate-500 mt-1">Overview of your research library and AI assistant.</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title="Total Papers"
          value={stats.totalPapers}
          icon={<FileText className="w-5 h-5 text-primary-600" />}
          color="primary"
          link="/papers"
        />
        <StatCard
          title="Analyzed"
          value={stats.analyzedPapers}
          icon={<Sparkles className="w-5 h-5 text-amber-600" />}
          color="amber"
          link="/papers"
        />
        <StatCard
          title="Collections"
          value={stats.totalCollections}
          icon={<FolderHeart className="w-5 h-5 text-purple-600" />}
          color="purple"
          link="/collections"
        />
        <StatCard
          title="Active Agents"
          value={stats.activeAgents}
          icon={<Zap className="w-5 h-5 text-emerald-600" />}
          color="emerald"
          link="/agents"
        />
      </div>

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Papers */}
        <div className="lg:col-span-2 card p-6">
          <div className="flex items-center justify-between mb-5">
            <h3 className="section-title flex items-center gap-2">
              <Library className="w-5 h-5 text-primary-600" />
              Recent Papers
            </h3>
            <Link to="/papers" className="text-sm font-medium text-primary-600 hover:text-primary-700 flex items-center gap-1">
              View all <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          {stats.recentPapers.length === 0 ? (
            <div className="empty-state py-12">
              <BookOpen className="w-12 h-12 mb-3 text-slate-300" />
              <p className="text-slate-500">No papers yet.</p>
              <Link to="/import" className="btn-primary mt-4">
                <Download className="w-4 h-4" /> Import Papers
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {stats.recentPapers.map((paper: any) => (
                <Link
                  key={paper.id}
                  to={`/papers/${paper.id}`}
                  className="flex items-start gap-4 p-4 rounded-xl hover:bg-slate-50 transition-colors group"
                >
                  <div className="w-10 h-10 rounded-lg bg-primary-50 flex items-center justify-center shrink-0">
                    <FileText className="w-5 h-5 text-primary-600" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h4 className="font-medium text-slate-900 truncate group-hover:text-primary-700 transition-colors">
                      {paper.title}
                    </h4>
                    <p className="text-sm text-slate-500 mt-0.5 truncate">{paper.authors?.join(', ')}</p>
                    <div className="flex flex-wrap gap-2 mt-2">
                      {paper.status === 'analyzed' ? (
                        <span className="badge-green">Analyzed</span>
                      ) : (
                        <span className="badge-amber">Pending</span>
                      )}
                      {paper.topics?.slice(0, 2).map((t: string) => (
                        <span key={t} className="badge-blue">{t}</span>
                      ))}
                    </div>
                  </div>
                  <ArrowRight className="w-5 h-5 text-slate-300 group-hover:text-primary-500 transition-colors shrink-0 mt-2" />
                </Link>
              ))}
            </div>
          )}
        </div>

        {/* Sidebar Info */}
        <div className="space-y-6">
          {/* Memory System */}
          <div className="card p-6">
            <h3 className="section-title flex items-center gap-2 mb-4">
              <Brain className="w-5 h-5 text-primary-600" />
              Memory System
            </h3>
            <div className="space-y-4">
              <MemoryBar
                label="Short-term"
                value={stats.memoryStats?.shortTerm?.entries || 0}
                max={50}
                icon={<Zap className="w-4 h-4 text-amber-500" />}
                color="amber"
              />
              <MemoryBar
                label="Long-term"
                value={stats.memoryStats?.longTerm?.totalMemories || 0}
                max={100}
                icon={<HardDrive className="w-4 h-4 text-emerald-500" />}
                color="emerald"
              />
              <MemoryBar
                label="RAG Index"
                value={stats.memoryStats?.rag?.totalDocuments || 0}
                max={200}
                icon={<Database className="w-4 h-4 text-blue-500" />}
                color="blue"
              />
            </div>
          </div>

          {/* Quick Actions */}
          <div className="card p-6">
            <h3 className="section-title mb-4">Quick Actions</h3>
            <div className="space-y-2">
              <Link to="/import" className="flex items-center gap-3 p-3 rounded-xl hover:bg-slate-50 transition-colors group">
                <div className="w-9 h-9 rounded-lg bg-primary-50 flex items-center justify-center">
                  <TrendingUp className="w-4 h-4 text-primary-600" />
                </div>
                <div className="flex-1">
                  <p className="text-sm font-medium text-slate-900">Import Papers</p>
                  <p className="text-xs text-slate-500">Crawl from arXiv</p>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-primary-500" />
              </Link>
              <Link to="/chat" className="flex items-center gap-3 p-3 rounded-xl hover:bg-slate-50 transition-colors group">
                <div className="w-9 h-9 rounded-lg bg-purple-50 flex items-center justify-center">
                  <MessageSquare className="w-4 h-4 text-purple-600" />
                </div>
                <div className="flex-1">
                  <p className="text-sm font-medium text-slate-900">AI Chat</p>
                  <p className="text-xs text-slate-500">Talk about papers</p>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-purple-500" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, icon, color, link }: {
  title: string; value: number; icon: React.ReactNode; color: string; link: string;
}) {
  const iconBg: Record<string, string> = {
    primary: 'bg-primary-100',
    amber: 'bg-amber-100',
    purple: 'bg-purple-100',
    emerald: 'bg-emerald-100',
  };

  return (
    <Link to={link} className="card-hover p-5 group">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-medium text-slate-500">{title}</span>
        <div className={`p-2 rounded-lg ${iconBg[color]}`}>{icon}</div>
      </div>
      <div className="flex items-end justify-between">
        <span className="text-2xl font-bold text-slate-900">{value}</span>
        <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-primary-500 transition-colors" />
      </div>
    </Link>
  );
}

function MemoryBar({ label, value, max, icon, color }: {
  label: string; value: number; max: number; icon: React.ReactNode; color: string;
}) {
  const pct = Math.min((value / max) * 100, 100);
  const barColor: Record<string, string> = {
    amber: 'bg-amber-500',
    emerald: 'bg-emerald-500',
    blue: 'bg-blue-500',
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-1.5">
        <div className="flex items-center gap-2">
          {icon}
          <span className="text-sm font-medium text-slate-700">{label}</span>
        </div>
        <span className="text-xs text-slate-500">{value}</span>
      </div>
      <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${barColor[color]} transition-all duration-500`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

function Download(props: any) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" x2="12" y1="15" y2="3" />
    </svg>
  );
}
