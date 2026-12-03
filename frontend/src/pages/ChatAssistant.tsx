import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import api from '../services/api';
import { ChatConversation, ChatMessage, Examination, Patient } from '../types';
import { DisclaimerBanner } from '../components/common/DisclaimerBanner';
import {
  MessageSquare,
  Send,
  User,
  Bot,
  Activity,
  Sparkles,
  Paperclip,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';

export const ChatAssistant: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialExamId = searchParams.get('examination_id');

  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [activeConv, setActiveConv] = useState<ChatConversation | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);

  // Context Selectors
  const [examinations, setExaminations] = useState<Examination[]>([]);
  const [selectedExamId, setSelectedExamId] = useState<string>(initialExamId || '');

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    // Load conversations & recent examinations for context selection
    Promise.all([
      api.get<ChatConversation[]>('/chat/history'),
      api.get<Examination[]>('/examinations'),
    ])
      .then(([cRes, eRes]) => {
        setConversations(cRes.data);
        setExaminations(eRes.data);
        if (cRes.data.length > 0) {
          setActiveConv(cRes.data[0]);
          setMessages(cRes.data[0].messages || []);
        }
      })
      .catch((err) => console.error('Failed to load chat history:', err))
      .finally(() => setLoading(false));
  }, []);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputMessage.trim() || sending) return;

    const text = inputMessage.trim();
    setInputMessage('');
    setSending(true);

    // Optimistic user bubble
    const tempUserMsg: ChatMessage = {
      id: Date.now(),
      role: 'user',
      content: text,
      llm_provider: 'user_input',
      context_snapshot_json: {},
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await api.post<ChatMessage>('/chat/message', {
        message: text,
        conversation_uid: activeConv?.conversation_uid,
        examination_id: selectedExamId ? parseInt(selectedExamId, 10) : undefined,
      });

      setMessages((prev) => [...prev, res.data]);
      // Refresh conversation list in background
      api.get<ChatConversation[]>('/chat/history').then((cRes) => setConversations(cRes.data));
    } catch (err: any) {
      console.error('Failed to send message:', err);
      const errMsg: ChatMessage = {
        id: Date.now() + 1,
        role: 'assistant',
        content:
          'Error connecting to Clinical AI Assistant. Please check your network connection and API configuration.',
        llm_provider: 'system_error',
        context_snapshot_json: {},
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setSending(false);
    }
  };

  const startNewConsultation = () => {
    setActiveConv(null);
    setMessages([]);
  };

  return (
    <div className="space-y-6">
      <DisclaimerBanner />

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden flex h-[720px]">
        {/* Left: Consultation History Sidebar */}
        <div className="w-64 border-r border-slate-200 bg-slate-50 flex flex-col flex-shrink-0">
          <div className="p-4 border-b border-slate-200 flex items-center justify-between">
            <h2 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Consultations ({conversations.length})
            </h2>
            <button
              onClick={startNewConsultation}
              className="text-xs font-semibold text-sky-600 hover:text-sky-700"
            >
              + New Chat
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {conversations.map((c) => (
              <button
                key={c.id}
                onClick={() => {
                  setActiveConv(c);
                  setMessages(c.messages || []);
                }}
                className={`w-full text-left p-2.5 rounded-lg text-xs transition ${
                  activeConv?.id === c.id
                    ? 'bg-sky-100 text-sky-900 font-semibold'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <div className="truncate font-medium">{c.title}</div>
                <div className="text-[10px] text-slate-400 mt-0.5">
                  {new Date(c.updated_at).toLocaleDateString()}
                </div>
              </button>
            ))}
          </div>

          {/* Context Selector */}
          <div className="p-3 border-t border-slate-200 bg-white">
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">
              Active Examination Context
            </label>
            <select
              value={selectedExamId}
              onChange={(e) => setSelectedExamId(e.target.value)}
              className="w-full px-2 py-1.5 text-xs border border-slate-300 rounded outline-none bg-white text-slate-700"
            >
              <option value="">General Clinical Knowledge</option>
              {examinations.map((ex) => (
                <option key={ex.id} value={ex.id}>
                  {ex.patient_name} — {ex.examination_uid}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Right: Chat Window */}
        <div className="flex-1 flex flex-col bg-white">
          {/* Chat Header */}
          <div className="p-4 border-b border-slate-200 flex items-center justify-between bg-white">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-sky-100 text-sky-700 flex items-center justify-center font-bold">
                <Sparkles className="w-4 h-4" />
              </div>
              <div>
                <div className="text-xs font-bold text-slate-800">
                  {activeConv?.title || 'New Clinical Consultation'}
                </div>
                <div className="text-[11px] text-slate-400">
                  {selectedExamId
                    ? `Grounded in examination #${selectedExamId}`
                    : 'General thoracic radiology assistance'}
                </div>
              </div>
            </div>

            <div className="text-[11px] text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
              Grounded AI Engine Ready
            </div>
          </div>

          {/* Messages Body */}
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-sm mx-auto text-slate-400 space-y-3">
                <Bot className="w-10 h-10 text-sky-400" />
                <div className="text-xs font-semibold text-slate-700">
                  MedVision AI Clinical Assistant
                </div>
                <p className="text-xs leading-relaxed">
                  Ask questions regarding radiographic findings, uncalibrated model probabilities,
                  triage rules, differential diagnosis considerations, or clinical terminology.
                </p>
                <div className="grid grid-cols-1 gap-1.5 text-[11px] text-sky-700 text-left w-full pt-2">
                  <button
                    onClick={() =>
                      setInputMessage(
                        'Explain the clinical significance of the top predicted findings in this examination.'
                      )
                    }
                    className="p-2 rounded bg-sky-50 hover:bg-sky-100 transition border border-sky-200"
                  >
                    • "Explain the clinical significance of top findings"
                  </button>
                  <button
                    onClick={() =>
                      setInputMessage('Why was this scan assigned its automated triage category?')
                    }
                    className="p-2 rounded bg-sky-50 hover:bg-sky-100 transition border border-sky-200"
                  >
                    • "Why was this scan assigned its triage category?"
                  </button>
                </div>
              </div>
            ) : (
              messages.map((m) => {
                const isUser = m.role === 'user';
                return (
                  <div
                    key={m.id}
                    className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : ''}`}
                  >
                    <div
                      className={`w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 text-xs font-bold ${
                        isUser ? 'bg-sky-600 text-white' : 'bg-navy-900 text-sky-300'
                      }`}
                    >
                      {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                    </div>
                    <div
                      className={`max-w-xl p-3.5 rounded-xl text-xs leading-relaxed whitespace-pre-wrap ${
                        isUser
                          ? 'bg-sky-600 text-white rounded-tr-none'
                          : 'bg-slate-100 text-slate-800 rounded-tl-none border border-slate-200'
                      }`}
                    >
                      {m.content}
                      {!isUser && m.llm_provider && (
                        <div className="text-[10px] text-slate-400 mt-2 pt-1.5 border-t border-slate-200/80">
                          Engine: {m.llm_provider}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Message Input Box */}
          <form onSubmit={handleSendMessage} className="p-4 border-t border-slate-200 bg-white">
            <div className="flex items-center gap-2">
              <input
                type="text"
                placeholder="Ask about AI predictions, reports, or radiology concepts..."
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                className="flex-1 px-4 py-2.5 text-xs border border-slate-300 rounded-lg outline-none focus:ring-2 focus:ring-sky-500"
              />
              <button
                type="submit"
                disabled={sending || !inputMessage.trim()}
                className="p-2.5 bg-sky-600 hover:bg-sky-700 text-white rounded-lg transition disabled:opacity-50 shadow-sm"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};
