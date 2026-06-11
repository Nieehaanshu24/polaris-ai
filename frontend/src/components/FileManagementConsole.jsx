import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import toast from 'react-hot-toast';

export default function FileManagementConsole({
  token,
  apiBase,
  templatesList,
  roleTemplate,
  setRoleTemplate,
  jdText,
  setJdText,
  jdFile,
  setJdFile,
  jdFileName,
  setJdFileName,
  onViewCandidateResult, // callback to open a candidate's evaluation detail
}) {
  const [googleConnected, setGoogleConnected] = useState(false);
  const [googleEmail, setGoogleEmail] = useState('');
  const [loadingStatus, setLoadingStatus] = useState(true);

  // Google Drive Explorer state
  const [driveFiles, setDriveFiles] = useState([]);
  const [currentFolderId, setCurrentFolderId] = useState('root');
  const [breadcrumbs, setBreadcrumbs] = useState([{ id: 'root', name: 'My Drive' }]);
  const [selectedDriveItems, setSelectedDriveItems] = useState(new Set());
  const [driveSearchQuery, setDriveSearchQuery] = useState('');
  const [loadingDrive, setLoadingDrive] = useState(false);

  // Ingestion History state
  const [ingestedFiles, setIngestedFiles] = useState([]);
  const [historySearchQuery, setHistorySearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [loadingHistory, setLoadingHistory] = useState(false);

  // File Upload state
  const [isDragOver, setIsDragOver] = useState(false);
  const [localFiles, setLocalFiles] = useState([]);
  const fileInputRef = useRef(null);

  // Load configuration & google status
  const fetchGoogleStatus = async () => {
    if (!token) return;
    try {
      const res = await axios.get(`${apiBase}/api/auth/google/status`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setGoogleConnected(res.data.connected);
      setGoogleEmail(res.data.email || '');
    } catch (err) {
      console.error('Failed to load Google status:', err);
    } finally {
      setLoadingStatus(false);
    }
  };

  // Load Ingested Files History
  const fetchIngestedHistory = async () => {
    if (!token) return;
    setLoadingHistory(true);
    try {
      const params = {};
      if (statusFilter !== 'All') {
        params.status_filter = statusFilter;
      }
      if (historySearchQuery) {
        params.search = historySearchQuery;
      }
      const res = await axios.get(`${apiBase}/api/ingest/files`, {
        params,
        headers: { Authorization: `Bearer ${token}` }
      });
      setIngestedFiles(res.data);
    } catch (err) {
      console.error('Failed to load ingestion history:', err);
    } finally {
      setLoadingHistory(false);
    }
  };

  // Load Google Drive Files
  const fetchDriveFiles = async (folderId = 'root', search = '') => {
    if (!token || !googleConnected) return;
    setLoadingDrive(true);
    try {
      const params = { folder_id: folderId };
      if (search) {
        params.search = search;
      }
      const res = await axios.get(`${apiBase}/api/ingest/google/files`, {
        params,
        headers: { Authorization: `Bearer ${token}` }
      });
      setDriveFiles(res.data);
    } catch (err) {
      console.error('Failed to load Google Drive files:', err);
      if (err.response?.status === 401) {
        toast.error('Google authorization expired. Please reconnect.');
        setGoogleConnected(false);
      } else {
        toast.error('Could not load Google Drive files.');
      }
    } finally {
      setLoadingDrive(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchGoogleStatus();
      fetchIngestedHistory();
    }
  }, [token, statusFilter, historySearchQuery]);

  useEffect(() => {
    if (googleConnected) {
      fetchDriveFiles(currentFolderId, driveSearchQuery);
    } else {
      setDriveFiles([]);
    }
  }, [googleConnected, currentFolderId, driveSearchQuery]);

  // Poll history status if there are active processing files
  useEffect(() => {
    const hasActiveFiles = ingestedFiles.some(f => ['Queued', 'Processing'].includes(f.status));
    if (!hasActiveFiles) return;

    const interval = setInterval(() => {
      fetchIngestedHistory();
    }, 3000);

    return () => clearInterval(interval);
  }, [ingestedFiles]);

  // Google OAuth Connection Flow
  const connectGoogle = async () => {
    try {
      // Fetch OAuth URL from server
      const stateToken = token; // use session token as OAuth state
      const res = await axios.get(`${apiBase}/api/auth/google/url`, {
        params: { state: stateToken }
      });
      
      const width = 600;
      const height = 650;
      const left = window.screen.width / 2 - width / 2;
      const top = window.screen.height / 2 - height / 2;
      
      // Open popup
      const popup = window.open(
        res.data.url,
        'Google OAuth',
        `width=${width},height=${height},left=${left},top=${top},status=no,resizable=yes`
      );
      
      // Wait for completion message
      const handleAuthMessage = (event) => {
        if (event.data?.type === 'GOOGLE_AUTH_SUCCESS') {
          toast.success('Successfully connected to Google Workspace!');
          fetchGoogleStatus();
          window.removeEventListener('message', handleAuthMessage);
        }
      };
      
      window.addEventListener('message', handleAuthMessage);
      
      // Fallback check if popup closed
      const checkPopup = setInterval(() => {
        if (!popup || popup.closed) {
          clearInterval(checkPopup);
          fetchGoogleStatus();
        }
      }, 1000);
      
    } catch (err) {
      // If server doesn't support backend OAuth client-secret flow, use client-side fallback
      toast.error('Starting standard Google authentication...');
      connectGoogleClientSide();
    }
  };

  // Client-side OAuth Fallback (via Google Identity Services)
  const connectGoogleClientSide = () => {
    try {
      axios.get(`${apiBase}/api/config`)
        .then(res => {
          const clientId = res.data.google_drive_client_id;
          if (!clientId) {
            toast.error('Google Client ID is not configured on the server.');
            return;
          }
          
          const client = window.google?.accounts?.oauth2?.initTokenClient({
            client_id: clientId,
            scope: 'https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/userinfo.email',
            callback: async (tokenResponse) => {
              if (tokenResponse.error) {
                toast.error('Google authorization failed.');
                return;
              }
              // Send token to backend
              try {
                const connectRes = await axios.post(`${apiBase}/api/auth/google/connect`, {
                  access_token: tokenResponse.access_token,
                  expires_in: tokenResponse.expires_in,
                }, {
                  headers: { Authorization: `Bearer ${token}` }
                });
                if (connectRes.data.success) {
                  toast.success(`Connected as ${connectRes.data.email || 'Google User'}`);
                  setGoogleConnected(true);
                  setGoogleEmail(connectRes.data.email || '');
                }
              } catch (e) {
                toast.error('Failed to link token with server.');
              }
            },
          });
          
          if (client) {
            client.requestAccessToken();
          } else {
            // Load script dynamically if missing
            const script = document.createElement('script');
            script.src = 'https://accounts.google.com/gsi/client';
            script.onload = () => {
              const retryClient = window.google?.accounts?.oauth2?.initTokenClient({
                client_id: clientId,
                scope: 'https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/userinfo.email',
                callback: async (tr) => {
                  try {
                    const cr = await axios.post(`${apiBase}/api/auth/google/connect`, {
                      access_token: tr.access_token,
                      expires_in: tr.expires_in,
                    }, {
                      headers: { Authorization: `Bearer ${token}` }
                    });
                    if (cr.data.success) {
                      toast.success(`Connected as ${cr.data.email}`);
                      setGoogleConnected(true);
                      setGoogleEmail(cr.data.email);
                    }
                  } catch (e) {
                    toast.error('Token validation failed.');
                  }
                }
              });
              retryClient?.requestAccessToken();
            };
            document.body.appendChild(script);
          }
        })
        .catch(err => {
          toast.error('Failed to connect to Google API config.');
        });
    } catch (e) {
      console.error(e);
      toast.error('Google OAuth script error.');
    }
  };

  const disconnectGoogle = async () => {
    try {
      await axios.post(`${apiBase}/api/auth/google/disconnect`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setGoogleConnected(false);
      setGoogleEmail('');
      setDriveFiles([]);
      toast.success('Disconnected Google account.');
    } catch (err) {
      toast.error('Failed to disconnect Google account.');
    }
  };

  // Google Drive Browsing / Folder double-click
  const handleDriveItemDoubleClick = (item) => {
    if (item.mimeType === 'application/vnd.google-apps.folder') {
      setCurrentFolderId(item.id);
      setBreadcrumbs(prev => [...prev, { id: item.id, name: item.name }]);
      setSelectedDriveItems(new Set());
    }
  };

  const handleBreadcrumbClick = (crumbIndex) => {
    const targetCrumb = breadcrumbs[crumbIndex];
    setCurrentFolderId(targetCrumb.id);
    setBreadcrumbs(prev => prev.slice(0, crumbIndex + 1));
    setSelectedDriveItems(new Set());
  };

  const toggleSelectDriveItem = (item) => {
    const next = new Set(selectedDriveItems);
    if (next.has(item.id)) {
      next.delete(item.id);
    } else {
      next.add(item.id);
    }
    setSelectedDriveItems(next);
  };

  // Import Selected Google Drive Files
  const importDriveSelection = async () => {
    if (selectedDriveItems.size === 0) return;
    
    // Build list of selected objects
    const itemsToImport = driveFiles
      .filter(f => selectedDriveItems.has(f.id))
      .map(f => ({ id: f.id, name: f.name, mimeType: f.mimeType }));
      
    const toastId = toast.loading(`Queueing ${itemsToImport.length} item(s)...`);
    
    try {
      await axios.post(`${apiBase}/api/ingest/google/import`, {
        items: itemsToImport,
        template_id: roleTemplate,
        jd_text: jdText
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      toast.dismiss(toastId);
      toast.success('Files successfully queued for processing!');
      setSelectedDriveItems(new Set());
      fetchIngestedHistory();
    } catch (err) {
      toast.dismiss(toastId);
      toast.error(err.response?.data?.detail || 'Import failed.');
    }
  };

  // Local files staging
  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files) {
      setLocalFiles(prev => [...prev, ...Array.from(e.dataTransfer.files)]);
    }
  };

  const handleFileSelect = (e) => {
    if (e.target.files) {
      setLocalFiles(prev => [...prev, ...Array.from(e.target.files)]);
    }
  };

  const removeLocalFile = (index) => {
    setLocalFiles(prev => prev.filter((_, i) => i !== index));
  };

  // Upload Local Staged Files
  const uploadLocalStaged = async () => {
    if (localFiles.length === 0) return;
    
    const toastId = toast.loading(`Uploading ${localFiles.length} file(s)...`);
    const formData = new FormData();
    localFiles.forEach(file => {
      formData.append('files', file);
    });
    if (roleTemplate) formData.append('template_id', roleTemplate);
    if (jdText) formData.append('jd_text', jdText);
    
    try {
      await axios.post(`${apiBase}/api/ingest/upload`, formData, {
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'multipart/form-data'
        }
      });
      
      toast.dismiss(toastId);
      toast.success('Upload complete! Resumes queued for screening.');
      setLocalFiles([]);
      fetchIngestedHistory();
    } catch (err) {
      toast.dismiss(toastId);
      toast.error(err.response?.data?.detail || 'Upload failed.');
    }
  };

  // Reprocess File Ingestion
  const handleReprocessFile = async (fileId) => {
    const toastId = toast.loading('Initializing reprocessing...');
    
    const formData = new FormData();
    if (roleTemplate) formData.append('template_id', roleTemplate);
    if (jdText) formData.append('jd_text', jdText);
    
    try {
      await axios.post(`${apiBase}/api/ingest/files/${fileId}/reprocess`, formData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.dismiss(toastId);
      toast.success('Reprocessing queued.');
      fetchIngestedHistory();
    } catch (err) {
      toast.dismiss(toastId);
      toast.error(err.response?.data?.detail || 'Reprocess failed.');
    }
  };

  // Delete Ingestion File
  const handleDeleteFile = async (fileId) => {
    if (!window.confirm('Are you sure you want to delete this file from history?')) return;
    try {
      await axios.delete(`${apiBase}/api/ingest/files/${fileId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success('File deleted.');
      fetchIngestedHistory();
    } catch (err) {
      toast.error('Failed to delete file.');
    }
  };

  const getMimeIcon = (mimeType, name = '') => {
    const ext = name.split('.').pop().toLowerCase();
    
    if (mimeType === 'application/vnd.google-apps.folder') {
      return (
        <svg className="w-8 height-8 text-yellow-500 fill-current" viewBox="0 0 24 24">
          <path d="M10 4H4c-1.11 0-1.99.89-1.99 2L2 18c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V8c0-1.11-.89-2-2-2h-8l-2-2z" />
        </svg>
      );
    }
    if (mimeType === 'application/vnd.google-apps.document' || ext === 'docx' || ext === 'doc') {
      return (
        <svg className="w-8 height-8 text-blue-500 fill-current" viewBox="0 0 24 24">
          <path d="M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z" />
        </svg>
      );
    }
    if (mimeType === 'application/vnd.google-apps.spreadsheet' || ext === 'xlsx' || ext === 'xls' || ext === 'csv') {
      return (
        <svg className="w-8 height-8 text-green-500 fill-current" viewBox="0 0 24 24">
          <path d="M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zM9 17H7v-2h2v2zm0-4H7v-2h2v2zm0-4H7V7h2v2zm4 8h-2v-2h2v2zm0-4h-2v-2h2v2zm0-4h-2V7h2v2zm4 8h-2v-2h2v2zm0-4h-2v-2h2v2zm0-4h-2V7h2v2z" />
        </svg>
      );
    }
    if (ext === 'pdf') {
      return (
        <svg className="w-8 height-8 text-red-500 fill-current" viewBox="0 0 24 24">
          <path d="M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-9.5 8.5c0 .83-.67 1.5-1.5 1.5H7v1.5H5.5V9H8c.83 0 1.5.67 1.5 1.5v.5zm5 2c0 .83-.67 1.5-1.5 1.5h-2.5V9H13c.83 0 1.5.67 1.5 1.5v3zm4-2.5H17v1h1.5v1.5H17V15h-1.5V9h3v1.5zm-8 3H8v-1.5h.5V11H8V9.5h.5V14zm4.5 0h-1v-3.5h1V14z" />
        </svg>
      );
    }
    if (ext === 'zip') {
      return (
        <svg className="w-8 height-8 text-purple-400 fill-current" viewBox="0 0 24 24">
          <path d="M20 6h-8l-2-2H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zm-6 4h-2v2h2v-2zm0 4h-2v2h2v-2z" />
        </svg>
      );
    }
    return (
      <svg className="w-8 height-8 text-gray-400 fill-current" viewBox="0 0 24 24">
        <path d="M6 2c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6H6zm7 7V3.5L18.5 9H13z" />
      </svg>
    );
  };

  const getFormatSize = (bytes) => {
    if (!bytes) return 'N/A';
    const kb = bytes / 1024;
    if (kb < 1024) return `${kb.toFixed(1)} KB`;
    const mb = kb / 1024;
    return `${mb.toFixed(1)} MB`;
  };

  return (
    <div className="file-management-console">
      <div className="console-header-section">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white mb-1">Workspace & File Ingestion</h2>
          <p className="text-sm text-gray-400">Import and screen documents from Google Workspace or local storage into Polaris.</p>
        </div>

        {/* Google OAuth Panel */}
        <div className="google-conn-card">
          {loadingStatus ? (
            <span className="spinner small"></span>
          ) : googleConnected ? (
            <div className="flex items-center gap-3">
              <div className="google-icon-wrapper connected">
                <svg className="w-5 h-5 text-green-400 fill-current" viewBox="0 0 24 24">
                  <path d="M21.35 11.1H12v2.7h5.38c-.23 1.22-.92 2.25-1.96 2.94v2.44h3.18c1.86-1.71 2.93-4.24 2.93-7.25 0-.63-.06-1.24-.18-1.83z" fill="#4285F4"/>
                  <path d="M12 21c2.43 0 4.47-.8 5.96-2.18l-2.94-2.28c-.81.54-1.86.86-3.02.86-2.33 0-4.3-1.57-5-3.69H3.84v2.53C5.32 18.73 8.41 21 12 21z" fill="#34A853"/>
                  <path d="M7 13.71c-.18-.54-.28-1.11-.28-1.71s.1-1.17.28-1.71V7.76H3.84C3.25 8.95 2.9 10.28 2.9 11.7s.35 2.75.94 3.94L7 13.71z" fill="#FBBC05"/>
                  <path d="M12 6.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58C16.47 3.73 14.43 3 12 3 8.41 3 5.32 5.27 3.84 8.21l3.16 2.45c.7-2.12 2.67-3.69 5-3.69z" fill="#EA4335"/>
                </svg>
              </div>
              <div className="flex flex-col">
                <span className="text-xs text-green-400 font-semibold tracking-wider uppercase">Google Workspace Linked</span>
                <span className="text-sm text-gray-200 font-medium">{googleEmail || 'Active Connection'}</span>
              </div>
              <button onClick={disconnectGoogle} className="btn-disconnect">Disconnect</button>
            </div>
          ) : (
            <div className="flex items-center gap-4">
              <p className="text-xs text-gray-300 max-w-sm m-0">Link your recruiter Google account to browse and screen files directly.</p>
              <button onClick={connectGoogle} className="btn-google-connect">
                <svg className="w-4 h-4 fill-current mr-2" viewBox="0 0 24 24">
                  <path d="M21.35 11.1H12v2.7h5.38c-.23 1.22-.92 2.25-1.96 2.94v2.44h3.18c1.86-1.71 2.93-4.24 2.93-7.25 0-.63-.06-1.24-.18-1.83z" fill="#4285F4"/>
                  <path d="M12 21c2.43 0 4.47-.8 5.96-2.18l-2.94-2.28c-.81.54-1.86.86-3.02.86-2.33 0-4.3-1.57-5-3.69H3.84v2.53C5.32 18.73 8.41 21 12 21z" fill="#34A853"/>
                  <path d="M7 13.71c-.18-.54-.28-1.11-.28-1.71s.1-1.17.28-1.71V7.76H3.84C3.25 8.95 2.9 10.28 2.9 11.7s.35 2.75.94 3.94L7 13.71z" fill="#FBBC05"/>
                  <path d="M12 6.58c1.32 0 2.5.45 3.44 1.35l2.58-2.58C16.47 3.73 14.43 3 12 3 8.41 3 5.32 5.27 3.84 8.21l3.16 2.45c.7-2.12 2.67-3.69 5-3.69z" fill="#EA4335"/>
                </svg>
                Connect Google Drive
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Target Criteria Configuration (Role & JD Selection) */}
      <div className="glass-panel template-criteria-config mb-6">
        <h3 className="text-sm font-semibold uppercase text-blue-400 tracking-wider mb-3">Auto-Screening Configuration (Optional)</h3>
        <p className="text-xs text-gray-400 mb-4">Select a target role template and copy-paste a job description. Files imported will be automatically screened against these criteria.</p>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-gray-300">Target Role Template</label>
            <select
              value={roleTemplate}
              onChange={(e) => setRoleTemplate(e.target.value)}
              className="form-control select-dark"
            >
              <option value="">-- No Auto-Screening --</option>
              {templatesList.map(t => (
                <option key={t.id} value={t.id}>{t.icon} {t.label}</option>
              ))}
            </select>
          </div>
          
          <div className="md:col-span-2 flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-gray-300">Job Description Text</label>
            <textarea
              value={jdText}
              onChange={(e) => setJdText(e.target.value)}
              placeholder="Paste job description details..."
              className="form-control textarea-dark"
              rows={3}
              disabled={!roleTemplate}
            />
          </div>
        </div>
      </div>

      {/* Grid: Google Drive Browser vs Local Uploads */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        
        {/* Panel 1: Google Drive Browser */}
        <div className="glass-panel flex flex-col min-h-[400px]">
          <div className="flex items-center justify-between border-b border-gray-800 pb-3 mb-3">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <svg className="w-5 h-5 text-blue-400 fill-current" viewBox="0 0 24 24">
                <path d="M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-2 10h-4v4h-2v-4H7v-2h4V7h2v4h4v2z" />
              </svg>
              Google Drive Files
            </h3>
            
            {googleConnected && (
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  placeholder="Search Drive..."
                  value={driveSearchQuery}
                  onChange={(e) => setDriveSearchQuery(e.target.value)}
                  className="drive-search-input"
                />
                {driveSearchQuery && (
                  <button onClick={() => setDriveSearchQuery('')} className="btn-icon-clear">
                    ✕
                  </button>
                )}
              </div>
            )}
          </div>

          {!googleConnected ? (
            <div className="flex-1 flex flex-col items-center justify-center text-center p-6">
              <svg className="w-16 h-16 text-gray-600 mb-3 fill-current" viewBox="0 0 24 24">
                <path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96z" />
              </svg>
              <h4 className="text-gray-300 font-bold mb-1">Google Workspace Not Linked</h4>
              <p className="text-xs text-gray-500 max-w-xs mb-4">Connect your Google account above to browse directories, PDFs, Word docs, Google Docs, and Sheets.</p>
              <button onClick={connectGoogle} className="btn btn-secondary">Connect Google account</button>
            </div>
          ) : (
            <div className="flex-1 flex flex-col">
              {/* Breadcrumbs */}
              <div className="drive-breadcrumbs mb-3">
                {breadcrumbs.map((crumb, idx) => (
                  <React.Fragment key={crumb.id}>
                    {idx > 0 && <span className="mx-1 text-gray-600">/</span>}
                    <button
                      onClick={() => handleBreadcrumbClick(idx)}
                      className={`crumb-btn ${idx === breadcrumbs.length - 1 ? 'active' : ''}`}
                    >
                      {crumb.name}
                    </button>
                  </React.Fragment>
                ))}
              </div>

              {/* Files Grid / List */}
              <div className="drive-files-container flex-1 overflow-y-auto max-h-[300px] border border-gray-800 rounded bg-black/40">
                {loadingDrive ? (
                  <div className="flex items-center justify-center h-full py-12">
                    <span className="spinner"></span>
                  </div>
                ) : driveFiles.length === 0 ? (
                  <div className="flex flex-col items-center justify-center h-full text-center p-8 text-gray-500">
                    <p className="text-sm">No supported files or folders found here.</p>
                  </div>
                ) : (
                  <table className="table-drive-explorer">
                    <thead>
                      <tr>
                        <th width="40"></th>
                        <th>Name</th>
                        <th width="100">Size</th>
                      </tr>
                    </thead>
                    <tbody>
                      {driveFiles.map(file => {
                        const isSelected = selectedDriveItems.has(file.id);
                        const isFolder = file.mimeType === 'application/vnd.google-apps.folder';
                        return (
                          <tr
                            key={file.id}
                            onDoubleClick={() => handleDriveItemDoubleClick(file)}
                            onClick={() => !isFolder && toggleSelectDriveItem(file)}
                            className={`drive-item-row ${isSelected ? 'selected' : ''} ${isFolder ? 'folder-row' : ''}`}
                          >
                            <td align="center">
                              {!isFolder ? (
                                <input
                                  type="checkbox"
                                  checked={isSelected}
                                  onChange={() => toggleSelectDriveItem(file)}
                                  onClick={(e) => e.stopPropagation()}
                                />
                              ) : (
                                <span className="folder-marker">📁</span>
                              )}
                            </td>
                            <td>
                              <div className="flex items-center gap-2 text-sm text-gray-200 font-medium">
                                {getMimeIcon(file.mimeType, file.name)}
                                <span className="truncate max-w-[240px]" title={file.name}>{file.name}</span>
                              </div>
                            </td>
                            <td className="text-xs text-gray-400">
                              {isFolder ? 'Folder' : getFormatSize(file.size)}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                )}
              </div>

              {/* Action area */}
              <div className="drive-action-bar border-t border-gray-800 pt-3 mt-3 flex items-center justify-between">
                <span className="text-xs text-gray-400">
                  {selectedDriveItems.size} file(s) selected
                </span>
                <button
                  disabled={selectedDriveItems.size === 0}
                  onClick={importDriveSelection}
                  className="btn btn-secondary primary"
                >
                  Import Selected
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Panel 2: Local Uploads Drag & Drop */}
        <div className="glass-panel flex flex-col min-h-[400px]">
          <div className="flex items-center justify-between border-b border-gray-800 pb-3 mb-3">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <svg className="w-5 h-5 text-blue-400 fill-current" viewBox="0 0 24 24">
                <path d="M9 16h6v-6h4l-7-7-7 7h4v6zm-4 2h14v2H5v-2z" />
              </svg>
              Upload Resumes
            </h3>
          </div>

          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`drag-drop-zone ${isDragOver ? 'active' : ''} flex-1 flex flex-col items-center justify-center text-center`}
          >
            <input
              type="file"
              multiple
              ref={fileInputRef}
              onChange={handleFileSelect}
              className="hidden"
              accept=".pdf,.docx,.doc,.txt,.rtf,.odt,.csv,.xlsx,.xls,.zip,.eml,.msg"
            />
            
            <div className="upload-cloud-icon mb-3">
              <svg className="w-12 h-12 text-gray-500 fill-current" viewBox="0 0 24 24">
                <path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM14 13v4h-4v-4H7l5-5 5 5h-3z" />
              </svg>
            </div>
            
            <h4 className="text-gray-300 font-bold mb-1">Drag & drop files here</h4>
            <p className="text-xs text-gray-500 max-w-xs">Supports PDF, DOCX, DOC, ODT, RTF, CSV, Excel, EML, ZIP archives containing resumes.</p>
            <span className="text-xs text-blue-400 underline mt-2 cursor-pointer">Browse local directories</span>
          </div>

          {localFiles.length > 0 && (
            <div className="staged-files-list mt-4 border border-gray-800 rounded bg-black/20 p-3 max-h-[140px] overflow-y-auto">
              <h5 className="text-xs font-semibold text-gray-400 mb-2 uppercase tracking-wider">Staged Files ({localFiles.length})</h5>
              <div className="flex flex-col gap-1.5">
                {localFiles.map((file, idx) => (
                  <div key={idx} className="staged-file-item flex items-center justify-between text-xs py-1 border-b border-gray-800/40">
                    <span className="text-gray-300 truncate max-w-[280px]" title={file.name}>{file.name}</span>
                    <div className="flex items-center gap-3">
                      <span className="text-gray-500">{getFormatSize(file.size)}</span>
                      <button onClick={(e) => { e.stopPropagation(); removeLocalFile(idx); }} className="remove-staged-btn">
                        ✕
                      </button>
                    </div>
                  </div>
                ))}
              </div>
              
              <div className="flex justify-end mt-3 border-t border-gray-800/60 pt-2.5">
                <button onClick={uploadLocalStaged} className="btn btn-secondary primary">
                  Upload & Screen
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Ingestion History / Processing log */}
      <div className="glass-panel flex flex-col min-h-[400px]">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-gray-800 pb-3 mb-4">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <svg className="w-5 h-5 text-blue-400 fill-current" viewBox="0 0 24 24">
                <path d="M13 3c-4.97 0-9 4.03-9 9H1l3.89 3.89.07.14L9 12H6c0-3.87 3.13-7 7-7s7 3.13 7 7-3.13 7-7 7c-1.93 0-3.68-.79-4.94-2.06l-1.42 1.42C8.27 19.99 10.51 21 13 21c4.97 0 9-4.03 9-9s-4.03-9-9-9zm-1 5v5l4.28 2.54.72-1.21-3.5-2.08V8H12z" />
              </svg>
              File Ingestion & Processing Logs
            </h3>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <input
              type="text"
              placeholder="Search uploads..."
              value={historySearchQuery}
              onChange={(e) => setHistorySearchQuery(e.target.value)}
              className="drive-search-input min-w-[200px]"
            />
            
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="form-control select-dark py-1 text-xs"
            >
              <option value="All">All Statuses</option>
              <option value="Queued">Queued</option>
              <option value="Processing">Processing</option>
              <option value="Completed">Completed</option>
              <option value="Failed">Failed</option>
            </select>
          </div>
        </div>

        {loadingHistory && ingestedFiles.length === 0 ? (
          <div className="flex items-center justify-center py-20">
            <span className="spinner"></span>
          </div>
        ) : ingestedFiles.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-center text-gray-500">
            <p className="text-sm">No ingestion records found. Start by connecting Google account or uploading files.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="table-ingest-log">
              <thead>
                <tr>
                  <th>Filename</th>
                  <th>Source</th>
                  <th>Candidate</th>
                  <th>Status</th>
                  <th>Score / Rec</th>
                  <th>Uploaded At</th>
                  <th width="110" className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {ingestedFiles.map((file) => {
                  const dateStr = new Date(file.created_at).toLocaleString();
                  return (
                    <tr key={file.id} className="ingest-log-row">
                      <td>
                        <div className="font-semibold text-gray-200 text-sm max-w-[260px] truncate" title={file.filename}>
                          {file.filename}
                        </div>
                      </td>
                      <td>
                        <span className={`source-badge ${file.source.toLowerCase().replace(/\s/g, '-')}`}>
                          {file.source}
                        </span>
                      </td>
                      <td>
                        <span className="text-xs text-gray-300 font-medium">
                          {file.candidate_name || '—'}
                        </span>
                      </td>
                      <td>
                        <span className={`status-badge ${file.status.toLowerCase()}`}>
                          {file.status === 'Processing' && <span className="spinner-indicator"></span>}
                          {file.status}
                        </span>
                        {file.status === 'Failed' && file.error_message && (
                          <div className="text-[10px] text-red-400 mt-1 max-w-[200px] truncate" title={file.error_message}>
                            {file.error_message}
                          </div>
                        )}
                      </td>
                      <td>
                        {file.status === 'Completed' && file.overall_score !== null ? (
                          <div className="flex items-center gap-1.5">
                            <span className={`score-badge ${file.overall_score >= 80 ? 'high' : file.overall_score >= 60 ? 'medium' : 'low'}`}>
                              {file.overall_score}/100
                            </span>
                            <span className={`rec-badge ${file.shortlist_recommendation?.toLowerCase()}`}>
                              {file.shortlist_recommendation}
                            </span>
                          </div>
                        ) : (
                          <span className="text-gray-500">—</span>
                        )}
                      </td>
                      <td className="text-xs text-gray-400">
                        {dateStr}
                      </td>
                      <td className="text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          {file.status === 'Completed' && file.has_eval && (
                            <button
                              onClick={() => onViewCandidateResult(file.result)}
                              className="btn-action-view"
                              title="View Candidate Analysis"
                            >
                              🔍
                            </button>
                          )}
                          <button
                            onClick={() => handleReprocessFile(file.id)}
                            className="btn-action-reprocess"
                            title="Reprocess File"
                          >
                            🔄
                          </button>
                          <button
                            onClick={() => handleDeleteFile(file.id)}
                            className="btn-action-delete"
                            title="Delete Record"
                          >
                            🗑️
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
