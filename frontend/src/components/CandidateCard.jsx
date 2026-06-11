import React, { memo, useState } from 'react';
import { IconMail, IconPhone, IconMap, IconClock, IconEdu, IconAlert, IconBrain, IconCheck } from './Icons';
import { CompetencyScorecard } from './CompetencyScorecard';
import { ScoreExplainer } from './ScoreExplainer';
import { InterviewPanel } from './InterviewPanel';
import api from '../api';

const API_BASE = api.defaults.baseURL;

function getBadgeClass(rec) {
  const l = (rec || '').toLowerCase();
  if (l.includes('strong')) return 'strong';
  if (l === 'yes') return 'yes';
  if (l.includes('maybe')) return 'maybe';
  return 'no';
}

function scoreColor(s) {
  return s >= 75 ? 'var(--green)' : s >= 50 ? 'var(--yellow)' : 'var(--red)';
}

const NOISE = ['none', 'no red flags', 'n/a', 'empty string if none', 'no flags'];

function cleanList(items, limit = 5) {
  return (Array.isArray(items) ? items : [])
    .filter(item => item && String(item).trim() && !NOISE.includes(String(item).toLowerCase().trim()))
    .slice(0, limit);
}

function ProgressRing({ value, size = 64, strokeWidth = 6, label, color, subtitle }) {
  const radius = (size - strokeWidth) / 2;
  const circ = 2 * Math.PI * radius;
  const offset = circ - (Math.max(0, Math.min(100, value)) / 100) * circ;
  return (
    <div className="progress-ring-card" style={{
      display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem',
      background: 'linear-gradient(180deg, rgba(20,20,21,0.98), rgba(15,15,16,0.96))', border: '1px solid rgba(255,255,255,0.06)',
      borderRadius: 'var(--r-md)', padding: '0.85rem', flex: 1, minWidth: '110px',
      boxShadow: 'inset 0 0 10px rgba(0, 0, 0, 0.05)',
      transition: 'all 0.2s ease'
    }}>
      <div style={{ position: 'relative', width: size, height: size }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ transform: 'rotate(-90deg)' }}>
          <circle cx={size/2} cy={size/2} r={radius} fill="transparent" stroke="rgba(255, 255, 255, 0.04)" strokeWidth={strokeWidth} />
          <circle cx={size/2} cy={size/2} r={radius} fill="transparent" stroke={color} strokeWidth={strokeWidth} strokeDasharray={circ} strokeDashoffset={offset} strokeLinecap="round" style={{ transition: 'stroke-dashoffset 0.5s ease-in-out' }} />
        </svg>
        <div style={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-1)', fontFamily: 'var(--font-mono)' }}>
          {value}%
        </div>
      </div>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>{label}</div>
        {subtitle && <div style={{ fontSize: '0.72rem', color: 'var(--text-1)', fontWeight: 700, marginTop: '0.15rem' }}>{subtitle}</div>}
      </div>
    </div>
  );
}

export const CandidateCard = memo(function CandidateCard({
  result, onRemove, isBlindMode, onCompareToggle, isCompareSelected, onCopilotOpen
}) {
  const [expanded, setExpanded] = useState(false);
  const [explorerType, setExplorerType] = useState(null);

  const handleReport = async () => {
    try {
      const fd = new FormData();
      fd.append('candidate_data', JSON.stringify(result));
      const res = await fetch(`${API_BASE}/api/report`, { method: 'POST', body: fd });
      const html = await res.text();
      const win = window.open('', '_blank');
      win.document.write(html);
      win.document.close();
    } catch (e) {
      console.error("Report generation failed", e);
    }
  };

  /* ── Error card ── */
  if (result.error) {
    return (
      <div className="candidate-card error-card">
        <div className="card-header">
          <div className="score-wrapper">
            <svg className="score-svg" viewBox="0 0 72 72">
              <circle className="score-bg" cx="36" cy="36" r="29" style={{ stroke: 'var(--red-subtle)' }} />
            </svg>
            <div className="score-text" style={{ color: 'var(--red)', fontSize: '1.3rem' }}>!</div>
          </div>
          <div className="card-identity">
            <div className="card-name">{result.filename || 'Unknown file'}</div>
            <div className="card-role" style={{ color: 'var(--red)' }}>Processing Failed</div>
            <div className="card-meta">
              <span className="card-meta-item">The screening engine encountered an issue while analyzing this resume.</span>
            </div>
          </div>
          {onRemove && (
            <button className="btn btn-secondary danger" onClick={onRemove} style={{ flexShrink: 0 }}>
              Dismiss
            </button>
          )}
        </div>
        <div className="card-body">
          <div className="error-message" style={{ color: 'var(--text-2)', fontSize: '0.85rem' }}>
            <span style={{ fontWeight: 600, color: 'var(--text-1)' }}>Possible reasons:</span>
            <ul style={{ paddingLeft: '1.25rem', marginTop: '0.5rem', lineHeight: 1.6 }}>
              <li>The file format is unsupported or corrupted.</li>
              <li>The service is currently experiencing high load.</li>
              <li>A temporary connection issue occurred. Please try again.</li>
            </ul>
          </div>
        </div>
      </div>
    );
  }

  const score   = result.overall_score || 0;
  const color   = scoreColor(score);
  const radius  = 29;
  const circ    = 2 * Math.PI * radius;
  const offset  = circ - (score / 100) * circ;
  const flags   = (result.red_flags || []).filter(f => f && !NOISE.includes(f.toLowerCase().trim()));
  const evidenceQuotes = cleanList(result.evidence_quotes, 4);
  const missingMustHaves = cleanList(result.missing_must_haves, 4);

  return (
    <div className="candidate-card" style={{ position: 'relative' }}>
      {onRemove && (
        <button className="card-remove-btn" onClick={onRemove} aria-label="Remove">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      )}

      {/* Header — Flagship metrics row (clickable to open explorer) */}
      <div className="card-header" style={{ display: 'flex', flexDirection: 'column', alignItems: 'stretch', gap: '0.85rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '1rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div className="card-identity" onClick={() => setExpanded(e => !e)} style={{ cursor: 'pointer', flex: 1 }}>
            <div className="card-name">
              {isBlindMode ? 'Redacted Candidate' : (result.candidate_name || 'Unknown Candidate')}
            </div>
            <div className="card-role">{result.current_role || 'Role not extracted'}</div>
          </div>
          <span className={`badge ${getBadgeClass(result.shortlist_recommendation)}`} style={{ height: 'fit-content' }}>
            {result.shortlist_recommendation}
          </span>
        </div>

        {/* Clicking any metric block opens the Evidence Explorer */}
        <div className="flagship-metrics-row" style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.75rem' }}>
          <div className="clickable-metric-block" onClick={() => setExplorerType('overall')} style={{ cursor: 'pointer', display: 'flex', flex: 1 }} title="Click to view Overall Fit evidence">
            <ProgressRing
              value={score}
              size={54}
              strokeWidth={5}
              label="Overall Fit"
              color={color}
              subtitle={`${score}/100`}
            />
          </div>
          <div className="clickable-metric-block" onClick={() => setExplorerType('verification')} style={{ cursor: 'pointer', display: 'flex', flex: 1 }} title="Click to view Verification details">
            <ProgressRing
              value={result.verification_score ?? result.authenticity_score ?? 100}
              size={54}
              strokeWidth={5}
              label="Verification"
              color={scoreColor(result.verification_score ?? result.authenticity_score ?? 100)}
              subtitle={`${result.verification_score ?? result.authenticity_score ?? 100}%`}
            />
          </div>
          <div className="clickable-metric-block" onClick={() => setExplorerType('risk')} style={{ cursor: 'pointer', display: 'flex', flex: 1 }} title="Click to view Hiring Risk reasons">
            <ProgressRing
              value={100 - (result.hiring_risk_score || 0)}
              size={54}
              strokeWidth={5}
              label="Safety Index"
              color={scoreColor(100 - (result.hiring_risk_score || 0))}
              subtitle={result.hiring_risk_level || 'Low Risk'}
            />
          </div>
        </div>
      </div>

      {/* Body */}
      <div className="card-body">
        {/* Insights Grid */}
        <div className="insights-grid">
          <div className="insight-card strengths">
            <div className="insight-title">Top Strengths</div>
            <ul className="insight-list">
              {(result.key_strengths || []).length > 0 ? 
                result.key_strengths.slice(0, 3).map((s, i) => <li key={i}>{s}</li>) : 
                <li className="empty">No key strengths extracted</li>}
            </ul>
          </div>
          <div className="insight-card risks">
            <div className="insight-title">Key Concerns</div>
            <ul className="insight-list">
              {result.hiring_risk_factors && result.hiring_risk_factors.length > 0 ? 
                result.hiring_risk_factors.slice(0, 3).map((rf, i) => <li key={i}>{rf.details}</li>) :
                ((result.red_flags || []).concat(result.gaps || [])).length > 0 ?
                ((result.red_flags || []).concat(result.gaps || [])).slice(0, 3).map((r, i) => <li key={i}>{r}</li>) :
                <li className="empty">No critical concerns identified</li>}
            </ul>
          </div>
        </div>

        {/* Expanded sections */}
        {expanded && (
          <>
            {/* Resume Inflation Detector (Flagship feature) */}
            <div className="resume-inflation-detector-panel" style={{
              background: 'linear-gradient(135deg, rgba(212,178,111,0.09), rgba(255,255,255,0.02))',
              border: '1px solid var(--blue-border)',
              padding: '1.25rem',
              borderRadius: '8px',
              marginTop: '1.25rem',
              marginBottom: '1.25rem',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.65rem'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--blue)', fontSize: '0.8rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  <IconBrain size={14} style={{ color: 'var(--blue)' }} />
                  <span>Resume Inflation Detector</span>
                </div>
                <span className={`pill ${
                  (result.inflation_level || 'Low').toLowerCase().includes('high') ? 'red' : 
                  (result.inflation_level || 'Low').toLowerCase().includes('med') ? 'yellow' : 'green'
                }`} style={{ fontSize: '0.72rem', textTransform: 'uppercase', padding: '2px 8px' }}>
                  {result.inflation_level || 'Low Inflation'}
                </span>
              </div>
              <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-2)', lineHeight: 1.45 }}>
                {result.inflation_reasoning || 'No significant skill or experience inflation detected.'}
              </p>
              {result.inflation_evidence && result.inflation_evidence.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.3rem', marginTop: '0.25rem' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Evidence Assessed</div>
                  <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-3)', lineHeight: 1.4 }}>
                    {result.inflation_evidence.map((ev, i) => <li key={i}>{ev}</li>)}
                  </ul>
                </div>
              )}
            </div>

            {/* Secondary Metadata Grid */}
            <div className="card-secondary-meta" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '1rem', background: 'var(--bg-2)', padding: '1rem', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.06)', marginBottom: '1.25rem' }}>
              <div className="meta-block">
                <span style={{ fontSize: '0.75rem', color: 'var(--text-3)', display: 'block', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Experience</span>
                <span style={{ fontSize: '0.9rem', color: 'var(--text-1)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.25rem', marginTop: '0.25rem' }}><IconClock style={{ verticalAlign: 'middle' }} /> {result.years_experience || 0} Years</span>
              </div>
              {!isBlindMode && result.location && result.location !== 'N/A' && (
                <div className="meta-block">
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-3)', display: 'block', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Location</span>
                  <span style={{ fontSize: '0.9rem', color: 'var(--text-1)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.25rem', marginTop: '0.25rem' }}><IconMap style={{ verticalAlign: 'middle' }} /> {result.location}</span>
                </div>
              )}
              {!isBlindMode && result.education && result.education !== 'N/A' && (
                <div className="meta-block">
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-3)', display: 'block', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Education</span>
                  <span style={{ fontSize: '0.9rem', color: 'var(--text-1)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.25rem', marginTop: '0.25rem' }}><IconEdu style={{ verticalAlign: 'middle' }} /> {result.education}</span>
                </div>
              )}
            </div>

            {/* Quick Actions Panel */}
            <div className="card-quick-actions" style={{ display: 'flex', gap: '0.75rem', marginBottom: '1.25rem' }}>
              {onCompareToggle && (
                <button
                  className={`compare-btn ${isCompareSelected ? 'selected' : ''}`}
                  onClick={() => onCompareToggle(result._id)}
                  style={{ padding: '0.5rem 1rem', fontSize: '0.8rem', cursor: 'pointer' }}
                >
                  {isCompareSelected ? '✓ Comparing' : '+ Compare Candidate'}
                </button>
              )}
              {onCopilotOpen && (
                <button
                  className="copilot-trigger-btn"
                  onClick={() => onCopilotOpen(result)}
                >
                  <IconBrain size={14} className="copilot-btn-icon" />
                  <span>Ask Hiring Copilot</span>
                </button>
              )}
              <button
                className="compare-btn"
                style={{ background: 'var(--bg-2)', border: '1px solid var(--border-strong)', color: 'var(--text-1)', padding: '0.5rem 1rem', fontSize: '0.8rem', cursor: 'pointer' }}
                onClick={handleReport}
              >
                📄 PDF Report
              </button>
            </div>

            {/* Recruiter Decision Panel */}
            <div className="decision-panel">
              <div className="decision-header">
                <div className="decision-stat">
                  <span className="label">Confidence</span>
                  <span className="value">{result.decision_confidence ?? '--'}%</span>
                </div>
                <div className="decision-reason">
                  {result.decision_reason || result.overall_reasoning || 'No decision reasoning provided.'}
                </div>
              </div>
              
              {result.decision_factors && result.decision_factors.length > 0 && (
                <div className="decision-factors">
                  {result.decision_factors.map((df, i) => (
                    <div key={i} className={`factor-pill ${df.present ? 'yes' : 'no'}`}>
                      {df.present ? '✓' : '✗'} {df.factor}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="evidence-brief">
              <div className="evidence-main">
                <div className="card-col-title">Recruiter Read</div>
                <p>{result.score_rationale || result.overall_reasoning || 'No score rationale provided.'}</p>
                {result.confidence_basis && (
                  <div className="confidence-basis">
                    <span>Confidence basis</span>
                    {result.confidence_basis}
                  </div>
                )}
                {result.audit_notes && (
                  <div className="audit-note">
                    <span>Audit note</span>
                    {result.audit_notes}
                  </div>
                )}
              </div>

              <div className="evidence-side">
                {evidenceQuotes.length > 0 && (
                  <div>
                    <div className="card-col-title">Evidence Quotes</div>
                    <ul className="evidence-list">
                      {evidenceQuotes.map((quote, i) => <li key={i}>{quote}</li>)}
                    </ul>
                  </div>
                )}
                {missingMustHaves.length > 0 && (
                  <div>
                    <div className="card-col-title">Missing Must-Haves</div>
                    <ul className="evidence-list risk">
                      {missingMustHaves.map((gap, i) => <li key={i}>{gap}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            </div>

            <ScoreExplainer result={result} />
            <CompetencyScorecard technical={result.technical_analysis} behavioral={result.behavioral_analysis} />
            
            {/* Structured Interview Blueprint Panel */}
            <InterviewPanel intelligence={result.deep_probes} blueprint={result.interview_blueprint} />

            {/* Keywords */}
            {(result.matched_keywords?.length > 0 || result.missing_keywords?.length > 0) && (
              <div>
                <div className="card-col-title" style={{ marginBottom: '0.5rem' }}>Keywords</div>
                <div className="pill-list">
                  {(result.matched_keywords || []).slice(0, 12).map((k, i) => (
                    <span key={i} className="pill green">{k}</span>
                  ))}
                  {(result.missing_keywords || []).slice(0, 8).map((k, i) => (
                    <span key={i} className="pill red">✕ {k}</span>
                  ))}
                </div>
              </div>
            )}

            {/* Verification Reasons & Deductions */}
            {result.verification_reasons && result.verification_reasons.length > 0 && (
              <div style={{
                background: 'rgba(245, 158, 11, 0.02)',
                border: '1px solid rgba(245, 158, 11, 0.15)',
                padding: '1.25rem',
                borderRadius: '8px',
                marginTop: '1.5rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.75rem'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--yellow)', fontSize: '0.82rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  <IconAlert size={14} />
                  <span>Resume Timeline & Integrity Deductions</span>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  {result.verification_reasons.map((reason, idx) => {
                    const title = reason.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
                    let desc = "Triggered by automated verification checks.";
                    if (reason === 'skill_inflation') desc = "High skill density: more than 30 distinct technical skills claimed.";
                    if (reason === 'buzzword_stuffing') desc = "High buzzword density: over 2% of the resume contains filler words.";
                    if (reason === 'skill_consistency_gap') desc = "Consistency gap: skills are listed but not backed by roles or projects.";
                    if (reason === 'unquantified_experience') desc = "Unquantified experience: work descriptions lack outcome metrics.";
                    if (reason === 'unquantified_projects') desc = "Unquantified projects: project achievements lack metrics.";
                    if (reason === 'ai_generated_patterns') desc = "Suspicious AI patterns: text style matches standard generative templates.";
                    if (reason === 'keyword_injection') desc = "Critical warning: possible system prompt or keyword injection attempt.";
                    
                    return (
                      <div key={idx} style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.4 }}>
                        <strong style={{ color: 'white' }}>• {title}</strong> — <span style={{ color: 'var(--text-3)' }}>{desc}</span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Contact */}
            {!isBlindMode && (result.email !== 'N/A' || result.phone !== 'N/A') && (
              <div className="contact-strip">
                {result.email && result.email !== 'N/A' &&
                  <div className="contact-item"><IconMail />{result.email}</div>}
                {result.phone && result.phone !== 'N/A' &&
                  <div className="contact-item"><IconPhone />{result.phone}</div>}
              </div>
            )}

            {/* Screened at */}
            <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', fontFamily: 'JetBrains Mono' }}>
              Screened {result.screened_at}
            </div>
          </>
        )}
      </div>

      <div className="expand-trigger" onClick={() => setExpanded(e => !e)} style={{
        display: 'flex', justifyContent: 'center', alignItems: 'center', padding: '1rem',
        cursor: 'pointer', background: 'linear-gradient(transparent, var(--bg-1))',
        borderTop: '1px solid var(--border-subtle)', color: 'var(--text-3)',
        transition: 'color 0.2s ease', gap: '0.5rem', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: 600
      }}>
        {expanded ? 'Show Less' : 'Show Details'}
        <svg style={{ transform: expanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.3s ease' }} width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
      </div>

      {/* ── Interactive Evidence Explorer Drawer overlay ── */}
      {explorerType && (
        <div className="evidence-explorer-drawer active" style={{
          position: 'fixed',
          top: 0,
          right: 0,
          bottom: 0,
          width: '450px',
          maxWidth: '100%',
          background: '#09080f', // dark premium Vaultflow color
          borderLeft: '1px solid var(--border-subtle)',
          boxShadow: '-10px 0 30px rgba(0,0,0,0.5)',
          zIndex: 1000,
          display: 'flex',
          flexDirection: 'column',
          animation: 'slideIn 0.25s ease-out'
        }}>
          {/* Backdrop for closing */}
          <div className="explorer-backdrop" onClick={() => setExplorerType(null)} style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: '450px',
            bottom: 0,
            background: 'rgba(0,0,0,0.4)',
            backdropFilter: 'blur(3px)',
            zIndex: 999
          }} />
          
          <div className="explorer-panel" style={{ display: 'flex', flexDirection: 'column', height: '100%', zIndex: 1000 }}>
            {/* Drawer Header */}
            <div className="explorer-header" style={{
              padding: '1.25rem 1.5rem',
              borderBottom: '1px solid var(--border-subtle)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: 'var(--bg-1)'
            }}>
              <h3 style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: 'white', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <IconBrain size={16} style={{ color: 'var(--blue)' }} />
                <span>
                  {explorerType === 'overall' && 'Overall Fit Audit'}
                  {explorerType === 'verification' && 'Timeline Verification'}
                  {explorerType === 'risk' && 'Hiring Risk Audit'}
                </span>
              </h3>
              <button onClick={() => setExplorerType(null)} style={{
                background: 'none', border: 'none', color: 'var(--text-3)', fontSize: '1.5rem', cursor: 'pointer', padding: '0 0.5rem', lineHeight: 1
              }} aria-label="Close panel">×</button>
            </div>

            {/* Drawer Content */}
            <div className="explorer-content" style={{
              padding: '1.5rem',
              overflowY: 'auto',
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              gap: '1.25rem'
            }}>
              
              {/* Overall Fit EXPLORER */}
              {explorerType === 'overall' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <span className="pill green" style={{ fontSize: '0.72rem', textTransform: 'uppercase' }}>Confidence: {result.decision_confidence}%</span>
                    <span className="pill purple" style={{ fontSize: '0.72rem', textTransform: 'uppercase' }}>{result.shortlist_recommendation}</span>
                  </div>

                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid rgba(255,255,255,0.06)', padding: '1rem', borderRadius: '6px' }}>
                    <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'var(--green)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Evidence Found (Key Strengths)</h4>
                    {result.key_strengths && result.key_strengths.length > 0 ? (
                      <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.35rem', lineHeight: 1.45 }}>
                        {result.key_strengths.map((s, idx) => <li key={idx}>✅ {s}</li>)}
                      </ul>
                    ) : (
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', fontStyle: 'italic' }}>No strengths cataloged.</div>
                    )}
                  </div>

                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid rgba(255,255,255,0.06)', padding: '1rem', borderRadius: '6px' }}>
                    <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'var(--red)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Evidence Missing (Gaps)</h4>
                    {result.gaps && result.gaps.length > 0 ? (
                      <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.35rem', lineHeight: 1.45 }}>
                        {result.gaps.map((g, idx) => <li key={idx}>✕ {g}</li>)}
                      </ul>
                    ) : (
                      <div style={{ fontSize: '0.78rem', color: 'var(--green)', fontStyle: 'italic' }}>No gaps identified.</div>
                    )}
                  </div>

                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid rgba(255,255,255,0.06)', padding: '1rem', borderRadius: '6px' }}>
                    <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'white', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Scoring Explanation</h4>
                    <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-2)', lineHeight: 1.45 }}>
                      {result.score_rationale || result.overall_reasoning}
                    </p>
                  </div>
                </div>
              )}

              {/* Verification EXPLORER */}
              {explorerType === 'verification' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <span className="pill purple" style={{ fontSize: '0.72rem', textTransform: 'uppercase' }}>Index: {result.verification_score ?? result.authenticity_score ?? 100}%</span>
                    <span className="pill yellow" style={{ fontSize: '0.72rem', textTransform: 'uppercase' }}>{result.verification_confidence || 'High'} Confidence</span>
                  </div>

                  <div style={{ background: 'rgba(22, 163, 74, 0.02)', border: '1px solid rgba(22, 163, 74, 0.15)', padding: '1rem', borderRadius: '6px' }}>
                    <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'var(--green)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Timeline & Integrity Evidence Found</h4>
                    {result.evidence_found && result.evidence_found.length > 0 ? (
                      <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.35rem', lineHeight: 1.45 }}>
                        {result.evidence_found.map((e, idx) => <li key={idx}>✅ {e}</li>)}
                      </ul>
                    ) : (
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', fontStyle: 'italic' }}>No timeline confirmations cataloged.</div>
                    )}
                  </div>

                  <div style={{ background: 'rgba(239, 68, 68, 0.02)', border: '1px solid rgba(239, 68, 68, 0.15)', padding: '1rem', borderRadius: '6px' }}>
                    <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'var(--red)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Timeline & Integrity Evidence Missing</h4>
                    {result.evidence_missing && result.evidence_missing.length > 0 ? (
                      <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.35rem', lineHeight: 1.45 }}>
                        {result.evidence_missing.map((e, idx) => <li key={idx}>✕ {e}</li>)}
                      </ul>
                    ) : (
                      <div style={{ fontSize: '0.78rem', color: 'var(--green)', fontStyle: 'italic' }}>All standard timeline integrity checks passed.</div>
                    )}
                  </div>

                  {result.claims_requiring_validation && result.claims_requiring_validation.length > 0 && (
                    <div style={{ background: 'rgba(245, 158, 11, 0.02)', border: '1px solid rgba(245, 158, 11, 0.15)', padding: '1rem', borderRadius: '6px' }}>
                      <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'var(--yellow)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Claims Requiring Validation</h4>
                      <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.35rem', lineHeight: 1.45 }}>
                        {result.claims_requiring_validation.map((c, idx) => <li key={idx}>⚠️ {c}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* Hiring Risk EXPLORER */}
              {explorerType === 'risk' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <span className="pill red" style={{ fontSize: '0.72rem', textTransform: 'uppercase' }}>Risk Score: {result.hiring_risk_score || 0}/100</span>
                    <span className="pill yellow" style={{ fontSize: '0.72rem', textTransform: 'uppercase' }}>{result.hiring_risk_level || 'Low Risk'}</span>
                  </div>

                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid rgba(255,255,255,0.06)', padding: '1rem', borderRadius: '6px' }}>
                    <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'white', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Active Risk Factors</h4>
                    {result.hiring_risk_factors && result.hiring_risk_factors.length > 0 ? (
                      <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.45rem', lineHeight: 1.45 }}>
                        {result.hiring_risk_factors.map((rf, idx) => (
                          <li key={idx}>
                            <span style={{ color: rf.severity === 'High' ? 'var(--red)' : rf.severity === 'Medium' ? 'var(--yellow)' : 'var(--green)', fontWeight: 700, marginRight: '4px' }}>
                              [{rf.severity}]
                            </span>
                            <strong>{rf.factor}</strong>: {rf.details}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <div style={{ fontSize: '0.78rem', color: 'var(--green)', fontStyle: 'italic' }}>✅ No active hiring risk factors flagged.</div>
                    )}
                  </div>

                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid rgba(255,255,255,0.06)', padding: '1rem', borderRadius: '6px' }}>
                    <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.8rem', color: 'white', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Hiring Risk Reasoning</h4>
                    <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-2)', lineHeight: 1.45 }}>
                      {result.hiring_risk_reasoning || "Assessment indicates a standard, low-risk candidate profile."}
                    </p>
                  </div>
                </div>
              )}

            </div>
          </div>
        </div>
      )}
    </div>
  );
});
