import React from 'react';

export function AnalyticsPanel({ results }) {
  if (!results || results.length === 0) {
    return (
      <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-3)' }}>
        No candidates screened yet.
      </div>
    );
  }

  const total = results.length;
  const avgScore = Math.round(results.reduce((acc, r) => acc + (r.overall_score || 0), 0) / total);
  
  const funnel = {
    strongYes: results.filter(r => r.shortlist_recommendation === 'Strong Yes' || r.shortlist_recommendation === 'Strong Hire').length,
    yes: results.filter(r => r.shortlist_recommendation === 'Yes' || r.shortlist_recommendation === 'Hire').length,
    maybe: results.filter(r => r.shortlist_recommendation === 'Maybe').length,
    no: results.filter(r => ['No', 'Strong No', 'Reject'].includes(r.shortlist_recommendation)).length
  };

  // Extract top skills across all
  const allSkills = {};
  results.forEach(r => {
    if (r.skills_match) {
      Object.entries(r.skills_match).forEach(([k, v]) => {
        if (typeof v === 'number') {
          allSkills[k] = (allSkills[k] || 0) + v;
        }
      });
    }
  });

  const sortedSkills = Object.entries(allSkills)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(x => ({ name: x[0], val: Math.round(x[1] / total) }));

  return (
    <div className="analytics-panel" style={{ padding: '1.5rem', background: 'var(--bg-card)', borderRadius: 'var(--r-lg)', border: '1px solid var(--border-strong)', backdropFilter: 'blur(20px)' }}>
      <h2 style={{ marginBottom: '1.5rem', fontFamily: 'Cabinet Grotesk, sans-serif', fontSize: '1.25rem' }}>Session Analytics</h2>
      
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
        <div style={{ padding: '1rem', background: 'var(--bg-2)', borderRadius: '8px', textAlign: 'center' }}>
          <div style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--text-1)' }}>{total}</div>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-3)', textTransform: 'uppercase' }}>Candidates</div>
        </div>
        <div style={{ padding: '1rem', background: 'var(--bg-2)', borderRadius: '8px', textAlign: 'center' }}>
          <div style={{ fontSize: '2rem', fontWeight: 'bold', color: avgScore >= 70 ? 'var(--green)' : 'var(--yellow)' }}>{avgScore}</div>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-3)', textTransform: 'uppercase' }}>Avg Score</div>
        </div>
        <div style={{ padding: '1rem', background: 'var(--bg-2)', borderRadius: '8px', textAlign: 'center' }}>
          <div style={{ fontSize: '2rem', fontWeight: 'bold', color: 'var(--green)' }}>{funnel.strongYes + funnel.yes}</div>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-3)', textTransform: 'uppercase' }}>Shortlisted</div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
        <div>
          <h3 style={{ marginBottom: '1rem', fontSize: '1rem' }}>Funnel</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <div style={{ width: '80px', fontSize: '0.85rem' }}>Strong Yes</div>
              <div style={{ flex: 1, height: '16px', background: 'var(--bg-2)', borderRadius: '8px', overflow: 'hidden' }}>
                <div style={{ width: `${(funnel.strongYes / total) * 100}%`, height: '100%', background: 'var(--green)' }} />
              </div>
              <div style={{ width: '30px', textAlign: 'right', fontSize: '0.85rem' }}>{funnel.strongYes}</div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <div style={{ width: '80px', fontSize: '0.85rem' }}>Yes</div>
              <div style={{ flex: 1, height: '16px', background: 'var(--bg-2)', borderRadius: '8px', overflow: 'hidden' }}>
                <div style={{ width: `${(funnel.yes / total) * 100}%`, height: '100%', background: 'var(--green-subtle)', opacity: 0.8 }} />
              </div>
              <div style={{ width: '30px', textAlign: 'right', fontSize: '0.85rem' }}>{funnel.yes}</div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <div style={{ width: '80px', fontSize: '0.85rem' }}>Maybe</div>
              <div style={{ flex: 1, height: '16px', background: 'var(--bg-2)', borderRadius: '8px', overflow: 'hidden' }}>
                <div style={{ width: `${(funnel.maybe / total) * 100}%`, height: '100%', background: 'var(--yellow)' }} />
              </div>
              <div style={{ width: '30px', textAlign: 'right', fontSize: '0.85rem' }}>{funnel.maybe}</div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <div style={{ width: '80px', fontSize: '0.85rem' }}>No</div>
              <div style={{ flex: 1, height: '16px', background: 'var(--bg-2)', borderRadius: '8px', overflow: 'hidden' }}>
                <div style={{ width: `${(funnel.no / total) * 100}%`, height: '100%', background: 'var(--red)' }} />
              </div>
              <div style={{ width: '30px', textAlign: 'right', fontSize: '0.85rem' }}>{funnel.no}</div>
            </div>
          </div>
        </div>

        <div>
          <h3 style={{ marginBottom: '1rem', fontSize: '1rem' }}>Top Skills Avg.</h3>
          {sortedSkills.map((s, i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', marginBottom: '0.5rem' }}>
              <div style={{ width: '120px', fontSize: '0.85rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {s.name.replace(/_/g, ' ')}
              </div>
              <div style={{ flex: 1, height: '8px', background: 'var(--bg-2)', borderRadius: '4px', overflow: 'hidden' }}>
                <div style={{ width: `${(s.val / 10) * 100}%`, height: '100%', background: '#6366f1' }} />
              </div>
              <div style={{ width: '30px', textAlign: 'right', fontSize: '0.85rem' }}>{s.val}/10</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
