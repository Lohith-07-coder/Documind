import React, { useState } from 'react';
import { uploadDocument } from '../services/api';

export function DocumentUpload({ onDocumentIndexed }) {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadState, setUploadState] = useState('idle'); // 'idle' | 'uploading' | 'processing' | 'success' | 'error'
  const [uploadResult, setUploadResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const [activeTab, setActiveTab] = useState('preview'); // 'preview' | 'json'

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (!file.name.toLowerCase().endsWith('.pdf')) {
        setErrorMessage('Please select a valid .pdf file.');
        setSelectedFile(null);
        return;
      }
      setSelectedFile(file);
      setErrorMessage(null);
      setUploadState('idle');
      setUploadResult(null);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setErrorMessage('Please select a PDF file first.');
      return;
    }

    setErrorMessage(null);
    setUploadState('uploading');

    const uploadTimer = setTimeout(() => {
      setUploadState('processing');
    }, 400);

    const result = await uploadDocument(selectedFile);
    clearTimeout(uploadTimer);

    if (result.success) {
      setUploadState('success');
      setUploadResult(result.data);
      if (onDocumentIndexed) {
        onDocumentIndexed(result.data);
      }
    } else {
      setUploadState('error');
      setErrorMessage(result.error || 'Failed to upload document.');
    }
  };


  const handleReset = () => {
    setSelectedFile(null);
    setUploadState('idle');
    setUploadResult(null);
    setErrorMessage(null);
  };

  return (
    <div className="card" style={{ width: '100%', marginTop: '2rem' }}>
      <div className="card-title" style={{ fontSize: '1.25rem' }}>
        <span>📄</span> Phase 2: PDF Document Ingestion & Text Extraction
      </div>
      <div className="card-body">
        <p style={{ marginBottom: '1.25rem' }}>
          Select a PDF file to upload to the FastAPI backend. PyMuPDF (`fitz`) will process the document page-by-page and extract text content while preserving page metadata.
        </p>

        {/* Upload Box */}
        <form onSubmit={handleUpload} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div
            style={{
              border: '2px dashed var(--border-color)',
              borderRadius: '10px',
              padding: '2rem 1.5rem',
              textAlign: 'center',
              backgroundColor: 'var(--bg-primary)',
              transition: 'border-color 0.2s ease',
              cursor: 'pointer'
            }}
          >
            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleFileChange}
              id="pdf-file-input"
              style={{ display: 'none' }}
              disabled={uploadState === 'uploading' || uploadState === 'processing'}
            />
            <label htmlFor="pdf-file-input" style={{ cursor: 'pointer', display: 'block' }}>
              <div style={{ fontSize: '2.5rem', marginBottom: '0.5rem' }}>📁</div>
              <div style={{ fontWeight: 600, fontSize: '1rem', color: 'var(--text-primary)' }}>
                {selectedFile ? selectedFile.name : 'Choose a PDF file'}
              </div>
              <div style={{ fontSize: '0.825rem', color: 'var(--text-secondary)', marginTop: '0.25rem' }}>
                {selectedFile
                  ? `${(selectedFile.size / (1024 * 1024)).toFixed(2)} MB`
                  : 'Click or drag & drop a PDF document (max 20MB)'}
              </div>
            </label>
          </div>

          {/* Action Buttons */}
          <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={!selectedFile || uploadState === 'uploading' || uploadState === 'processing'}
              style={{
                opacity: (!selectedFile || uploadState === 'uploading' || uploadState === 'processing') ? 0.6 : 1,
                cursor: (!selectedFile || uploadState === 'uploading' || uploadState === 'processing') ? 'not-allowed' : 'pointer'
              }}
            >
              {uploadState === 'uploading' && '⏳ Uploading...'}
              {uploadState === 'processing' && '🔍 Extracting text...'}
              {(uploadState === 'idle' || uploadState === 'success' || uploadState === 'error') && '🚀 Upload & Extract'}
            </button>

            {(selectedFile || uploadResult || errorMessage) && (
              <button type="button" onClick={handleReset} className="btn btn-outline">
                Clear
              </button>
            )}
          </div>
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
            <strong>⚠️ Error:</strong> {errorMessage}
          </div>
        )}

        {/* Processing Indicator */}
        {(uploadState === 'uploading' || uploadState === 'processing') && (
          <div
            style={{
              marginTop: '1.25rem',
              padding: '1rem',
              borderRadius: '8px',
              backgroundColor: 'var(--status-checking-bg)',
              border: '1px solid var(--status-checking-border)',
              color: 'var(--status-checking-text)',
              fontSize: '0.9rem',
              display: 'flex',
              alignItems: 'center',
              gap: '0.75rem'
            }}
          >
            <div className="status-dot" style={{ backgroundColor: '#f59e0b', animation: 'pulse 1s infinite' }} />
            <span>
              {uploadState === 'uploading' ? 'Uploading document stream to FastAPI endpoint...' : 'PyMuPDF is reading page buffers & extracting text...'}
            </span>
          </div>
        )}

        {/* Success & Extraction Preview */}
        {uploadState === 'success' && uploadResult && (
          <div style={{ marginTop: '1.5rem' }}>
            {/* Status Summary Banner */}
            <div
              style={{
                padding: '1rem',
                borderRadius: '8px',
                backgroundColor: uploadResult.status === 'no_text_found' ? 'var(--status-checking-bg)' : 'var(--status-connected-bg)',
                border: `1px solid ${uploadResult.status === 'no_text_found' ? 'var(--status-checking-border)' : 'var(--status-connected-border)'}`,
                color: uploadResult.status === 'no_text_found' ? 'var(--status-checking-text)' : 'var(--status-connected-text)',
                marginBottom: '1.25rem',
                fontSize: '0.925rem'
              }}
            >
              <div style={{ fontWeight: 600, fontSize: '1rem', marginBottom: '0.25rem' }}>
                {uploadResult.status === 'no_text_found' ? '⚠️ Scanned / Image PDF Detected' : '✅ Document Uploaded & Processed Successfully'}
              </div>
              <div>{uploadResult.message || 'Page-by-page text extraction completed.'}</div>
            </div>

            {/* Metadata Summary */}
            <div className="meta-box" style={{ marginBottom: '1.5rem' }}>
              <div className="meta-row">
                <span className="meta-key">Document Name:</span>
                <span className="meta-val">{uploadResult.document_name}</span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Document ID:</span>
                <span className="meta-val">{uploadResult.document_id}</span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Total Pages:</span>
                <span className="meta-val">{uploadResult.page_count}</span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Extracted Pages:</span>
                <span className="meta-val">{uploadResult.extracted_pages}</span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Chunks Created:</span>
                <span className="meta-val">{uploadResult.chunks_created || 0}</span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Vectors Indexed:</span>
                <span className="meta-val">{uploadResult.embeddings_created || 0}</span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Status:</span>
                <span className="meta-val" style={{ color: uploadResult.status === 'indexed' || uploadResult.status === 'processed' ? '#34d399' : '#fbbf24' }}>
                  {uploadResult.status}
                </span>
              </div>

            </div>

            {/* View Mode Tabs */}
            <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
              <button
                type="button"
                className={`btn ${activeTab === 'preview' ? 'btn-primary' : 'btn-outline'}`}
                onClick={() => setActiveTab('preview')}
                style={{ padding: '0.4rem 0.9rem', fontSize: '0.825rem' }}
              >
                📖 Page Text Preview ({uploadResult.pages.length})
              </button>
              <button
                type="button"
                className={`btn ${activeTab === 'json' ? 'btn-primary' : 'btn-outline'}`}
                onClick={() => setActiveTab('json')}
                style={{ padding: '0.4rem 0.9rem', fontSize: '0.825rem' }}
              >
                {'{ }'} Raw Response JSON
              </button>
            </div>

            {/* Tab 1: Page Text Preview */}
            {activeTab === 'preview' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxHeight: '500px', overflowY: 'auto', paddingRight: '0.25rem' }}>
                {uploadResult.pages && uploadResult.pages.length > 0 ? (
                  uploadResult.pages.map((page) => (
                    <div
                      key={page.page_number}
                      style={{
                        backgroundColor: 'var(--bg-primary)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                        padding: '1rem'
                      }}
                    >
                      <div
                        style={{
                          fontWeight: 600,
                          fontSize: '0.875rem',
                          color: '#a5b4fc',
                          marginBottom: '0.5rem',
                          display: 'flex',
                          justifyContent: 'space-between',
                          borderBottom: '1px dashed var(--border-subtle)',

                          paddingBottom: '0.35rem'
                        }}
                      >
                        <span>Page {page.page_number}</span>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          {page.text ? `${page.text.length} characters` : '0 characters'}
                        </span>
                      </div>
                      <pre
                        style={{
                          whiteSpace: 'pre-wrap',
                          wordBreak: 'break-word',
                          fontFamily: 'inherit',
                          fontSize: '0.875rem',
                          color: page.text?.trim() ? 'var(--text-primary)' : 'var(--text-muted)',
                          fontStyle: page.text?.trim() ? 'normal' : 'italic',
                          margin: 0
                        }}
                      >
                        {page.text?.trim() ? page.text : '[ No extractable text on this page ]'}
                      </pre>
                    </div>
                  ))
                ) : (
                  <div style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>No pages found in response.</div>
                )}
              </div>
            )}

            {/* Tab 2: Raw JSON View */}
            {activeTab === 'json' && (
              <pre
                style={{
                  backgroundColor: 'var(--bg-primary)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '8px',
                  padding: '1rem',
                  fontSize: '0.8rem',
                  color: '#a5b4fc',
                  maxHeight: '400px',
                  overflowY: 'auto'
                }}
              >
                {JSON.stringify(uploadResult, null, 2)}
              </pre>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default DocumentUpload;
