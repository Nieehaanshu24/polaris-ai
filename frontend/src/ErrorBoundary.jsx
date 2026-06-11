import React from 'react';

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, errorInfo) {
    this.setState({ error, errorInfo });
    console.error("ErrorBoundary caught an error:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '3rem 2rem',
          color: '#e5e5e5',
          backgroundColor: '#0a0a0a',
          minHeight: '100vh',
          fontFamily: "'Inter', -apple-system, sans-serif",
          textAlign: 'center'
        }}>
          <div style={{
            width: 64,
            height: 64,
            borderRadius: 16,
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid rgba(239, 68, 68, 0.2)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: '1.5rem',
            fontSize: '1.5rem'
          }}>
            ⚠
          </div>
          <h2 style={{
            fontSize: '1.5rem',
            fontWeight: 700,
            marginBottom: '0.75rem',
            color: '#ffffff',
            letterSpacing: '-0.02em'
          }}>
            Something went wrong
          </h2>
          <p style={{
            color: '#a1a1aa',
            fontSize: '0.9rem',
            maxWidth: 420,
            lineHeight: 1.6,
            marginBottom: '2rem'
          }}>
            The application encountered an unexpected error. Please try refreshing the page. If the problem persists, contact support.
          </p>
          <details style={{
            whiteSpace: 'pre-wrap',
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.08)',
            padding: '1rem 1.25rem',
            borderRadius: '12px',
            fontSize: '0.78rem',
            color: '#71717a',
            maxWidth: 600,
            width: '100%',
            textAlign: 'left',
            marginBottom: '2rem',
            fontFamily: "'JetBrains Mono', monospace"
          }}>
            <summary style={{ cursor: 'pointer', color: '#a1a1aa', marginBottom: '0.5rem' }}>Error details</summary>
            {this.state.error && this.state.error.toString()}
            <br />
            {this.state.errorInfo && this.state.errorInfo.componentStack}
          </details>
          <button
            onClick={() => window.location.reload()}
            style={{
              padding: '0.75rem 2rem',
              background: 'linear-gradient(135deg, #0070F3, #3b82f6)',
              color: 'white',
              border: 'none',
              borderRadius: '99px',
              cursor: 'pointer',
              fontSize: '0.9rem',
              fontWeight: 600,
              fontFamily: "'Inter', sans-serif",
              boxShadow: '0 0 20px rgba(0, 112, 243, 0.4)',
              transition: 'all 0.2s'
            }}
          >
            Refresh Page
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
