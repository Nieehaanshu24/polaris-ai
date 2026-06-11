import React, { useState, useEffect } from 'react';
import { IconCheck } from './Icons';
import api from '../api';

export function TemplatePicker({ selectedTemplate, onSelect }) {
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/api/templates')
      .then(res => {
        setTemplates(res.data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to fetch templates:", err);
        setLoading(false);
      });
  }, []);

  if (loading) return <div className="template-picker-loading">Loading role templates…</div>;
  if (!templates.length) return <div className="template-picker-loading">No templates available.</div>;

  const grouped = templates.reduce((acc, t) => {
    if (!acc[t.category]) acc[t.category] = [];
    acc[t.category].push(t);
    return acc;
  }, {});

  return (
    <div className="template-picker" style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '0.5rem' }}>
      {Object.entries(grouped).map(([category, items]) => (
        <div key={category} className="template-group">
          <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--text-3)', marginBottom: '0.5rem', fontWeight: 600 }}>
            {category}
          </div>
          <div className="template-picker-grid">
            {items.map(t => {
              const isActive = selectedTemplate === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  className={`template-card ${isActive ? 'active' : ''}`}
                  onClick={() => onSelect(t.id)}
                >
                  <span style={{ fontSize: '1.2rem' }}>{t.icon}</span>
                  <span className="template-card-label">{t.label}</span>
                  {isActive && <IconCheck size={14} style={{ color: '#60a5fa', flexShrink: 0 }} />}
                </button>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
