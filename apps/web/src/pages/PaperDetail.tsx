import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Sparkles, MessageCircle, ArrowLeft, Lightbulb, TrendingUp, Target,
  BookOpen, Loader2, StickyNote, Highlighter, BookMarked, BarChart3,
  GitCompare, Quote, Plus, Trash2, Save, CheckCircle2, FileText,
} from 'lucide-react';
import {
  getPaper, analyzePaper, getNotes, createNote, deleteNote,
  getHighlights, createHighlight, deleteHighlight,
  getReadingProgress, saveReadingProgress,
  comparePapers, recommendPapers, getCitation, getPapers,
} from '../services/api';
import ChatDialog from '../components/chat/ChatDialog';

interface Paper {
  id: string;
  title: string;
  authors: string[];
  abstract: string;
  topics?: string[];
  tags?: string[];
  innovationScore?: number;
  relevanceScore?: number;
  userDirection?: string;
  analysis?: {
    summary?: string;
    keyPoints?: string[];
    methodology?: string;
    conclusion?: string;
    innovationPoints?: string[];
    relevanceAnalysis?: string;
    referenceValue?: string;
    qualityScore?: number;
  };
  status: string;
}

interface NoteItem {
  id: string;
  content: string;
  createdAt?: string;
}

interface HighlightItem {
  id: string;
  text: string;
  note?: string;
  createdAt?: string;
}

export default function PaperDetail() {
  const { id } = useParams<{ id: string }>();
  const [paper, setPaper] = useState<Paper | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [showChat, setShowChat] = useState(false);

  // Notes
  const [notes, setNotes] = useState<NoteItem[]>([]);
  const [newNote, setNewNote] = useState('');
  const [notesLoading, setNotesLoading] = useState(false);

  // Highlights
  const [highlights, setHighlights] = useState<HighlightItem[]>([]);
  const [newHighlight, setNewHighlight] = useState('');
  const [highlightNote, setHighlightNote] = useState('');
  const [highlightsLoading, setHighlightsLoading] = useState(false);

  // Reading Progress
  const [currentPage, setCurrentPage] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [progressSaving, setProgressSaving] = useState(false);

  // Compare / Recommend / Citation
  const [compareResults, setCompareResults] = useState<any>(null);
  const [recommendResults, setRecommendResults] = useState<any>(null);
  const [citation, setCitation] = useState('');
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [showCompareModal, setShowCompareModal] = useState(false);
  const [allPapers, setAllPapers] = useState<{ id: string; title: string }[]>([]);
  const [compareSearch, setCompareSearch] = useState('');

  useEffect(() => {
    if (id) {
      loadPaper();
      loadNotes();
      loadHighlights();
      loadProgress();
    }
  }, [id]);

  const loadPaper = async () => {
    setLoading(true);
    try {
      const res = await getPaper(id!);
      setPaper(res.data);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const loadNotes = async () => {
    setNotesLoading(true);
    try {
      const res = await getNotes(id!);
      setNotes(res.data.items || []);
    } catch {
      setNotes([]);
    } finally {
      setNotesLoading(false);
    }
  };

  const loadHighlights = async () => {
    setHighlightsLoading(true);
    try {
      const res = await getHighlights(id!);
      setHighlights(res.data.items || []);
    } catch {
      setHighlights([]);
    } finally {
      setHighlightsLoading(false);
    }
  };

  const loadProgress = async () => {
    try {
      const res = await getReadingProgress(id!);
      const data = res.data;
      if (data) {
        setCurrentPage(data.currentPage || 0);
        setTotalPages(data.totalPages || 1);
      }
    } catch {
      // ignore
    }
  };

  const handleAnalyze = async () => {
    setAnalyzing(true);
    try {
      await analyzePaper(id!);
      setTimeout(() => loadPaper(), 2000);
    } catch {
      setAnalyzing(false);
    }
  };

  const handleAddNote = async () => {
    if (!newNote.trim()) return;
    try {
      await createNote({ paperId: id, content: newNote.trim() });
      setNewNote('');
      await loadNotes();
    } catch {
      // ignore
    }
  };

  const handleDeleteNote = async (noteId: string) => {
    try {
      await deleteNote(noteId);
      await loadNotes();
    } catch {
      // ignore
    }
  };

  const handleAddHighlight = async () => {
    if (!newHighlight.trim()) return;
    try {
      await createHighlight({ paperId: id, text: newHighlight.trim(), note: highlightNote.trim() || undefined });
      setNewHighlight('');
      setHighlightNote('');
      await loadHighlights();
    } catch {
      // ignore
    }
  };

  const handleDeleteHighlight = async (hlId: string) => {
    try {
      await deleteHighlight(hlId);
      await loadHighlights();
    } catch {
      // ignore
    }
  };

  const handleSaveProgress = async () => {
    setProgressSaving(true);
    try {
      await saveReadingProgress({
        paperId: id!,
        currentPage,
        totalPages: Math.max(totalPages, 1),
        percentage: Math.min(Math.round((currentPage / Math.max(totalPages, 1)) * 100), 100),
      });
      setTimeout(() => setProgressSaving(false), 1500);
    } catch {
      setProgressSaving(false);
    }
  };

  const handleCompare = async (otherId: string) => {
    setActionLoading('compare');
    setShowCompareModal(false);
    try {
      const res = await comparePapers({ paperIds: [id!, otherId] });
      setCompareResults(res.data);
    } catch {
      // ignore
    } finally {
      setActionLoading(null);
    }
  };

  const handleRecommend = async () => {
    setActionLoading('recommend');
    try {
      const res = await recommendPapers({ paperId: id!, limit: 5 });
      setRecommendResults(res.data);
    } catch {
      // ignore
    } finally {
      setActionLoading(null);
    }
  };

  const handleCitation = async () => {
    setActionLoading('citation');
    try {
      const res = await getCitation(id!);
      setCitation(res.data.citation || res.data.format || '');
    } catch {
      // ignore
    } finally {
      setActionLoading(null);
    }
  };

  const openCompareModal = async () => {
    setShowCompareModal(true);
    setCompareSearch('');
    try {
      const res = await getPapers({ pageSize: 100 });
      setAllPapers((res.data.items || [])
        .filter((p: any) => p.id !== id)
        .map((p: any) => ({ id: p.id, title: p.title })));
    } catch {
      setAllPapers([]);
    }
  };

  const filteredComparePapers = allPapers.filter((p) =>
    p.title.toLowerCase().includes(compareSearch.toLowerCase())
  );

  const pct = Math.min(Math.round((currentPage / Math.max(totalPages, 1)) * 100), 100);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
      </div>
    );
  }

  if (!paper) {
    return (
      <div className="p-8 text-center">
        <p className="text-slate-500">Paper not found.</p>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-5xl mx-auto animate-fade-in">
      {/* Breadcrumb */}
      <Link
        to="/papers"
        className="inline-flex items-center gap-2 text-sm text-slate-500 hover:text-slate-700 mb-4 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> Back to Papers
      </Link>

      {/* Title */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight mb-2">{paper.title}</h1>
        <p className="text-slate-600">{paper.authors?.join(', ')}</p>
      </div>

      {/* Action Bar */}
      <div className="flex flex-wrap gap-2 mb-8">
        {paper.status !== 'analyzed' && (
          <button
            onClick={handleAnalyze}
            disabled={analyzing}
            className="btn-primary gap-2"
          >
            {analyzing ? (
              <><Loader2 className="w-4 h-4 animate-spin" /> Analyzing...</>
            ) : (
              <><Sparkles className="w-4 h-4" /> Analyze</>
            )}
          </button>
        )}
        <button onClick={() => setShowChat(true)} className="btn-secondary gap-2">
          <MessageCircle className="w-4 h-4" /> Chat
        </button>
        <button onClick={openCompareModal} disabled={actionLoading === 'compare'} className="btn-secondary gap-2">
          <GitCompare className="w-4 h-4" /> Compare
        </button>
        <button onClick={handleRecommend} disabled={actionLoading === 'recommend'} className="btn-secondary gap-2">
          <BarChart3 className="w-4 h-4" /> Recommend
        </button>
        <button onClick={handleCitation} disabled={actionLoading === 'citation'} className="btn-secondary gap-2">
          <Quote className="w-4 h-4" /> Citation
        </button>
      </div>

      {/* Scores */}
      {(paper.innovationScore !== undefined || paper.relevanceScore !== undefined) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
          {paper.innovationScore !== undefined && (
            <ScoreCard title="Innovation" score={paper.innovationScore} icon={<Lightbulb className="w-5 h-5 text-amber-600" />} color="amber" />
          )}
          {paper.relevanceScore !== undefined && (
            <ScoreCard title="Relevance" score={paper.relevanceScore} icon={<Target className="w-5 h-5 text-emerald-600" />} color="emerald" />
          )}
        </div>
      )}

      {/* Tags */}
      <div className="flex flex-wrap gap-2 mb-8">
        {paper.topics?.map((topic) => (
          <span key={topic} className="badge-blue">{topic}</span>
        ))}
        {paper.tags?.map((tag) => (
          <span key={tag} className="badge-gray">{tag}</span>
        ))}
        {paper.status === 'pending' && (
          <span className="badge-amber">Pending Analysis</span>
        )}
      </div>

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Abstract */}
          <section className="card p-6">
            <h2 className="section-title flex items-center gap-2 mb-3">
              <BookOpen className="w-5 h-5 text-primary-600" /> Abstract
            </h2>
            <p className="text-slate-700 leading-relaxed">{paper.abstract}</p>
          </section>

          {/* Analysis */}
          {paper.analysis && (
            <div className="space-y-6">
              {paper.analysis.summary && (
                <AnalysisSection title="Summary" icon={<BookOpen className="w-5 h-5 text-primary-600" />}>
                  <p className="text-slate-700 leading-relaxed">{paper.analysis.summary}</p>
                </AnalysisSection>
              )}
              {paper.analysis.innovationPoints && paper.analysis.innovationPoints.length > 0 && (
                <AnalysisSection title="Innovation Points" icon={<Lightbulb className="w-5 h-5 text-amber-600" />} accent="amber">
                  <ul className="space-y-2">
                    {paper.analysis.innovationPoints.map((point, i) => (
                      <li key={i} className="flex gap-3">
                        <span className="flex-shrink-0 w-6 h-6 bg-amber-100 text-amber-700 rounded-full flex items-center justify-center text-xs font-bold">{i + 1}</span>
                        <span className="text-slate-700">{point}</span>
                      </li>
                    ))}
                  </ul>
                </AnalysisSection>
              )}
              {paper.analysis.keyPoints && paper.analysis.keyPoints.length > 0 && (
                <AnalysisSection title="Key Points" icon={<TrendingUp className="w-5 h-5 text-primary-600" />}>
                  <ul className="space-y-2">
                    {paper.analysis.keyPoints.map((point, i) => (
                      <li key={i} className="flex gap-3">
                        <span className="flex-shrink-0 w-6 h-6 bg-primary-100 text-primary-700 rounded-full flex items-center justify-center text-xs font-bold">{i + 1}</span>
                        <span className="text-slate-700">{point}</span>
                      </li>
                    ))}
                  </ul>
                </AnalysisSection>
              )}
              {paper.analysis.relevanceAnalysis && (
                <AnalysisSection title="Relevance" icon={<Target className="w-5 h-5 text-emerald-600" />} accent="emerald">
                  <p className="text-slate-700 leading-relaxed">{paper.analysis.relevanceAnalysis}</p>
                </AnalysisSection>
              )}
              {paper.analysis.referenceValue && (
                <AnalysisSection title="Reference Value" icon={<Sparkles className="w-5 h-5 text-purple-600" />} accent="purple">
                  <p className="text-slate-700 leading-relaxed">{paper.analysis.referenceValue}</p>
                </AnalysisSection>
              )}
              {paper.analysis.methodology && (
                <AnalysisSection title="Methodology" icon={<BookOpen className="w-5 h-5 text-primary-600" />}>
                  <p className="text-slate-700 leading-relaxed">{paper.analysis.methodology}</p>
                </AnalysisSection>
              )}
              {paper.analysis.conclusion && (
                <AnalysisSection title="Conclusion" icon={<BookOpen className="w-5 h-5 text-primary-600" />}>
                  <p className="text-slate-700 leading-relaxed">{paper.analysis.conclusion}</p>
                </AnalysisSection>
              )}
            </div>
          )}

          {/* Compare Results */}
          {compareResults && (
            <section className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="section-title flex items-center gap-2"><GitCompare className="w-5 h-5 text-primary-600" />Comparison</h3>
                <button onClick={() => setCompareResults(null)} className="btn-ghost p-2"><Trash2 className="w-4 h-4" /></button>
              </div>
              <pre className="text-sm text-slate-700 bg-slate-50 p-4 rounded-xl overflow-auto max-h-80 whitespace-pre-wrap">{JSON.stringify(compareResults, null, 2)}</pre>
            </section>
          )}

          {/* Recommend Results */}
          {recommendResults && (
            <section className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="section-title flex items-center gap-2"><BarChart3 className="w-5 h-5 text-primary-600" />Recommendations</h3>
                <button onClick={() => setRecommendResults(null)} className="btn-ghost p-2"><Trash2 className="w-4 h-4" /></button>
              </div>
              <pre className="text-sm text-slate-700 bg-slate-50 p-4 rounded-xl overflow-auto max-h-80 whitespace-pre-wrap">{JSON.stringify(recommendResults, null, 2)}</pre>
            </section>
          )}

          {/* Citation */}
          {citation && (
            <section className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="section-title flex items-center gap-2"><Quote className="w-5 h-5 text-primary-600" />Citation</h3>
                <button onClick={() => setCitation('')} className="btn-ghost p-2"><Trash2 className="w-4 h-4" /></button>
              </div>
              <p className="text-sm text-slate-700 bg-slate-50 p-4 rounded-xl font-mono whitespace-pre-wrap">{citation}</p>
            </section>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Reading Progress */}
          <div className="card p-6">
            <h3 className="section-title flex items-center gap-2 mb-4">
              <BookMarked className="w-5 h-5 text-primary-600" /> Reading Progress
            </h3>
            <div className="mb-4">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-sm text-slate-600">Progress</span>
                <span className="text-sm font-semibold text-slate-900">{pct}%</span>
              </div>
              <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-primary-500 rounded-full transition-all" style={{ width: `${pct}%` }} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3 mb-3">
              <div>
                <label className="block text-xs text-slate-500 mb-1">Current Page</label>
                <input
                  type="number"
                  min={0}
                  value={currentPage}
                  onChange={(e) => setCurrentPage(Number(e.target.value))}
                  className="input"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-500 mb-1">Total Pages</label>
                <input
                  type="number"
                  min={1}
                  value={totalPages}
                  onChange={(e) => setTotalPages(Number(e.target.value))}
                  className="input"
                />
              </div>
            </div>
            <button onClick={handleSaveProgress} disabled={progressSaving} className="btn-primary w-full gap-2">
              {progressSaving ? (
                <><CheckCircle2 className="w-4 h-4" /> Saved</>
              ) : (
                <><Save className="w-4 h-4" /> Save Progress</>
              )}
            </button>
          </div>

          {/* Notes */}
          <div className="card p-6">
            <h3 className="section-title flex items-center gap-2 mb-4">
              <StickyNote className="w-5 h-5 text-amber-600" /> Notes ({notes.length})
            </h3>
            <div className="space-y-3 mb-4">
              {notesLoading ? (
                <div className="skeleton h-16 w-full" />
              ) : notes.length === 0 ? (
                <p className="text-sm text-slate-400 py-2">No notes yet.</p>
              ) : (
                notes.map((note) => (
                  <div key={note.id} className="bg-slate-50 rounded-xl p-3 group">
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm text-slate-700 flex-1">{note.content}</p>
                      <button
                        onClick={() => handleDeleteNote(note.id)}
                        className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-red-50 text-slate-400 hover:text-red-500 transition-all"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
            <div className="flex gap-2">
              <textarea
                value={newNote}
                onChange={(e) => setNewNote(e.target.value)}
                placeholder="Add a note..."
                className="textarea flex-1 text-sm min-h-[60px]"
                rows={2}
              />
              <button onClick={handleAddNote} disabled={!newNote.trim()} className="btn-primary self-end">
                <Plus className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Highlights */}
          <div className="card p-6">
            <h3 className="section-title flex items-center gap-2 mb-4">
              <Highlighter className="w-5 h-5 text-purple-600" /> Highlights ({highlights.length})
            </h3>
            <div className="space-y-3 mb-4 max-h-[300px] overflow-y-auto">
              {highlightsLoading ? (
                <div className="skeleton h-16 w-full" />
              ) : highlights.length === 0 ? (
                <p className="text-sm text-slate-400 py-2">No highlights yet.</p>
              ) : (
                highlights.map((hl) => (
                  <div key={hl.id} className="bg-purple-50/50 border border-purple-100 rounded-xl p-3 group">
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm text-slate-800 font-medium flex-1">"{hl.text}"</p>
                      <button
                        onClick={() => handleDeleteHighlight(hl.id)}
                        className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-red-50 text-slate-400 hover:text-red-500 transition-all"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                    {hl.note && <p className="text-xs text-slate-500 mt-1">{hl.note}</p>}
                  </div>
                ))
              )}
            </div>
            <div className="space-y-2">
              <textarea
                value={newHighlight}
                onChange={(e) => setNewHighlight(e.target.value)}
                placeholder="Highlight text..."
                className="textarea text-sm min-h-[50px]"
                rows={2}
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  value={highlightNote}
                  onChange={(e) => setHighlightNote(e.target.value)}
                  placeholder="Optional note..."
                  className="input flex-1 text-sm"
                />
                <button onClick={handleAddHighlight} disabled={!newHighlight.trim()} className="btn-primary">
                  <Plus className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Chat Dialog */}
      {showChat && (
        <ChatDialog paperId={paper.id} paperTitle={paper.title} onClose={() => setShowChat(false)} />
      )}

      {/* Compare Modal */}
      {showCompareModal && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg max-h-[70vh] flex flex-col animate-slide-up">
            <div className="p-5 border-b border-slate-100 flex items-center justify-between">
              <h3 className="section-title">Select Paper to Compare</h3>
              <button onClick={() => setShowCompareModal(false)} className="btn-ghost p-2">
                <ArrowLeft className="w-4 h-4" />
              </button>
            </div>
            <div className="p-4 border-b border-slate-100">
              <input
                type="text"
                placeholder="Search papers..."
                value={compareSearch}
                onChange={(e) => setCompareSearch(e.target.value)}
                className="input"
                autoFocus
              />
            </div>
            <div className="flex-1 overflow-y-auto p-2">
              {filteredComparePapers.length === 0 ? (
                <div className="py-12 text-center text-slate-400">
                  <BookOpen className="w-10 h-10 mx-auto mb-2 text-slate-300" />
                  <p className="text-sm">No other papers found.</p>
                </div>
              ) : (
                <div className="space-y-1">
                  {filteredComparePapers.map((p) => (
                    <button
                      key={p.id}
                      onClick={() => handleCompare(p.id)}
                      className="w-full text-left p-3 rounded-xl hover:bg-slate-50 transition-colors flex items-center gap-3"
                    >
                      <FileText className="w-4 h-4 text-slate-400 shrink-0" />
                      <p className="text-sm font-medium text-slate-900 truncate">{p.title}</p>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function ScoreCard({ title, score, icon, color }: {
  title: string; score: number; icon: React.ReactNode; color: 'amber' | 'emerald' | 'blue';
}) {
  const barColor = { amber: 'bg-amber-500', emerald: 'bg-emerald-500', blue: 'bg-blue-500' }[color];
  const bgColor = { amber: 'bg-amber-50', emerald: 'bg-emerald-50', blue: 'bg-blue-50' }[color];
  return (
    <div className={`card p-5 ${bgColor}`}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-slate-600">{title}</span>
        {icon}
      </div>
      <div className="flex items-end gap-2">
        <span className="text-3xl font-bold text-slate-900">{score.toFixed(1)}</span>
        <span className="text-sm text-slate-500 mb-1">/ 10</span>
      </div>
      <div className="mt-2 h-2 bg-white rounded-full overflow-hidden">
        <div className={`h-full rounded-full ${barColor}`} style={{ width: `${(score / 10) * 100}%` }} />
      </div>
    </div>
  );
}

function AnalysisSection({ title, icon, accent, children }: {
  title: string; icon: React.ReactNode; accent?: string; children: React.ReactNode;
}) {
  const borderColor: Record<string, string> = {
    amber: 'border-l-amber-500',
    emerald: 'border-l-emerald-500',
    purple: 'border-l-purple-500',
  };
  return (
    <section className={`card p-6 border-l-4 ${borderColor[accent || ''] || 'border-l-primary-500'}`}>
      <h3 className="section-title mb-3 flex items-center gap-2">{icon}{title}</h3>
      {children}
    </section>
  );
}
