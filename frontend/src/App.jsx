import { useState, useRef, useEffect, useMemo } from 'react';
import { Virtuoso } from 'react-virtuoso';
import toast, { Toaster } from 'react-hot-toast';
import drivePickerParams from 'react-google-drive-picker';
const useDrivePicker = drivePickerParams.default || drivePickerParams;
import './App.css';
import { IconSettings, IconUpload, IconFile, IconGrid, IconList, IconCheck, IconDownload, IconSearch, IconX, IconUsers, IconTrendUp, IconStar, IconZap, IconAlert, IconBrain } from './components/Icons';
import { CandidateCard } from './components/CandidateCard';
import { TemplatePicker } from './components/TemplatePicker';
import { CopilotDrawer } from './components/CopilotDrawer';
import { PipelineTable } from './components/PipelineTable';
import { CompareView } from './components/CompareView';
import IntroPage from './components/IntroPage';
import AuthPage from './components/AuthPage';
import PricingPage from './components/PricingPage';
import FileManagementConsole from './components/FileManagementConsole';
import { usePersistentState } from './hooks/usePersistentState';
import api, { screenResume, rankCandidates, exportCandidates, extractText, screenBatchResumes, getBatchStatus } from './api';

import axios from 'axios';

const API_BASE = api.defaults.baseURL;
const sleep = ms => new Promise(r => setTimeout(r, ms));

const DEFAULT_JD = `Senior Data & AI Consultant
Hybrid/Remote | 8-10+ years experience

REQUIRED SKILLS:
- Machine Learning: supervised/unsupervised, time series
- GenAI & LLMs: GPT, Llama, Claude - RAG architectures
- MLOps: MLflow, W&B, CI/CD for ML
- Cloud: AWS / Azure / GCP
- Data stack: SQL, Python, Spark, Databricks`;

const STATIC_PAGES = {
  privacy: {
    title: 'Privacy Policy',
    paragraphs: [
      'Polaris processes candidate and recruiting data on behalf of customers to provide resume extraction, screening, ranking, and workflow automation features. Customer data is not sold to third parties.',
      'Workspace data is retained according to the settings chosen by the account administrator. When deletion is requested, associated records are removed from active application storage within a reasonable operational window, subject to backups and legal retention obligations.',
      'We do not intentionally train public foundation models on customer resume content. If an AI provider is used, the request is sent only for the selected screening task and should be configured under the customer\'s own vendor and compliance requirements.',
      'Customers are responsible for ensuring they have a lawful basis to process applicant data and for meeting local employment, privacy, and notice obligations.'
    ]
  },
  terms: {
    title: 'Terms of Service',
    paragraphs: [
      'Polaris is provided as a software service for recruiting workflow support. Outputs are decision-support artifacts and should not be treated as a substitute for human judgment or legal advice.',
      'You are responsible for the legality, accuracy, and appropriateness of data uploaded to the platform, including candidate resumes, job descriptions, and third-party files.',
      'Access may be suspended for abuse, unauthorized access attempts, or material violation of the service limits. Service availability, rate limits, and integrations may change as the product evolves.',
      'To the maximum extent permitted by law, the service is provided "as is" without warranties of merchantability, fitness for a particular purpose, or non-infringement.'
    ]
  },
  security: {
    title: 'Security & Compliance',
    paragraphs: [
      'Polaris is designed with server-side authentication, role-based application flows, and configurable API-backed integrations. Secrets should be supplied via environment variables and never committed to source control.',
      'Data minimization is a default principle: the product truncates screening context where practical and exposes retention-related controls in workspace settings. Customers should align those settings with internal policy before production use.',
      'Compliance readiness depends on the customer deployment, hosting posture, and configured vendors. Before production rollout, validate encryption, access controls, audit logging, backup handling, and vendor data-processing terms.',
      'Security reviews should include dependency scanning, secrets scanning, and review of AI vendor usage. Polaris does not claim certification unless explicitly contracted and documented for a specific deployment.'
    ]
  },
  about: {
    title: 'About Polaris',
    paragraphs: [
      'Polaris is a recruiting workflow platform built to help teams screen candidate resumes, surface verification signals, and organize review decisions in one place.',
      'The product combines text extraction, candidate profile parsing, deterministic scoring, and AI-assisted explanations to support faster first-pass review.',
      'Its primary use case is high-volume screening where recruiters need a consistent way to compare candidates while still reviewing the underlying evidence.'
    ]
  },
  faq: {
    title: 'Frequently Asked Questions',
    items: [
      { q: 'Is candidate data stored permanently?', a: 'No. Data retention is controlled through workspace settings and should be configured by the account administrator according to internal policy.' },
      { q: 'How does the fit score work?', a: 'The fit score is a hybrid output that combines template alignment, parsed resume evidence, authenticity checks, and AI-assisted scoring where enabled.' },
      { q: 'Can Polaris be used for compliance-sensitive hiring?', a: 'It can support compliance-sensitive workflows, but customers must validate legal obligations, review outputs for bias, and perform their own policy checks before relying on the product in production.' }
    ]
  },
  contact: {
    title: 'Contact Polaris',
    paragraphs: [
      'For implementation questions, security reviews, and procurement discussions, contact the Polaris team through the support or sales channels exposed in the app.',
      'If you are evaluating the product for an enterprise deployment, we recommend reviewing access controls, data retention, and AI vendor requirements before rollout.'
    ]
  }
};

function PolarisMark({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
      <rect width="32" height="32" rx="9" fill="#0a0a0a" stroke="rgba(255,255,255,0.1)"/>
      <path d="M16 6 L18.5 13.5 L26 16 L18.5 18.5 L16 26 L13.5 18.5 L6 16 L13.5 13.5 Z" fill="url(#p-grad)"/>
      <defs>
        <linearGradient id="p-grad" x1="6" y1="6" x2="26" y2="26" gradientUnits="userSpaceOnUse">
          <stop stopColor="#60A5FA" />
          <stop offset="1" stopColor="#8B5CF6" />
        </linearGradient>
      </defs>
    </svg>
  );
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem('polaris_token') || '');
  const [user, setUser] = useState(() => {
    const u = localStorage.getItem('polaris_user');
    return u ? JSON.parse(u) : null;
  });

  const [activePage, setActivePage] = useState('landing');
  const [isBlindMode, setIsBlindMode] = useState(() => (localStorage.getItem('polaris-blind') === 'true'));
  const [roleTemplate, setRoleTemplate] = useState(() => localStorage.getItem('polaris-template') || 'general');
  const [driveClientId, setDriveClientId] = useState('');
  const [driveApiKey, setDriveApiKey] = useState('');

  const [jdText, setJdText] = useState(() => localStorage.getItem('polaris-jd-text') || DEFAULT_JD);
  const [jdFile, setJdFile] = useState(null);
  const [jdFileName, setJdFileName] = useState(() => localStorage.getItem('polaris-jd-filename') || '');
  const [strictnessLevel, setStrictnessLevel] = useState(() => localStorage.getItem('polaris-strictness') || 'Standard Assessment');
  const [activeCopilotCandidate, setActiveCopilotCandidate] = useState(null);
  const [queue, setQueue] = useState([]);
  const queueRef = useRef([]);
  useEffect(() => {
    queueRef.current = queue;
  }, [queue]);
  const [results, setResults] = usePersistentState('polaris-results', []);
  const [history, setHistory] = useState([]);

  const [isRanking, setIsRanking] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const isPausedRef = useRef(false);
  useEffect(() => { isPausedRef.current = isPaused; }, [isPaused]);
  const abortRef = useRef(null);
  const [progress, setProgress] = useState({ current: 0, total: 0, startTime: null });
  const [errorLog, setErrorLog] = useState([]);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [settingsTab, setSettingsTab] = useState('workspace');
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [viewMode, setViewMode] = useState(() => localStorage.getItem('polaris-viewmode') || 'grid');
  const [filterRec, setFilterRec] = useState(() => localStorage.getItem('polaris-filter-rec') || 'All');
  const [sortBy, setSortBy] = useState(() => localStorage.getItem('polaris-sort-by') || 'score-desc');
  const [searchQuery, setSearchQuery] = useState(() => localStorage.getItem('polaris-search-query') || '');
  const [compareIds, setCompareIds] = useState([]);
  const [templatesList, setTemplatesList] = useState([]);

  const fileInputRef = useRef(null);
  const jdInputRef = useRef(null);

  // Set Auth header on api
  useEffect(() => {
    if (token) {
      api.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      localStorage.setItem('polaris_token', token);
    } else {
      delete api.defaults.headers.common['Authorization'];
      localStorage.removeItem('polaris_token');
    }
  }, [token]);

  // Protected routes check
  useEffect(() => {
    if (!token && ['dashboard', 'ingest'].includes(activePage)) {
      setActivePage('landing');
    }
  }, [token, activePage]);

  // Google auth message listener
  useEffect(() => {
    const handleAuthSuccess = (e) => {
      if (e.data?.type === 'GOOGLE_AUTH_SUCCESS') {
        toast.success("Google account connected successfully!");
      }
    };
    window.addEventListener('message', handleAuthSuccess);
    return () => window.removeEventListener('message', handleAuthSuccess);
  }, []);


  useEffect(() => {
    if (user) {
      localStorage.setItem('polaris_user', JSON.stringify(user));
    } else {
      localStorage.removeItem('polaris_user');
    }
  }, [user]);

  // Load templates list and server-side config on mount
  useEffect(() => {
    axios.get(`${API_BASE}/api/config`)
      .then(res => {
        setDriveClientId(res.data.google_drive_client_id || '');
        setDriveApiKey(res.data.google_picker_api_key || '');
      })
      .catch(err => {
        console.error("Failed to load server configuration keys:", err);
      });

    axios.get(`${API_BASE}/api/templates`)
      .then(res => {
        setTemplatesList(res.data);
      })
      .catch(err => {
        console.error("Failed to load templates list:", err);
      });
  }, []);

  useEffect(() => {
    localStorage.setItem('polaris-blind', isBlindMode);
    localStorage.setItem('polaris-template', roleTemplate);
    localStorage.setItem('polaris-jd-text', jdText);
    localStorage.setItem('polaris-viewmode', viewMode);
    localStorage.setItem('polaris-jd-filename', jdFileName);
    localStorage.setItem('polaris-strictness', strictnessLevel);
    localStorage.setItem('polaris-filter-rec', filterRec);
    localStorage.setItem('polaris-sort-by', sortBy);
    localStorage.setItem('polaris-search-query', searchQuery);
  }, [isBlindMode, roleTemplate, jdText, viewMode, jdFileName, strictnessLevel, filterRec, sortBy, searchQuery]);

  // Sync keyboard escape
  useEffect(() => {
    const h = e => {
      if (e.key !== 'Escape') return;
      if (isSettingsOpen) setIsSettingsOpen(false);
      if (isSidebarOpen) setIsSidebarOpen(false);
      if (activeCopilotCandidate) setActiveCopilotCandidate(null);
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, [isSettingsOpen, isSidebarOpen, activeCopilotCandidate]);

  const handleLogin = (accessToken, userProfile) => {
    setToken(accessToken);
    setUser(userProfile);
    setActivePage('dashboard');
  };

  const handleLogout = () => {
    setToken('');
    setUser(null);
    setResults([]);
    setActivePage('landing');
    toast.success('Logged out successfully');
  };

  const fetchHistory = async () => {
    if (!token) return;
    try {
      const res = await axios.get(`${API_BASE}/api/history`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setHistory(res.data);
    } catch (e) {
      console.error("Failed to fetch history:", e);
    }
  };

  useEffect(() => {
    if (token) {
      fetchHistory();
    }
  }, [token]);

  // Drive picker
  const [openDrivePicker, authRes] = useDrivePicker();
  const authResRef = useRef(null);
  useEffect(() => { authResRef.current = authRes; }, [authRes]);

  const triggerDrivePicker = () => {
    if (!driveClientId || !driveApiKey) { toast.error('Configure Google Drive in Settings.'); setIsSettingsOpen(true); return; }
    openDrivePicker({
      clientId: driveClientId, developerKey: driveApiKey, viewId: 'DOCS',
      viewMimeTypes: 'application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain',
      customScopes: ['https://www.googleapis.com/auth/drive.readonly'],
      multiselect: true, supportDrives: true,
      callbackFunction: async (data) => {
        if (data.action !== 'picked') return;
        setIsProcessing(true);
        try {
          const t = authResRef.current?.access_token;
          if (!t) throw new Error('No auth token');
          const fetched = await Promise.all(data.docs.map(async doc => {
            const res = await fetch(`https://www.googleapis.com/drive/v3/files/${doc.id}?alt=media`, { headers: { Authorization: `Bearer ${t}` } });
            if (!res.ok) throw new Error(`Failed: ${doc.name}`);
            return new File([await res.blob()], doc.name, { type: doc.mimeType });
          }));
          addFilesToQueue(fetched);
        } catch (e) { toast.error(e.message); }
        setIsProcessing(false);
      }
    });
  };


  
  const addFilesToQueue = (newFiles) => {
    const newItems = Array.from(newFiles).map(file => ({
      id: Math.random().toString(36).substring(7) + '-' + Date.now(),
      file: file,
      name: file.name,
      status: 'Queued',
      error: null
    }));
    setQueue(prev => {
      const updated = [...prev, ...newItems];
      queueRef.current = updated;
      return updated;
    });
    toast.success(`${newItems.length} file(s) added to queue`);
  };

  const processFiles = async () => {
    if (isProcessing) return;
    
    const queuedItems = queueRef.current.filter(x => x.status === 'Queued');
    if (queuedItems.length === 0) {
      toast.error('No resumes queued to screen.');
      return;
    }

    setIsProcessing(true);
    setIsPaused(false);
    isPausedRef.current = false;
    abortRef.current = new AbortController();

    const totalQueued = queuedItems.length;
    setProgress({ current: 0, total: totalQueued, startTime: Date.now() });

    try {
      // 1. Mark items as processing in local state
      setQueue(prev => prev.map(x => x.status === 'Queued' ? { ...x, status: 'Processing' } : x));

      // 2. Call the batch screen API
      const files = queuedItems.map(x => x.file);
      const batchData = await screenBatchResumes(
        files,
        roleTemplate,
        jdFile,
        jdText,
        abortRef.current?.signal
      );

      const batchId = batchData.batch_id;

      // 3. Start Polling status
      while (true) {
        if (abortRef.current?.signal.aborted) {
          throw new DOMException('Aborted', 'AbortError');
        }

        const statusData = await getBatchStatus(batchId, abortRef.current?.signal);
        
        // Map queue items to their statuses from backend batch
        const resumesStatus = statusData.resumes || []; // list of {filename, status, result, error}
        
        setQueue(prev => {
          let updated = [...prev];
          resumesStatus.forEach(r => {
            const index = updated.findIndex(x => x.name === r.filename && ['Processing', 'Queued'].includes(x.status));
            if (index !== -1) {
              const statusMap = {
                'queued': 'Queued',
                'processing': 'Processing',
                'completed': 'Completed',
                'failed': 'Failed'
              };
              updated[index] = {
                ...updated[index],
                status: statusMap[r.status] || 'Processing',
                error: r.error
              };
            }
          });
          queueRef.current = updated;
          return updated;
        });

        // Add completed and failed results to the list of results
        const finishedResumes = resumesStatus.filter(r => r.status === 'completed' || r.status === 'failed');
        
        setResults(prev => {
          let updated = [...prev];
          finishedResumes.forEach(r => {
            const exists = updated.some(x => x.filename === r.filename);
            if (!exists) {
              const item = queuedItems.find(x => x.name === r.filename);
              let finalResult = null;
              if (r.status === 'failed') {
                finalResult = { error: true, message: r.error, filename: r.filename, _id: item ? item.id : r.filename };
              } else if (r.result) {
                finalResult = { ...r.result, _id: item ? item.id : r.filename };
              }
              if (finalResult) updated.push(finalResult);
            }
          });
          return updated;
        });

        // Update progress
        const completedCount = resumesStatus.filter(r => ['completed', 'failed'].includes(r.status)).length;
        setProgress(p => ({ ...p, current: Math.min(completedCount, p.total) }));

        // Check if all done
        if (statusData.status === 'completed') {
          // Automatically save session to history if logged in
          if (token) {
            try {
              const batchResults = statusData.resumes
                .filter(r => r.status === 'completed' && r.result)
                .map(r => {
                  const item = queuedItems.find(x => x.name === r.filename);
                  return { ...r.result, _id: item ? item.id : r.filename };
                });
              
              if (batchResults.length > 0) {
                await axios.post(`${API_BASE}/api/history/save`, {
                  job_description: jdText,
                  template_id: roleTemplate,
                  results_json: JSON.stringify(batchResults)
                }, {
                  headers: { Authorization: `Bearer ${token}` }
                });
                fetchHistory();
              }
            } catch (e) {
              console.error("Failed to auto-save history session:", e);
            }
          }
          break;
        }

        // Wait 1 second before next poll
        await sleep(1000);
      }
    } catch (err) {
      if (err.name === 'AbortError' || err.name === 'CanceledError' || err.message === 'canceled') {
        toast.error('Screening stopped');
        return;
      }
      toast.error(err.message || 'Batch screening failed.');
      setQueue(prev => {
        const updated = prev.map(x => x.status === 'Processing' ? { ...x, status: 'Failed', error: err.message || 'Batch screening failed.' } : x);
        queueRef.current = updated;
        return updated;
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const cancelProcessing = () => {
    if (abortRef.current) {
      abortRef.current.abort();
    }
    setIsProcessing(false);
    setQueue(prev => {
      const updated = prev.map(x => x.status === 'Processing' ? { ...x, status: 'Queued' } : x);
      queueRef.current = updated;
      return updated;
    });
    toast.error('Screening stopped');
  };

  const retryItem = (itemId) => {
    setQueue(prev => {
      const updated = prev.map(item => item.id === itemId ? { ...item, status: 'Queued', error: null } : item);
      queueRef.current = updated;
      setTimeout(() => {
        processFiles();
      }, 0);
      return updated;
    });
  };

  const removeResult = (id) => {
    setResults(prev => prev.filter(r => r._id !== id));
    setQueue(prev => {
      const updated = prev.filter(x => x.id !== id);
      queueRef.current = updated;
      return updated;
    });
  };

  const purgeAll = () => toast(t => (
    <div style={{ display:'flex', flexDirection:'column', gap:'0.5rem' }}>
      <b>Delete all {results.length} results?</b>
      <div style={{ display:'flex', gap:'0.5rem', justifyContent:'flex-end' }}>
        <button className="btn btn-secondary" onClick={() => toast.dismiss(t.id)}>Cancel</button>
        <button className="btn btn-secondary danger" onClick={() => { setResults([]); toast.dismiss(t.id); toast.success('Cleared'); }}>Delete All</button>
      </div>
    </div>
  ), { duration: 6000 });

  const [isExportOpen, setIsExportOpen] = useState(false);

  const downloadLocalCSV = (candidates) => {
    if (!candidates || !candidates.length) return;
    
    const headers = [
      "Candidate Name", "Email", "Phone", "Location", "Current Role",
      "Years Experience", "Education", "Overall Score", "Shortlist Recommendation",
      "Hiring Risk Level", "Verification Risk Level", "Key Strengths", "Key Concerns"
    ];
    
    const rows = candidates.map(c => {
      let concerns = "";
      const concerns_list = c.hiring_risk_factors || [];
      if (Array.isArray(concerns_list) && concerns_list.length && typeof concerns_list[0] === 'object') {
        concerns = concerns_list.map(rf => `[${rf.severity || 'LOW'}] ${rf.factor}: ${rf.details}`).join(', ');
      } else {
        concerns = (c.gaps || c.red_flags || []).join(', ');
      }
      
      const strengths = Array.isArray(c.key_strengths) ? c.key_strengths.join(', ') : (c.key_strengths || '');
      
      return [
        c.candidate_name || "N/A",
        c.email || "N/A",
        c.phone || "N/A",
        c.location || "N/A",
        c.current_role || "N/A",
        c.years_experience || 0,
        c.education || "N/A",
        c.overall_score || 0,
        c.shortlist_recommendation || "Maybe",
        c.hiring_risk_level || "Low Risk",
        c.verification_risk_level || "Low Risk",
        strengths,
        concerns
      ];
    });
    
    const csvContent = [
      headers.join(','),
      ...rows.map(row => row.map(val => {
        const strVal = String(val).replace(/"/g, '""');
        return `"${strVal}"`;
      }).join(','))
    ].join('\n');
    
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.setAttribute("href", url);
    link.setAttribute("download", `polaris_export_${new Date().toISOString().slice(0,10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const exportToGoogleSheets = async () => {
    if (!filteredResults.length) { toast.error('Nothing to export.'); return; }
    const toastId = toast.loading('Exporting to Google Sheets...');
    try {
      const data = await exportCandidates(filteredResults);
      toast.dismiss(toastId);
      if (data.success) {
        toast.success(
          <span>Export successful! <a href={data.sheet_url} target="_blank" rel="noreferrer" style={{color: 'white', textDecoration:'underline'}}>Open Sheet</a></span>,
          { duration: 8000 }
        );
      } else {
        throw new Error('Export returned success: false');
      }
    } catch (err) {
      toast.dismiss(toastId);
      toast.error('Google Sheets export failed. Initiating fallback CSV download...');
      console.error(err);
      downloadLocalCSV(filteredResults);
    }
  };

  const toggleCompare = (id) => {
    setCompareIds(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);
  };

  const handleRank = async () => {
    if (!results.length) return;
    setIsRanking(true);
    try {
      const data = await rankCandidates(results);
      if (data.ranked_candidates) setResults(data.ranked_candidates);
    } catch (e) { console.error("Ranking failed", e); }
    finally { setIsRanking(false); }
  };

  const filteredResults = useMemo(() => {
    let res = results.filter(r => {
      if (r.error) return true; // Always show errors
      if (filterRec === 'Shortlist' && !['Strong Hire','Hire','Maybe'].includes(r.shortlist_recommendation)) return false;
      if (filterRec !== 'All' && filterRec !== 'Shortlist' && r.shortlist_recommendation !== filterRec) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        if (!(r.candidate_name||'').toLowerCase().includes(q) && !(r.current_role||'').toLowerCase().includes(q)) return false;
      }
      return true;
    });
    res.sort((a, b) => {
      if (a.error && !b.error) return -1; // Bring errors to top
      if (!a.error && b.error) return 1;
      if (sortBy === 'score-desc') return (b.overall_score||0) - (a.overall_score||0);
      if (sortBy === 'score-asc')  return (a.overall_score||0) - (b.overall_score||0);
      if (sortBy === 'name')       return (a.candidate_name||'').localeCompare(b.candidate_name||'');
      return 0;
    });
    return res;
  }, [results, filterRec, searchQuery, sortBy]);

  const stats = useMemo(() => {
    const valid = results.filter(r => !r.error);
    
    const strongHires = results.filter(r => r.shortlist_recommendation === 'Strong Hire').length;
    const hires = results.filter(r => r.shortlist_recommendation === 'Hire').length;
    const maybes = results.filter(r => r.shortlist_recommendation === 'Maybe').length;
    const rejects = results.filter(r => r.shortlist_recommendation === 'Reject').length;
    
    const missingKwsCount = {};
    valid.forEach(r => {
      (r.missing_keywords || []).forEach(kw => {
        const clean = String(kw).toLowerCase().trim();
        if (clean) {
          missingKwsCount[clean] = (missingKwsCount[clean] || 0) + 1;
        }
      });
    });
    const sortedKws = Object.entries(missingKwsCount)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 3)
      .map(x => x[0].toUpperCase());

    const risksCount = {};
    valid.forEach(r => {
      (r.hiring_risk_factors || []).forEach(rf => {
        const f = rf.factor || '';
        if (f) {
          risksCount[f] = (risksCount[f] || 0) + 1;
        }
      });
      (r.verification_reasons || []).forEach(reason => {
        const clean = String(reason).replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        if (clean) {
          risksCount[clean] = (risksCount[clean] || 0) + 1;
        }
      });
    });
    const sortedRisks = Object.entries(risksCount)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 3)
      .map(x => x[0]);

    return {
      total: valid.length,
      strongHires,
      hires,
      maybes,
      rejects,
      avg: valid.length ? Math.round(valid.reduce((a,r) => a+(r.overall_score||0),0)/valid.length) : 0,
      topSkillGaps: sortedKws,
      highestRiskAreas: sortedRisks
    };
  }, [results]);

  // Page Routing Logic
  if (activePage === 'landing') {
    return (
      <IntroPage 
        onGetStarted={() => {
          if (token) {
            setActivePage('dashboard');
          } else {
            setActivePage('login');
          }
        }}
        onShowPricing={() => setActivePage('pricing')}
        onBookDemo={() => {
          toast.success("Thanks - our team will follow up within 24 hours.");
        }}
        onShowPage={(page) => setActivePage(page)}
      />
    );
  }

  if (activePage === 'login') {
    return <AuthPage onLogin={handleLogin} />;
  }

  if (activePage === 'pricing') {
    return (
      <PricingPage 
        onBackToDashboard={() => setActivePage(token ? 'dashboard' : 'landing')} 
        onBookDemo={() => {
          toast.success("Thanks - our team will follow up within 24 hours.");
        }}
      />
    );
  }

  if (['privacy', 'terms', 'security', 'about', 'faq', 'contact'].includes(activePage)) {
    const page = STATIC_PAGES[activePage];
    return (
      <div style={{ maxWidth: '800px', margin: '4rem auto', padding: '2.5rem', color: '#f8fafc', background: 'rgba(15, 23, 42, 0.4)', borderRadius: '16px', border: '1px solid rgba(255, 255, 255, 0.08)', fontFamily: 'Inter, sans-serif', boxShadow: '0 20px 25px -5px rgb(0 0 0 / 0.5)' }}>
        <button onClick={() => setActivePage(token ? 'dashboard' : 'landing')} style={{ background: 'none', border: 'none', color: '#3b82f6', cursor: 'pointer', marginBottom: '2rem', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '0.25rem', fontWeight: 500 }}>← Back</button>
        <div>
          <h1 style={{ marginBottom: '1.25rem', fontSize: '2.2rem', fontWeight: 700 }}>{page.title}</h1>
          {page.paragraphs?.map((p) => (
            <p key={p} style={{ color: '#94a3b8', lineHeight: 1.7, fontSize: '0.95rem', marginTop: '1rem' }}>{p}</p>
          ))}
          {page.items && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', marginTop: '1.5rem' }}>
              {page.items.map((item) => (
                <div key={item.q}>
                  <h4 style={{ color: '#fff', fontSize: '1.1rem', marginBottom: '0.5rem' }}>{item.q}</h4>
                  <p style={{ color: '#94a3b8', lineHeight: 1.6 }}>{item.a}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }
  // Dashboard Page (authenticated)
  return (
    <div className="app-shell">
      <Toaster position="bottom-right" toastOptions={{ style: { background: 'rgba(20,20,20,0.95)', color: 'var(--text-1)', border: '1px solid var(--border-2)', fontSize: '0.85rem', backdropFilter: 'blur(12px)' } }} />

      {isSidebarOpen && (
        <div className="sidebar-backdrop visible" onClick={() => setIsSidebarOpen(false)} aria-hidden="true" />
      )}

      {/* ── Settings Modal ── */}
      {isSettingsOpen && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setIsSettingsOpen(false)}>
          <div className="modal settings-modal" role="dialog" aria-modal="true" style={{ maxWidth: '850px', width: '90%', height: '80vh' }}>
            <div className="modal-header">
              <h2>Workspace Settings</h2>
              <button className="btn btn-ghost" onClick={() => setIsSettingsOpen(false)}><IconX size={16}/></button>
            </div>
            
            <div className="settings-shell" style={{ display: 'flex', flex: 1, minHeight: 0 }}>
              {/* Sidebar Navigation */}
              <div className="settings-sidebar" style={{ width: '220px', borderRight: '1px solid var(--border-subtle)', padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '0.25rem', background: 'rgba(255,255,255,0.01)' }}>
                {[
                  { id: 'workspace', label: 'Workspace' },
                  { id: 'analysis', label: 'Analysis' },
                  { id: 'templates', label: 'Templates' },
                  { id: 'integrations', label: 'Integrations' },
                  { id: 'security', label: 'Security' },
                  { id: 'advanced', label: 'Advanced' }
                ].map(tab => (
                  <button 
                    key={tab.id} 
                    className={`settings-nav-btn ${settingsTab === tab.id ? 'active' : ''}`}
                    onClick={() => setSettingsTab(tab.id)}
                    style={{
                      textAlign: 'left', padding: '0.6rem 0.85rem', background: 'transparent',
                      border: 'none', borderRadius: 'var(--r-md)', cursor: 'pointer',
                      fontSize: '0.85rem', fontWeight: 550, color: settingsTab === tab.id ? 'var(--blue)' : 'var(--text-2)',
                      backgroundColor: settingsTab === tab.id ? 'var(--blue-subtle)' : 'transparent',
                      transition: 'all 0.15s ease'
                    }}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              {/* Settings Form Body */}
              <div className="settings-content" style={{ flex: 1, padding: '1.75rem 2.25rem', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                {settingsTab === 'workspace' && (
                  <div className="settings-section">
                    <div className="settings-card-stripe">
                      <div className="settings-card-stripe-header">
                        <h3 className="settings-card-stripe-title">Workspace Profile</h3>
                        <p className="settings-card-stripe-desc">Manage your organization's workspace name, region, and details.</p>
                      </div>
                      <div className="settings-card-stripe-body">
                        <div className="input-group">
                          <label className="input-label" style={{ fontSize: '0.8rem', fontWeight: 600, color: 'white' }}>Organization Name</label>
                          <input className="input" placeholder="Enter organization name" defaultValue="Polaris Workspace" style={{ width: '100%' }} />
                        </div>
                        <div className="input-group" style={{ marginTop: '1rem' }}>
                          <label className="input-label" style={{ fontSize: '0.8rem', fontWeight: 600, color: 'white' }}>Default Assessment Region</label>
                          <select className="select" style={{ width: '100%' }}>
                            <option>Asia Pacific (Mumbai)</option>
                            <option>US East (N. Virginia)</option>
                            <option>Europe (Frankfurt)</option>
                          </select>
                        </div>
                      </div>
                      <div className="settings-card-stripe-footer">
                        <span>Organization details are shared with team administrators only.</span>
                      </div>
                    </div>

                    <div className="settings-card-stripe">
                      <div className="settings-card-stripe-header">
                        <h3 className="settings-card-stripe-title">Reporting & Exports</h3>
                        <p className="settings-card-stripe-desc">Select the default parameters for generated screening reports and CSV files.</p>
                      </div>
                      <div className="settings-card-stripe-body">
                        <div className="input-group">
                          <label className="input-label" style={{ fontSize: '0.8rem', fontWeight: 600, color: 'white' }}>Spreadsheet Field Separator</label>
                          <select className="select" style={{ width: '100%' }}>
                            <option>Comma (Standard CSV)</option>
                            <option>Semicolon</option>
                            <option>Tab (TSV)</option>
                          </select>
                        </div>
                        
                        <div className="input-group" style={{ marginTop: '1.25rem' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.82rem', color: 'var(--text-2)' }}>
                            <input type="checkbox" style={{ width: 'auto', cursor: 'pointer' }} /> 
                            <span>Automatically push completed screenings to connected cloud sheets</span>
                          </div>
                        </div>
                      </div>
                      <div className="settings-card-stripe-footer">
                        <span>CSV fields will follow standard UTF-8 text encoding.</span>
                      </div>
                    </div>
                  </div>
                )}

                {settingsTab === 'analysis' && (
                  <div className="settings-section">
                    <div className="settings-card-stripe">
                      <div className="settings-card-stripe-header">
                        <h3 className="settings-card-stripe-title">Evaluation Anonymization</h3>
                        <p className="settings-card-stripe-desc">Toggle blind mode parameters to eliminate cognitive bias from candidate reviews.</p>
                      </div>
                      <div className="settings-card-stripe-body" style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                        <div style={{ paddingRight: '1rem' }}>
                          <div style={{ fontWeight: 600, color: 'white', fontSize: '0.85rem' }}>Blind Evaluation Mode</div>
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', marginTop: '0.25rem', lineHeight: 1.4 }}>Redact personal identifiable information (PII) like names, locations, and contact info from card previews to enforce objective screening.</div>
                        </div>
                        <button className={`btn ${isBlindMode ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setIsBlindMode(b => !b)} style={{ flexShrink: 0, fontSize: '0.8rem' }}>
                          {isBlindMode ? '🙈 Enabled' : '👁 Disabled'}
                        </button>
                      </div>
                      <div className="settings-card-stripe-footer">
                        <span>Anonymization does not modify original files, only dashboard views.</span>
                      </div>
                    </div>
                    
                    <div className="settings-card-stripe">
                      <div className="settings-card-stripe-header">
                        <h3 className="settings-card-stripe-title">Screening Strictness</h3>
                        <p className="settings-card-stripe-desc">Set the target strictness level for scoring timeline consistency and experience.</p>
                      </div>
                      <div className="settings-card-stripe-body">
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                          {['Standard Assessment', 'Strict Verification', 'Maximum Rigor'].map(lvl => (
                            <button 
                              key={lvl} 
                              className={`btn btn-secondary ${lvl === strictnessLevel ? 'active' : ''}`} 
                              onClick={() => setStrictnessLevel(lvl)}
                              style={{ fontSize: '0.75rem', padding: '0.5rem 0.75rem', flex: 1 }}
                            >
                              {lvl}
                            </button>
                          ))}
                        </div>
                      </div>
                      <div className="settings-card-stripe-footer">
                        <span>Higher strictness triggers heavier penalties for unverifiable claims or short tenures.</span>
                      </div>
                    </div>
                  </div>
                )}

                {settingsTab === 'templates' && (() => {
                  const activeTemplateObj = templatesList.find(t => t.id === roleTemplate);
                  return (
                    <div className="settings-section">
                      <div className="settings-card-stripe">
                        <div className="settings-card-stripe-header">
                          <h3 className="settings-card-stripe-title">Active Assessment Rubric</h3>
                          <p className="settings-card-stripe-desc">Set the target template category to customize the screening criteria.</p>
                        </div>
                        <div className="settings-card-stripe-body">
                          <TemplatePicker selectedTemplate={roleTemplate} onSelect={setRoleTemplate} />
                          
                          {activeTemplateObj && (
                            <div style={{
                              background: 'rgba(255, 255, 255, 0.01)',
                              border: '1px solid var(--border-subtle)',
                              borderRadius: '8px',
                              padding: '1.25rem',
                              marginTop: '1.25rem',
                              display: 'flex',
                              flexDirection: 'column',
                              gap: '1rem'
                            }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem' }}>
                                <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-1)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                  <IconBrain size={14} style={{ color: 'var(--blue)' }} />
                                  <span>Hiring Playbook: {activeTemplateObj.label}</span>
                                </span>
                                <button
                                  type="button"
                                  className="btn btn-secondary"
                                  style={{ fontSize: '0.75rem', padding: '0.25rem 0.5rem', borderRadius: '4px' }}
                                  onClick={() => {
                                    const mustHaveLines = (activeTemplateObj.must_haves || []).map(s => `• ${s}`).join('\n');
                                    const preferredLines = (activeTemplateObj.preferred || []).map(s => `• ${s}`).join('\n');
                                    const focusLines = (activeTemplateObj.interview_focus || []).map(s => `• ${s}`).join('\n');
                                    
                                    const defaultJdText = [
                                      `${activeTemplateObj.label} Role Description`,
                                      `Minimum Experience: ${activeTemplateObj.min_exp || 3}+ years`,
                                      ``,
                                      `REQUIRED SKILLS & MUST-HAVES:`,
                                      mustHaveLines || `• Core domain expertise`,
                                      ``,
                                      `PREFERRED SKILLS:`,
                                      preferredLines || `• Strong technical capabilities`,
                                      ``,
                                      `KEY INTERVIEW FOCUS AREAS:`,
                                      focusLines || `• General problem solving`
                                    ].join('\n');
                                    
                                    setJdText(defaultJdText);
                                    setJdFile(null);
                                    setJdFileName('');
                                    toast.success(`Default playbook Job Description applied for ${activeTemplateObj.label}!`);
                                  }}
                                >
                                  Apply Playbook JD
                                </button>
                              </div>

                              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', fontSize: '0.78rem' }}>
                                <div>
                                  <div style={{ fontWeight: 600, color: 'var(--text-1)', marginBottom: '0.25rem' }}>Must-Have Skills</div>
                                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
                                    {(activeTemplateObj.must_haves || []).map(s => (
                                      <span key={s} className="pill" style={{ background: 'var(--bg-hover)', color: 'var(--text-1)', borderColor: 'var(--border)' }}>{s}</span>
                                    ))}
                                    {(!activeTemplateObj.must_haves || activeTemplateObj.must_haves.length === 0) && <span style={{ color: 'var(--text-3)', fontStyle: 'italic' }}>None listed</span>}
                                  </div>
                                </div>

                                <div>
                                  <div style={{ fontWeight: 600, color: 'var(--text-1)', marginBottom: '0.25rem' }}>Preferred Skills</div>
                                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem' }}>
                                    {(activeTemplateObj.preferred || []).map(s => (
                                      <span key={s} className="pill" style={{ background: 'var(--blue-subtle)', color: 'var(--blue)', borderColor: 'var(--blue-border)' }}>{s}</span>
                                    ))}
                                    {(!activeTemplateObj.preferred || activeTemplateObj.preferred.length === 0) && <span style={{ color: 'var(--text-3)', fontStyle: 'italic' }}>None listed</span>}
                                  </div>
                                </div>
                              </div>

                              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', fontSize: '0.78rem', borderTop: '1px solid var(--border-subtle)', paddingTop: '0.75rem' }}>
                                <div>
                                  <div style={{ fontWeight: 600, color: 'var(--yellow)', marginBottom: '0.25rem' }}>Red Flags to Watch</div>
                                  <ul style={{ paddingLeft: '1rem', margin: 0, color: 'var(--text-3)' }}>
                                    {(activeTemplateObj.red_flags || []).map((f, i) => (
                                      <li key={i}>{f}</li>
                                    ))}
                                    {(!activeTemplateObj.red_flags || activeTemplateObj.red_flags.length === 0) && <li>No specific red flags defined</li>}
                                  </ul>
                                </div>

                                <div>
                                  <div style={{ fontWeight: 600, color: 'var(--green)', marginBottom: '0.25rem' }}>Positive Hiring Signals</div>
                                  <ul style={{ paddingLeft: '1rem', margin: 0, color: 'var(--text-3)' }}>
                                    {(activeTemplateObj.hiring_signals || []).map((f, i) => (
                                      <li key={i}>{f}</li>
                                    ))}
                                    {(!activeTemplateObj.hiring_signals || activeTemplateObj.hiring_signals.length === 0) && <li>No specific signals defined</li>}
                                  </ul>
                                </div>
                              </div>
                            </div>
                          )}
                        </div>
                        <div className="settings-card-stripe-footer">
                          <span>Assessment weights automatically shift based on the selected rubric template.</span>
                        </div>
                      </div>

                      <div className="settings-card-stripe">
                        <div className="settings-card-stripe-header">
                          <h3 className="settings-card-stripe-title">Job Description (Evaluation Context)</h3>
                          <p className="settings-card-stripe-desc">Upload a document or edit raw text to calibrate the screening engine.</p>
                        </div>
                        <div className="settings-card-stripe-body">
                          <div style={{ display:'flex', gap:'0.5rem', marginBottom:'0.75rem' }}>
                            <input type="file" ref={jdInputRef} accept=".pdf,.docx,.txt" hidden onChange={async (e) => {
                              const file = e.target.files[0];
                              if (file) {
                                setJdFile(file);
                                setJdFileName(file.name);
                                const toastId = toast.loading(`Extracting job description: ${file.name}...`);
                                try {
                                  let text = '';
                                  if (file.type === "text/plain") {
                                    const reader = new FileReader();
                                    text = await new Promise((resolve) => {
                                      reader.onload = (evt) => resolve(evt.target.result);
                                      reader.readAsText(file);
                                    });
                                  } else {
                                    const res = await extractText(file);
                                    text = res.text;
                                  }
                                  setJdText(text);
                                  toast.success('Job description loaded successfully', { id: toastId });
                                } catch (err) {
                                  toast.error(`Failed to extract text: ${err.message}`, { id: toastId });
                                  setJdFile(null);
                                  setJdFileName('');
                                }
                              }
                            }} />
                            <button className="btn btn-secondary" onClick={() => jdInputRef.current.click()} style={{ fontSize:'0.8rem' }}>
                              <IconFile size={14} style={{ marginRight: '4px' }}/> {jdFileName ? jdFileName : 'Upload JD document'}
                            </button>
                            {(jdFile || jdFileName) && <button className="btn btn-secondary danger" onClick={() => { setJdFile(null); setJdFileName(''); setJdText(''); }}>Remove</button>}
                          </div>
                          <textarea className="input" rows={6} value={jdText} onChange={e => setJdText(e.target.value)} disabled={!!jdFile || !!jdFileName} placeholder="Paste job description text here…" style={{ opacity: (jdFile || jdFileName) ? 0.4 : 1, fontFamily: 'var(--font-mono)', fontSize: '0.8rem', width: '100%' }} />
                        </div>
                        <div className="settings-card-stripe-footer">
                          <span>This text acts as the ground-truth criteria. Extracted JD text persists across page reloads.</span>
                        </div>
                      </div>
                    </div>
                  );
                })()}

                {settingsTab === 'integrations' && (
                  <div className="settings-section">
                    <div>
                      <h3 style={{ fontSize: '1.2rem', marginBottom: '0.25rem', color: 'white' }}>Integrations & ATS Connections</h3>
                      <p style={{ color: 'var(--text-3)', fontSize: '0.8rem' }}>Connect third-party cloud directories to import candidate resumes from cloud folders.</p>
                    </div>

                    <div className="card-settings" style={{ border: '1px solid var(--border-subtle)', padding: '1.25rem', borderRadius: '8px', background: 'rgba(255,255,255,0.01)', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                      <h4 style={{ fontSize: '0.9rem', color: 'white', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        Google Cloud Integration
                      </h4>
                      <p style={{ color: 'var(--text-3)', fontSize: '0.78rem' }}>
                        Google Drive OAuth credentials are managed securely on the server side using the environment configuration keys `GOOGLE_DRIVE_CLIENT_ID` and `GOOGLE_PICKER_API_KEY`.
                      </p>
                      <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.25rem', fontSize: '0.75rem' }}>
                        <span style={{ color: driveClientId ? 'var(--green)' : 'var(--red)' }}>
                          ● OAuth Client ID: {driveClientId ? 'Configured' : 'Missing'}
                        </span>
                        <span style={{ color: driveApiKey ? 'var(--green)' : 'var(--red)' }}>
                          ● Developer API Key: {driveApiKey ? 'Configured' : 'Missing'}
                        </span>
                      </div>
                    </div>

                    {/* Empty State for other connections */}
                    <div style={{ border: '1px dashed var(--border-subtle)', padding: '1.5rem', borderRadius: '8px', textAlign: 'center', color: 'var(--text-3)', fontSize: '0.8rem' }}>
                      <IconSettings size={18} style={{ margin: '0 auto 0.5rem', opacity: 0.5 }} />
                      <span>Ashby, Greenhouse, and Workday integrations are available on the <b>Enterprise subscription tier</b>. Contact sales to activate.</span>
                    </div>
                  </div>
                )}

                {settingsTab === 'security' && (
                  <div className="settings-section">
                    <div>
                      <h3 style={{ fontSize: '1.2rem', marginBottom: '0.25rem', color: 'white' }}>Security, Compliance & Audits</h3>
                      <p style={{ color: 'var(--text-3)', fontSize: '0.8rem' }}>Monitor access tokens, compliance configurations, and security protocols.</p>
                    </div>

                    <div className="card-settings" style={{ border: '1px solid var(--border-subtle)', padding: '1.25rem', borderRadius: '8px', background: 'rgba(255,255,255,0.01)', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                      <div className="input-group">
                        <label className="input-label" style={{ fontSize: '0.8rem', color: 'var(--text-2)' }}>Authentication Context Status</label>
                        <input className="input" value={user?.auth_provider === 'google' ? 'Google OAuth Account Active' : 'Email/Password Credentials Active'} disabled style={{ width: '100%', opacity: 0.7 }} />
                      </div>
                      <div className="input-group">
                        <label className="input-label" style={{ fontSize: '0.8rem', color: 'var(--text-2)' }}>Client Session Rolling Expiry</label>
                        <input className="input" value="24 Hours (Automatic Token Invalidation)" disabled style={{ width: '100%', opacity: 0.7 }} />
                      </div>
                      <div className="input-group">
                        <label className="input-label" style={{ fontSize: '0.8rem', color: 'var(--text-2)' }}>Data Retention Period</label>
                        <select className="select" disabled style={{ width: '100%', opacity: 0.7 }}>
                          <option>In-Memory Only (Zero Data Retention)</option>
                          <option>30-Day Auto Purge (GDPR Compliant)</option>
                        </select>
                      </div>
                    </div>
                  </div>
                )}

                {settingsTab === 'advanced' && (
                  <div className="settings-section">
                    <div>
                      <h3 style={{ fontSize: '1.2rem', marginBottom: '0.25rem', color: 'white' }}>Advanced Preferences</h3>
                      <p style={{ color: 'var(--text-3)', fontSize: '0.8rem' }}>Perform maintenance operations and destructive actions on client-side state.</p>
                    </div>

                    <div className="card-settings" style={{ display:'flex', justifyContent:'space-between', alignItems:'center', background: 'rgba(239, 68, 68, 0.03)', padding: '1.25rem', borderRadius: '8px', border: '1px solid rgba(239, 68, 68, 0.15)' }}>
                      <div style={{ paddingRight: '1.5rem' }}>
                        <div style={{ fontWeight: 600, color: 'var(--red)', fontSize: '0.85rem' }}>Purge Local Screening Cache</div>
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-3)', marginTop: '0.25rem', lineHeight: 1.4 }}>Wipe all candidate screening records stored in the browser's persistent cache. This action is irreversible.</div>
                      </div>
                      <button className="btn btn-secondary danger" style={{ fontSize:'0.75rem', whiteSpace: 'nowrap', flexShrink: 0 }} onClick={() => { if(confirm('Factory reset local cache? This will clear all results.')) { setResults([]); toast.success('Cache cleared'); } }}>
                        Clear Cache
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="modal-footer" style={{ borderTop: '1px solid var(--border-subtle)', background: 'rgba(0,0,0,0.2)' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-3)' }}>Polaris Intelligence v1.0.0</span>
              <button className="btn btn-primary" onClick={() => setIsSettingsOpen(false)}>Save & Close</button>
            </div>
          </div>
        </div>
      )}

      {/* ── Sidebar ── */}
      <aside className={`sidebar-main ${isSidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-inner">

          <div className="brand-zone">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div className="brand-logo" onClick={() => setActivePage('landing')} style={{ cursor: 'pointer' }}>
                <PolarisMark size={32} />
                <div className="brand-wordmark">Polaris<em>.ai</em></div>
              </div>
              <button className="btn btn-ghost danger" style={{ fontSize: '0.75rem', padding: '4px 8px' }} onClick={handleLogout}>Logout</button>
            </div>
            <div className="brand-tagline">{user ? `Signed in as ${user.full_name || user.email}` : 'Resume Intelligence Platform'}</div>
          </div>

          {/* Navigation Tab Switcher */}
          <div className="sidebar-nav-tabs" style={{ padding: '0.25rem 0 0.75rem 0', display: 'flex', flexDirection: 'column', gap: '0.35rem', borderBottom: '1px solid var(--border-subtle)', marginBottom: '0.75rem' }}>
            <button 
              className={`sidebar-nav-tab-btn ${activePage === 'dashboard' ? 'active' : ''}`}
              onClick={() => setActivePage('dashboard')}
              style={{
                display: 'flex', alignItems: 'center', gap: '0.6rem', padding: '0.6rem 0.85rem',
                background: activePage === 'dashboard' ? 'var(--blue-subtle)' : 'transparent',
                border: 'none', borderRadius: 'var(--r-md)', cursor: 'pointer', textAlign: 'left',
                width: '100%', color: activePage === 'dashboard' ? 'var(--blue)' : 'var(--text-2)',
                fontSize: '0.85rem', fontWeight: 600, transition: 'all 0.15s ease'
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                <line x1="9" y1="3" x2="9" y2="21"/>
                <line x1="18" y1="9" x2="15" y2="9"/>
                <line x1="18" y1="15" x2="15" y2="15"/>
              </svg>
              Screening Dashboard
            </button>
            <button 
              className={`sidebar-nav-tab-btn ${activePage === 'ingest' ? 'active' : ''}`}
              onClick={() => setActivePage('ingest')}
              style={{
                display: 'flex', alignItems: 'center', gap: '0.6rem', padding: '0.6rem 0.85rem',
                background: activePage === 'ingest' ? 'var(--blue-subtle)' : 'transparent',
                border: 'none', borderRadius: 'var(--r-md)', cursor: 'pointer', textAlign: 'left',
                width: '100%', color: activePage === 'ingest' ? 'var(--blue)' : 'var(--text-2)',
                fontSize: '0.85rem', fontWeight: 600, transition: 'all 0.15s ease'
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
              </svg>
              Workspace & Ingestion
            </button>
          </div>

          <div className="sidebar-section">
            <div className="s-label"><span className="s-label-left">Upload Resumes</span></div>
            <div
              className={`dropzone ${isDragging ? 'active' : ''}`}
              role="button" tabIndex={0}
              onDragOver={e => { e.preventDefault(); setIsDragging(true); }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={e => { e.preventDefault(); setIsDragging(false); if (e.dataTransfer.files?.length) addFilesToQueue(e.dataTransfer.files); }}
              onClick={() => fileInputRef.current.click()}
              onKeyDown={e => (e.key === 'Enter' || e.key === ' ') && fileInputRef.current.click()}
            >
              <input type="file" multiple accept=".pdf,.docx,.txt" ref={fileInputRef} hidden onChange={e => addFilesToQueue(e.target.files)} />
              <IconUpload size={24} />
              <div className="dropzone-title">Drop files or click to browse</div>
              <div className="dropzone-sub">PDF · DOCX · TXT</div>
            </div>
            <button className="btn btn-secondary full" style={{ fontSize:'0.78rem' }} onClick={triggerDrivePicker}>
              <IconFile size={14}/> Google Drive Import
            </button>
          </div>

          <div className="sidebar-section grow">
            <div className="s-label">
              <span className="s-label-left">Queue ({queue.length})</span>
              {queue.length > 0 && <button className="btn btn-ghost" style={{ fontSize:'0.65rem' }} onClick={() => setQueue([])}>Clear</button>}
            </div>
            {queue.length === 0
              ? <div className="queue-empty">No files queued</div>
              : <div className="queue-list">
                  {queue.map((item) => (
                    <div key={item.id} className={`queue-item status-${item.status.toLowerCase()}`}>
                      <div className="queue-item-main" style={{ display: 'flex', flexDirection: 'column', flex: 1, minWidth: 0, gap: '0.15rem' }}>
                        <span className="queue-item-name" title={item.name}>{item.name}</span>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <span className={`status-tag ${item.status.toLowerCase()}`}>{item.status}</span>
                          {item.status === 'Failed' && (
                            <span className="queue-error-text" title={item.error} style={{ fontSize: '0.68rem', color: 'var(--red)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '120px' }}>
                              {item.error}
                            </span>
                          )}
                        </div>
                      </div>
                      <div className="queue-actions" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                        {item.status === 'Failed' && (
                          <button className="btn-retry-icon" onClick={() => retryItem(item.id)} title="Retry Screening" style={{ background: 'transparent', border: 'none', color: '#60a5fa', cursor: 'pointer', padding: '2px', display: 'flex', alignItems: 'center' }}>
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
                          </button>
                        )}
                        <span className="queue-remove" onClick={() => setQueue(p => p.filter(x => x.id !== item.id))}><IconX size={11}/></span>
                      </div>
                    </div>
                  ))}
                </div>
            }
          </div>

          {/* Saved screening history */}
          <div className="sidebar-section">
            <div className="s-label"><span>Saved History</span></div>
            <div className="history-list" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '140px', overflowY: 'auto' }}>
              {history.map(h => (
                <button 
                  key={h.id} 
                  className="history-item-btn" 
                  onClick={() => {
                    setResults(h.results);
                    setJdText(h.job_description || '');
                    setRoleTemplate(h.template_id || 'general');
                    toast.success("Loaded session from history");
                  }}
                  style={{
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid rgba(255,255,255,0.05)',
                    borderRadius: '6px',
                    padding: '0.5rem 0.75rem',
                    color: 'var(--text-2)',
                    fontSize: '0.78rem',
                    textAlign: 'left',
                    cursor: 'pointer',
                    width: '100%'
                  }}
                >
                  <div style={{ fontWeight: 600 }}>{h.template_id.toUpperCase()} Batch</div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-3)' }}>{new Date(h.created_at).toLocaleString()}</div>
                </button>
              ))}
              {history.length === 0 && <div style={{ fontSize: '0.75rem', color: 'var(--text-3)', fontStyle: 'italic' }}>No saved sessions yet</div>}
            </div>
          </div>

          {isProcessing && progress.total > 0 && (
            <div className="sidebar-section">
              <div className="progress-wrap">
                <div className="progress-meta">
                  <span>{progress.current}/{progress.total} screened</span>
                  <span>{progress.current > 0 && progress.startTime
                    ? `~${Math.round(((Date.now()-progress.startTime)/progress.current)*(progress.total-progress.current)/1000)}s left`
                    : 'Estimating…'}</span>
                </div>
                <div className="progress-track"><div className="progress-fill" style={{ width:`${(progress.current/progress.total)*100}%` }}/></div>
              </div>
            </div>
          )}

          <div className="sidebar-section">
            {isProcessing ? (
              <div style={{ display:'flex', gap:'0.5rem' }}>
                <button className="btn btn-secondary full" onClick={() => setIsPaused(p => !p)}>{isPaused ? '▶ Resume' : '⏸ Pause'}</button>
                <button className="btn btn-secondary danger" onClick={cancelProcessing}><IconX size={14}/> Stop</button>
              </div>
            ) : (
              <button className="btn btn-primary full lg" onClick={processFiles} disabled={queue.filter(x => x.status === 'Queued').length === 0}>
                <IconZap size={16}/> Screen {queue.filter(x => x.status === 'Queued').length > 0 ? `${queue.filter(x => x.status === 'Queued').length} Resume${queue.filter(x => x.status === 'Queued').length>1?'s':''}` : 'Resumes'}
              </button>
            )}
            <button className="btn btn-secondary full" onClick={() => setIsSettingsOpen(true)}>
              <IconSettings size={15}/> Settings
            </button>
          </div>

        </div>
      </aside>

      {/* ── Main ── */}
      <div className="main-content">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu-btn" onClick={() => setIsSidebarOpen(s => !s)}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
            </button>
            <span className="topbar-title">Candidate Intelligence Dashboard</span>
            {isProcessing && <span className="topbar-badge" style={{ animation:'pulse 1.5s ease-in-out infinite' }}>● LIVE</span>}
          </div>
          <div className="topbar-right">
            {errorLog.length > 0 && (
              <button className="btn btn-ghost danger" style={{ fontSize:'0.75rem' }} onClick={() => {
                const blob = new Blob([JSON.stringify(errorLog, null, 2)], { type:'application/json' });
                Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download:'polaris_errors.json' }).click();
              }}>⚠ {errorLog.length} errors</button>
            )}
            {results.length > 0 && (
              <>
                <button className="btn btn-secondary" style={{ fontSize:'0.8rem' }} onClick={handleRank} disabled={isRanking || results.length < 2}>
                  <IconTrendUp size={14}/> {isRanking ? 'Ranking...' : 'Rank'}
                </button>
                <div className="export-dropdown-container" style={{ position: 'relative' }}>
                  <button className="btn btn-secondary" style={{ fontSize:'0.8rem', display: 'flex', alignItems: 'center', gap: '4px' }} onClick={() => setIsExportOpen(!isExportOpen)}>
                    <IconDownload size={14}/> Export
                  </button>
                  {isExportOpen && (
                    <>
                      <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, zIndex: 99 }} onClick={() => setIsExportOpen(false)} />
                      <div className="export-dropdown-menu" style={{
                        position: 'absolute', right: 0, top: 'calc(100% + 6px)',
                        background: 'rgba(20, 20, 20, 0.95)', border: '1px solid var(--border-subtle)',
                        borderRadius: '8px', padding: '0.5rem', minWidth: '180px',
                        boxShadow: '0 10px 15px -3px rgba(0,0,0,0.5)', zIndex: 100,
                        display: 'flex', flexDirection: 'column', gap: '4px',
                        backdropFilter: 'blur(12px)'
                      }}>
                        <button className="export-dropdown-item" style={{
                          background: 'none', border: 'none', color: 'var(--text-1)',
                          padding: '0.5rem 0.75rem', borderRadius: '4px', textAlign: 'left',
                          fontSize: '0.8rem', cursor: 'pointer', display: 'flex',
                          alignItems: 'center', gap: '8px', transition: 'background-color 0.15s ease'
                        }} onClick={async () => {
                          setIsExportOpen(false);
                          await exportToGoogleSheets();
                        }}>
                          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                          Export to Sheets
                        </button>
                        <button className="export-dropdown-item" style={{
                          background: 'none', border: 'none', color: 'var(--text-1)',
                          padding: '0.5rem 0.75rem', borderRadius: '4px', textAlign: 'left',
                          fontSize: '0.8rem', cursor: 'pointer', display: 'flex',
                          alignItems: 'center', gap: '8px', transition: 'background-color 0.15s ease'
                        }} onClick={() => {
                          setIsExportOpen(false);
                          downloadLocalCSV(filteredResults);
                        }}>
                          <IconDownload size={14}/>
                          Download CSV
                        </button>
                      </div>
                    </>
                  )}
                </div>
                <button className="btn btn-ghost danger" style={{ fontSize:'0.75rem' }} onClick={purgeAll}>Purge All</button>
              </>
            )}
            <button className="btn btn-secondary" style={{ fontSize: '0.8rem' }} onClick={() => setActivePage('pricing')}>Pricing</button>
            <button className="btn-icon" title="Settings" onClick={() => setIsSettingsOpen(true)}><IconSettings size={15}/></button>
          </div>
        </header>

        {activePage === 'ingest' ? (
          <div className="feed-area" style={{ padding: '2rem', flex: 1, overflowY: 'auto' }}>
            <FileManagementConsole
              token={token}
              apiBase={API_BASE}
              templatesList={templatesList}
              roleTemplate={roleTemplate}
              setRoleTemplate={setRoleTemplate}
              jdText={jdText}
              setJdText={setJdText}
              jdFile={jdFile}
              setJdFile={setJdFile}
              jdFileName={jdFileName}
              setJdFileName={setJdFileName}
              onViewCandidateResult={(result) => {
                setResults(prev => {
                  if (prev.some(x => x._id === result._id)) return prev;
                  return [...prev, result];
                });
                setActiveCopilotCandidate(result);
                setActivePage('dashboard');
              }}
            />
          </div>
        ) : (
          <>
            {results.length > 0 && (
              <>
                <div className="stats-strip">
                  {[
                    { label:'Screened',      value: stats.total,       cls:'',       icon: <IconUsers size={14}/> },
                    { label:'Strong Hires',  value: stats.strongHires, cls:'green',  icon: <IconStar size={14}/> },
                    { label:'Hires',         value: stats.hires,       cls:'green',  icon: <IconCheck size={14}/> },
                    { label:'Maybes',        value: stats.maybes,      cls:'yellow', icon: <IconTrendUp size={14}/> },
                    { label:'Rejects',       value: stats.rejects,     cls:'blue',   icon: <IconX size={14}/> },
                    { label:'Avg Score',     value: stats.avg,         cls: stats.avg>=70?'green':stats.avg>=50?'yellow':'blue', icon: <IconZap size={14}/> },
                  ].map(({ label, value, cls, icon }) => (
                    <div key={label} className="stat-card">
                      <div className="stat-label" style={{ display:'flex', alignItems:'center', gap:'0.35rem' }}>{icon}{label}</div>
                      <div className={`stat-value ${cls}`}>{value}</div>
                    </div>
                  ))}
                </div>

                <div className="cohort-analysis-strip">
                  <div className="cohort-card gap-card">
                    <div className="cohort-card-header">
                      <IconZap size={14} className="cohort-header-icon" />
                      <span className="cohort-card-title">Cohort Top Skill Gaps</span>
                    </div>
                    <div className="cohort-tag-list">
                      {stats.topSkillGaps && stats.topSkillGaps.length > 0 ? (
                        stats.topSkillGaps.map(gap => (
                          <span key={gap} className="cohort-gap-tag">
                            {gap}
                          </span>
                        ))
                      ) : (
                        <span className="cohort-empty-text">No significant gaps identified</span>
                      )}
                    </div>
                  </div>

                  <div className="cohort-card risk-card">
                    <div className="cohort-card-header">
                      <IconAlert size={14} className="cohort-header-icon" />
                      <span className="cohort-card-title">Highest Cohort Risk Areas</span>
                    </div>
                    <div className="cohort-tag-list">
                      {stats.highestRiskAreas && stats.highestRiskAreas.length > 0 ? (
                        stats.highestRiskAreas.map(risk => (
                          <span key={risk} className="cohort-risk-tag">
                            {risk}
                          </span>
                        ))
                      ) : (
                        <span className="cohort-empty-text">No common risks detected</span>
                      )}
                    </div>
                  </div>
                </div>
              </>
            )}

            <div className="feed-area">
              {results.length > 0 && (
                <div className="feed-toolbar">
                  <div className="feed-toolbar-left">
                    <div style={{ position:'relative', display:'flex', alignItems:'center' }}>
                      <IconSearch size={14} style={{ position:'absolute', left:'0.65rem', color:'var(--text-3)', pointerEvents:'none' }}/>
                      <input className="input" style={{ paddingLeft:'2rem', width:180, padding:'0.5rem 0.75rem 0.5rem 2rem', fontSize:'0.8rem' }}
                        placeholder="Search…" value={searchQuery} onChange={e => setSearchQuery(e.target.value)} />
                    </div>
                    <select className="select" value={filterRec} onChange={e => setFilterRec(e.target.value)}>
                      <option value="All">All Results</option>
                      <option value="Shortlist">Shortlist</option>
                      <option value="Strong Hire">Strong Hire</option>
                      <option value="Hire">Hire</option>
                      <option value="Maybe">Maybe</option>
                      <option value="Reject">Reject</option>
                    </select>
                    <select className="select" value={sortBy} onChange={e => setSortBy(e.target.value)}>
                      <option value="score-desc">Score ↓</option>
                      <option value="score-asc">Score ↑</option>
                      <option value="name">Name A–Z</option>
                    </select>
                    <span style={{ fontSize:'0.72rem', color:'var(--text-3)' }}>{filteredResults.length} of {results.length}</span>
                  </div>
                  <div className="feed-toolbar-right">
                    {compareIds.length > 0 && (
                      <button className="btn btn-primary" style={{ padding:'0.5rem 1rem', fontSize:'0.8rem' }} onClick={() => setViewMode(v => v==='compare'?'grid':'compare')}>
                        {viewMode==='compare' ? '✕ Exit Compare' : `⇄ Compare (${compareIds.length})`}
                      </button>
                    )}
                    <div className="view-toggle">
                      <button className={viewMode==='grid'?'active':''} onClick={() => setViewMode('grid')}><IconGrid size={13}/> Grid</button>
                      <button className={viewMode==='table'?'active':''} onClick={() => setViewMode('table')}><IconList size={13}/> Table</button>
                    </div>
                    <button className={`btn-icon ${isBlindMode?'active':''}`} title="Blind Mode" onClick={() => setIsBlindMode(b => !b)}>
                      {isBlindMode ? '🙈' : '👁'}
                    </button>
                  </div>
                </div>
              )}

              {results.length > 0 && filteredResults.length === 0 ? (
                <div style={{ textAlign: 'center', marginTop: '4rem', color: 'var(--text-muted)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem' }}>
                  <p>No candidates match the current filter ("{filterRec}").</p>
                  <button className="btn btn-secondary" onClick={() => setFilterRec('All')}>Show All Candidates</button>
                </div>
              ) : viewMode === 'compare' && compareIds.length > 0 ? (
                <CompareView 
                  results={compareIds.map(id => results.find(x => x._id === id)).filter(Boolean)}
                  isBlindMode={isBlindMode}
                  onRemove={toggleCompare}
                />
              ) : viewMode === 'table' && results.length > 0 ? (
                <PipelineTable 
                  results={filteredResults} 
                  isBlindMode={isBlindMode} 
                  onRemove={removeResult}
                  onCopilotOpen={setActiveCopilotCandidate}
                  onViewDetails={setActiveCopilotCandidate}
                />
              ) : results.length > 0 ? (
                <div className="list-body">
                  <Virtuoso style={{ height:'100%' }} data={filteredResults}
                    itemContent={(index, r) => (
                      <div style={{ paddingBottom:'1rem' }}>
                        <CandidateCard 
                          key={r._id ? `${r._id}-${index}` : `card-${index}`}
                          result={r}
                          isBlindMode={isBlindMode}
                          onRemove={() => removeResult(r._id)}
                          isCompareSelected={compareIds.includes(r._id)}
                          onCompareToggle={toggleCompare}
                          onCopilotOpen={setActiveCopilotCandidate}
                        />
                      </div>
                    )}
                  />
                </div>
              ) : (
                <div className="onboarding-empty">
                  <h3 className="onboarding-title">Welcome to Polaris Intelligence</h3>
                  <p className="onboarding-subtitle">To initialize your first AI screening batch, upload candidate resumes or connect your Google Drive above.</p>
                  
                  <div className="onboarding-grid">
                    <div className="onboarding-card" onClick={() => fileInputRef.current?.click()}>
                      <div className="onboarding-icon"><IconUpload size={24} /></div>
                      <h3>Upload Resumes</h3>
                      <p>Drop PDF or DOCX files to start.</p>
                    </div>
                    
                    <div className="onboarding-card" onClick={triggerDrivePicker}>
                      <div className="onboarding-icon"><IconSettings size={24} /></div>
                      <h3>Google Drive</h3>
                      <p>Import resumes from your Drive folder.</p>
                    </div>
                    
                    <div className="onboarding-card" onClick={() => { setIsSettingsOpen(true); setSettingsTab('templates'); }}>
                      <div className="onboarding-icon"><IconZap size={24} /></div>
                      <h3>Role Template</h3>
                      <p>Configure screening templates and JD details.</p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </div>
      
      <CopilotDrawer 
        candidate={activeCopilotCandidate} 
        onClose={() => setActiveCopilotCandidate(null)} 
      />
    </div>
  );
}
