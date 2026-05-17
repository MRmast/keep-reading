import { useState, useEffect } from 'react';
import {
  Brain, Zap, HardDrive, Database, Search, Loader2,
  Minimize2, Clock, FileText, X,
} from 'lucide-react';
import {
  getMemoryStats, compressMemory, searchRag, getLongTermMemories,
} from '../services/api';

interface MemoryStats {
  shortTerm?: { entries: number; maxEntries: number };
  longTerm?: { totalMemories: number };
  rag?: { totalDocuments: number };
}

interface RagResult {
  document?: string;
  content?: string;
  score?: number;
  metadata?: any;
}

interface LongTermMemory {
  id: string;
  content: string;
  category?: string;
  createdAt?: string;
}

export default function MemoryPage() {
  const [stats, setStats] = useState<MemoryStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [compressing, setCompressing] = useState(false);

  // RAG Search
  const [ragQuery, setRagQuery] = useState('');
  const [ragResults, setRagResults] = useState<RagResult[]>([]);
  const [ragLoading, setRagLoading] = useState(false);

  // Long-term memories
  const [ltm, setLtm] = useState<LongTermMemory[]>([]);
  const [ltmLoading, setLtmLoading] = useState(false);

  useEffect(() => {
    loadStats();
    loadLtm();
  }, []);

  const loadStats = async () => {
    setLoading(true);
    try {
      const res = await getMemoryStats();
      setStats(res.data);
    } catch {
      setStats(null);
    } finally {
      setLoading(false);
    }
  };

  const loadLtm = async () => {
    setLtmLoading(true);
    try {
      const res = await getLongTermMemories();
      const items = res.data.items || res.data.memories || [];
      setLtm(items.map((m: any) => ({
        id: m.id || `m-${Math.random()}`,
        content: m.content || m.memory || '',
        category: m.category,
        createdAt: m.createdAt,
      })));
    } catch {
      setLtm([]);
    } finally {
      setLtmLoading(false);
    }
  };

  const handleCompress = async () => {
    setCompressing(true);
    try {
      await compressMemory();
      await loadStats();
      await loadLtm();
    } catch {
      // ignore
    } finally {
      setCompressing(false);
    }
  };

  const handleRagSearch = async () => {
    if (!ragQuery.trim()) return;
    setRagLoading(true);
    try {
      const res = await searchRag(ragQuery.trim(), 10);
      const items = res.data.results || res.data.documents || [];
      setRagResults(items.map((r: any) => ({
        document: r.document || r.id,
        content: r.content || r.text,
        score: r.score || r.relevance,
        metadata: r.metadata,
      })));
    } catch {
      setRagResults([]);
    } finally {
      setRagLoading(false);
    }
  };

  const shortTerm = stats?.shortTerm;
  const longTerm = stats?.longTerm;
  const rag = stats?.rag;

  return (
    <div className="p-8 max-w-6xl mx-auto animate-fade-in">
      <div className="page-header">
        <div>
          <h2 className="page-title flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-pink-600 flex items-center justify-center shadow-glow">
              <Brain className="w-5 h-5 text-white" />
            </div>
            Memory System
          </h2>
          <p className="text-slate-500 mt-1">Inspect and manage AI memory subsystems.</p>
        </div>
        <button
          onClick={handleCompress}
          disabled={compressing}
          className="btn-secondary gap-2"
        >
          {compressing ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Minimize2 className="w-4 h-4" />
          )}
          Compress Memory
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
        <MemoryCard
          icon={<Zap className="w-5 h-5 text-amber-600" />}
          label="Short-term Memory"
          value={shortTerm?.entries ?? 0}
          max={shortTerm?.maxEntries ?? 50}
          color="amber"
          loading={loading}
        />
        <MemoryCard
          icon={<HardDrive className="w-5 h-5 text-emerald-600" />}
          label="Long-term Memory"
          value={longTerm?.totalMemories ?? 0}
          max={100}
          color="emerald"
          loading={loading}
        />
        <MemoryCard
          icon={<Database className="w-5 h-5 text-blue-600" />}
          label="RAG Documents"
          value={rag?.totalDocuments ?? 0}
          max={200}
          color="blue"
          loading={loading}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* RAG Search */}
        <div className="card p-6">
          <h3 className="section-title flex items-center gap-2 mb-4">
            <Database className="w-5 h-5 text-primary-600" />
            RAG Search
          </h3>
          <div className="flex gap-2 mb-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="text"
                placeholder="Search memory documents..."
                value={ragQuery}
                onChange={(e) => setRagQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleRagSearch()}
                className="input pl-10"
              />
            </div>
            <button
              onClick={handleRagSearch}
              disabled={ragLoading || !ragQuery.trim()}
              className="btn-primary"
            >
              {ragLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
            </button>
          </div>

          {ragResults.length > 0 && (
            <div className="space-y-3 max-h-[400px] overflow-y-auto">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-slate-400">{ragResults.length} results</span>
                <button onClick={() => setRagResults([])} className="btn-ghost p-1">
                  <X className="w-3 h-3" />
                </button>
              </div>
              {ragResults.map((r, idx) => (
                <div key={idx} className="bg-slate-50 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-mono text-slate-500 truncate max-w-[200px]">{r.document}</span>
                    {r.score !== undefined && (
                      <span className="badge-blue text-[10px]">Score: {r.score.toFixed(3)}</span>
                    )}
                  </div>
                  <p className="text-sm text-slate-700 line-clamp-3">{r.content}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Long-term Memories */}
        <div className="card p-6">
          <h3 className="section-title flex items-center gap-2 mb-4">
            <HardDrive className="w-5 h-5 text-emerald-600" />
            Long-term Memories
          </h3>
          {ltmLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-6 h-6 animate-spin text-primary-600" />
            </div>
          ) : ltm.length === 0 ? (
            <div className="empty-state py-12">
              <Brain className="w-10 h-10 mb-2 text-slate-300" />
              <p className="text-sm text-slate-500">No long-term memories yet.</p>
            </div>
          ) : (
            <div className="space-y-3 max-h-[400px] overflow-y-auto">
              <p className="text-xs text-slate-400 mb-2">{ltm.length} memories stored</p>
              {ltm.map((m) => (
                <div key={m.id} className="bg-slate-50 rounded-xl p-4">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <FileText className="w-3 h-3 text-slate-400" />
                      <span className="text-xs font-mono text-slate-500 truncate max-w-[150px]">{m.id}</span>
                    </div>
                    {m.category && (
                      <span className="badge-emerald text-[10px]">{m.category}</span>
                    )}
                  </div>
                  <p className="text-sm text-slate-700 line-clamp-3">{m.content}</p>
                  {m.createdAt && (
                    <div className="flex items-center gap-1 mt-2 text-xs text-slate-400">
                      <Clock className="w-3 h-3" />
                      {new Date(m.createdAt).toLocaleString()}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function MemoryCard({
  icon, label, value, max, color, loading,
}: {
  icon: React.ReactNode;
  label: string;
  value: number;
  max: number;
  color: 'amber' | 'emerald' | 'blue';
  loading: boolean;
}) {
  const pct = Math.min((value / max) * 100, 100);
  const barColor = {
    amber: 'bg-amber-500',
    emerald: 'bg-emerald-500',
    blue: 'bg-blue-500',
  }[color];
  const bgColor = {
    amber: 'bg-amber-50',
    emerald: 'bg-emerald-50',
    blue: 'bg-blue-50',
  }[color];

  return (
    <div className="card-hover p-5">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className={`p-2 rounded-lg ${bgColor}`}>{icon}</div>
          <span className="text-sm font-medium text-slate-600">{label}</span>
        </div>
        {loading ? (
          <div className="skeleton h-5 w-10" />
        ) : (
          <span className="text-lg font-bold text-slate-900">{value}</span>
        )}
      </div>
      <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${barColor} transition-all duration-500`}
          style={{ width: loading ? '0%' : `${pct}%` }}
        />
      </div>
      <p className="text-xs text-slate-400 mt-1.5">{value} / {max}</p>
    </div>
  );
}
