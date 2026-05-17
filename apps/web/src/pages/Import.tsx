import { useState } from 'react';
import { Download, Search, Loader2, FileText, CheckCircle, AlertCircle, BookOpen } from 'lucide-react';
import { crawlPapers } from '../services/api';

const CATEGORIES = [
  { id: 'cs.AI', label: 'Artificial Intelligence' },
  { id: 'cs.CV', label: 'Computer Vision' },
  { id: 'cs.CL', label: 'Computation & Language (NLP)' },
  { id: 'cs.LG', label: 'Machine Learning' },
  { id: 'cs.IR', label: 'Information Retrieval' },
  { id: 'cs.DB', label: 'Databases' },
  { id: 'cs.SE', label: 'Software Engineering' },
  { id: 'cs.DC', label: 'Distributed Computing' },
  { id: 'cs.CR', label: 'Cryptography & Security' },
  { id: 'cs.NE', label: 'Neural & Evolutionary Computing' },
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
      setError('Please select at least one category');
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
      setError(e.response?.data?.error || e.message || 'Crawl failed');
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
            Import Papers
          </h2>
          <p className="text-slate-500 mt-1">Crawl papers from arXiv and import them into your library.</p>
        </div>
      </div>

      <div className="card p-6 mb-6">
        <h3 className="section-title mb-4 flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-primary-600" />
          arXiv Categories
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
          <label className="block text-sm font-medium text-slate-700 mb-2">Search Query (optional)</label>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., transformer, federated learning..."
              className="input pl-10"
            />
          </div>
        </div>

        <div className="card p-6">
          <label className="block text-sm font-medium text-slate-700 mb-2">Limit</label>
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
              Crawling...
            </>
          ) : (
            <>
              <Download className="w-4 h-4" />
              Start Crawling
            </>
          )}
        </button>
        {selectedCategories.length > 0 && (
          <span className="text-sm text-slate-500">
            {selectedCategories.length} categor{selectedCategories.length === 1 ? 'y' : 'ies'} selected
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
              Crawl Complete &mdash; {result.total || result.papers?.length || 0} papers found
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
                      <span className="badge-green">PDF Downloaded</span>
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
