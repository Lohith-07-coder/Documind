import React, { useState, useEffect, useCallback } from 'react';
import Header from './components/Header';
import DocumentUpload from './components/DocumentUpload';
import SemanticSearch from './components/SemanticSearch';
import ChatInterface from './components/ChatInterface';
import { checkHealth } from './services/api';

export function App() {
  const [status, setStatus] = useState('checking'); // 'checking' | 'connected' | 'disconnected'
  const [healthData, setHealthData] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const [lastUploadedDoc, setLastUploadedDoc] = useState(null);
  const [isDevMode, setIsDevMode] = useState(false);

  const verifyBackend = useCallback(async () => {
    setStatus('checking');
    setErrorMessage(null);

    const result = await checkHealth();
    if (result.connected) {
      setStatus('connected');
      setHealthData(result.data);
    } else {
      setStatus('disconnected');
      setHealthData(null);
      setErrorMessage(result.error || 'Unable to communicate with FastAPI backend');
    }
  }, []);

  useEffect(() => {
    verifyBackend();
  }, [verifyBackend]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
      <Header status={status} isDevMode={isDevMode} setIsDevMode={setIsDevMode} />

      <main className="container" style={{ flex: 1 }}>
        <section style={{ textAlign: 'center', margin: '2.5rem 0 1.5rem 0' }}>
          <h2 style={{ fontSize: '2.25rem', fontWeight: 700, marginBottom: '0.75rem' }}>
            DocuMind AI Knowledge Assistant
          </h2>
          <p style={{ color: 'var(--text-secondary)', maxWidth: '750px', margin: '0 auto', fontSize: '1.05rem' }}>
            Upload PDF documents, extract structured text, run hybrid vector/keyword retrieval, and ask natural language questions with grounded LLM answers and source citations.
          </p>
        </section>

        <div className="dashboard-grid">
          {/* Health Status Card */}
          <div className="card">
            <div className="card-title">
              <span style={{ fontSize: '1.2rem' }}>⚡</span> System Health & Connection
            </div>
            <div className="card-body">
              <p style={{ marginBottom: '1rem' }}>
                Verifies REST communication between Vite client (port 5173) and FastAPI server (port 8000).
              </p>

              {status === 'connected' && healthData && (
                <div className="meta-box">
                  <div className="meta-row">
                    <span className="meta-key">Status:</span>
                    <span className="meta-val" style={{ color: '#34d399' }}>{healthData.status}</span>
                  </div>
                  <div className="meta-row">
                    <span className="meta-key">Service:</span>
                    <span className="meta-val">{healthData.service}</span>
                  </div>
                  <div className="meta-row">
                    <span className="meta-key">Version:</span>
                    <span className="meta-val">{healthData.version}</span>
                  </div>
                  <div className="meta-row">
                    <span className="meta-key">Endpoint:</span>
                    <span className="meta-val">GET /api/health</span>
                  </div>
                </div>
              )}

              {status === 'disconnected' && (
                <div className="meta-box" style={{ borderColor: 'var(--status-disconnected-border)' }}>
                  <div className="meta-row">
                    <span className="meta-key">Error:</span>
                    <span className="meta-val" style={{ color: '#f87171' }}>{errorMessage}</span>
                  </div>
                  <div className="meta-row" style={{ marginTop: '0.5rem' }}>
                    <span className="meta-key">Target URL:</span>
                    <span className="meta-val">http://localhost:8000/api/health</span>
                  </div>
                </div>
              )}

              <div style={{ marginTop: '1.25rem', display: 'flex', gap: '0.75rem' }}>
                <button onClick={verifyBackend} className="btn btn-primary">
                  <span>🔄</span> Re-check Connection
                </button>
                <a
                  href="http://localhost:8000/docs"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-outline"
                  style={{ textDecoration: 'none' }}
                >
                  Open Swagger Docs ↗
                </a>
              </div>
            </div>
          </div>

          {/* Architecture Roadmap Card */}
          <div className="card">
            <div className="card-title">
              <span style={{ fontSize: '1.2rem' }}>🛠️</span> RAG Pipeline Architecture
            </div>
            <div className="card-body">
              <p style={{ marginBottom: '0.75rem' }}>
                Production Pipeline Complete (Phases 1 - 10):
              </p>
              <ul style={{ paddingLeft: '1.2rem', color: 'var(--text-secondary)', fontSize: '0.875rem', lineHeight: '1.7' }}>
                <li><strong>Ingestion & Chunking:</strong> PyMuPDF Page Text Extraction & Token-Aware Chunker</li>
                <li><strong>Hybrid Retrieval:</strong> FAISS Dense Vector + BM25 Lexical Keyword Search + RRF</li>
                <li><strong>Reranker & Generation:</strong> Cross-Encoder Reranker & Grounded LLM Provider</li>
                <li><strong>Security & Hardening:</strong> Untrusted Data Prompt Defense & Request ID Tracing</li>
              </ul>
            </div>
          </div>
        </div>

        {/* PDF Ingestion UI Component */}
        <DocumentUpload onDocumentIndexed={(doc) => setLastUploadedDoc(doc)} />

        {/* Interactive RAG Chat Interface Component */}
        <ChatInterface currentDocument={lastUploadedDoc} isDevMode={isDevMode} />

        {/* Developer Mode Debugging Component */}
        {isDevMode && <SemanticSearch currentDocument={lastUploadedDoc} />}
      </main>

      <footer className="app-footer">
        DocuMind AI Knowledge Assistant — Production Architecture Active
      </footer>
    </div>
  );
}

export default App;
