import { useState, useRef, useEffect } from 'react';
import {
  MessageSquare, Send, User, Bot, Loader2, Trash2,
  BookOpen,
} from 'lucide-react';
import {
  chatAboutPaper, getChatHistory, clearChatHistory,
} from '../services/api';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  paperId?: string;
  paperTitle?: string;
  createdAt?: string;
}

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadHistory();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadHistory = async () => {
    setHistoryLoading(true);
    try {
      const res = await getChatHistory();
      const items = res.data.items || res.data.messages || [];
      setMessages(
        items.map((m: any, idx: number) => ({
          id: m.id || `msg-${idx}`,
          role: m.role || m.sender || 'assistant',
          content: m.content || m.message || '',
          paperId: m.paperId,
          paperTitle: m.paperTitle,
          createdAt: m.createdAt || m.timestamp,
        }))
      );
    } catch {
      setMessages([]);
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleSend = async () => {
    const text = input.trim();
    if (!text || loading) return;

    const userMsg: ChatMessage = {
      id: `tmp-${Date.now()}`,
      role: 'user',
      content: text,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await chatAboutPaper({ paperId: 'general', message: text });
      const data = res.data;
      const reply: ChatMessage = {
        id: `reply-${Date.now()}`,
        role: 'assistant',
        content: data.reply || data.response || data.content || 'No response',
        paperId: data.paperId,
        paperTitle: data.paperTitle,
      };
      setMessages((prev) => [...prev, reply]);
    } catch (e: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `Error: ${e.response?.data?.error || e.message || 'Failed to send message'}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleClear = async () => {
    if (!confirm('Clear all chat history?')) return;
    try {
      await clearChatHistory();
      setMessages([]);
    } catch {
      // ignore
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-1px)] animate-fade-in">
      {/* Header */}
      <div className="px-8 py-5 border-b border-slate-200/80 bg-white/80 backdrop-blur flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-purple-600 flex items-center justify-center shadow-glow">
            <MessageSquare className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="page-title text-xl">AI Chat</h2>
            <p className="text-xs text-slate-500">Talk about your research with AI</p>
          </div>
        </div>
        {messages.length > 0 && (
          <button onClick={handleClear} className="btn-ghost gap-2 text-red-500 hover:text-red-600 hover:bg-red-50">
            <Trash2 className="w-4 h-4" />
            Clear
          </button>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-8 py-6">
        {historyLoading ? (
          <div className="flex items-center justify-center h-full">
            <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
          </div>
        ) : messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-slate-400">
            <div className="w-16 h-16 rounded-2xl bg-purple-50 flex items-center justify-center mb-4">
              <Bot className="w-8 h-8 text-purple-600" />
            </div>
            <h3 className="text-lg font-semibold text-slate-700 mb-1">Start a conversation</h3>
            <p className="text-sm text-slate-500 mb-6 max-w-sm text-center">
              Ask questions about papers, request summaries, or discuss research topics.
            </p>
            <div className="flex flex-wrap gap-2 max-w-lg justify-center">
              {['Summarize the latest transformer papers', 'Compare CNN vs ViT architectures', 'Explain attention mechanisms'].map((q) => (
                <button
                  key={q}
                  onClick={() => { setInput(q); }}
                  className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-sm text-slate-600 hover:border-primary-300 hover:text-primary-700 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-6">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
              >
                <div className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 ${
                  msg.role === 'user' ? 'bg-slate-100' : 'bg-purple-100'
                }`}>
                  {msg.role === 'user' ? (
                    <User className="w-4 h-4 text-slate-600" />
                  ) : (
                    <Bot className="w-4 h-4 text-purple-600" />
                  )}
                </div>
                <div className={`max-w-[80%] ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                  <div className={`rounded-2xl px-5 py-3 text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-primary-600 text-white'
                      : 'bg-white border border-slate-200/80 text-slate-800 shadow-sm'
                  }`}>
                    {msg.content}
                  </div>
                  {msg.paperId && msg.paperId !== 'general' && (
                    <div className="mt-1.5 flex items-center gap-1.5 text-xs text-slate-400">
                      <BookOpen className="w-3 h-3" />
                      <span>About: {msg.paperTitle || msg.paperId}</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex gap-4">
                <div className="w-8 h-8 rounded-xl bg-purple-100 flex items-center justify-center shrink-0">
                  <Bot className="w-4 h-4 text-purple-600" />
                </div>
                <div className="bg-white border border-slate-200/80 rounded-2xl px-5 py-3 shadow-sm">
                  <div className="flex items-center gap-2 text-sm text-slate-500">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Thinking...
                  </div>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <div className="px-8 py-4 border-t border-slate-200/80 bg-white shrink-0">
        <div className="max-w-3xl mx-auto relative">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything about your research..."
            rows={1}
            className="textarea pr-14 py-3.5 max-h-40 min-h-[52px]"
            style={{ resize: 'none' }}
            onInput={(e) => {
              const target = e.target as HTMLTextAreaElement;
              target.style.height = 'auto';
              target.style.height = `${Math.min(target.scrollHeight, 160)}px`;
            }}
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="absolute right-2 bottom-2 p-2 rounded-xl bg-primary-600 text-white hover:bg-primary-700 disabled:opacity-40 disabled:hover:bg-primary-600 transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-center text-[11px] text-slate-400 mt-2">
          Press Enter to send, Shift+Enter for new line
        </p>
      </div>
    </div>
  );
}
