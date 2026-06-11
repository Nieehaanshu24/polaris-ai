import React from 'react';
import { IconX } from './Icons';

function getBadgeClass(rec) {
  const l = (rec || '').toLowerCase();
  if (l.includes('strong')) return 'strong';
  if (l === 'hire' || l === 'yes') return 'yes';
  if (l.includes('maybe')) return 'maybe';
  return 'no';
}

function scoreColor(s) {
  if (s >= 75) return 'var(--green)';
  if (s >= 50) return 'var(--yellow)';
  return 'var(--red)';
}

export function CompareView({ results, isBlindMode, onRemove }) {
  if (!results || results.length === 0) return null;

  // 1. Programmatic Winner Calculations
  const maxScore = Math.max(...results.map(r => r.overall_score || 0));
  const maxAuth = Math.max(...results.map(r => r.authenticity_score || 0));
  const maxExp = Math.max(...results.map(r => r.years_experience || 0));

  const isScoreWinner = (r) => (r.overall_score || 0) === maxScore && maxScore > 0;
  const isAuthWinner = (r) => (r.authenticity_score || 0) === maxAuth && maxAuth > 0;
  const isExpWinner = (r) => (r.years_experience || 0) === maxExp && maxExp > 0;

  // Pick the absolute best fit candidate to feature in the recommendation banner
  const bestFitCandidate = results.reduce((prev, current) => ((prev.overall_score || 0) > (current.overall_score || 0)) ? prev : current, results[0]);
  const showBanner = bestFitCandidate && bestFitCandidate.overall_score >= 70;

  return (
    <div className="compare-view-container" style={{ padding: '0.5rem 0' }}>
      {/* Hiring Recommendation Banner */}
      {showBanner && (
        <div className="compare-rec-banner" style={{
          display: 'flex', alignItems: 'center', gap: '1.25rem',
          background: 'linear-gradient(135deg, rgba(212, 178, 111, 0.04) 0%, rgba(212, 178, 111, 0.08) 100%)',
          border: '1px solid var(--blue-border)',
          padding: '1.25rem 1.75rem', borderRadius: '16px', marginBottom: '2rem',
          boxShadow: '0 8px 30px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.05)'
        }}>
          <div style={{
            width: '42px', height: '42px', borderRadius: '50%',
            background: 'var(--blue-subtle)', color: 'var(--blue)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: '1.25rem', fontWeight: 'bold', flexShrink: 0
          }}>
            ★
          </div>
          <div>
            <div style={{ color: 'white', fontWeight: 700, fontSize: '0.98rem', letterSpacing: '-0.01em' }}>
              Polaris Intelligent Priority Highlight
            </div>
            <div style={{ color: 'var(--text-2)', fontSize: '0.85rem', marginTop: '0.25rem', lineHeight: 1.45 }}>
              Recruiters should prioritize interviewing <strong>{isBlindMode ? 'Redacted Candidate' : bestFitCandidate.candidate_name}</strong> first. They lead this evaluation batch with a Fit Score of <strong>{bestFitCandidate.overall_score}/100</strong> and showcase the highest rubric alignment.
            </div>
          </div>
        </div>
      )}

      {/* Comparison Grid Board */}
      <div className="compare-view-wrapper" style={{ border: '1px solid var(--border-subtle)', borderRadius: '16px', overflow: 'hidden', background: 'var(--bg-1)' }}>
        <table className="compare-table" style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr>
              <th style={{ width: '220px', padding: '1.75rem 1.5rem', verticalAlign: 'middle', background: 'rgba(255,255,255,0.02)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)' }}>
                <span style={{ fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '1px', color: 'var(--text-3)', fontWeight: 700 }}>Comparison Criteria</span>
              </th>
              {results.map(r => (
                <th key={r._id} style={{ padding: '1.75rem 1.5rem', background: 'rgba(255,255,255,0.02)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', position: 'relative' }}>
                  <div className="compare-header-card" style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                    <button className="btn-ghost" style={{ position: 'absolute', top: -10, right: -10, padding: '6px', borderRadius: '50%' }} onClick={() => onRemove(r._id)} aria-label="Remove Candidate">
                      <IconX size={13} />
                    </button>
                    <div className="pt-avatar" style={{ marginBottom: '0.75rem', width: '40px', height: '40px', fontSize: '1rem' }}>
                      {isBlindMode ? '?' : (r.candidate_name ? r.candidate_name.charAt(0).toUpperCase() : '?')}
                    </div>
                    <div className="pt-name" style={{ fontSize: '1rem', fontWeight: 700, color: 'white' }}>{isBlindMode ? '██████' : r.candidate_name}</div>
                    <div className="pt-role" style={{ fontSize: '0.8rem', color: 'var(--text-3)', marginTop: '0.2rem' }}>{r.current_role || '—'}</div>
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {/* Category Winner Summary Highlights */}
            <tr>
              <td className="compare-label" style={{ padding: '1rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Platform Victory Summary
              </td>
              {results.map(r => {
                const wins = [];
                if (isScoreWinner(r)) wins.push('★ Best Fit');
                if (isAuthWinner(r)) wins.push('★ Most Credible');
                if (isExpWinner(r)) wins.push('★ Most Experienced');
                return (
                  <td key={r._id} style={{ padding: '1rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', verticalAlign: 'middle' }}>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
                      {wins.map((w, idx) => (
                        <span key={idx} style={{
                          fontSize: '0.72rem', fontWeight: 700, padding: '3px 8px', borderRadius: '4px',
                          background: w.includes('Fit') ? 'var(--green-subtle)' : w.includes('Credible') ? 'var(--blue-subtle)' : 'rgba(59, 130, 246, 0.08)',
                          color: w.includes('Fit') ? 'var(--green)' : w.includes('Credible') ? 'var(--blue)' : '#60a5fa',
                          border: w.includes('Fit') ? '1px solid var(--green-border)' : w.includes('Credible') ? '1px solid var(--blue-border)' : '1px solid rgba(59, 130, 246, 0.2)'
                        }}>
                          {w}
                        </span>
                      ))}
                      {wins.length === 0 && <span style={{ color: 'var(--text-3)', fontSize: '0.78rem', fontStyle: 'italic' }}>Competitor</span>}
                    </div>
                  </td>
                );
              })}
            </tr>

            {/* SECTION: TECHNICAL ALIGNMENT */}
            <tr style={{ background: 'rgba(0,0,0,0.15)' }}>
              <td colSpan={results.length + 1} style={{ padding: '0.5rem 1.5rem', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.7rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px', color: 'var(--text-3)' }}>
                Technical Alignment
              </td>
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.25rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Fit Score
              </td>
              {results.map(r => {
                const s = r.overall_score || 0;
                const isWinner = isScoreWinner(r);
                return (
                  <td key={r._id} style={{
                    padding: '1.25rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)',
                    background: isWinner ? 'rgba(16, 185, 129, 0.01)' : 'transparent',
                    borderLeft: isWinner ? '3px solid #10b981' : 'none'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                      <div className="pt-score-ring" style={{ borderColor: scoreColor(s), width: 44, height: 44, fontSize: '1rem', borderWidth: '3px' }}>
                        {s}
                      </div>
                      {isWinner && <span style={{ fontSize: '0.7rem', color: '#34d399', fontWeight: 700, textTransform: 'uppercase' }}>🏆 Best Match</span>}
                    </div>
                  </td>
                );
              })}
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.25rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Technical Strengths
              </td>
              {results.map(r => (
                <td key={r._id} style={{ padding: '1.25rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)' }}>
                  <ul className="insight-list" style={{ padding: 0, margin: 0 }}>
                    {(r.key_strengths || []).slice(0, 4).map((s, i) => (
                      <li key={i} style={{ fontSize: '0.82rem', color: '#cbd5e1', marginBottom: '0.5rem', display: 'flex', gap: '0.5rem', lineHeight: 1.45 }}>
                        <span style={{ color: 'var(--green)' }}>✓</span> {s}
                      </li>
                    ))}
                    {(r.key_strengths || []).length === 0 && <li style={{ fontSize: '0.8rem', color: 'var(--text-3)', listStyle: 'none' }}>—</li>}
                  </ul>
                </td>
              ))}
            </tr>

            {/* SECTION: CREDIBILITY & INTEGRITY */}
            <tr style={{ background: 'rgba(0,0,0,0.15)' }}>
              <td colSpan={results.length + 1} style={{ padding: '0.5rem 1.5rem', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.7rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px', color: 'var(--text-3)' }}>
                Credibility & Risk Factors
              </td>
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.25rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Authenticity Score
              </td>
              {results.map(r => {
                const auth = r.authenticity_score || 0;
                const isWinner = isAuthWinner(r);
                return (
                  <td key={r._id} style={{
                    padding: '1.25rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)',
                    background: isWinner ? 'var(--blue-subtle)' : 'transparent',
                    borderLeft: isWinner ? '3px solid var(--blue)' : 'none'
                  }}>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', maxWidth: '140px' }}>
                      <span style={{ fontSize: '1.25rem', fontWeight: 800, color: 'white', fontFamily: 'var(--font-mono)' }}>{auth}%</span>
                      <div className="pt-auth-track" style={{ height: '5px', width: '100%', background: 'rgba(255,255,255,0.08)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div className="pt-auth-fill" style={{ width: `${auth}%`, height: '100%', background: auth >= 70 ? 'var(--green)' : auth >= 40 ? 'var(--yellow)' : 'var(--red)' }} />
                      </div>
                      {isWinner && <span style={{ fontSize: '0.68rem', color: 'var(--blue)', fontWeight: 700, textTransform: 'uppercase', marginTop: '0.2rem' }}>🏆 Most Credible</span>}
                    </div>
                  </td>
                );
              })}
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.25rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Key Concerns & Gaps
              </td>
              {results.map(r => {
                const concerns = (r.red_flags || []).concat(r.gaps || []).slice(0, 4);
                return (
                  <td key={r._id} style={{ padding: '1.25rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)' }}>
                    <ul className="insight-list" style={{ padding: 0, margin: 0 }}>
                      {concerns.map((gp, i) => (
                        <li key={i} style={{ fontSize: '0.82rem', color: '#cbd5e1', marginBottom: '0.5rem', display: 'flex', gap: '0.5rem', lineHeight: 1.45 }}>
                          <span style={{ color: 'var(--red)' }}>⚠</span> {gp}
                        </li>
                      ))}
                      {concerns.length === 0 && <li style={{ fontSize: '0.8rem', color: 'var(--text-3)', listStyle: 'none' }}>—</li>}
                    </ul>
                  </td>
                );
              })}
            </tr>

            {/* SECTION: EXPERIENCE & BACKGROUND */}
            <tr style={{ background: 'rgba(0,0,0,0.15)' }}>
              <td colSpan={results.length + 1} style={{ padding: '0.5rem 1.5rem', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.7rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px', color: 'var(--text-3)' }}>
                Professional Background
              </td>
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.25rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Experience (Years)
              </td>
              {results.map(r => {
                const yrs = r.years_experience || 0;
                const isWinner = isExpWinner(r);
                return (
                  <td key={r._id} style={{
                    padding: '1.25rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)',
                    background: isWinner ? 'rgba(59, 130, 246, 0.01)' : 'transparent',
                    borderLeft: isWinner ? '3px solid #3b82f6' : 'none'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span style={{ fontSize: '0.9rem', color: 'white', fontWeight: 600 }}>{yrs} years</span>
                      {isWinner && <span style={{ fontSize: '0.68rem', color: '#60a5fa', fontWeight: 700, textTransform: 'uppercase' }}>🏆 Most Senior</span>}
                    </div>
                  </td>
                );
              })}
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.25rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Highest Education
              </td>
              {results.map(r => (
                <td key={r._id} style={{ padding: '1.25rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.85rem', color: 'var(--text-2)' }}>
                  {r.education || '—'}
                </td>
              ))}
            </tr>

            {/* SECTION: DECISION BASIS */}
            <tr style={{ background: 'rgba(0,0,0,0.15)' }}>
              <td colSpan={results.length + 1} style={{ padding: '0.5rem 1.5rem', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.7rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px', color: 'var(--text-3)' }}>
                Decision Basis
              </td>
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.25rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Recommendation
              </td>
              {results.map(r => (
                <td key={r._id} style={{ padding: '1.25rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)' }}>
                  <span className={`badge ${getBadgeClass(r.shortlist_recommendation)}`} style={{ padding: '5px 12px', fontSize: '0.75rem' }}>
                    {r.shortlist_recommendation || '—'}
                  </span>
                </td>
              ))}
            </tr>
            <tr>
              <td className="compare-label" style={{ padding: '1.5rem 1.5rem', background: 'rgba(255,255,255,0.01)', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-3)' }}>
                Screening Rationale
              </td>
              {results.map(r => (
                <td key={r._id} style={{ padding: '1.5rem 1.5rem', borderRight: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', fontSize: '0.85rem', color: 'var(--text-2)', lineHeight: 1.5, verticalAlign: 'top' }}>
                  {r.decision_reason || r.overall_reasoning || '—'}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
