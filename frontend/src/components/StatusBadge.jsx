import React from 'react';

/**
 * StatusBadge Component
 * @param {{ status: 'checking' | 'connected' | 'disconnected' }} props
 */
export function StatusBadge({ status }) {
  let label = 'Backend Status: Checking...';
  let className = 'checking';

  if (status === 'connected') {
    label = 'Backend Status: ● Connected';
    className = 'connected';
  } else if (status === 'disconnected') {
    label = 'Backend Status: ● Disconnected';
    className = 'disconnected';
  }

  return (
    <div className={`status-badge ${className}`}>
      <span className="status-dot"></span>
      <span>{label}</span>
    </div>
  );
}

export default StatusBadge;
