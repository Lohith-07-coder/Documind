import React from 'react';
import StatusBadge from './StatusBadge';

export function Header({ status }) {
  return (
    <header className="app-header">
      <div className="header-content">
        <div>
          <h1 className="brand-title">DocuMind</h1>
          <p className="brand-subtitle">AI Knowledge Assistant</p>
        </div>
        <StatusBadge status={status} />
      </div>
    </header>
  );
}

export default Header;
