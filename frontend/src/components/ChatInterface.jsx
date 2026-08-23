import React, { useState, useRef, useEffect } from 'react';
import { queryRAG } from '../services/api';

export function ChatInterface({ currentDocument, isDevMode }) {
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      sender: 'ai',
      text: 'Hello! I am DocuMind, your AI Knowledge Assistant. Ask me questions about your uploaded PDF documents, and I will generate grounded answers with source citations.',
      sources: [],
      retrieved_count: 0,
      unique_retrieved_count: 0,
      cited_count: 0
    }
  ]);
  const [inputQuery, setInputQuery] = useState('');
  const [retrievalMethod, setRetrievalMethod] = useState('hybrid_reranked');
  const [topK, setTopK] = useState(5);
  const [useDocFilter, setUseDocFilter] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [expandedSourceMsgId, setExpandedSourceMsgId] = useState(null);

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSend = async (e) => {
    e.preventDefault();
    const query = inputQuery.trim();
    if (!query || isLoading) return;

    const userMsgId = `user_${Date.now()}`;
    const userMsg = {
      id: userMsgId,
      sender: 'user',
      text: query
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputQuery('');
    setIsLoading(true);

    const docIdFilter = (useDocFilter && currentDocument?.document_id) ? currentDocument.document_id : null;
    const result = await queryRAG(query, parseInt(topK, 10), docIdFilter, retrievalMethod);
    setIsLoading(false);

    if (result.success && result.data) {
      const aiMsg = {
        id: `ai_${Date.now()}`,
        sender: 'ai',
        text: result.data.answer,
        sources: result.data.sources || [],
        retrieved_sources: result.data.retrieved_sources || [],
        retrieved_count: result.data.retrieved_count || 0,
        unique_retrieved_count: result.data.unique_retrieved_count || (result.data.retrieved_sources ? result.data.retrieved_sources.length : 0),
        cited_count: result.data.cited_count || (result.data.sources ? result.data.sources.length : 0),
        retrieval: result.data.retrieval
      };
      setMessages((prev) => [...prev, aiMsg]);
    } else {
      const errorMsg = {
        id: `err_${Date.now()}`,
        sender: 'ai',
        text: `⚠️ Error: ${result.error || 'Failed to generate answer.'}`,
        sources: [],
        retrieved_count: 0,
        unique_retrieved_count: 0,
        cited_count: 0
      };
      setMessages((prev) => [...prev, errorMsg]);
    }
  };

  const toggleSources = (msgId) => {
    setExpandedSourceMsgId((prev) => (prev === msgId ? null : msgId));
  };

  return (
    <div className="card" style={{ width: '100%', marginTop: '2rem' }}>
      <div className="card-title" style={{ fontSize: '1.25rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span>🤖</span> DocuMind Q&A Assistant
        </div>
        {isDevMode && (
          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
            <select
              value={retrievalMethod}
              onChange={(e) => setRetrievalMethod(e.target.value)}
              style={{
                padding: '0.35rem 0.6rem',
                borderRadius: '6px',
                backgroundColor: 'var(--bg-primary)',
                border: '1px solid var(--border-color)',
                color: '#818cf8',
                fontSize: '0.8rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              <option value="hybrid_reranked">Hybrid + Cross-Encoder Reranker ✨</option>
              <option value="hybrid">RRF Hybrid Search</option>
              <option value="vector">Vector Search (FAISS)</option>
              <option value="bm25">BM25 Keyword Search</option>
            </select>

            <select
              value={topK}
              onChange={(e) => setTopK(e.target.value)}
              style={{
                padding: '0.35rem 0.6rem',
                borderRadius: '6px',
                backgroundColor: 'var(--bg-primary)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-primary)',
                fontSize: '0.8rem',
                cursor: 'pointer'
              }}
            >
              <option value={3}>Top 3 Context</option>
              <option value={5}>Top 5 Context</option>
              <option value={10}>Top 10 Context</option>
            </select>
          </div>
        )}
      </div>

      <div className="card-body">
        {/* Chat History Thread */}
        <div
          style={{
            backgroundColor: 'var(--bg-primary)',
            borderRadius: '10px',
            border: '1px solid var(--border-color)',
            padding: '1.25rem',
            minHeight: '350px',
            maxHeight: '500px',
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column',
            gap: '1rem'
          }}
        >
          {messages.map((msg) => (
            <div
              key={msg.id}
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: msg.sender === 'user' ? 'flex-end' : 'flex-start'
              }}
            >
              {/* Message Header */}
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.25rem', padding: '0 0.25rem' }}>
                {msg.sender === 'user' ? '👤 You' : '🤖 DocuMind Assistant'}
              </div>

              {/* Message Content Bubble */}
              <div
                style={{
                  maxWidth: '85%',
                  padding: '0.9rem 1.15rem',
                  borderRadius: msg.sender === 'user' ? '14px 14px 2px 14px' : '14px 14px 14px 2px',
                  backgroundColor: msg.sender === 'user' ? '#4f46e5' : 'var(--card-bg)',
                  color: 'var(--text-primary)',
                  fontSize: '0.925rem',
                  lineHeight: '1.6',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  border: msg.sender === 'user' ? 'none' : '1px solid var(--border-color)',
                  boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
                }}
              >
                {msg.text}

                {/* Developer Mode Metrics Badge */}
                {isDevMode && msg.retrieval && (
                  <div style={{ marginTop: '0.5rem', fontSize: '0.75rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ backgroundColor: 'rgba(129, 140, 248, 0.2)', color: '#818cf8', padding: '0.15rem 0.4rem', borderRadius: '4px', fontWeight: 600 }}>
                      {msg.retrieval.method.toUpperCase()}
                    </span>
                    <span>• {msg.cited_count} source(s) cited from {msg.unique_retrieved_count || msg.retrieved_count} unique retrieved candidates</span>
                  </div>
                )}
              </div>

              {/* Source Citations Display */}
              {msg.sources && msg.sources.length > 0 && (
                <div style={{ marginTop: '0.35rem', marginLeft: '0.5rem' }}>
                  <button
                    type="button"
                    onClick={() => toggleSources(msg.id)}
                    style={{
                      background: 'none',
                      border: 'none',
                      color: '#34d399',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '0.3rem'
                    }}
                  >
                    <span>📌</span> {expandedSourceMsgId === msg.id ? 'Hide Sources' : `View ${msg.sources.length} Cited Source(s)`}
                  </button>

                  {/* Expandable Sources Drawer */}
                  {expandedSourceMsgId === msg.id && (
                    <div
                      style={{
                        marginTop: '0.5rem',
                        backgroundColor: 'var(--bg-primary)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        padding: '0.75rem 1rem',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '0.5rem',
                        maxWidth: '550px'
                      }}
                    >
                      {msg.sources.map((src, i) => (
                        <div key={src.chunk_id || i} style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '0.25rem', borderBottom: '1px dashed var(--border-subtle)', paddingBottom: '0.5rem' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span>
                              <strong>[Source {src.source_index || i + 1}]</strong> 📄 {src.document_name} (Page {src.page_numbers ? src.page_numbers.join(', ') : '1'})
                            </span>
                            {isDevMode && <span style={{ color: '#818cf8', fontWeight: 600 }}>Score: {src.score}</span>}
                          </div>
                          {src.text && (
                            <div style={{ fontSize: '0.775rem', color: 'var(--text-muted)', backgroundColor: 'var(--card-bg)', padding: '0.4rem 0.6rem', borderRadius: '4px', fontStyle: 'italic' }}>
                              "{src.text.length > 150 ? src.text.substring(0, 150) + '...' : src.text}"
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}

          {/* Typing Loading Indicator */}
          {isLoading && (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.25rem' }}>🤖 DocuMind Assistant</div>
              <div style={{ padding: '0.75rem 1.25rem', borderRadius: '14px 14px 14px 2px', backgroundColor: 'var(--card-bg)', border: '1px solid var(--border-color)', color: 'var(--text-secondary)', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <div className="status-dot" style={{ backgroundColor: '#818cf8', animation: 'pulse 1s infinite' }} />
                Retrieving grounded context & generating answer...
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar Form */}
        <form onSubmit={handleSend} style={{ display: 'flex', gap: '0.75rem', marginTop: '1rem', flexDirection: 'column' }}>
          <div style={{ display: 'flex', gap: '0.75rem' }}>
            <input
              type="text"
              value={inputQuery}
              onChange={(e) => setInputQuery(e.target.value)}
              placeholder="Ask a question about your documents..."
              style={{
                flex: 1,
                padding: '0.85rem 1.15rem',
                borderRadius: '8px',
                backgroundColor: 'var(--bg-primary)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-primary)',
                fontSize: '0.95rem'
              }}
              disabled={isLoading}
            />
            <button
              type="submit"
              className="btn btn-primary"
              disabled={!inputQuery.trim() || isLoading}
              style={{
                padding: '0.85rem 1.5rem',
                opacity: (!inputQuery.trim() || isLoading) ? 0.6 : 1,
                cursor: (!inputQuery.trim() || isLoading) ? 'not-allowed' : 'pointer'
              }}
            >
              Ask 🚀
            </button>
          </div>

          {currentDocument && (
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.825rem', color: 'var(--text-secondary)', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={useDocFilter}
                onChange={(e) => setUseDocFilter(e.target.checked)}
              />
              Restrict question context to uploaded file: <strong>{currentDocument.document_name}</strong>
            </label>
          )}
        </form>
      </div>
    </div>
  );
}

export default ChatInterface;
