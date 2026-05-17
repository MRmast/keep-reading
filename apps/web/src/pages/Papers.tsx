import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Search, Plus, Sparkles, ArrowRight, Library, BookOpen } from 'lucide-react';
import { getPapers } from '../services/api';

interface PaperItem {
  id: string;
  title: string;
  authors: string[];
  abstract: string;
  status: string;
  topics?: string[];
  tags?: string[];
  innovationScore?: number;
  relevanceScore?: number;
  createdAt: string;
}

export default function Papers() {
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [papers, setPapers] = useState<PaperItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadPapers();
  }, []);

  const loadPapers = async () => {
    setLoading(true);
    try {
      const res = await getPapers({ page: 1, pageSize: 50 });
      setPapers(res.data.items || []);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const filteredPapers = papers.filter((p) => {
    const matchesSearch =
      p.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.abstract?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.authors?.some((a) => a.toLowerCase().includes(searchQuery.toLowerCase()));
    const matchesStatus = statusFilter === 'all' || p.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="p-8 max-w-6xl mx-auto animate-fade-in">
      <div className="page-header">
        <div>
          <h2 className="page-title flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary-600 flex items-center justify-center shadow-glow">
              <Library className="w-5 h-5 text-white" />
            </div>
            论文
          </h2>
          <p className="text-slate-500 mt-1">浏览并管理你的研究文库</p>
        </div>
        <Link to="/import" className="btn-primary gap-2">
          <Plus className="w-4 h-4" />
          导入论文
        </Link>
      </div>

      <div className="flex items-center gap-4 mb-6">
        <div className="flex-1 relative max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            placeholder="搜索论文..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="input pl-10"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="input w-40"
        >
          <option value="all">全部状态</option>
          <option value="analyzed">已分析</option>
          <option value="pending">待分析</option>
        </select>
      </div>

      {loading ? (
        <div className="grid gap-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card p-6 space-y-3">
              <div className="skeleton h-5 w-3/4" />
              <div className="skeleton h-4 w-1/2" />
              <div className="flex gap-2">
                <div className="skeleton h-5 w-16" />
                <div className="skeleton h-5 w-16" />
              </div>
            </div>
          ))}
        </div>
      ) : filteredPapers.length === 0 ? (
        <div className="card p-16 empty-state">
          <BookOpen className="w-12 h-12 mb-3 text-slate-300" />
          <p className="text-slate-500 mb-1">未找到论文</p>
          <p className="text-sm text-slate-400 mb-6">
            从 arXiv 导入论文或手动添加
          </p>
          <Link to="/import" className="btn-primary gap-2">
            <Plus className="w-4 h-4" />
            导入论文
          </Link>
        </div>
      ) : (
        <div className="grid gap-4">
          {filteredPapers.map((paper) => (
            <PaperCard key={paper.id} paper={paper} />
          ))}
        </div>
      )}
    </div>
  );
}

function PaperCard({ paper }: { paper: PaperItem }) {
  return (
    <div className="card-hover p-6 group">
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <h3 className="text-lg font-semibold text-slate-900 mb-1 truncate">
            {paper.title}
          </h3>
          <p className="text-sm text-slate-500 mb-3">{paper.authors?.join(', ')}</p>

          <div className="flex flex-wrap gap-2 mb-3">
            {paper.topics?.map((topic) => (
              <span key={topic} className="badge-blue">
                {topic}
              </span>
            ))}
            {paper.tags?.map((tag) => (
              <span key={tag} className="badge-gray">
                {tag}
              </span>
            ))}
            {paper.status === 'pending' && (
              <span className="badge-amber flex items-center gap-1">
                <Sparkles className="w-3 h-3" /> 待分析
              </span>
            )}
          </div>

          <div className="flex gap-4 text-sm">
            {paper.innovationScore !== undefined && (
              <span className="text-amber-600 font-medium">
                创新性: {paper.innovationScore.toFixed(1)}/10
              </span>
            )}
            {paper.relevanceScore !== undefined && (
              <span className="text-emerald-600 font-medium">
                相关性: {paper.relevanceScore.toFixed(1)}/10
              </span>
            )}
          </div>
        </div>

        <Link
          to={`/papers/${paper.id}`}
          className="btn-secondary shrink-0 self-center"
        >
          查看 <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    </div>
  );
}
