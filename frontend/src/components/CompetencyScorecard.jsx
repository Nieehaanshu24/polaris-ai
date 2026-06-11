import React from 'react';

import { IconBrain } from './Icons';

export function CompetencyScorecard({ technical, behavioral }) {
  if (!technical?.length && !behavioral?.length) {
    return (
      <div className="empty-state-premium">
        <IconBrain size={24} style={{ color: 'var(--text-3)', marginBottom: '0.5rem' }} />
        <h4 style={{ color: 'var(--text-1)', fontSize: '0.9rem', marginBottom: '0.2rem' }}>Insufficient Data</h4>
        <p style={{ color: 'var(--text-3)', fontSize: '0.8rem', textAlign: 'center', maxWidth: '300px' }}>
          The resume did not contain enough specific technical or behavioral evidence to generate a reliable competency scorecard.
        </p>
      </div>
    );
  }

  const getConfidenceColor = (conf) => {
    const c = (conf || '').toLowerCase();
    if (c === 'high' || c === 'strong') return 'var(--green)';
    if (c === 'medium' || c === 'moderate') return 'var(--yellow)';
    return 'var(--red)';
  };

  const getWidth = (conf) => {
    const c = (conf || '').toLowerCase();
    if (c === 'high' || c === 'strong') return '95%';
    if (c === 'medium' || c === 'moderate') return '60%';
    return '30%';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {technical?.length > 0 && (
        <div>
          <h4 style={{ fontSize: '0.75rem', color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.75rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem' }}>
            Technical Competencies
          </h4>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {technical.map((item, i) => (
              <div key={i} style={{ background: 'var(--bg-2)', padding: '0.85rem', borderRadius: '6px', border: '1px solid var(--border-subtle)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                  <div style={{ fontWeight: 600, color: 'var(--text-1)', fontSize: '0.9rem' }}>{item.skill}</div>
                  <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', fontSize: '0.7rem' }}>
                    <span style={{ color: getConfidenceColor(item.confidence), fontWeight: 500 }}>
                      {item.confidence} Confidence
                    </span>
                    <span style={{ background: 'var(--bg-3)', padding: '2px 6px', borderRadius: '4px', color: 'var(--text-2)' }}>
                      {item.importance}
                    </span>
                  </div>
                </div>
                
                <div style={{ width: '100%', height: '4px', background: 'var(--bg-1)', borderRadius: '2px', marginBottom: '0.75rem', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: getWidth(item.confidence), background: getConfidenceColor(item.confidence), borderRadius: '2px' }} />
                </div>
                
                <div style={{ fontSize: '0.8rem', color: 'var(--text-2)', fontStyle: 'italic', paddingLeft: '0.5rem', borderLeft: '2px solid var(--border-strong)' }}>
                  "{item.evidence}"
                </div>

                {item.missing_skills?.length > 0 && (
                  <div style={{ marginTop: '0.6rem', fontSize: '0.75rem', color: 'var(--text-3)' }}>
                    <span style={{ color: 'var(--yellow)', fontWeight: 500 }}>Gaps:</span> {Array.isArray(item.missing_skills) ? item.missing_skills.join(', ') : item.missing_skills}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {behavioral?.length > 0 && (
        <div>
          <h4 style={{ fontSize: '0.75rem', color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.75rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem' }}>
            Behavioral Signals
          </h4>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {behavioral.map((item, i) => (
              <div key={i} style={{ display: 'flex', gap: '1rem', background: 'var(--bg-2)', padding: '0.85rem', borderRadius: '6px', border: '1px solid var(--border-subtle)' }}>
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600, color: 'var(--text-1)', fontSize: '0.85rem', marginBottom: '0.25rem' }}>
                    {item.category}
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-2)' }}>
                    {item.evidence}
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'flex-start' }}>
                  <span style={{ fontSize: '0.7rem', padding: '3px 8px', borderRadius: '12px', background: 'var(--bg-1)', color: getConfidenceColor(item.signal_strength), border: `1px solid ${getConfidenceColor(item.signal_strength)}33`, fontWeight: 500 }}>
                    {item.signal_strength} Signal
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
