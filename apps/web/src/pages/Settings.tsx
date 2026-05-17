import { useState, useEffect } from 'react';
import { Settings, Brain, Database, HardDrive, Zap, Save, Loader2, CheckCircle2 } from 'lucide-react';
import { getUserDirection, setUserDirection } from '../services/api';

export default function SettingsPage() {
  const [direction, setDirection] = useState('');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    loadDirection();
  }, []);

  const loadDirection = async () => {
    try {
      const res = await getUserDirection();
      setDirection(res.data.direction || '');
    } catch {
      // ignore
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await setUserDirection(direction);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch {
      // ignore
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="p-8 max-w-4xl mx-auto animate-fade-in">
      <div className="page-header">
        <div>
          <h2 className="page-title flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-slate-700 flex items-center justify-center shadow-glow">
              <Settings className="w-5 h-5 text-white" />
            </div>
            Settings
          </h2>
          <p className="text-slate-500 mt-1">Configure your research assistant preferences.</p>
        </div>
      </div>

      <div className="space-y-6">
        {/* Memory System Overview */}
        <div className="card p-6">
          <h3 className="section-title flex items-center gap-2 mb-5">
            <Brain className="w-5 h-5 text-primary-600" />
            Memory System
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <MemoryCard
              title="Short-term Memory"
              description="Current conversation context stored in RAM. Auto-compresses every 10 conversation rounds."
              icon={<Zap className="w-5 h-5 text-amber-600" />}
              color="amber"
            />
            <MemoryCard
              title="Long-term Memory"
              description="Persistent memories stored as HTML files. Compressed and archived periodically."
              icon={<HardDrive className="w-5 h-5 text-emerald-600" />}
              color="emerald"
            />
            <MemoryCard
              title="RAG Knowledge Base"
              description="All papers indexed with manual TF-IDF vectors for semantic search."
              icon={<Database className="w-5 h-5 text-blue-600" />}
              color="blue"
            />
          </div>
          <div className="mt-5 p-4 bg-slate-50 rounded-xl border border-slate-100">
            <p className="text-sm text-slate-600 leading-relaxed">
              <strong className="text-slate-800">How it works:</strong> All memories are stored as HTML files (no Markdown).
              Short-term memory auto-compresses into long-term memory every <strong>10 conversation rounds</strong>
              (one round = user message + assistant reply), not by time.
              RAG layer builds a TF-IDF vector index over all papers for retrieval.
            </p>
          </div>
        </div>

        {/* Research Direction */}
        <div className="card p-6">
          <h3 className="section-title mb-2">Research Direction</h3>
          <p className="text-sm text-slate-500 mb-5">
            Define your research interests so the AI can evaluate paper relevance
            and suggest adaptations specifically for your work.
          </p>
          <textarea
            value={direction}
            onChange={(e) => setDirection(e.target.value)}
            placeholder="e.g., Deep learning for medical image analysis, focusing on segmentation and federated learning..."
            className="textarea min-h-[120px]"
          />
          <div className="flex items-center gap-3 mt-4">
            <button
              onClick={handleSave}
              disabled={saving}
              className="btn-primary gap-2"
            >
              {saving ? (
                <><Loader2 className="w-4 h-4 animate-spin" /> Saving...</>
              ) : saved ? (
                <><CheckCircle2 className="w-4 h-4" /> Saved</>
              ) : (
                <><Save className="w-4 h-4" /> Save Direction</>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function MemoryCard({
  title,
  description,
  icon,
  color,
}: {
  title: string;
  description: string;
  icon: React.ReactNode;
  color: 'amber' | 'emerald' | 'blue';
}) {
  const colors: Record<string, string> = {
    amber: 'bg-amber-50 border-amber-100',
    emerald: 'bg-emerald-50 border-emerald-100',
    blue: 'bg-blue-50 border-blue-100',
  };

  return (
    <div className={`rounded-xl border p-4 ${colors[color]}`}>
      <div className="flex items-center gap-2 mb-2">
        {icon}
        <h4 className="font-medium text-slate-900">{title}</h4>
      </div>
      <p className="text-sm text-slate-600">{description}</p>
    </div>
  );
}
