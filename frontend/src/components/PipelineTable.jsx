import React, { memo, useState } from 'react';
import { IconUser } from './Icons';

function getInitials(name) {
  if (!name || name === 'N/A') return '?';
  const parts = name.split(' ');
  if (parts.length === 1) return parts[0].charAt(0).toUpperCase();
  return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
}

function getBadgeClass(rec) {
  const l = (rec || '').toLowerCase();
  if (l.includes('strong')) return 'strong';
  if (l === 'hire' || l === 'yes') return 'yes';
  if (l.includes('maybe')) return 'maybe';
  return 'no';
}

function scoreColor(s) {
  if (s >= 75) return '#10b981'; // var(--green)
  if (s >= 50) return '#f59e0b'; // var(--yellow)
  return '#ef4444'; // var(--red)
}

export const PipelineTable = memo(function PipelineTable({ results, isBlindMode, onRemove, onCopilotOpen, onViewDetails }) {
  const [activeMenu, setActiveMenu] = useState(null);

  return (
    <div className="pipeline-wrapper">
      <table className="pipeline-table">
        <thead>
          <tr>
            <th>Candidate</th>
            <th>Recommendation</th>
            <th>Fit Score</th>
            <th>Authenticity</th>
            <th>Experience</th>
            <th>Top Skills</th>
            <th>Risk Level</th>
            <th className="pt-actions-header">Actions</th>
          </tr>
        </thead>
        <tbody>
          {results.map((r, i) => {
            const rowId = r._id ? `${r._id}-${i}` : `row-${i}`;
            
            if (r.error) {
              return (
                <tr key={rowId} className="pt-row-error pt-row">
                  <td>
                    <div className="pt-candidate">
                      <div className="pt-avatar pt-avatar-error">!</div>
                      <div className="pt-info">
                        <div className="pt-name">{isBlindMode ? `Candidate #${rowId.toString().slice(-4)}` : (r.filename || 'Error Processing')}</div>
                        <div className="pt-role-sub" style={{ color: 'var(--red)' }}>Screening Failed</div>
                      </div>
                    </div>
                  </td>
                  <td>
                    <span className="badge no">Error</span>
                  </td>
                  <td>
                    <div className="pt-score-ring error-ring">—</div>
                  </td>
                  <td>N/A</td>
                  <td>N/A</td>
                  <td>
                    <span className="error-text-small">{r.message || 'API error or parser failure'}</span>
                  </td>
                  <td>
                    <span className="pill red">High Risk</span>
                  </td>
                  <td className="pt-actions">
                    <button className="btn-ghost danger" onClick={() => onRemove(r._id)}>Remove</button>
                  </td>
                </tr>
              );
            }

            const score = r.overall_score || 0;
            const auth = r.authenticity_score || 0;
            const numRedFlags = (r.red_flags || []).length;
            const skills = (r.key_strengths || []).slice(0, 3);
            const exp = r.years_experience !== undefined ? `${r.years_experience} yrs` : 'N/A';

            return (
              <tr key={rowId} className="pt-row animate-fade-in">
                <td>
                  <div className="pt-candidate" onClick={() => onViewDetails(r)} style={{ cursor: 'pointer' }}>
                    <div className="pt-avatar">
                      {isBlindMode ? <IconUser size={14} /> : getInitials(r.candidate_name)}
                    </div>
                    <div className="pt-info">
                      <div className="pt-name">{isBlindMode ? `Candidate #${rowId.toString().slice(-4)}` : r.candidate_name}</div>
                      <div className="pt-role-sub">{r.current_role || '—'}</div>
                    </div>
                  </div>
                </td>
                <td>
                  <span className={`badge ${getBadgeClass(r.shortlist_recommendation)}`}>
                    {r.shortlist_recommendation || '—'}
                  </span>
                </td>
                <td>
                  <div className="pt-score">
                    <div className="pt-score-ring" style={{ borderColor: scoreColor(score), color: scoreColor(score), fontWeight: 600 }}>
                      {score}
                    </div>
                  </div>
                </td>
                <td>
                  <div className="pt-auth">
                    <div className="pt-auth-track">
                      <div className="pt-auth-fill" style={{ width: `${auth}%`, background: auth >= 70 ? 'var(--green)' : auth >= 40 ? 'var(--yellow)' : 'var(--red)' }} />
                    </div>
                    <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.72rem' }}>{auth}%</span>
                  </div>
                </td>
                <td className="pt-exp">{exp}</td>
                <td>
                  <div className="pt-skills-tags">
                    {skills.map((s, idx) => (
                      <span key={idx} className="pt-skill-tag">{s}</span>
                    ))}
                    {skills.length === 0 && <span style={{ color: 'var(--text-muted)' }}>—</span>}
                  </div>
                </td>
                <td>
                  {numRedFlags === 0 ? (
                    <span className="pill green">Low Risk</span>
                  ) : numRedFlags < 3 ? (
                    <span className="pill yellow">Med Risk</span>
                  ) : (
                    <span className="pill red">High Risk</span>
                  )}
                </td>
                <td className="pt-actions">
                  <div className="pt-action-buttons">
                    <button className="btn-table-action" onClick={() => onViewDetails(r)}>View</button>
                    <button className="btn-table-action primary" onClick={() => onCopilotOpen(r)}>Copilot</button>
                    <button className="btn-table-action danger" onClick={() => onRemove(r._id)}>✕</button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
});
