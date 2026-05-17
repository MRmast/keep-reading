import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  FolderHeart, Plus, Search, ArrowRight, ArrowLeft,
  Trash2, Pencil, X, FileText, Loader2, BookOpen,
} from 'lucide-react';
import {
  getCollections, getCollection, createCollection, updateCollection,
  deleteCollection, addPaperToCollection, removePaperFromCollection,
  getPapers,
} from '../services/api';

interface CollectionItem {
  id: string;
  name: string;
  description?: string;
  paperCount?: number;
  createdAt?: string;
}

interface CollectionPaper {
  paperId: string;
  title?: string;
  authors?: string[];
  notes?: string;
}

interface PaperOption {
  id: string;
  title: string;
  authors: string[];
}

export default function CollectionsPage() {
  const [collections, setCollections] = useState<CollectionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [view, setView] = useState<'list' | 'detail'>('list');
  const [selectedCollection, setSelectedCollection] = useState<CollectionItem | null>(null);
  const [collectionPapers, setCollectionPapers] = useState<CollectionPaper[]>([]);
  const [detailLoading, setDetailLoading] = useState(false);

  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showAddPaperModal, setShowAddPaperModal] = useState(false);
  const [modalLoading, setModalLoading] = useState(false);

  // Form states
  const [formName, setFormName] = useState('');
  const [formDesc, setFormDesc] = useState('');
  const [allPapers, setAllPapers] = useState<PaperOption[]>([]);
  const [addPaperSearch, setAddPaperSearch] = useState('');

  useEffect(() => {
    loadCollections();
  }, []);

  const loadCollections = async () => {
    setLoading(true);
    try {
      const res = await getCollections();
      const items = res.data.items || [];
      setCollections(items.map((c: any) => ({
        id: c.id,
        name: c.name,
        description: c.description,
        paperCount: c.papers?.length || 0,
        createdAt: c.createdAt,
      })));
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const openDetail = async (col: CollectionItem) => {
    setSelectedCollection(col);
    setView('detail');
    setDetailLoading(true);
    try {
      const res = await getCollection(col.id);
      const data = res.data;
      setCollectionPapers((data.papers || []).map((p: any) => ({
        paperId: p.paperId || p.id,
        title: p.title,
        authors: p.authors,
        notes: p.notes,
      })));
    } catch {
      setCollectionPapers([]);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!formName.trim()) return;
    setModalLoading(true);
    try {
      await createCollection({ name: formName.trim(), description: formDesc.trim() || undefined });
      setShowCreateModal(false);
      setFormName('');
      setFormDesc('');
      await loadCollections();
    } catch {
      // ignore
    } finally {
      setModalLoading(false);
    }
  };

  const handleUpdate = async () => {
    if (!selectedCollection || !formName.trim()) return;
    setModalLoading(true);
    try {
      await updateCollection(selectedCollection.id, { name: formName.trim(), description: formDesc.trim() || undefined });
      setShowEditModal(false);
      setSelectedCollection({ ...selectedCollection, name: formName.trim(), description: formDesc.trim() });
      await loadCollections();
    } catch {
      // ignore
    } finally {
      setModalLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this collection?')) return;
    try {
      await deleteCollection(id);
      if (selectedCollection?.id === id) {
        setView('list');
        setSelectedCollection(null);
      }
      await loadCollections();
    } catch {
      // ignore
    }
  };

  const openAddPaper = async () => {
    setShowAddPaperModal(true);
    setAddPaperSearch('');
    try {
      const res = await getPapers({ pageSize: 100 });
      const items = res.data.items || [];
      setAllPapers(items.map((p: any) => ({ id: p.id, title: p.title, authors: p.authors || [] })));
    } catch {
      setAllPapers([]);
    }
  };

  const handleAddPaper = async (paperId: string) => {
    if (!selectedCollection) return;
    setModalLoading(true);
    try {
      await addPaperToCollection(selectedCollection.id, paperId);
      // Refresh detail
      const res = await getCollection(selectedCollection.id);
      const data = res.data;
      setCollectionPapers((data.papers || []).map((p: any) => ({
        paperId: p.paperId || p.id,
        title: p.title,
        authors: p.authors,
        notes: p.notes,
      })));
      await loadCollections();
    } catch {
      // ignore
    } finally {
      setModalLoading(false);
    }
  };

  const handleRemovePaper = async (paperId: string) => {
    if (!selectedCollection) return;
    try {
      await removePaperFromCollection(selectedCollection.id, paperId);
      setCollectionPapers((prev) => prev.filter((p) => p.paperId !== paperId));
      await loadCollections();
    } catch {
      // ignore
    }
  };

  const filteredCollections = collections.filter((c) =>
    c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.description?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const filteredAddPapers = allPapers
    .filter((p) => !collectionPapers.some((cp) => cp.paperId === p.id))
    .filter((p) =>
      p.title.toLowerCase().includes(addPaperSearch.toLowerCase()) ||
      p.authors?.some((a) => a.toLowerCase().includes(addPaperSearch.toLowerCase()))
    );

  if (view === 'detail' && selectedCollection) {
    return (
      <div className="p-8 max-w-5xl mx-auto animate-fade-in">
        {/* Detail Header */}
        <div className="page-header">
          <button
            onClick={() => { setView('list'); setSelectedCollection(null); }}
            className="btn-ghost gap-2"
          >
            <ArrowLeft className="w-4 h-4" />
            Back
          </button>
          <div className="flex items-center gap-3">
            <button
              onClick={() => {
                setFormName(selectedCollection.name);
                setFormDesc(selectedCollection.description || '');
                setShowEditModal(true);
              }}
              className="btn-secondary gap-2"
            >
              <Pencil className="w-4 h-4" />
              Edit
            </button>
            <button
              onClick={() => handleDelete(selectedCollection.id)}
              className="btn-danger gap-2"
            >
              <Trash2 className="w-4 h-4" />
              Delete
            </button>
          </div>
        </div>

        <div className="mb-6">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-12 h-12 rounded-xl bg-purple-50 flex items-center justify-center">
              <FolderHeart className="w-6 h-6 text-purple-600" />
            </div>
            <div>
              <h2 className="page-title">{selectedCollection.name}</h2>
              {selectedCollection.description && (
                <p className="text-slate-500 text-sm mt-0.5">{selectedCollection.description}</p>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between mb-4">
          <p className="text-sm text-slate-500">
            {collectionPapers.length} paper{collectionPapers.length === 1 ? '' : 's'}
          </p>
          <button onClick={openAddPaper} className="btn-primary gap-2">
            <Plus className="w-4 h-4" />
            Add Paper
          </button>
        </div>

        {detailLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
          </div>
        ) : collectionPapers.length === 0 ? (
          <div className="card p-12 empty-state">
            <BookOpen className="w-12 h-12 mb-3 text-slate-300" />
            <p className="text-slate-500 mb-4">No papers in this collection yet.</p>
            <button onClick={openAddPaper} className="btn-primary gap-2">
              <Plus className="w-4 h-4" />
              Add Paper
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {collectionPapers.map((paper) => (
              <div key={paper.paperId} className="card-hover p-5 flex items-start gap-4 group">
                <div className="w-10 h-10 rounded-lg bg-primary-50 flex items-center justify-center shrink-0">
                  <FileText className="w-5 h-5 text-primary-600" />
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="font-medium text-slate-900 truncate">{paper.title || 'Untitled Paper'}</h4>
                  <p className="text-sm text-slate-500 mt-0.5 truncate">{paper.authors?.join(', ')}</p>
                  {paper.notes && (
                    <p className="text-sm text-slate-600 mt-2 bg-slate-50 p-2 rounded-lg">{paper.notes}</p>
                  )}
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Link
                    to={`/papers/${paper.paperId}`}
                    className="btn-ghost p-2"
                    title="View paper"
                  >
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                  <button
                    onClick={() => handleRemovePaper(paper.paperId)}
                    className="btn-ghost p-2 text-red-500 hover:text-red-600 hover:bg-red-50"
                    title="Remove from collection"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Add Paper Modal */}
        {showAddPaperModal && (
          <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg max-h-[80vh] flex flex-col animate-slide-up">
              <div className="flex items-center justify-between p-5 border-b border-slate-100">
                <h3 className="section-title">Add Paper to Collection</h3>
                <button onClick={() => setShowAddPaperModal(false)} className="btn-ghost p-2">
                  <X className="w-4 h-4" />
                </button>
              </div>
              <div className="p-4 border-b border-slate-100">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <input
                    type="text"
                    placeholder="Search papers..."
                    value={addPaperSearch}
                    onChange={(e) => setAddPaperSearch(e.target.value)}
                    className="input pl-9"
                    autoFocus
                  />
                </div>
              </div>
              <div className="flex-1 overflow-y-auto p-2">
                {filteredAddPapers.length === 0 ? (
                  <div className="py-12 text-center text-slate-400">
                    <BookOpen className="w-10 h-10 mx-auto mb-2 text-slate-300" />
                    <p className="text-sm">No papers found to add.</p>
                  </div>
                ) : (
                  <div className="space-y-1">
                    {filteredAddPapers.map((paper) => (
                      <button
                        key={paper.id}
                        onClick={() => handleAddPaper(paper.id)}
                        disabled={modalLoading}
                        className="w-full text-left p-3 rounded-xl hover:bg-slate-50 transition-colors flex items-center gap-3"
                      >
                        <FileText className="w-4 h-4 text-slate-400 shrink-0" />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-slate-900 truncate">{paper.title}</p>
                          <p className="text-xs text-slate-500 truncate">{paper.authors?.join(', ')}</p>
                        </div>
                        <Plus className="w-4 h-4 text-primary-600" />
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Edit Modal */}
        {showEditModal && (
          <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-xl w-full max-w-md animate-slide-up">
              <div className="p-6">
                <h3 className="section-title mb-4">Edit Collection</h3>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1.5">Name</label>
                    <input
                      type="text"
                      value={formName}
                      onChange={(e) => setFormName(e.target.value)}
                      className="input"
                      placeholder="Collection name"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1.5">Description</label>
                    <textarea
                      value={formDesc}
                      onChange={(e) => setFormDesc(e.target.value)}
                      className="textarea"
                      rows={3}
                      placeholder="Optional description"
                    />
                  </div>
                </div>
                <div className="flex items-center justify-end gap-3 mt-6">
                  <button onClick={() => setShowEditModal(false)} className="btn-ghost">Cancel</button>
                  <button onClick={handleUpdate} disabled={modalLoading} className="btn-primary">
                    {modalLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Save Changes'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl mx-auto animate-fade-in">
      <div className="page-header">
        <div>
          <h2 className="page-title flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-purple-600 flex items-center justify-center shadow-glow">
              <FolderHeart className="w-5 h-5 text-white" />
            </div>
            Collections
          </h2>
          <p className="text-slate-500 mt-1">Organize your papers into curated collections.</p>
        </div>
        <button onClick={() => setShowCreateModal(true)} className="btn-primary gap-2">
          <Plus className="w-4 h-4" />
          New Collection
        </button>
      </div>

      <div className="mb-6 max-w-md">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search collections..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="input pl-10"
          />
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card p-6 space-y-4">
              <div className="skeleton h-10 w-10 rounded-xl" />
              <div className="skeleton h-5 w-3/4" />
              <div className="skeleton h-4 w-1/2" />
            </div>
          ))}
        </div>
      ) : filteredCollections.length === 0 ? (
        <div className="card p-16 empty-state">
          <FolderHeart className="w-12 h-12 mb-3 text-slate-300" />
          <p className="text-slate-500 mb-1">No collections yet.</p>
          <p className="text-sm text-slate-400 mb-6">Create a collection to organize your research papers.</p>
          <button onClick={() => setShowCreateModal(true)} className="btn-primary gap-2">
            <Plus className="w-4 h-4" />
            New Collection
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredCollections.map((col) => (
            <button
              key={col.id}
              onClick={() => openDetail(col)}
              className="card-hover p-6 text-left group"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="w-10 h-10 rounded-xl bg-purple-50 flex items-center justify-center">
                  <FolderHeart className="w-5 h-5 text-purple-600" />
                </div>
                <ArrowRight className="w-4 h-4 text-slate-300 group-hover:text-purple-500 transition-colors" />
              </div>
              <h3 className="font-semibold text-slate-900 mb-1 truncate">{col.name}</h3>
              {col.description && (
                <p className="text-sm text-slate-500 line-clamp-2 mb-3">{col.description}</p>
              )}
              <p className="text-xs text-slate-400 font-medium">
                {col.paperCount || 0} paper{(col.paperCount || 0) === 1 ? '' : 's'}
              </p>
            </button>
          ))}
        </div>
      )}

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md animate-slide-up">
            <div className="p-6">
              <h3 className="section-title mb-4">New Collection</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1.5">Name</label>
                  <input
                    type="text"
                    value={formName}
                    onChange={(e) => setFormName(e.target.value)}
                    className="input"
                    placeholder="e.g., Transformer Papers"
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
                    placeholder="Optional description"
                  />
                </div>
              </div>
              <div className="flex items-center justify-end gap-3 mt-6">
                <button onClick={() => setShowCreateModal(false)} className="btn-ghost">Cancel</button>
                <button onClick={handleCreate} disabled={modalLoading || !formName.trim()} className="btn-primary">
                  {modalLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Create'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
