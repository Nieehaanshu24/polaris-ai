import React, { useState, useEffect, useRef } from 'react';
import { IconX, IconBrain, IconCheck, IconAlert, IconClock, IconEdu, IconMap, IconShield, IconZap, IconTrendUp, IconList } from './Icons';
import api from '../api';

const API_BASE = api.defaults.baseURL || 'http://localhost:8000';

function renderMarkdown(text) {
  if (!text) return '';
  // Premium custom regex-based markdown parser
  let html = text
    .replace(/^### (.*$)/gim, '<h3 style="font-family: \'Cabinet Grotesk\'; color: white; margin: 1rem 0 0.5rem; font-size: 1.05rem; font-weight: 700; border-bottom: 1px solid var(--border-subtle); padding-bottom: 0.25rem;">$1</h3>')
    .replace(/^## (.*$)/gim, '<h2 style="font-family: \'Cabinet Grotesk\'; color: white; margin: 1.25rem 0 0.5rem; font-size: 1.2rem; font-weight: 700;">$1</h2>')
    .replace(/^# (.*$)/gim, '<h1 style="font-family: \'Cabinet Grotesk\'; color: white; margin: 1.5rem 0 0.75rem; font-size: 1.35rem; font-weight: 800;">$1</h1>')
    .replace(/^\* (.*$)/gim, '<li style="margin-left: 1rem; margin-bottom: 0.35rem; color: var(--text-2); font-size: 0.82rem; list-style-type: disc;">$1</li>')
    .replace(/^- (.*$)/gim, '<li style="margin-left: 1rem; margin-bottom: 0.35rem; color: var(--text-2); font-size: 0.82rem; list-style-type: disc;">$1</li>')
    .replace(/\*\*(.*?)\*\*/g, '<strong style="color: white; font-weight: 600;">$1</strong>')
    .replace(/`(.*?)`/g, '<code style="background: rgba(255,255,255,0.06); padding: 2px 5px; border-radius: 4px; font-family: var(--font-mono); font-size: 0.78rem; color: #60a5fa;">$1</code>')
    .split('\n').map(line => {
      const trimmed = line.trim();
      if (!trimmed) return '<div style="height: 0.4rem;"></div>';
      if (trimmed.startsWith('<h') || trimmed.startsWith('<li') || trimmed.startsWith('<div')) return line;
      return `<p style="margin-bottom: 0.5rem; line-height: 1.5; color: var(--text-2); font-size: 0.82rem;">${line}</p>`;
    }).join('');
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}

export function CopilotDrawer({ candidate, onClose, jdText = '', cohortCandidates = [] }) {
  const [activeTab, setActiveTab] = useState('insights');
  const [chatHistory, setChatHistory] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const chatBottomRef = useRef(null);

  useEffect(() => {
    if (!candidate) return undefined;
    
    // Set up initial greeting
    setChatHistory([
      {
        role: 'system',
        content: `Hello! I am your Hiring Copilot.\n\nI have loaded the verified candidate briefing for **${candidate.candidate_name}** on the left.\n\nHow can I help you support your hiring decisions today? You can write a question below or trigger a standard playbook audit.`
      }
    ]);

    const onKey = e => { if (e.key === 'Escape') onClose(); };
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', onKey);
    return () => {
      document.body.style.overflow = '';
      window.removeEventListener('keydown', onKey);
    };
  }, [candidate, onClose]);

  // Scroll chat to bottom on new messages
  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatHistory, chatLoading]);

  if (!candidate) return null;

  const scoreColor = (s) => {
    return s >= 75 ? 'var(--green)' : s >= 50 ? 'var(--yellow)' : 'var(--red)';
  };

  const getRiskPillClass = (level) => {
    const l = (level || '').toLowerCase();
    if (l.includes('high')) return 'pill red';
    if (l.includes('med')) return 'pill yellow';
    return 'pill green';
  };

  const cleanList = (items, limit = 6) => {
    const noise = ['none', 'no red flags', 'n/a', 'empty string if none', 'no flags'];
    return (Array.isArray(items) ? items : [])
      .filter(item => item && String(item).trim() && !noise.includes(String(item).toLowerCase().trim()))
      .slice(0, limit);
  };

  const evidenceFound = cleanList(candidate.evidence_found);
  const evidenceMissing = cleanList(candidate.evidence_missing);
  const riskFactors = candidate.hiring_risk_factors || [];
  const deepProbes = candidate.deep_probes || [];

  const handleSendChat = async (textToSend) => {
    const promptText = textToSend || chatInput;
    if (!promptText.trim() || chatLoading) return;

    // Add user message to log
    const updatedHistory = [...chatHistory, { role: 'user', content: promptText }];
    setChatHistory(updatedHistory);
    if (!textToSend) setChatInput('');
    setChatLoading(true);

    try {
      const fd = new FormData();
      fd.append('candidate_data', JSON.stringify(candidate));
      fd.append('question', promptText);
      if (jdText) fd.append('jd', jdText);
      if (cohortCandidates && cohortCandidates.length > 0) {
        const cohortData = cohortCandidates.map(c => ({
          name: c.candidate_name,
          score: c.overall_score,
          role: c.current_role,
          rec: c.shortlist_recommendation,
          yoe: c.years_experience,
          risk: c.hiring_risk_level
        }));
        fd.append('batch_candidates', JSON.stringify(cohortData));
      }
      // Only send last 6 turns of chat history to avoid prompt bloat
      const chatTurns = updatedHistory
        .filter(h => h.role !== 'system')
        .slice(-6)
        .map(h => ({ role: h.role, content: h.content }));
      fd.append('chat_history', JSON.stringify(chatTurns));

      const res = await fetch(`${API_BASE}/api/copilot`, {
        method: 'POST',
        body: fd
      });
      const data = await res.json();
      
      setChatHistory(prev => [...prev, { role: 'system', content: data.answer || "No response received." }]);
    } catch (e) {
      console.error("Copilot chat query failed:", e);
      setChatHistory(prev => [...prev, { role: 'system', content: `⚠️ **Error communicating with Copilot:** ${e.message}` }]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <>
      <div className="copilot-backdrop" onClick={onClose} aria-hidden="true" />
      <div className="copilot-drawer" role="dialog" aria-modal="true" aria-label="Polaris Hiring Intelligence Console">
        
        {/* Header */}
        <div className="copilot-header">
          <div className="copilot-title">
            <div className="copilot-icon">
              <IconShield size={20} />
            </div>
            <div>
              <h2 className="copilot-header-title">Hiring Intelligence Console</h2>
              <span className="copilot-header-subtitle">Context: {candidate.candidate_name} • {candidate.current_role}</span>
            </div>
          </div>
          <button onClick={onClose} className="btn-icon" aria-label="Close Brief Console"><IconX size={18} /></button>
        </div>

        {/* 2-Column Main Workspace */}
        <div className="copilot-workspace">
          
          {/* Left Column: Structured Intelligence Brief */}
          <div className="copilot-brief-panel">
            {/* Tab Navigation */}
            <div className="copilot-tabs">
              {[
                { id: 'insights', label: 'Brief' },
                { id: 'evidence', label: 'Evidence Audit' },
                { id: 'interview', label: `Playbook (${deepProbes.length})` }
              ].map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`copilot-tab-btn ${activeTab === tab.id ? 'active' : ''}`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* Scrollable Brief Body */}
            <div className="copilot-brief-body">
              {activeTab === 'insights' && (
                <>
                  {/* Summary row */}
                  <div className="copilot-summary-row">
                    <div className="copilot-summary-card">
                      <div className="copilot-summary-label">Overall Score</div>
                      <div className="copilot-summary-value-wrap">
                        <span className="copilot-summary-value" style={{ color: scoreColor(candidate.overall_score) }}>
                          {candidate.overall_score}
                        </span>
                        <span className="copilot-summary-denom">/100</span>
                      </div>
                      <div className="copilot-summary-rec">
                        Rec: <strong className="copilot-highlight">{candidate.shortlist_recommendation}</strong>
                      </div>
                    </div>

                    <div className="copilot-summary-card meta-card">
                      <div className="copilot-meta-row">
                        <IconClock size={12} className="copilot-meta-icon" />
                        <span><strong>{candidate.years_experience} Yrs</strong> Exp</span>
                      </div>
                      <div className="copilot-meta-row">
                        <IconEdu size={12} className="copilot-meta-icon" />
                        <span className="copilot-edu-text" title={candidate.education}>
                          <strong>{candidate.education !== 'N/A' ? candidate.education : 'No degree listed'}</strong>
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Verification Index */}
                  <div className="copilot-section-card">
                    <div className="copilot-section-header">
                      <span className="copilot-section-title">Verification Index</span>
                      <span className={getRiskPillClass(candidate.verification_risk_level)}>
                        {candidate.verification_risk_level}
                      </span>
                    </div>
                    <div className="copilot-verification-progress-row">
                      <div className="copilot-verification-score" style={{ color: scoreColor(candidate.verification_score || candidate.authenticity_score) }}>
                        {candidate.verification_score || candidate.authenticity_score}%
                      </div>
                      <div className="copilot-verification-track">
                        <div className="copilot-verification-fill" style={{
                          width: `${candidate.verification_score || candidate.authenticity_score}%`,
                          background: scoreColor(candidate.verification_score || candidate.authenticity_score)
                        }} />
                      </div>
                    </div>
                    <p className="copilot-section-desc">
                      Timeline continuity and skill bloating audit score.
                    </p>
                  </div>

                  {/* Hiring Risk factors */}
                  <div className="copilot-section-card">
                    <div className="copilot-section-header">
                      <span className="copilot-section-title">Risk Profile</span>
                      <span className={getRiskPillClass(candidate.hiring_risk_level)}>
                        Score: {candidate.hiring_risk_score}
                      </span>
                    </div>
                    {riskFactors.length > 0 ? (
                      <div className="copilot-risk-factors-list">
                        {riskFactors.map((rf, idx) => (
                          <div key={idx} className="copilot-risk-factor-item">
                            <div className="copilot-risk-factor-header">
                              <strong className="copilot-highlight">{rf.factor}</strong>
                              <span className={`copilot-risk-severity ${(rf.severity || '').toLowerCase()}`}>{rf.severity}</span>
                            </div>
                            <div className="copilot-risk-factor-details">{rf.details}</div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="copilot-no-risks-msg">
                        <IconCheck size={12} /> No critical hiring risks flagged.
                      </div>
                    )}
                  </div>

                  {/* Rationale */}
                  <div className="copilot-rationale-card">
                    <span className="copilot-rationale-title">Decision Rationale</span>
                    <p className="copilot-rationale-desc">
                      {candidate.decision_reason || candidate.overall_reasoning}
                    </p>
                  </div>
                </>
              )}

              {activeTab === 'evidence' && (
                <div className="copilot-evidence-wrapper">
                  <div className="copilot-evidence-column positive">
                    <div className="copilot-evidence-col-header positive">
                      <IconCheck size={14} /> Verified Evidence
                    </div>
                    {evidenceFound.length > 0 ? (
                      <ul className="copilot-evidence-bullet-list">
                        {evidenceFound.map((item, idx) => <li key={idx}>{item}</li>)}
                      </ul>
                    ) : (
                      <div className="copilot-evidence-empty-msg">No positive evidence points found.</div>
                    )}
                  </div>

                  <div className="copilot-evidence-column deficits">
                    <div className="copilot-evidence-col-header deficits">
                      <IconAlert size={14} /> Deficits & Missing Claims
                    </div>
                    {evidenceMissing.length > 0 ? (
                      <ul className="copilot-evidence-bullet-list">
                        {evidenceMissing.map((item, idx) => <li key={idx}>{item}</li>)}
                      </ul>
                    ) : (
                      <div className="copilot-evidence-empty-msg-green">No critical deficits logged.</div>
                    )}
                  </div>
                </div>
              )}

              {activeTab === 'interview' && (
                <div className="copilot-interview-probes">
                  {deepProbes.length > 0 ? (
                    deepProbes.map((probe, i) => (
                      <div key={i} className="copilot-probe-item">
                        <div className="copilot-probe-claim">
                          Probe {i + 1}: {probe.claim || 'General Claim'}
                        </div>
                        <div className="copilot-probe-q-box">
                          {probe.verification_question}
                        </div>
                        <div className="copilot-probe-indicators">
                          <div className="copilot-probe-indicator strong">✓ {probe.strong_answer_indicators?.slice(0, 80)}...</div>
                          <div className="copilot-probe-indicator weak">✗ {probe.weak_answer_indicators?.slice(0, 80)}...</div>
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="copilot-probes-empty-state">
                      No verification probes generated.
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Right Column: Hiring Copilot Chat Console */}
          <div className="copilot-chat-panel">
            
            {/* Scrollable Message History */}
            <div className="copilot-chat-history">
              {chatHistory.map((msg, i) => {
                const isUser = msg.role === 'user';
                return (
                  <div key={i} className={`copilot-chat-msg-wrapper ${isUser ? 'user' : 'system'}`}>
                    {/* Role Label */}
                    <span className="copilot-chat-role-label">
                      {isUser ? 'Recruiter' : 'Hiring Copilot'}
                    </span>
                    {/* Message Bubble */}
                    <div className="copilot-chat-bubble">
                      {isUser ? <p className="copilot-user-bubble-text">{msg.content}</p> : renderMarkdown(msg.content)}
                    </div>
                  </div>
                );
              })}

              {chatLoading && (
                <div className="copilot-chat-loading-indicator">
                  <IconZap size={14} className="spin" />
                  <span>Thinking...</span>
                </div>
              )}
              <div ref={chatBottomRef} />
            </div>

            {/* Bottom Actions & Input Panel */}
            <div className="copilot-chat-footer">
              {/* Playbook Quick Actions */}
              <div className="copilot-quick-actions">
                {[
                  { label: 'Explain Score', cmd: 'explain score', icon: <IconTrendUp size={11} /> },
                  { label: 'Audit Risks', cmd: 'identify risks', icon: <IconAlert size={11} /> },
                  { label: 'Show Evidence', cmd: 'show evidence', icon: <IconList size={11} /> },
                  { label: 'Compare Candidate', cmd: 'Compare this candidate against others in this batch', icon: <IconZap size={11} /> },
                  { label: 'Generate Interview Plan', cmd: 'Generate a technical interview plan', icon: <IconBrain size={11} /> },
                ].map(act => (
                  <button
                    key={act.label}
                    onClick={() => handleSendChat(act.cmd)}
                    disabled={chatLoading}
                    className="copilot-quick-action-btn"
                  >
                    {act.icon}
                    <span>{act.label}</span>
                  </button>
                ))}
              </div>

              {/* Chat Text Input Form */}
              <form onSubmit={(e) => { e.preventDefault(); handleSendChat(); }} className="copilot-chat-form">
                <input
                  className="input copilot-chat-input"
                  placeholder="Ask a question..."
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  disabled={chatLoading}
                />
                <button
                  type="submit"
                  disabled={chatLoading || !chatInput.trim()}
                  className="btn btn-primary copilot-chat-submit-btn"
                >
                  Ask
                </button>
              </form>
            </div>

          </div>
        </div>
      </div>
    </>
  );
}
