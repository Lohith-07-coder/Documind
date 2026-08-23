import React from 'react';
import StatusBadge from './StatusBadge';

export function Header({ status, isDevMode, setIsDevMode }) {
  return (
    <header className="app-header">
      <div className="header-content">
        <div>
          <h1 className="brand-title">DocuMind</h1>
          <p className="brand-subtitle">AI Knowledge Assistant</p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          {/* Developer / Debug Mode Toggle Switch */}
          <button
            type="button"
            onClick={() => setIsDevMode(!isDevMode)}
            style={{
              padding: '0.4rem 0.8rem',
              borderRadius: '20px',
              backgroundColor: isDevMode ? '#4f46e5' : 'var(--bg-primary)',
              border: `1px solid ${isDevMode ? '#818cf8' : 'var(--border-color)'}`,
              color: isDevMode ? '#ffffff' : 'var(--text-secondary)',
              fontSize: '0.8rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.4rem',
              transition: 'all 0.2s ease'
            }}
            title="Toggle Developer/Debug Mode to inspect candidate scores and latency"
          >
            <span>🛠️</span> Dev Mode: <strong>{isDevMode ? 'ON' : 'OFF'}</strong>
          </button>

          <StatusBadge status={status} />
        </div>
      </div>
    </header>
  );
}

export default Header;
