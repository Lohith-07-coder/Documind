import React, { useState } from 'react';
import { searchDocuments } from '../services/api';

export function SemanticSearch({ currentDocument }) {
  const [query, setQuery] = useState('');
  const [topK, setTopK] = useState(5);
  const [retrievalMethod, setRetrievalMethod] = useState('hybrid_reranked'); // 'vector' | 'bm25' | 'hybrid' | 'hybrid_reranked'
  const [useDocFilter, setUseDocFilter] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const [searchResults, setSearchResults] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const [showRerankComparison, setShowRerankComparison] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) {
      setErrorMessage('Please enter a search question or query.');
      return;
    }

    setErrorMessage(null);
    setIsSearching(true);

    const docIdFilter = (useDocFilter && currentDocument?.document_id) ? currentDocument.document_id : null;
    const result = await searchDocuments(query.trim(), parseInt(topK, 10), docIdFilter, retrievalMethod);
    setIsSearching(false);

    if (result.success) {
      setSearchResults(result.data);
    } else {
      setErrorMessage(result.error || 'Failed to execute search.');
      setSearchResults(null);
    }
  };

  return (
    <div className="card" style={{ width: '100%', marginTop: '2rem' }}>
      <div className="card-title" style={{ fontSize: '1.25rem' }}>
        <span>🔍</span> Phase 4, 6 & 7: Retrieval & Cross-Encoder Debugging
      </div>
      <div className="card-body">
        <p style={{ marginBottom: '1.25rem' }}>
          Test and compare retrieval strategies across <strong>Dense Vector (FAISS)</strong>, <strong>Sparse Keyword (BM25)</strong>, <strong>RRF Hybrid</strong>, and <strong>Cross-Encoder Re-ranking</strong> (`ms-marco-MiniLM-L-6-v2`).
        </p>

        {/* Search Query Form */}
        <form onSubmit={handleSearch} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. What is the fee amount or system architecture?"
              style={{
                flex: 1,
                minWidth: '280px',
                padding: '0.75rem 1rem',
                borderRadius: '8px',
                backgroundColor: 'var(--bg-primary)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-primary)',
                fontSize: '0.95rem'
              }}
              disabled={isSearching}
            />

            <select
              value={topK}
              onChange={(e) => setTopK(e.target.value)}
              style={{
                padding: '0.75rem 1rem',
                borderRadius: '8px',
                backgroundColor: 'var(--bg-primary)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-primary)',
                fontSize: '0.95rem',
                cursor: 'pointer'
              }}
              disabled={isSearching}
            >
              <option value={3}>Top 3 Chunks</option>
              <option value={5}>Top 5 Chunks</option>
              <option value={10}>Top 10 Chunks</option>
              <option value={20}>Top 20 Chunks</option>
            </select>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={!query.trim() || isSearching}
              style={{
                opacity: (!query.trim() || isSearching) ? 0.6 : 1,
                cursor: (!query.trim() || isSearching) ? 'not-allowed' : 'pointer'
              }}
            >
              {isSearching ? '⏳ Reranking...' : '⚡ Search & Rerank'}
            </button>
          </div>

          {/* Retrieval Method Radio Group */}
          <div style={{ display: 'flex', gap: '1.5rem', alignItems: 'center', flexWrap: 'wrap', backgroundColor: 'var(--bg-primary)', padding: '0.75rem 1rem', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
            <span style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
              Retrieval Pipeline:
            </span>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.875rem', cursor: 'pointer', fontWeight: 600, color: '#818cf8' }}>
              <input
                type="radio"
                name="retrievalMethod"
                value="hybrid_reranked"
                checked={retrievalMethod === 'hybrid_reranked'}
                onChange={(e) => setRetrievalMethod(e.target.value)}
              />
              Hybrid + Cross-Encoder Reranker ✨
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.875rem', cursor: 'pointer' }}>
              <input
                type="radio"
                name="retrievalMethod"
                value="hybrid"
                checked={retrievalMethod === 'hybrid'}
                onChange={(e) => setRetrievalMethod(e.target.value)}
              />
              Hybrid (Vector + BM25 RRF)
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.875rem', cursor: 'pointer' }}>
              <input
                type="radio"
                name="retrievalMethod"
                value="vector"
                checked={retrievalMethod === 'vector'}
                onChange={(e) => setRetrievalMethod(e.target.value)}
              />
              Vector Search (FAISS)
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.875rem', cursor: 'pointer' }}>
              <input
                type="radio"
                name="retrievalMethod"
                value="bm25"
                checked={retrievalMethod === 'bm25'}
                onChange={(e) => setRetrievalMethod(e.target.value)}
              />
              BM25 Keyword Search
            </label>
          </div>

          {currentDocument && (
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.875rem', color: 'var(--text-secondary)', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={useDocFilter}
                onChange={(e) => setUseDocFilter(e.target.checked)}
              />
              Filter search exclusively to current document ({currentDocument.document_name})
            </label>
          )}
        </form>

        {/* Error Alert */}
        {errorMessage && (
          <div
            style={{
              marginTop: '1.25rem',
              padding: '1rem',
              borderRadius: '8px',
              backgroundColor: 'var(--status-disconnected-bg)',
              border: '1px solid var(--status-disconnected-border)',
              color: 'var(--status-disconnected-text)',
              fontSize: '0.9rem'
            }}
          >
            <strong>⚠️ Search Error:</strong> {errorMessage}
          </div>
        )}

        {/* Search Results Display */}
        {searchResults && (
          <div style={{ marginTop: '1.75rem' }}>
            <div style={{ fontWeight: 600, fontSize: '1.1rem', marginBottom: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
              <span>
                Search Results ({searchResults.results ? searchResults.results.length : 0})
              </span>
              <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                {searchResults.retrieval_method.includes('reranked') && (
                  <button
                    type="button"
                    onClick={() => setShowRerankComparison((prev) => !prev)}
                    style={{
                      backgroundColor: 'var(--bg-primary)',
                      border: '1px solid var(--border-color)',
                      color: '#a5b4fc',
                      padding: '0.3rem 0.75rem',
                      borderRadius: '6px',
                      fontSize: '0.8rem',
                      fontWeight: 600,
                      cursor: 'pointer'
                    }}
                  >
                    {showRerankComparison ? 'Hide Rank Details' : '📊 View Reranker Scores & Rank Shift'}
                  </button>
                )}
                <span style={{ fontSize: '0.825rem', color: 'var(--text-secondary)', fontWeight: 400 }}>
                  Query: "{searchResults.query}" | Method: <strong style={{ color: '#a5b4fc', textTransform: 'uppercase' }}>{searchResults.retrieval_method}</strong>
                </span>
              </div>
            </div>

            {searchResults.results && searchResults.results.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {searchResults.results.map((item, idx) => (
                  <div
                    key={item.chunk_id || idx}
                    style={{
                      backgroundColor: 'var(--bg-primary)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                      padding: '1.25rem',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '0.75rem'
                    }}
                  >
                    {/* Result Header Badges */}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <span style={{ backgroundColor: 'var(--border-color)', color: 'var(--text-primary)', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 700 }}>
                          #{item.rank || idx + 1}
                        </span>
                        <span style={{ fontWeight: 600, fontSize: '0.95rem', color: '#a5b4fc' }}>
                          📄 {item.document_name}
                        </span>
                        <span style={{ fontSize: '0.825rem', color: 'var(--text-secondary)' }}>
                          Page(s): {item.page_numbers ? item.page_numbers.join(', ') : '1'}
                        </span>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                        {item.rerank_score !== null && item.rerank_score !== undefined ? (
                          <>
                            <span style={{ backgroundColor: 'rgba(129, 140, 248, 0.15)', color: '#818cf8', border: '1px solid rgba(129, 140, 248, 0.3)', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 600 }}>
                              Cross-Encoder Score: {item.rerank_score}
                            </span>
                            {item.retrieval_score !== null && item.retrieval_score !== undefined && (
                              <span style={{ backgroundColor: 'rgba(52, 211, 153, 0.15)', color: '#34d399', border: '1px solid rgba(52, 211, 153, 0.3)', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 600 }}>
                                RRF Score: {item.retrieval_score}
                              </span>
                            )}
                          </>
                        ) : (
                          <span style={{ backgroundColor: 'rgba(52, 211, 153, 0.15)', color: '#34d399', border: '1px solid rgba(52, 211, 153, 0.3)', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 600 }}>
                            Score: {item.score}
                          </span>
                        )}
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          {item.chunk_id}
                        </span>
                      </div>
                    </div>

                    {/* Chunk Text Preview */}
                    <div
                      style={{
                        backgroundColor: 'var(--card-bg)',
                        padding: '1rem',
                        borderRadius: '6px',
                        fontSize: '0.9rem',
                        lineHeight: '1.6',
                        color: 'var(--text-primary)',
                        whiteSpace: 'pre-wrap',
                        wordBreak: 'break-word',
                        borderLeft: '3px solid #8b5cf6'
                      }}
                    >
                      {item.text}
                    </div>

                    {/* Reranker Debugging Drawer */}
                    {showRerankComparison && item.rerank_score !== null && item.rerank_score !== undefined && (
                      <div style={{ marginTop: '0.25rem', backgroundColor: 'var(--card-bg)', padding: '0.6rem 0.85rem', borderRadius: '6px', fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span>
                          <strong>Cross-Encoder Joint Attention:</strong> Evaluated (Query + Chunk Text) pair batch inference.
                        </span>
                        <span>
                          First-stage RRF Score: <strong>{item.retrieval_score}</strong> $\rightarrow$ Final Reranker Score: <strong>{item.rerank_score}</strong>
                        </span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ padding: '1.5rem', textAlign: 'center', backgroundColor: 'var(--bg-primary)', borderRadius: '8px', border: '1px dashed var(--border-color)', color: 'var(--text-muted)' }}>
                No matching chunks found using {searchResults.retrieval_method.toUpperCase()} search for query "{searchResults.query}".
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default SemanticSearch;
