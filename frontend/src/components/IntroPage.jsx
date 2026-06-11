import React, { useState, useEffect, useRef } from 'react';
import { ArrowRight, CheckCircle2, ShieldCheck, Zap, BrainCircuit, Activity, Lock, Users, BarChart, Clock, Terminal, AlertTriangle } from 'lucide-react';
import ConstellationCanvas from './ConstellationCanvas';
import '../landing.css';

// Candidate Data for the Centerpiece Interactive Demo
const DEMO_CANDIDATES = [
  {
    id: 'jane',
    name: 'Jane Cooper',
    role: 'Senior ML Engineer',
    recommendation: 'Strong Hire',
    badgeClass: 'strong',
    fitScore: 94,
    authenticityScore: 96,
    riskLevel: 'Low Risk',
    riskClass: 'green',
    yearsExperience: 8,
    strengths: [
      'Deployed core RAG and LLM systems yielding 40% latency improvements',
      'Engineered multi-node PyTorch training pipelines for deep network sets',
      'Established workspace model tracking using MLflow and SageMaker'
    ],
    gaps: [
      'Limited production database management or SQL optimization details',
      'Minor gap in Spark/Databricks data transformation layers'
    ],
    probes: [
      {
        claim: 'Implemented multi-node PyTorch training cluster...',
        question: 'How did you handle the data parallel communication bottlenecks across nodes?',
        strong: 'Discussed gradient bucket adjustments, Ring-AllReduce algorithms, and network interface cards (NICs) bandwidth.',
        weak: 'Used generic packages without tuning communication thresholds or explaining latency overhead.'
      }
    ],
    chatPrompts: [
      { q: "Summarize Jane's strengths", a: "Jane Cooper is an outstanding ML Engineer. She offers deep hands-on skills in LLM engineering and RAG caching, backed by direct metrics (40% latency drop). Her career shows a continuous 8-year timeline with zero gaps." },
      { q: "Verify her deep learning expertise", a: "Jane's PyTorch credentials are verified. When probed on multi-node distribution, she explains Ring-AllReduce algorithms and gradient bucketing, proving she did the work herself instead of using black-box libraries." },
      { q: "What is her primary gap?", a: "Jane has a minor gap in traditional big data tooling (Spark, dbt, Spark Streaming). However, her core software foundations and ML foundations are extremely strong, making her highly trainable." }
    ]
  },
  {
    id: 'marcus',
    name: 'Marcus Vance',
    role: 'Senior Data Consultant',
    recommendation: 'Hire',
    badgeClass: 'yes',
    fitScore: 81,
    authenticityScore: 72,
    riskLevel: 'Med Risk',
    riskClass: 'yellow',
    yearsExperience: 7,
    strengths: [
      'Led C-suite database migration projects for enterprise clients',
      'Exceptional query optimization and SQL scaling foundations',
      'Built cloud analytics pipelines handling 50M+ rows'
    ],
    gaps: [
      'Heuristics Warning: 8-month employment timeline gap in 2024',
      'No hands-on experience deploying GenAI or LLM APIs'
    ],
    probes: [
      {
        claim: 'Optimized complex query execution to save 30% pipeline runtime...',
        question: 'What execution plan properties did you inspect to resolve the slow joins?',
        strong: 'Identified nested loop index scans, re-ordered join steps, and created composite keys.',
        weak: 'Mentions generic index creation without looking at specific query optimizer parameters.'
      }
    ],
    chatPrompts: [
      { q: "Summarize Marcus's strengths", a: "Marcus Vance is a seasoned Data Consultant with strong database optimization skills and stakeholder management experience. He successfully led migrations handling over 50 million database rows." },
      { q: "Explain the Medium Risk warning", a: "Polaris flagged a timeline verification mismatch. Marcus has an unexplained 8-month employment gap in 2024. Recruiter should verify this during the initial screening call." },
      { q: "Evaluate his AI fit", a: "Marcus is strong in database scaling but has no hands-on experience with LLMs or MLOps frameworks. He fits a traditional Data Consultant role, but not a pure AI engineer." }
    ]
  },
  {
    id: 'alex',
    name: 'Alex Rivera',
    role: 'Software Developer',
    recommendation: 'Reject',
    badgeClass: 'no',
    fitScore: 42,
    authenticityScore: 35,
    riskLevel: 'High Risk',
    riskClass: 'red',
    yearsExperience: 3,
    strengths: [
      'Basic frontend coding experience in React and TypeScript',
      'Configured basic serverless backend endpoints'
    ],
    gaps: [
      'Heuristics Mismatch: Claims overlapping full-time roles in 2025',
      'Fails to meet minimum ML, Cloud, or Big Data experience requirements',
      'Vague descriptions of infrastructure ownership'
    ],
    probes: [
      {
        claim: 'Led development of distributed backend microservices...',
        question: 'What distributed messaging broker did you configure and how did you handle offsets?',
        strong: 'Explains Kafka partition structures, Zookeeper consensus, and commit logs.',
        weak: 'Confuses simple HTTP load balancing with message broker synchronization.'
      }
    ],
    chatPrompts: [
      { q: "Summarize Alex's report", a: "Alex Rivera is a junior-level developer. His credentials are flagged as High Risk due to an overlapping timeline claiming two concurrent full-time positions. He lacks the ML and MLOps skills required for this job description." },
      { q: "Why was Alex rejected?", a: "Alex fits less than 40% of the job description. In addition to missing critical skills (ML, cloud infrastructure), his 35% authenticity score flags potential timeline inflation." },
      { q: "What should I ask him in screening?", a: "If you call him, strictly verify the overlapping dates in 2025. Probe his microservices claim by asking him to draw the data routing layer." }
    ]
  }
];

export default function IntroPage({ onGetStarted, onShowPricing, onBookDemo, onShowPage }) {
  const [selectedCand, setSelectedCand] = useState(DEMO_CANDIDATES[0]);
  const [billingPeriod, setBillingPeriod] = useState('monthly');
  const [chatMessages, setChatMessages] = useState([
    { role: 'assistant', content: "Choose a profile on the left and ask for a deeper read. Polaris will answer with evidence, signals, and a screening angle you can actually use." }
  ]);
  const [isTyping, setIsTyping] = useState(false);
  const [activePromptIndex, setActivePromptIndex] = useState(null);
  
  // Custom typing animation simulation
  const typeMessage = (text) => {
    setIsTyping(true);
    setChatMessages(prev => [...prev, { role: 'assistant', content: '' }]);
    
    let index = 0;
    const interval = setInterval(() => {
      setChatMessages(prev => {
        const next = [...prev];
        const lastMsg = next[next.length - 1];
        lastMsg.content = text.substring(0, index + 1);
        return next;
      });
      index++;
      if (index >= text.length) {
        clearInterval(interval);
        setIsTyping(false);
      }
    }, 12);
  };

  const handlePromptClick = (prompt, idx) => {
    if (isTyping) return;
    setActivePromptIndex(idx);
    setChatMessages(prev => [...prev, { role: 'user', content: prompt.q }]);
    
    setTimeout(() => {
      typeMessage(prompt.a);
    }, 400);
  };

  // Reset chat when candidate shifts
  useEffect(() => {
    setChatMessages([
      { role: 'assistant', content: `I'm reviewing ${selectedCand.name}'s verified profile. Ask for strengths, gaps, or the best follow-up question for a live screen.` }
    ]);
    setActivePromptIndex(null);
  }, [selectedCand]);

  const starterPrice = billingPeriod === 'monthly' ? 999 : Math.round(999 * 0.8);
  const growthPrice = billingPeriod === 'monthly' ? 3999 : Math.round(3999 * 0.8);
  const businessPrice = billingPeriod === 'monthly' ? 9999 : Math.round(9999 * 0.8);

  return (
    <div className="os-landing">
      {/* 3D Constellation WebGL Background */}
      <ConstellationCanvas />

      {/* Modern Overlay Mesh Glow */}
      <div className="landing-mesh-bg"></div>

      {/* Navigation Dock */}
      <nav className="os-dock os-glass">
        <div className="nav-brand" onClick={() => onShowPage('landing')}>
          <div className="brand-logo-mark">
            <svg width="24" height="24" viewBox="0 0 32 32" fill="none">
              <path d="M16 6 L19 13 L26 16 L19 19 L16 26 L13 19 L6 16 L13 13 Z" fill="url(#p-grad-nav)"/>
              <defs>
                <linearGradient id="p-grad-nav" x1="6" y1="6" x2="26" y2="26" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#60A5FA" />
                  <stop offset="1" stopColor="#8B5CF6" />
                </linearGradient>
              </defs>
            </svg>
          </div>
          <span>Polaris</span>
        </div>
        <div className="nav-divider"></div>
        <div className="nav-links">
          <button className="nav-link-btn" onClick={onShowPricing}>Pricing</button>
          <button className="nav-link-btn" onClick={() => onShowPage('faq')}>FAQ</button>
          <button className="nav-link-btn" onClick={() => onShowPage('about')}>About</button>
          <button className="nav-link-btn" onClick={() => onShowPage('contact')}>Contact</button>
        </div>
        <button className="os-btn-primary nav-signin-btn" onClick={onGetStarted}>
          Sign In
        </button>
      </nav>

      {/* Hero Section */}
      <section className="landing-section hero-section" style={{ position: 'relative', zIndex: 2 }}>
        <div className="hero-pill-badge animate-fade-in">
          <div className="ai-pulse"></div>
          <span>Recruiting intelligence, shaped like an editorial product</span>
        </div>
        
        <h1 className="hero-headline animate-slide-up">
          Verification-First<br/>
          Candidate Screening.
        </h1>
        <p className="hero-subheadline animate-fade-in-delay">
          Polaris screens, ranks, and cross-checks candidate resumes with verification signals, evidence-led scoring, and interview prompts designed for fast, human decision-making.
        </p>
        
        <div className="hero-cta-group animate-fade-in-delay">
          <button className="os-btn-primary lg" onClick={onGetStarted}>
            Start Screening <ArrowRight size={16} style={{ marginLeft: '6px' }} />
          </button>
          <button className="os-btn-secondary lg" onClick={() => onShowPage('contact')}>
            Book a Walkthrough
          </button>
        </div>

        <div className="hero-trust-bar animate-fade-in-delay" style={{ marginTop: '5rem', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.25rem' }}>
          <span style={{ fontSize: '0.68rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '2px', color: '#64748b' }}>
            Built for teams that want cleaner signal, not louder claims
          </span>
          <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', opacity: 0.72, flexWrap: 'wrap', justifyContent: 'center' }}>
            {['Evidence-led scoring', 'Privacy-first defaults', 'Human review built in', 'Audit-friendly outputs', 'Screening that feels premium'].map(label => (
              <span key={label} className="hero-feature-chip">{label}</span>
            ))}
          </div>
        </div>
      </section>

      {/* Centerpiece: Interactive Product Demo */}
      <section className="landing-section" style={{ position: 'relative', zIndex: 2, padding: '2rem 1rem' }}>
        <div className="section-header text-center">
          <span className="section-pre">Interactive screening room</span>
          <h2>Experience the review surface</h2>
          <p style={{ maxWidth: '600px', margin: '0.5rem auto 2.5rem' }}>Explore how Polaris turns candidate evidence into a cleaner first read, sharper prompts, and a calmer decision flow.</p>
        </div>

        <div className="demo-sandbox-grid os-glass">
          {/* Sidebar Candidate List */}
          <div className="demo-sidebar">
            <div className="sidebar-header">Shortlist</div>
            <div className="candidate-selector-list">
              {DEMO_CANDIDATES.map(cand => {
                const isSelected = selectedCand.id === cand.id;
                return (
                  <button 
                    key={cand.id}
                    onClick={() => { if(!isTyping) setSelectedCand(cand); }}
                    className={`demo-selector-btn ${isSelected ? 'active' : ''}`}
                    disabled={isTyping}
                  >
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', alignItems: 'flex-start', flex: 1 }}>
                      <div className="demo-btn-name">{cand.name}</div>
                      <div className="demo-btn-role">{cand.role}</div>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '4px' }}>
                      <span className={`badge ${cand.badgeClass}`} style={{ fontSize: '0.65rem', padding: '2px 6px' }}>
                        {cand.recommendation}
                      </span>
                      <span style={{ fontSize: '0.8rem', fontWeight: 600, color: isSelected ? 'var(--blue)' : 'var(--text-2)' }}>
                        {cand.fitScore}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
            
            {/* Quick Prompts Panel */}
            <div className="demo-quick-chat-panel">
              <div className="chat-header">
                <BrainCircuit size={13} style={{ color: 'var(--blue)' }} /> Prompt set
              </div>
              <div className="prompts-grid">
                {selectedCand.chatPrompts.map((p, idx) => (
                  <button
                    key={idx}
                    onClick={() => handlePromptClick(p, idx)}
                    className={`prompt-option-btn ${activePromptIndex === idx ? 'selected' : ''}`}
                    disabled={isTyping}
                  >
                    {p.q}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Active Candidate Profile Card View */}
          <div className="demo-profile-panel">
            <div className="panel-header">
              <div className="candidate-main-details">
                <h3>{selectedCand.name}</h3>
                <span>{selectedCand.role} · {selectedCand.yearsExperience} yrs experience</span>
              </div>
              <div className="panel-badges">
                <span className={`badge ${selectedCand.badgeClass}`} style={{ fontSize: '0.8rem', padding: '4px 10px' }}>
                  {selectedCand.recommendation}
                </span>
                <span className={`pill ${selectedCand.riskClass}`}>
                  {selectedCand.riskLevel}
                </span>
              </div>
            </div>

            <div className="profile-metrics-strip">
              <div className="metric-box">
                <div className="m-label">Fit Score</div>
                <div className="m-val" style={{ color: selectedCand.fitScore >= 75 ? 'var(--green)' : selectedCand.fitScore >= 50 ? 'var(--yellow)' : 'var(--red)' }}>
                  {selectedCand.fitScore}<span style={{ fontSize: '1rem', color: 'var(--text-3)' }}>/100</span>
                </div>
              </div>
              <div className="metric-box">
                <div className="m-label">Authenticity Tracker</div>
                <div className="m-val">{selectedCand.authenticityScore}%</div>
                <div style={{ width: '100%', height: '4px', background: 'var(--border-subtle)', borderRadius: '2px', overflow: 'hidden', marginTop: '6px' }}>
                  <div style={{
                    width: `${selectedCand.authenticityScore}%`,
                    height: '100%',
                    background: selectedCand.authenticityScore >= 70 ? 'var(--green)' : selectedCand.authenticityScore >= 40 ? 'var(--yellow)' : 'var(--red)'
                  }} />
                </div>
              </div>
            </div>

            <div className="profile-insights-columns">
              <div className="insight-col green-theme">
                <div className="col-title">Verified Strengths</div>
                <ul>
                  {selectedCand.strengths.map((str, idx) => <li key={idx}>{str}</li>)}
                </ul>
              </div>
              <div className="insight-col red-theme">
                <div className="col-title">Identified Gaps & Risks</div>
                <ul>
                  {selectedCand.gaps.map((gp, idx) => <li key={idx}>{gp}</li>)}
                </ul>
              </div>
            </div>

            {/* Chat Logs Window */}
            <div className="chat-window-wrapper">
              <div className="chat-messages-container">
                {chatMessages.map((msg, i) => (
                  <div key={i} className={`demo-chat-bubble ${msg.role}`}>
                    <div className="bubble-author">
                      {msg.role === 'assistant' ? 'Polaris Copilot' : 'Recruiter'}
                    </div>
                    <div className="bubble-body">{msg.content}</div>
                  </div>
                ))}
                {isTyping && (
                  <div className="demo-chat-bubble assistant typing">
                    <span className="dot"></span><span className="dot"></span><span className="dot"></span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>



      {/* Focus Feature: Deep Probe Engine Showcase */}
      <section className="landing-section" style={{ position: 'relative', zIndex: 2 }}>
        <div className="glass-panel showcase-panel">
          <div className="showcase-content">
            <span className="section-pre">Polaris signature feature</span>
            <h2>Interview prompts, composed like an editorial brief</h2>
            <p style={{ color: 'var(--text-2)', marginBottom: '1.5rem', lineHeight: 1.6 }}>
              Polaris scans resumes for complex technical claims and generates prompts that feel grounded, concise, and easy to use in a real call.
            </p>
            <div className="showcase-benefits">
              <div className="showcase-item">
                <CheckCircle2 size={16} color="var(--green)" />
                <span>Anchored to the source resume</span>
              </div>
              <div className="showcase-item">
                <CheckCircle2 size={16} color="var(--green)" />
                <span>Shows strong-answer direction</span>
              </div>
              <div className="showcase-item">
                <CheckCircle2 size={16} color="var(--green)" />
                <span>Surfaces hand-waving and mismatches</span>
              </div>
            </div>
          </div>

          <div className="showcase-visual os-glass">
            <div className="visual-header">
              <Terminal size={14} color="var(--blue)" />
              <span>Probe panel</span>
            </div>
            <div className="visual-body">
              <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--blue)', fontWeight: 600, letterSpacing: '0.5px' }}>Claim to verify</div>
              <p style={{ color: 'white', fontWeight: 500, margin: '0.25rem 0 1rem', fontSize: '0.9rem', borderLeft: '2px solid var(--blue)', paddingLeft: '0.75rem' }}>
                "Built and maintained our core multi-region database replication..."
              </p>

              <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', color: 'var(--text-3)', fontWeight: 600, letterSpacing: '0.5px' }}>Probing Question</div>
              <p style={{ color: 'white', margin: '0.25rem 0 1rem', fontSize: '0.88rem' }}>
                How did you address replication lag spikes during peak writes, and how did you verify transaction order consistency across regions?
              </p>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '1rem' }}>
                <div style={{ borderTop: '2px solid var(--green)', background: 'rgba(16, 185, 129, 0.02)', padding: '0.75rem', borderRadius: '4px' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--green)', fontWeight: 600, textTransform: 'uppercase' }}>Strong answer</div>
                  <p style={{ fontSize: '0.75rem', color: 'var(--text-2)', margin: '0.25rem 0 0' }}>Mentions consensus approach, log handling, and concrete steps taken to control lag.</p>
                </div>
                <div style={{ borderTop: '2px solid var(--red)', background: 'rgba(239, 68, 68, 0.02)', padding: '0.75rem', borderRadius: '4px' }}>
                  <div style={{ fontSize: '0.7rem', color: 'var(--red)', fontWeight: 600, textTransform: 'uppercase' }}>Red flags</div>
                  <p style={{ fontSize: '0.75rem', color: 'var(--text-2)', margin: '0.25rem 0 0' }}>Defaults to vague scaling language and cannot explain the architecture behind the claim.</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section className="landing-section" style={{ position: 'relative', zIndex: 2 }}>
        <div className="pricing-hero" style={{ padding: '0 0 2rem' }}>
          <span className="section-pre">Straightforward pricing</span>
          <h2>Plans shaped around screening volume</h2>
          <p className="pricing-sub" style={{ margin: '0.5rem 0 1.5rem' }}>Choose a plan based on usage, team size, and how deeply you want to operationalize review.</p>
          
          <div className="billing-toggle">
            <span className={billingPeriod === 'monthly' ? 'active' : ''}>Monthly</span>
            <button 
              className={`toggle-switch ${billingPeriod === 'annual' ? 'annual' : ''}`}
              onClick={() => setBillingPeriod(billingPeriod === 'monthly' ? 'annual' : 'monthly')}
            >
              <span className="toggle-knob" />
            </button>
            <span className={billingPeriod === 'annual' ? 'active' : ''}>
              Yearly <span className="discount-badge" style={{ background: 'var(--blue-subtle)', color: 'var(--blue)' }}>Save 20%</span>
            </span>
          </div>
        </div>

        <div className="pricing-grid">
          {/* Starter */}
          <div className="pricing-card os-glass">
            <div className="card-tier">Starter</div>
            <div className="card-price">
              <span className="currency">₹</span>
              <span className="amount">{starterPrice.toLocaleString('en-IN')}</span>
              <span className="period">/mo</span>
            </div>
            <div className="card-desc">Best for occasional hiring or teams validating the workflow.</div>
            <button className="pricing-cta-btn btn-outline" onClick={onGetStarted}>Start Trial</button>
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
          <div className="pricing-card popular os-glass">
            <div className="popular-ribbon">Most Popular</div>
            <div className="card-tier" style={{ color: 'white' }}>Growth</div>
            <div className="card-price">
              <span className="currency">₹</span>
              <span className="amount">{growthPrice.toLocaleString('en-IN')}</span>
              <span className="period">/mo</span>
            </div>
            <div className="card-desc">For teams that want deeper assessments and faster internal review cycles.</div>
            <button className="pricing-cta-btn btn-primary" onClick={onGetStarted}>Start Trial</button>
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
          <div className="pricing-card os-glass">
            <div className="card-tier">Business</div>
            <div className="card-price">
              <span className="currency">₹</span>
              <span className="amount">{businessPrice.toLocaleString('en-IN')}</span>
              <span className="period">/mo</span>
            </div>
            <div className="card-desc">For operations that need stronger controls, collaboration, and rollout support.</div>
            <button className="pricing-cta-btn btn-outline" onClick={() => onShowPage('contact')}>Contact</button>
            <ul className="card-features">
              <li><strong>5,000</strong> screenings / month</li>
              <li>Everything in Growth</li>
              <li>Advanced Recruiting Analytics</li>
              <li>Multi-user Collaboration</li>
              <li>Granular Permission Roles</li>
              <li>Direct ATS Integrations</li>
              <li>Dedicated Success Manager</li>
            </ul>
          </div>
        </div>
      </section>

      {/* Footer Section */}
      <footer className="landing-footer" style={{ position: 'relative', zIndex: 2 }}>
        <div className="footer-grid">
          <div className="footer-col">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1.25rem' }}>
              <svg width="24" height="24" viewBox="0 0 32 32" fill="none">
                <path d="M16 6 L19 13 L26 16 L19 19 L16 26 L13 19 L6 16 L13 13 Z" fill="url(#p-grad-foot)"/>
                <defs>
                  <linearGradient id="p-grad-foot" x1="6" y1="6" x2="26" y2="26" gradientUnits="userSpaceOnUse">
                    <stop stopColor="#60A5FA" />
                    <stop offset="1" stopColor="#8B5CF6" />
                  </linearGradient>
                </defs>
              </svg>
              <span style={{ fontWeight: 800, fontSize: '1.2rem', color: 'white', letterSpacing: '-0.02em' }}>Polaris</span>
            </div>
            <p style={{ fontSize: '0.85rem', color: '#94a3b8', maxWidth: '250px', lineHeight: 1.5 }}>
              A distinctive screening workspace for teams that want evidence, clarity, and a calmer review process.
            </p>
          </div>
          <div className="footer-col">
            <h4>Product</h4>
            <ul>
              <li><button className="footer-link-btn" onClick={onShowPricing}>Pricing</button></li>
              <li><button className="footer-link-btn" onClick={() => onShowPage('faq')}>FAQ</button></li>
            </ul>
          </div>
          <div className="footer-col">
            <h4>Support</h4>
            <ul>
              <li><button className="footer-link-btn" onClick={() => onShowPage('security')}>Security</button></li>
              <li><button className="footer-link-btn" onClick={() => onShowPage('contact')}>Contact</button></li>
            </ul>
          </div>
          <div className="footer-col">
            <h4>Legal</h4>
            <ul>
              <li><button className="footer-link-btn" onClick={() => onShowPage('privacy')}>Privacy</button></li>
              <li><button className="footer-link-btn" onClick={() => onShowPage('terms')}>Terms</button></li>
            </ul>
          </div>
        </div>
        <div style={{ borderTop: '1px solid rgba(255,255,255,0.05)', paddingTop: '24px', textAlign: 'center', color: '#64748b', fontSize: '0.8rem', marginTop: '3rem' }}>
          © 2026 Polaris Intelligence, Inc. All rights reserved.
        </div>
      </footer>
    </div>
  );
}
