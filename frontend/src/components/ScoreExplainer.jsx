import React, { useState } from 'react';
import { IconCheck, IconX, IconAlert, IconBrain } from './Icons';

export function ScoreExplainer({ result }) {
  const [isOpen, setIsOpen] = useState(false);

  if (!result || !result.score_explainability) return null;
  const exp = result.score_explainability;
  const fitScore = exp.fit_score || 0;
  const authScore = result.authenticity_score ?? 100;
  const overallScore = result.overall_score || 0;
  
  const riskScore = result.hiring_risk_score ?? 0;
  const riskLevel = result.hiring_risk_level || 'Low Risk';
  const riskFactors = result.hiring_risk_factors || [];
  
  const evidenceFound = result.evidence_found || [];
  const evidenceMissing = result.evidence_missing || [];

  return (
    <div className="score-explainer-card" style={{ marginTop: '1rem', background: 'var(--bg-1)', borderRadius: '8px', border: '1px solid var(--border-strong)', overflow: 'hidden' }}>
      <button 
        onClick={() => setIsOpen(!isOpen)}
        style={{ 
          width: '100%', padding: '0.75rem 1rem', display: 'flex', 
          justifyContent: 'space-between', alignItems: 'center', 
          background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-2)' 
        }}
      >
        <span style={{ fontSize: '0.9rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <IconBrain size={14} style={{ color: 'var(--blue)' }} /> Verification & Scoring Audit
        </span>
        <span style={{ fontSize: '0.8rem', opacity: 0.7 }}>{isOpen ? 'Hide Details' : 'Show Details'}</span>
      </button>

      {isOpen && (
        <div style={{ padding: '1.25rem', borderTop: '1px solid var(--border-subtle)', fontSize: '0.85rem', color: 'var(--text-1)', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          
          {/* Formula & Reasoning */}
          <div>
            <div style={{ fontWeight: 600, fontSize: '0.75rem', color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '0.5rem' }}>
              Formula & Calculation Basis
            </div>
            <div style={{ background: 'var(--bg-2)', padding: '0.85rem', borderRadius: '6px', border: '1px solid var(--border-subtle)', lineHeight: 1.4 }}>
              <div style={{ fontWeight: 600, color: 'var(--blue)', fontSize: '0.95rem', marginBottom: '0.25rem' }}>
                Overall Score: {overallScore}/100
              </div>
              <div style={{ color: 'var(--text-2)', fontSize: '0.8rem', fontFamily: 'JetBrains Mono', marginBottom: '0.5rem' }}>
                ({fitScore} Fit Score × 80%) + ({authScore} Verification Score × 20%)
              </div>
              <p style={{ margin: 0, color: 'var(--text-2)', fontSize: '0.82rem' }}>
                {exp.overall_score?.reasoning}
              </p>
            </div>
          </div>

          {/* Breakdowns Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
            
            {/* 1. Fit Factors */}
            <div style={{ padding: '0.85rem', background: 'var(--bg-2)', borderRadius: '6px', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontWeight: 600, color: 'white', marginBottom: '0.5rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.25rem' }}>
                Fit Factors (Fit: {fitScore}/100)
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                {[
                  { name: 'Skill Match (35%)', val: exp.factor_breakdown?.skill_match },
                  { name: 'Experience Match (25%)', val: exp.factor_breakdown?.experience_match },
                  { name: 'Domain Relevance (15%)', val: exp.factor_breakdown?.domain_relevance },
                  { name: 'Seniority Match (15%)', val: exp.factor_breakdown?.seniority_match },
                  { name: 'Education Match (10%)', val: exp.factor_breakdown?.education_match }
                ].map(f => (
                  <div key={f.name} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                    <span style={{ color: 'var(--text-3)' }}>{f.name}</span>
                    <span style={{ fontWeight: 600, color: 'var(--text-1)' }}>{f.val != null ? `${Math.round(f.val)}/100` : 'N/A'}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* 2. Verification Index */}
            <div style={{ padding: '0.85rem', background: 'var(--bg-2)', borderRadius: '6px', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontWeight: 600, color: 'white', marginBottom: '0.5rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.25rem' }}>
                Credibility Index (Score: {authScore}/100)
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <span style={{ color: 'var(--text-3)' }}>Integrity Risk:</span>
                <span style={{ 
                  fontWeight: 700, 
                  color: authScore >= 80 ? 'var(--green)' : authScore >= 50 ? 'var(--yellow)' : 'var(--red)' 
                }}>
                  {result.verification_risk_level || 'Low Risk'}
                </span>
              </div>
              {result.verification_reasons && result.verification_reasons.length > 0 ? (
                <div style={{ fontSize: '0.75rem' }}>
                  <div style={{ color: 'var(--yellow)', fontWeight: 600, marginBottom: '0.25rem' }}>Deductions:</div>
                  <ul style={{ paddingLeft: '1rem', margin: 0, color: 'var(--text-3)', display: 'flex', flexDirection: 'column', gap: '0.15rem' }}>
                    {result.verification_reasons.map((r, idx) => (
                      <li key={idx}>{r.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</li>
                    ))}
                  </ul>
                </div>
              ) : (
                <div style={{ fontSize: '0.78rem', color: 'var(--green)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                  <IconCheck size={12} /> Passed all timeline, realism, and inflation checks.
                </div>
              )}
            </div>

            {/* 3. Hiring Risk Engine */}
            <div style={{ padding: '0.85rem', background: 'var(--bg-2)', borderRadius: '6px', border: '1px solid var(--border-subtle)' }}>
              <div style={{ fontWeight: 600, color: 'white', marginBottom: '0.5rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.25rem' }}>
                Hiring Risk Engine (Risk: {riskScore}/100)
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <span style={{ color: 'var(--text-3)' }}>Hiring Risk Level:</span>
                <span style={{ 
                  fontWeight: 700, 
                  color: riskLevel === 'High Risk' ? 'var(--red)' : riskLevel === 'Medium Risk' ? 'var(--yellow)' : 'var(--green)' 
                }}>
                  {riskLevel}
                </span>
              </div>
              {riskFactors.length > 0 ? (
                <div style={{ fontSize: '0.75rem' }}>
                  <div style={{ color: 'var(--red)', fontWeight: 600, marginBottom: '0.25rem' }}>Active Risk Factors:</div>
                  <ul style={{ paddingLeft: '1rem', margin: 0, color: 'var(--text-3)', display: 'flex', flexDirection: 'column', gap: '0.15rem' }}>
                    {riskFactors.map((rf, idx) => (
                      <li key={idx} title={rf.details}>
                        <strong>{rf.factor}</strong> ({rf.severity})
                      </li>
                    ))}
                  </ul>
                </div>
              ) : (
                <div style={{ fontSize: '0.78rem', color: 'var(--green)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                  <IconCheck size={12} /> Standard candidate risk profiles.
                </div>
              )}
            </div>

          </div>

          {/* Evidence Engine: Found vs Missing */}
          <div>
            <div style={{ fontWeight: 600, fontSize: '0.75rem', color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '0.5rem' }}>
              Evidence Engine (Objective Audit Grid)
            </div>
            
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1rem' }}>
              
              {/* Evidence Found */}
              <div style={{ border: '1px solid rgba(22, 163, 74, 0.2)', background: 'rgba(22, 163, 74, 0.02)', borderRadius: '6px', padding: '0.85rem' }}>
                <div style={{ fontWeight: 600, color: 'var(--green)', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '0.35rem', marginBottom: '0.5rem', borderBottom: '1px solid rgba(22, 163, 74, 0.1)', paddingBottom: '0.25rem' }}>
                  <IconCheck size={14} /> Verified Evidence Found
                </div>
                {evidenceFound.length > 0 ? (
                  <ul style={{ paddingLeft: '1rem', margin: 0, fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {evidenceFound.map((ef, idx) => <li key={idx}>{ef}</li>)}
                  </ul>
                ) : (
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', fontStyle: 'italic' }}>No positive indicators recorded.</div>
                )}
              </div>

              {/* Evidence Missing */}
              <div style={{ border: '1px solid rgba(239, 68, 68, 0.2)', background: 'rgba(239, 68, 68, 0.02)', borderRadius: '6px', padding: '0.85rem' }}>
                <div style={{ fontWeight: 600, color: 'var(--red)', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '0.35rem', marginBottom: '0.5rem', borderBottom: '1px solid rgba(239, 68, 68, 0.1)', paddingBottom: '0.25rem' }}>
                  <IconX size={14} /> Required Evidence Missing / Gaps
                </div>
                {evidenceMissing.length > 0 ? (
                  <ul style={{ paddingLeft: '1rem', margin: 0, fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {evidenceMissing.map((em, idx) => <li key={idx} style={{ color: 'var(--text-2)' }}>{em}</li>)}
                  </ul>
                ) : (
                  <div style={{ fontSize: '0.78rem', color: 'var(--green)', fontStyle: 'italic' }}>All requested evidence was found.</div>
                )}
              </div>

            </div>
          </div>

        </div>
      )}
    </div>
  );
}
