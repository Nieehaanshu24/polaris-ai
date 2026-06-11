import React, { useState } from 'react';
import { IconBrain, IconAlert, IconCheck, IconX } from './Icons';

export function InterviewPanel({ intelligence, blueprint }) {
  const [activeTab, setActiveTab] = useState('Trajectory');

  const hasBlueprint = blueprint && typeof blueprint === 'object' && (blueprint.career_review || (blueprint.technical_validation && blueprint.technical_validation.length > 0));

  if (!hasBlueprint) {
    // Fallback to old deep_probes rendering
    if (!intelligence || !Array.isArray(intelligence) || intelligence.length === 0) {
      return (
        <div className="empty-state-premium">
          <IconAlert size={24} style={{ color: 'var(--text-3)', marginBottom: '0.5rem' }} />
          <h4 style={{ color: 'var(--text-1)', fontSize: '0.9rem', marginBottom: '0.2rem' }}>No Probes Generated</h4>
          <p style={{ color: 'var(--text-3)', fontSize: '0.8rem', textAlign: 'center', maxWidth: '300px' }}>
            No highly specific claims found in this resume to generate verification questions.
          </p>
        </div>
      );
    }

    // Categorize probes
    const categorized = {
      All: intelligence,
      Experience: [],
      Projects: [],
      Skills: []
    };

    intelligence.forEach(probe => {
      const claim = (probe.claim || '').toLowerCase();
      if (claim.includes('skill')) {
        categorized.Skills.push(probe);
      } else if (claim.includes('experience') || claim.includes('role')) {
        categorized.Experience.push(probe);
      } else if (claim.includes('project')) {
        categorized.Projects.push(probe);
      } else {
        categorized.Experience.push(probe); // default fallback group
      }
    });

    const activeProbes = categorized[activeTab === 'Trajectory' ? 'All' : activeTab] || intelligence;

    const tabClass = (tab) => `btn btn-ghost ${activeTab === tab ? 'active' : ''}`;

    return (
      <div style={{ marginTop: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem', marginBottom: '0.25rem' }}>
          <h4 style={{ fontSize: '0.75rem', color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.05em', margin: 0 }}>
            <IconBrain size={12} style={{ marginRight: '6px', verticalAlign: 'text-top' }} /> Interview Intelligence Playbook
          </h4>
          <button
            onClick={() => {
              const bp = [
                `# Polaris Interview Blueprint`,
                `Generated: ${new Date().toLocaleDateString()}`,
                `Probing questions for active claim validation.`,
                `==================================================`,
                ...intelligence.map((probe, i) => [
                  `\n### PROBE ${i + 1}: ${probe.claim ? probe.claim.toUpperCase() : 'GENERAL CLAIM'}`,
                  `- **Question**: ${probe.verification_question}`,
                  probe.follow_up_questions ? `- **Follow-up**: ${probe.follow_up_questions}` : null,
                  `- **Strong Answer Signals**: ${probe.strong_answer_indicators || probe.expected_good_answer}`,
                  `- **Weak Answer Signals**: ${probe.weak_answer_indicators || probe.warning_signs}`,
                  probe.red_flags ? `- **Red Flags**: ${probe.red_flags}` : null,
                ].filter(Boolean).join('\n'))
              ].join('\n');
              
              navigator.clipboard.writeText(bp)
                .then(() => alert('Interview Blueprint copied to clipboard!'))
                .catch(err => console.error('Failed to copy blueprint:', err));
            }}
            className="btn btn-secondary"
            style={{ fontSize: '0.68rem', padding: '0.25rem 0.5rem', borderRadius: '4px', height: '24px', lineHeight: '24px', display: 'flex', alignItems: 'center' }}
          >
            📋 Copy Blueprint
          </button>
        </div>

        {/* Playbook Navigation tabs */}
        <div style={{ display: 'flex', gap: '0.5rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem', flexWrap: 'wrap' }}>
          {[
            { id: 'Trajectory', label: `All Probes (${intelligence.length})` },
            { id: 'Experience', label: `Experience (${categorized.Experience.length})` },
            { id: 'Projects', label: `Projects (${categorized.Projects.length})` },
            { id: 'Skills', label: `Skills (${categorized.Skills.length})` }
          ].map(tab => (
            <button 
              key={tab.id} 
              className={tabClass(tab.id)} 
              onClick={() => setActiveTab(tab.id)}
              style={{ 
                fontSize: '0.75rem', padding: '0.35rem 0.6rem', borderRadius: '4px',
                backgroundColor: activeTab === tab.id ? 'rgba(59, 130, 246, 0.08)' : 'transparent',
                color: activeTab === tab.id ? '#60a5fa' : 'var(--text-2)',
                border: 'none', cursor: 'pointer'
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {activeProbes.map((probe, i) => (
            <div key={i} style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--border-subtle)', borderRadius: '8px', padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '0.25rem' }}>Claim to Verify</div>
                <div style={{ fontSize: '0.92rem', color: 'var(--text-1)', fontWeight: 550, paddingLeft: '0.75rem', borderLeft: '2px solid #3b82f6' }}>
                  {probe.claim}
                </div>
              </div>
              <div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '0.25rem' }}>Probing Question</div>
                <div style={{ fontSize: '0.88rem', color: 'var(--text-1)', lineHeight: 1.4 }}>
                  {probe.verification_question}
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
                <div style={{ background: 'var(--bg-1)', padding: '0.75rem', borderRadius: '6px', borderTop: '2px solid var(--green)' }}>
                  <div style={{ fontSize: '0.72rem', color: 'var(--green)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '0.35rem' }}>Strong Answer</div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{probe.strong_answer_indicators || probe.expected_good_answer}</div>
                </div>
                <div style={{ background: 'var(--bg-1)', padding: '0.75rem', borderRadius: '6px', borderTop: '2px solid var(--yellow)' }}>
                  <div style={{ fontSize: '0.72rem', color: 'var(--yellow)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '0.35rem' }}>Weak Answer</div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{probe.weak_answer_indicators || probe.warning_signs}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Render Premium Structured Blueprint
  const handleCopyBlueprint = () => {
    const sections = [
      `# Structured Interview Blueprint`,
      `Generated: ${new Date().toLocaleDateString()}`,
      `==================================================`,
      `\n## 1. Career Trajectory Review`,
      blueprint.career_review || 'N/A',
      `\n## 2. Technical Validation Questions`,
      ...(blueprint.technical_validation || []).map(t => 
        `- **Area**: ${t.area}\n  - **Question**: ${t.question}\n  - **Strong Signal**: ${t.expected_signal}\n  - **Red Flag**: ${t.red_flag}`
      ),
      `\n## 3. Project Architecture Deep Dives`,
      ...(blueprint.project_deep_dive || []).map(p => 
        `- **Project**: ${p.project}\n  - **Question**: ${p.question}\n  - **Strong Signal**: ${p.expected_signal}\n  - **Red Flag**: ${p.red_flag}`
      ),
      `\n## 4. Behavioral & Collaboration Probes`,
      ...(blueprint.behavioral_assessment || []).map(b => 
        `- **Topic**: ${b.topic}\n  - **Question**: ${b.question}\n  - **Strong Signal**: ${b.expected_signal}\n  - **Red Flag**: ${b.red_flag}`
      ),
      `\n## 5. Claim Inconsistencies & Timeline Verification`,
      ...(blueprint.verification_questions || []).map(v => 
        `- **Claim**: "${v.claim}"\n  - **Question**: ${v.question}\n  - **Strong Signal**: ${v.expected_signal}\n  - **Red Flag**: ${v.red_flag}${v.guidance ? `\n  - **Guidance**: ${v.guidance}` : ''}`
      ),
      `\n## 6. Expected Signals & Red Flags`,
      `**Strong Signals:**`,
      ...(blueprint.expected_strong_signals || []).map(s => `- ✅ ${s}`),
      `\n**Weak Signals:**`,
      ...(blueprint.expected_weak_signals || []).map(w => `- ⚠️ ${w}`),
      `\n**Red Flags:**`,
      ...(blueprint.red_flags || []).map(f => `- 🚨 ${f}`)
    ];
    
    navigator.clipboard.writeText(sections.join('\n'))
      .then(() => alert('Structured Interview Blueprint copied to clipboard!'))
      .catch(err => console.error('Failed to copy blueprint:', err));
  };

  const activeTabClean = ['Trajectory', 'Technical', 'Projects', 'Behavioral', 'Verification'].includes(activeTab) ? activeTab : 'Trajectory';

  return (
    <div style={{ marginTop: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem', marginBottom: '0.25rem' }}>
        <h4 style={{ fontSize: '0.75rem', color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.05em', margin: 0 }}>
          <IconBrain size={12} style={{ marginRight: '6px', verticalAlign: 'text-top', color: '#a78bfa' }} /> Structured Interview Blueprint
        </h4>
        <button
          onClick={handleCopyBlueprint}
          className="btn btn-secondary"
          style={{ fontSize: '0.68rem', padding: '0.25rem 0.5rem', borderRadius: '4px', height: '24px', lineHeight: '24px', display: 'flex', alignItems: 'center' }}
        >
          📋 Copy Full Blueprint
        </button>
      </div>

      {/* Blueprint Sub-Tabs */}
      <div style={{ display: 'flex', gap: '0.35rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem', flexWrap: 'wrap' }}>
        {['Trajectory', 'Technical', 'Projects', 'Behavioral', 'Verification'].map(tab => (
          <button 
            key={tab} 
            className={`btn btn-ghost ${activeTabClean === tab ? 'active' : ''}`} 
            onClick={() => setActiveTab(tab)}
            style={{ 
              fontSize: '0.75rem', padding: '0.35rem 0.6rem', borderRadius: '4px',
              backgroundColor: activeTabClean === tab ? 'rgba(124, 58, 237, 0.08)' : 'transparent',
              color: activeTabClean === tab ? '#c084fc' : 'var(--text-2)',
              border: 'none', cursor: 'pointer'
            }}
          >
            {tab}
          </button>
        ))}
      </div>

      <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--border-subtle)', borderRadius: '8px', padding: '1.25rem' }}>
        
        {/* Tab 1: Trajectory */}
        {activeTabClean === 'Trajectory' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '0.4rem' }}>Candidate History Review</div>
              <p style={{ margin: 0, fontSize: '0.88rem', color: 'var(--text-1)', lineHeight: 1.5 }}>
                {blueprint.career_review || 'No career trajectory review provided.'}
              </p>
            </div>
            
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '0.5rem' }}>
              <div style={{ background: 'var(--bg-1)', padding: '0.75rem', borderRadius: '6px', borderTop: '2px solid var(--green)' }}>
                <div style={{ fontSize: '0.72rem', color: 'var(--green)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '0.35rem' }}>Expected Strong Signals</div>
                <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                  {blueprint.expected_strong_signals?.map((s, idx) => <li key={idx}>✅ {s}</li>) || <li>No strong signals logged.</li>}
                </ul>
              </div>
              <div style={{ background: 'var(--bg-1)', padding: '0.75rem', borderRadius: '6px', borderTop: '2px solid var(--red)' }}>
                <div style={{ fontSize: '0.72rem', color: 'var(--red)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '0.35rem' }}>Domain Red Flags</div>
                <ul style={{ margin: 0, paddingLeft: '1.25rem', fontSize: '0.78rem', color: 'var(--text-2)', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                  {blueprint.red_flags?.map((f, idx) => <li key={idx} style={{ color: 'var(--red)' }}>🚨 {f}</li>) || <li>No red flags logged.</li>}
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Technical */}
        {activeTabClean === 'Technical' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {blueprint.technical_validation && blueprint.technical_validation.length > 0 ? (
              blueprint.technical_validation.map((t, idx) => (
                <div key={idx} style={{ borderBottom: idx < blueprint.technical_validation.length - 1 ? '1px solid var(--border-subtle)' : 'none', paddingBottom: idx < blueprint.technical_validation.length - 1 ? '1rem' : 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.7rem', padding: '2px 8px', borderRadius: '12px', background: 'var(--bg-1)', color: '#60a5fa', border: '1px solid rgba(96, 165, 250, 0.2)', fontWeight: 600 }}>
                      {t.area || 'Required Skill'}
                    </span>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '0.15rem' }}>Validation Question</div>
                    <div style={{ fontSize: '0.88rem', color: 'var(--text-1)', fontWeight: 550, lineHeight: 1.4 }}>{t.question}</div>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '0.25rem' }}>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--green)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Strong Signal</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{t.expected_signal}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--red)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Red Flag</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{t.red_flag}</div>
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: 'var(--text-3)', fontStyle: 'italic', fontSize: '0.82rem', textAlign: 'center' }}>No technical validations logged.</div>
            )}
          </div>
        )}

        {/* Tab 3: Projects */}
        {activeTabClean === 'Projects' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {blueprint.project_deep_dive && blueprint.project_deep_dive.length > 0 ? (
              blueprint.project_deep_dive.map((p, idx) => (
                <div key={idx} style={{ borderBottom: idx < blueprint.project_deep_dive.length - 1 ? '1px solid var(--border-subtle)' : 'none', paddingBottom: idx < blueprint.project_deep_dive.length - 1 ? '1rem' : 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.7rem', padding: '2px 8px', borderRadius: '12px', background: 'var(--bg-1)', color: '#c084fc', border: '1px solid rgba(192, 132, 252, 0.2)', fontWeight: 600 }}>
                      {p.project || 'Project'}
                    </span>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '0.15rem' }}>Architecture Probe</div>
                    <div style={{ fontSize: '0.88rem', color: 'var(--text-1)', fontWeight: 550, lineHeight: 1.4 }}>{p.question}</div>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '0.25rem' }}>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--green)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Strong Signal</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{p.expected_signal}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--red)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Red Flag</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{p.red_flag}</div>
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: 'var(--text-3)', fontStyle: 'italic', fontSize: '0.82rem', textAlign: 'center' }}>No project architecture probes logged.</div>
            )}
          </div>
        )}

        {/* Tab 4: Behavioral */}
        {activeTabClean === 'Behavioral' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {blueprint.behavioral_assessment && blueprint.behavioral_assessment.length > 0 ? (
              blueprint.behavioral_assessment.map((b, idx) => (
                <div key={idx} style={{ borderBottom: idx < blueprint.behavioral_assessment.length - 1 ? '1px solid var(--border-subtle)' : 'none', paddingBottom: idx < blueprint.behavioral_assessment.length - 1 ? '1rem' : 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.7rem', padding: '2px 8px', borderRadius: '12px', background: 'var(--bg-1)', color: '#3b82f6', border: '1px solid rgba(59, 130, 246, 0.2)', fontWeight: 600 }}>
                      {b.topic || 'Collaboration & Culture'}
                    </span>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '0.15rem' }}>Behavioral Probe</div>
                    <div style={{ fontSize: '0.88rem', color: 'var(--text-1)', fontWeight: 550, lineHeight: 1.4 }}>{b.question}</div>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '0.25rem' }}>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--green)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Strong Signal</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{b.expected_signal}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--red)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Red Flag</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{b.red_flag}</div>
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: 'var(--text-3)', fontStyle: 'italic', fontSize: '0.82rem', textAlign: 'center' }}>No behavioral assessments logged.</div>
            )}
          </div>
        )}

        {/* Tab 5: Verification */}
        {activeTabClean === 'Verification' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {blueprint.verification_questions && blueprint.verification_questions.length > 0 ? (
              blueprint.verification_questions.map((v, idx) => (
                <div key={idx} style={{ borderBottom: idx < blueprint.verification_questions.length - 1 ? '1px solid var(--border-subtle)' : 'none', paddingBottom: idx < blueprint.verification_questions.length - 1 ? '1rem' : 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '0.7rem', padding: '2px 8px', borderRadius: '12px', background: 'var(--bg-1)', color: 'var(--yellow)', border: '1px solid rgba(245, 158, 11, 0.2)', fontWeight: 600 }}>
                      VERIFICATION: {v.claim ? `"${v.claim.slice(0, 40)}${v.claim.length > 40 ? '...' : ''}"` : 'Timeline Gap/Overlap'}
                    </span>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '0.15rem' }}>Probing Question</div>
                    <div style={{ fontSize: '0.88rem', color: 'var(--text-1)', fontWeight: 550, lineHeight: 1.4 }}>{v.question}</div>
                  </div>
                  {v.guidance && (
                    <div style={{ background: 'var(--bg-2)', padding: '0.6rem', borderRadius: '4px', borderLeft: '2.5px solid var(--yellow)', fontSize: '0.78rem', color: 'var(--text-2)', fontStyle: 'italic' }}>
                      <strong>Recruiter Guidance:</strong> {v.guidance}
                    </div>
                  )}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '0.25rem' }}>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--green)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Strong Signal</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{v.expected_signal}</div>
                    </div>
                    <div>
                      <div style={{ fontSize: '0.68rem', color: 'var(--red)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>Red Flag</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-2)', lineHeight: 1.3 }}>{v.red_flag}</div>
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ color: 'var(--text-3)', fontStyle: 'italic', fontSize: '0.82rem', textAlign: 'center' }}>No specific claim inconsistencies flagged for validation.</div>
            )}
          </div>
        )}

      </div>
    </div>
  );
}
