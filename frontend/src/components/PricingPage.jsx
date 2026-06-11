import React, { useState } from 'react';
import '../pricing.css';

export default function PricingPage({ onBackToDashboard, onBookDemo }) {
  const [billingPeriod, setBillingPeriod] = useState('monthly'); // 'monthly' or 'annual'

  const starterPrice = billingPeriod === 'monthly' ? 999 : Math.round(999 * 0.8);
  const growthPrice = billingPeriod === 'monthly' ? 3999 : Math.round(3999 * 0.8);
  const businessPrice = billingPeriod === 'monthly' ? 9999 : Math.round(9999 * 0.8);

  // ROI Calculator State
  const [resumesScreened, setResumesScreened] = useState(300);
  const [minutesPerResume, setMinutesPerResume] = useState(15);
  const [recruiterHourlyRate, setRecruiterHourlyRate] = useState(600); // in INR

  // Calculations
  const hoursSavedPerMonth = Math.round((resumesScreened * minutesPerResume) / 60);
  const costSavedPerMonth = Math.round(hoursSavedPerMonth * recruiterHourlyRate);

  const faqs = [
    {
      q: "How does the AI credits system work?",
      a: "Each candidate resume you upload and screen using a role template consumes 1 screening credit. Re-running the evaluation or using the Copilot chat drawer on a already screened candidate does not consume additional credits."
    },
    {
      q: "Can we customize the screening evaluation criteria?",
      a: "Yes! On the Growth plan and above, you can build custom Role Templates defining your specific must-have criteria, nice-to-haves, custom scoring weightages, and targeted behavioral competencies."
    },
    {
      q: "What is your data privacy and retention policy?",
      a: "Polaris takes data privacy extremely seriously. Candidate resumes are parsed entirely in memory and analyzed over secure, private API sessions. We never use your candidate data to train public AI models. You have full control over data retention in your settings."
    },
    {
      q: "Do you integrate with our existing Applicant Tracking System (ATS)?",
      a: "Yes, our Business and Enterprise plans support direct integrations with major ATS platforms including Greenhouse, Lever, Workday, and Ashby. Custom webhook integrations can be set up easily."
    },
    {
      q: "Is there a limit on how many team members can use Polaris?",
      a: "The Starter plan is restricted to 1 user. The Growth plan includes up to 5 user seats. Business and Enterprise plans offer unlimited team member seats with granular role-based access controls (RBAC)."
    },
    {
      q: "What kind of support can we expect?",
      a: "Starter users receive email support. Growth plan subscribers receive priority email and chat support with a 12-hour SLA. Business and Enterprise customers receive a dedicated Slack channel and a personal Customer Success Manager."
    }
  ];

  return (
    <div className="pricing-container">
      <div className="pricing-hero">
        {onBackToDashboard && (
          <button className="pricing-back-btn" onClick={onBackToDashboard}>
            ← Back to Dashboard
          </button>
        )}
        <h1>Simple, Transparent Pricing</h1>
        <p className="pricing-sub">Transform your recruiting intelligence. Choose the plan that fits your hiring velocity.</p>
        
        <div className="billing-toggle">
          <span className={billingPeriod === 'monthly' ? 'active' : ''}>Monthly</span>
          <button 
            className={`toggle-switch ${billingPeriod === 'annual' ? 'annual' : ''}`}
            onClick={() => setBillingPeriod(billingPeriod === 'monthly' ? 'annual' : 'monthly')}
          >
            <span className="toggle-knob" />
          </button>
          <span className={billingPeriod === 'annual' ? 'active' : ''}>
            Yearly <span className="discount-badge">Save 20%</span>
          </span>
        </div>
      </div>

      <div className="pricing-grid">
        {/* Starter */}
        <div className="pricing-card">
          <div className="card-tier">Starter</div>
          <div className="card-price">
            <span className="currency">₹</span>
            <span className="amount">{starterPrice.toLocaleString('en-IN')}</span>
            <span className="period">/mo</span>
          </div>
          <div className="card-desc">Perfect for early stage startups or occasional hiring.</div>
          <button className="pricing-cta-btn btn-outline" onClick={onBookDemo}>Start Free Trial</button>
          <ul className="card-features">
            <li><strong>100</strong> screenings / month</li>
            <li>AI Candidate Ranking</li>
            <li>Side-by-side Candidate Comparison</li>
            <li>AI-generated Interview questions</li>
            <li>Basic Analytics Panel</li>
            <li>Email support</li>
          </ul>
        </div>

        {/* Growth - Most Popular */}
        <div className="pricing-card popular">
          <div className="popular-ribbon">Most Popular</div>
          <div className="card-tier">Growth</div>
          <div className="card-price">
            <span className="currency">₹</span>
            <span className="amount">{growthPrice.toLocaleString('en-IN')}</span>
            <span className="period">/mo</span>
          </div>
          <div className="card-desc">For growing companies requiring deep assessment pipelines.</div>
          <button className="pricing-cta-btn btn-primary" onClick={onBookDemo}>Start Free Trial</button>
          <ul className="card-features">
            <li><strong>1,000</strong> screenings / month</li>
            <li>Advanced AI Ranking</li>
            <li>Behavioral Match Intelligence</li>
            <li>Deep Candidate Probes</li>
            <li>Heuristic Authenticity Scoring</li>
            <li>Custom Role Templates</li>
            <li>PDF/Excel Exports</li>
            <li>Priority 24/7 support</li>
          </ul>
        </div>

        {/* Business */}
        <div className="pricing-card">
          <div className="card-tier">Business</div>
          <div className="card-price">
            <span className="currency">₹</span>
            <span className="amount">{businessPrice.toLocaleString('en-IN')}</span>
            <span className="period">/mo</span>
          </div>
          <div className="card-desc">For mid-sized businesses with regular hiring workflows.</div>
          <button className="pricing-cta-btn btn-outline" onClick={onBookDemo}>Contact Sales</button>
          <ul className="card-features">
            <li><strong>5,000</strong> screenings / month</li>
            <li>Everything in Growth</li>
            <li>Advanced Recruiting Analytics</li>
            <li>Multi-user Collaboration & Shared Workspace</li>
            <li>Granular Permission Roles</li>
            <li>Direct ATS Integrations (Greenhouse, Lever)</li>
            <li>Dedicated Onboarding Manager</li>
          </ul>
        </div>

        {/* Enterprise */}
        <div className="pricing-card enterprise">
          <div className="card-tier">Enterprise</div>
          <div className="card-price">
            <span className="amount">Custom</span>
          </div>
          <div className="card-desc">Tailored pipelines, security, and integration scale.</div>
          <button className="pricing-cta-btn btn-outline" onClick={onBookDemo}>Book Demo</button>
          <ul className="card-features">
            <li><strong>Unlimited</strong> screenings</li>
            <li>Fully Custom Workflows & API Access</li>
            <li>SAML SSO & Audit Logs</li>
            <li>Private / On-Prem Deployments</li>
            <li>Custom LLM Fine-Tuning</li>
            <li>SLA Guarantee & dedicated engineering contact</li>
          </ul>
        </div>
      </div>

      {/* ROI Calculator Section */}
      <div className="roi-calculator-section" style={{ margin: '4rem auto', maxWidth: '900px', padding: '2.5rem', background: 'var(--bg-2)', border: '1px solid var(--border-subtle)', borderRadius: '16px' }}>
        <h2 style={{ textAlign: 'center', marginBottom: '0.5rem', color: 'white' }}>Recruiting ROI Calculator</h2>
        <p style={{ textAlign: 'center', color: 'var(--text-3)', fontSize: '0.9rem', marginBottom: '2.5rem' }}>Calculate how much time and recruiter overhead cost you save by screening with Polaris.</p>
        
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '2.5rem' }}>
          {/* Inputs */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.85rem', color: 'var(--text-2)', fontWeight: 500 }}>
                <span>Resumes Screened / Month</span>
                <span style={{ color: '#60a5fa', fontWeight: 600 }}>{resumesScreened}</span>
              </div>
              <input 
                type="range" min="50" max="5000" step="50" 
                value={resumesScreened} onChange={e => setResumesScreened(Number(e.target.value))}
                style={{ width: '100%', height: '4px', background: 'var(--border-subtle)', borderRadius: '2px', outline: 'none', accentColor: '#3b82f6' }}
              />
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.85rem', color: 'var(--text-2)', fontWeight: 500 }}>
                <span>Manual Screening Time / Resume</span>
                <span style={{ color: '#60a5fa', fontWeight: 600 }}>{minutesPerResume} mins</span>
              </div>
              <input 
                type="range" min="5" max="45" step="5" 
                value={minutesPerResume} onChange={e => setMinutesPerResume(Number(e.target.value))}
                style={{ width: '100%', height: '4px', background: 'var(--border-subtle)', borderRadius: '2px', outline: 'none', accentColor: '#3b82f6' }}
              />
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.85rem', color: 'var(--text-2)', fontWeight: 500 }}>
                <span>Recruiter Hourly Rate</span>
                <span style={{ color: '#60a5fa', fontWeight: 600 }}>₹{recruiterHourlyRate} / hr</span>
              </div>
              <input 
                type="range" min="200" max="2500" step="50" 
                value={recruiterHourlyRate} onChange={e => setRecruiterHourlyRate(Number(e.target.value))}
                style={{ width: '100%', height: '4px', background: 'var(--border-subtle)', borderRadius: '2px', outline: 'none', accentColor: '#3b82f6' }}
              />
            </div>
          </div>

          {/* Outputs */}
          <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', background: 'rgba(96, 165, 250, 0.02)', border: '1px solid rgba(255, 255, 255, 0.05)', borderRadius: '12px', padding: '1.5rem 2.5rem', gap: '1.5rem' }}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-3)', letterSpacing: '1px', fontWeight: 600 }}>Time Saved / Month</div>
              <div style={{ fontSize: '2.5rem', fontWeight: 800, color: '#60a5fa', fontFamily: 'var(--font-mono)', marginTop: '0.25rem' }}>{hoursSavedPerMonth} hrs</div>
            </div>
            <div style={{ textAlign: 'center', borderTop: '1px solid var(--border-subtle)', paddingTop: '1.5rem' }}>
              <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-3)', letterSpacing: '1px', fontWeight: 600 }}>Recruiting Overhead Saved</div>
              <div style={{ fontSize: '2.5rem', fontWeight: 800, color: 'var(--green)', fontFamily: 'var(--font-mono)', marginTop: '0.25rem' }}>₹{costSavedPerMonth.toLocaleString('en-IN')}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Feature Comparison Table */}
      <div className="comparison-section">
        <h2>Compare Features</h2>
        <div className="comparison-table-wrapper">
          <table className="comparison-table">
            <thead>
              <tr>
                <th>Features</th>
                <th>Starter</th>
                <th>Growth</th>
                <th>Business</th>
                <th>Enterprise</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Monthly Screenings Limit</td>
                <td>100</td>
                <td>1,000</td>
                <td>5,000</td>
                <td>Unlimited</td>
              </tr>
              <tr>
                <td>AI Screening & Fit Scoring</td>
                <td>✓</td>
                <td>✓</td>
                <td>✓</td>
                <td>✓</td>
              </tr>
              <tr>
                <td>Authenticity / Credibility Checks</td>
                <td>Basic</td>
                <td>Advanced</td>
                <td>Advanced</td>
                <td>Custom Rules</td>
              </tr>
              <tr>
                <td>Custom Templates Builder</td>
                <td>—</td>
                <td>✓</td>
                <td>✓</td>
                <td>✓</td>
              </tr>
              <tr>
                <td>ATS Platform Sync</td>
                <td>—</td>
                <td>—</td>
                <td>✓</td>
                <td>✓</td>
              </tr>
              <tr>
                <td>Team Access & SSO</td>
                <td>—</td>
                <td>—</td>
                <td>✓</td>
                <td>✓</td>
              </tr>
              <tr>
                <td>Support SLA</td>
                <td>48 hours</td>
                <td>12 hours</td>
                <td>Dedicated Slack</td>
                <td>Custom Dedicated</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {/* FAQ Section */}
      <div className="faq-section">
        <h2>Frequently Asked Questions</h2>
        <div className="faq-grid">
          {faqs.map((faq, idx) => (
            <div className="faq-item" key={idx}>
              <h3>{faq.q}</h3>
              <p>{faq.a}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
