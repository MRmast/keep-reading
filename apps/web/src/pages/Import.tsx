import { useState } from 'react';
import { Download, Search, Loader2, FileText, CheckCircle, AlertCircle, BookOpen } from 'lucide-react';
import { crawlPapers } from '../services/api';

const CATEGORIES = [
  { id: 'cs.AI', label: '人工智能' },
  { id: 'cs.CV', label: '计算机视觉' },
  { id: 'cs.CL', label: '计算与语言 (NLP)' },
  { id: 'cs.LG', label: '机器学习' },
  { id: 'cs.IR', label: '信息检索' },
  { id: 'cs.DB', label: '数据库' },
  { id: 'cs.SE', label: '软件工程' },
  { id: 'cs.DC', label: '分布式计算' },
  { id: 'cs.CR', label: '密码学与安全' },
  { id: 'cs.NE', label: '神经与演化计算' },
];

export default function ImportPage() {
  const [selectedCategories, setSelectedCategories] = useState<string[]>(['cs.AI']);
  const [query, setQuery] = useState('');
  const [limit, setLimit] = useState(10);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState('');

  const toggleCategory = (cat: string) => {
    setSelectedCategories((prev) =>
      prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat]
    );
  };

  const handleCrawl = async () => {
    if (selectedCategories.length === 0) {
      setError('请至少选择一个分类');
      return;
    }
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const res = await crawlPapers({
        categories: selectedCategories,
        query: query.trim() || undefined,
        limit,
      });
      setResult(res.data);
    } catch (e: any) {
      setError(e.response?.data?.error || e.message || '爬取失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-8 max-w-4xl mx-auto animate-fade-in">
      <div className="page-header">
        <div>
          <h2 className="page-title flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary-600 flex items-center justify-center shadow-glow">
              <Download className="w-5 h-5 text-white" />
            </div>
            导入论文
          </h2>
          <p className="text-slate-500 mt-1">从 arXiv 爬取论文并导入到你的文库。</p>
        </div>
      </div>

      <div className="card p-6 mb-6">
        <h3 className="section-title mb-4 flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-primary-600" />
          arXiv 分类
        </h3>
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map((cat) => {
            const selected = selectedCategories.includes(cat.id);
            return (
              <button
                key={cat.id}
                onClick={() => toggleCategory(cat.id)}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium border transition-all duration-200 ${
                  selected
                    ? 'bg-primary-600 text-white border-primary-600 shadow-sm'
                    : 'bg-white text-slate-600 border-slate-200 hover:border-primary-300 hover:text-primary-700'
                }`}
              >
                {cat.label}
                {selected && <span className="ml-1 text-primary-200">✓</span>}
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        <div className="card p-6">
          <label className="block text-sm font-medium text-slate-700 mb-2">搜索关键词（可选）</label>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="例如：transformer, federated learning..."
              className="input pl-10"
            />
          </div>
        </div>

        <div className="card p-6">
          <label className="block text-sm font-medium text-slate-700 mb-2">数量限制</label>
          <div className="flex items-center gap-4">
            <input
              type="range"
              min={1}
              max={50}
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
              className="flex-1 accent-primary-600"
            />
            <span className="text-sm font-semibold text-slate-900 w-10 text-right">{limit}</span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-4 mb-8">
        <button
          onClick={handleCrawl}
          disabled={loading || selectedCategories.length === 0}
          className="btn-primary px-8"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              爬取中...
            </>
          ) : (
            <>
              <Download className="w-4 h-4" />
              开始爬取
            </>
          )}
        </button>
        {selectedCategories.length > 0 && (
          <span className="text-sm text-slate-500">
            已选 {selectedCategories.length} 个分类
          </span>
        )}
      </div>

      {error && (
        <div className="card p-4 mb-6 border-red-200 bg-red-50 flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 shrink-0" />
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      {result && (
        <div className="animate-slide-up">
          <div className="flex items-center gap-3 mb-4">
            <CheckCircle className="w-6 h-6 text-emerald-600" />
            <h3 className="section-title">
              爬取完成 &mdash; 找到 {result.total || result.papers?.length || 0} 篇论文
            </h3>
          </div>

          <div className="grid gap-3">
            {result.papers?.map((paper: any, idx: number) => (
              <div
                key={paper.source_id || idx}
                className="card-hover p-5 flex items-start gap-4"
              >
                <div className="w-10 h-10 rounded-xl bg-primary-50 flex items-center justify-center shrink-0">
                  <FileText className="w-5 h-5 text-primary-600" />
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="font-semibold text-slate-900 truncate">{paper.title}</h4>
                  <p className="text-sm text-slate-500 mt-0.5">{paper.authors?.join(', ')}</p>
                  <p className="text-sm text-slate-600 mt-2 line-clamp-2">{paper.abstract}</p>
                  <div className="flex flex-wrap gap-2 mt-3">
                    {paper.categories?.map((c: string) => (
                      <span key={c} className="badge-gray">{c}</span>
                    ))}
                    {paper.local_pdf_path && (
                      <span className="badge-green">PDF 已下载</span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
