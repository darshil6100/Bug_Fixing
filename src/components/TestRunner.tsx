import { useState, useRef, useEffect } from 'react';
import { Play, Square, Eye, Terminal, CheckCircle, XCircle, Clock } from 'lucide-react';

interface TestRunnerProps {
  config: any;
  testCases: any[];
  isRunning: boolean;
  setIsRunning: (running: boolean) => void;
  onShowPreview: () => void;
}

export default function TestRunner({ config, testCases, isRunning, setIsRunning, onShowPreview }: TestRunnerProps) {
  const [logs, setLogs] = useState<Array<{ text: string; level: string }>>([]);
  const [testStatus, setTestStatus] = useState<'idle' | 'running' | 'success' | 'error'>('idle');
  const [progress, setProgress] = useState({ current: 0, total: 0 });
  const logsEndRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const addLog = (message: string, level: string = 'info') => {
    const timestamp = new Date().toLocaleTimeString();
    setLogs(prev => [...prev, { text: `[${timestamp}] ${message}`, level }]);
  };

  const startTest = async () => {
    if (!config.frontend_url || !config.llm_api_key || testCases.length === 0) {
      addLog('Error: Please configure all required fields and add at least one test case', 'error');
      return;
    }
    setIsRunning(true);
    setTestStatus('running');
    setLogs([]);
    setProgress({ current: 0, total: testCases.length });

    try {
      const response = await fetch('http://192.168.1.144:8001/run-tests', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ config, test_cases: testCases })
      });
      if (!response.ok) throw new Error('Failed to start test execution');

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      if (reader) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value);
          chunk.split('\n').filter(l => l.trim()).forEach(line => {
            try {
              const data = JSON.parse(line);
              if (data.type === 'log') addLog(data.message, data.level);
              else if (data.type === 'progress') setProgress({ current: data.current, total: data.total });
              else if (data.type === 'complete') {
                setTestStatus(data.success ? 'success' : 'error');
                addLog(`Test execution completed. ${data.message}`, data.success ? 'success' : 'error');
              }
            } catch (e) { addLog(line); }
          });
        }
      }
    } catch (error) {
      addLog(`Error: ${error}`, 'error');
      setTestStatus('error');
    } finally {
      setIsRunning(false);
    }
  };

  const stopTest = () => {
    if (wsRef.current) wsRef.current.close();
    setIsRunning(false);
    setTestStatus('idle');
    addLog('Test execution stopped by user', 'warning');
  };

  const getLogColor = (level: string, text: string) => {
    if (level === 'error' || text.includes('Error')) return '#f87171';
    if (level === 'success' || text.includes('Success')) return '#34d399';
    if (level === 'warning' || text.includes('Warning')) return '#fbbf24';
    return 'rgba(226, 232, 240, 0.75)';
  };

  const statusConfig = {
    idle: { label: 'Ready', color: '#94a3b8', icon: <Terminal size={15} /> },
    running: { label: 'Running', color: '#60a5fa', icon: <Clock size={15} style={{ animation: 'spin 1s linear infinite' }} /> },
    success: { label: 'Passed', color: '#34d399', icon: <CheckCircle size={15} /> },
    error: { label: 'Failed', color: '#f87171', icon: <XCircle size={15} /> },
  };

  const status = statusConfig[testStatus];
  const progressPercent = progress.total > 0 ? (progress.current / progress.total) * 100 : 0;

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }

        .runner-panel {
          font-family: 'Outfit', sans-serif;
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 20px;
          overflow: hidden;
        }

        .runner-header {
          background: linear-gradient(135deg, rgba(15,23,42,0.8), rgba(30,41,59,0.8));
          border-bottom: 1px solid rgba(255,255,255,0.07);
          padding: 1.25rem 1.5rem;
          display: flex; align-items: center; justify-content: space-between;
          flex-wrap: wrap; gap: 1rem;
        }

        .runner-header-left { display: flex; align-items: center; gap: 12px; }
        .runner-header-icon {
          width: 38px; height: 38px;
          background: linear-gradient(135deg, #334155, #475569);
          border-radius: 10px;
          display: flex; align-items: center; justify-content: center;
          border: 1px solid rgba(255,255,255,0.1);
        }
        .runner-title { font-size: 1.05rem; font-weight: 700; color: #fff; letter-spacing: -0.2px; }

        .status-badge {
          display: flex; align-items: center; gap: 6px;
          background: rgba(255,255,255,0.06);
          border-radius: 50px; padding: 4px 12px;
          font-size: 0.8rem; font-weight: 600;
          border: 1px solid rgba(255,255,255,0.08);
        }

        .runner-header-right { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

        .progress-text {
          font-family: 'JetBrains Mono', monospace;
          font-size: 0.78rem; color: rgba(255,255,255,0.5);
          background: rgba(255,255,255,0.06);
          border-radius: 50px; padding: 4px 12px;
        }

        .btn-preview {
          display: flex; align-items: center; gap: 7px;
          background: rgba(255,255,255,0.08);
          border: 1px solid rgba(255,255,255,0.12);
          border-radius: 50px; padding: 7px 16px;
          color: rgba(255,255,255,0.8);
          font-family: 'Outfit', sans-serif;
          font-size: 0.85rem; font-weight: 600; cursor: pointer;
          transition: all 0.25s ease;
        }
        .btn-preview:hover { background: rgba(255,255,255,0.14); color: #fff; }

        .btn-run {
          display: flex; align-items: center; gap: 7px;
          background: linear-gradient(135deg, #22c55e, #16a34a);
          border: none; border-radius: 50px;
          padding: 8px 20px; color: #fff;
          font-family: 'Outfit', sans-serif;
          font-size: 0.9rem; font-weight: 700; cursor: pointer;
          transition: all 0.3s ease; letter-spacing: 0.02em;
        }
        .btn-run:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(34,197,94,0.35); }
        .btn-run:disabled { opacity: 0.4; cursor: not-allowed; transform: none; box-shadow: none; }

        .btn-stop {
          display: flex; align-items: center; gap: 7px;
          background: linear-gradient(135deg, #ef4444, #dc2626);
          border: none; border-radius: 50px;
          padding: 8px 20px; color: #fff;
          font-family: 'Outfit', sans-serif;
          font-size: 0.9rem; font-weight: 700; cursor: pointer;
          transition: all 0.3s ease;
        }
        .btn-stop:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(239,68,68,0.35); }

        .runner-body { padding: 1.5rem; }

        .terminal {
          background: #0a0e1a;
          border: 1px solid rgba(255,255,255,0.07);
          border-radius: 14px;
          overflow: hidden;
        }
        .terminal-bar {
          background: rgba(255,255,255,0.04);
          border-bottom: 1px solid rgba(255,255,255,0.06);
          padding: 0.65rem 1rem;
          display: flex; align-items: center; gap: 7px;
        }
        .t-dot {
          width: 10px; height: 10px; border-radius: 50%;
        }
        .terminal-title {
          font-family: 'JetBrains Mono', monospace;
          font-size: 0.72rem; color: rgba(255,255,255,0.3);
          margin-left: 4px;
        }

        .terminal-logs {
          padding: 1rem 1.25rem;
          height: 360px;
          overflow-y: auto;
          scrollbar-width: thin;
          scrollbar-color: rgba(255,255,255,0.08) transparent;
        }
        .terminal-logs::-webkit-scrollbar { width: 3px; }
        .terminal-logs::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.08); border-radius: 2px; }

        .empty-state {
          height: 100%;
          display: flex; flex-direction: column;
          align-items: center; justify-content: center; gap: 12px;
          color: rgba(255,255,255,0.18);
        }
        .empty-icon {
          width: 48px; height: 48px;
          background: rgba(255,255,255,0.04);
          border-radius: 12px;
          display: flex; align-items: center; justify-content: center;
        }
        .empty-text { font-size: 0.85rem; }

        .log-line {
          font-family: 'JetBrains Mono', monospace;
          font-size: 0.78rem;
          line-height: 1.7;
          padding: 1px 0;
          animation: fadeIn 0.2s ease both;
        }

        .progress-wrap { margin-top: 1.25rem; }
        .progress-meta {
          display: flex; justify-content: space-between;
          margin-bottom: 0.5rem;
        }
        .progress-label { font-size: 0.8rem; color: rgba(255,255,255,0.4); }
        .progress-val { font-size: 0.8rem; color: rgba(255,255,255,0.5); font-family: 'JetBrains Mono', monospace; }
        .progress-track {
          height: 6px;
          background: rgba(255,255,255,0.07);
          border-radius: 50px; overflow: hidden;
        }
        .progress-fill {
          height: 100%;
          background: linear-gradient(90deg, #00d4ff, #6366f1);
          border-radius: 50px;
          transition: width 0.4s cubic-bezier(0.4, 0, 0.2, 1);
          box-shadow: 0 0 10px rgba(0, 212, 255, 0.5);
        }
      `}</style>

      <div className="runner-panel">
        <div className="runner-header">
          <div className="runner-header-left">
            <div className="runner-header-icon">
              <Terminal size={18} color="#94a3b8" />
            </div>
            <span className="runner-title">Test Runner</span>
            <div className="status-badge" style={{ color: status.color, borderColor: `${status.color}30` }}>
              {status.icon}
              <span>{status.label}</span>
            </div>
          </div>

          <div className="runner-header-right">
            {isRunning && progress.total > 0 && (
              <div className="progress-text">
                {progress.current} / {progress.total} tests
              </div>
            )}
            <button className="btn-preview" onClick={onShowPreview}>
              <Eye size={15} /> Preview
            </button>
            {!isRunning ? (
              <button className="btn-run" onClick={startTest} disabled={testCases.length === 0}>
                <Play size={15} /> Run Tests
              </button>
            ) : (
              <button className="btn-stop" onClick={stopTest}>
                <Square size={15} /> Stop
              </button>
            )}
          </div>
        </div>

        <div className="runner-body">
          <div className="terminal">
            <div className="terminal-bar">
              <div className="t-dot" style={{ background: '#ff5f57' }} />
              <div className="t-dot" style={{ background: '#fbbf24' }} />
              <div className="t-dot" style={{ background: '#34d399' }} />
              <span className="terminal-title">testflow — output</span>
            </div>
            <div className="terminal-logs">
              {logs.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-icon">
                    <Terminal size={22} />
                  </div>
                  <span className="empty-text">Waiting for test execution...</span>
                </div>
              ) : (
                <>
                  {logs.map((log, i) => (
                    <div key={i} className="log-line" style={{ color: getLogColor(log.level, log.text) }}>
                      {log.text}
                    </div>
                  ))}
                  <div ref={logsEndRef} />
                </>
              )}
            </div>
          </div>

          {isRunning && progress.total > 0 && (
            <div className="progress-wrap">
              <div className="progress-meta">
                <span className="progress-label">Test Progress</span>
                <span className="progress-val">{Math.round(progressPercent)}%</span>
              </div>
              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${progressPercent}%` }} />
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}