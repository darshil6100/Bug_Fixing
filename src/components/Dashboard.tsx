import { useState } from 'react';
import { LogOut, User, Zap, Activity } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import ConfigurationPanel from './ConfigurationPanel';
import TestCaseManager from './TestCaseManager';
import TestRunner from './TestRunner';
import FrontendPreview from './FrontendPreview';

interface TestCase {
  name: string;
  description: string;
  steps: string[];
  expected_outcome: string;
}

export default function Dashboard() {
  const { user, signOut } = useAuth();
  const [config, setConfig] = useState({
    frontend_url: '',
    frontend_path: '',
    backend_path: '',
    llm_api_key: '',
    programming_language_frontend: '',
    programming_language_backend: '',
    backend_target_files: [],
    frontend_target_files: []
  });
  const [testCases, setTestCases] = useState<TestCase[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [showPreview, setShowPreview] = useState(false);

  const handleLogout = async () => { await signOut(); };

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

        * { box-sizing: border-box; margin: 0; padding: 0; }

        .dash-root {
          font-family: 'Outfit', sans-serif;
          min-height: 100vh;
          background: #080c14;
          position: relative;
          overflow-x: hidden;
        }

        .bg-mesh {
          position: fixed;
          inset: 0;
          pointer-events: none;
          z-index: 0;
        }
        .bg-mesh::before {
          content: '';
          position: absolute; inset: 0;
          background-image:
            linear-gradient(rgba(0, 212, 255, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(0, 212, 255, 0.03) 1px, transparent 1px);
          background-size: 60px 60px;
        }
        .bg-orb-1 {
          position: fixed;
          width: 600px; height: 600px;
          background: radial-gradient(circle, rgba(0,212,255,0.12), transparent 70%);
          top: -200px; left: -200px;
          border-radius: 50%; filter: blur(60px);
          pointer-events: none; z-index: 0;
        }
        .bg-orb-2 {
          position: fixed;
          width: 500px; height: 500px;
          background: radial-gradient(circle, rgba(99,102,241,0.1), transparent 70%);
          bottom: -150px; right: -150px;
          border-radius: 50%; filter: blur(60px);
          pointer-events: none; z-index: 0;
        }

        /* HEADER */
        .header {
          position: sticky; top: 0; z-index: 100;
          background: rgba(8, 12, 20, 0.8);
          backdrop-filter: blur(20px);
          -webkit-backdrop-filter: blur(20px);
          border-bottom: 1px solid rgba(255,255,255,0.07);
          padding: 0 2.5rem;
        }
        .header-inner {
          max-width: 1400px;
          margin: 0 auto;
          height: 68px;
          display: flex;
          align-items: center;
          justify-content: space-between;
        }

        .brand {
          display: flex; align-items: center; gap: 10px;
          text-decoration: none;
        }
        .brand-icon {
          width: 36px; height: 36px;
          background: linear-gradient(135deg, #00d4ff, #6366f1);
          border-radius: 10px;
          display: flex; align-items: center; justify-content: center;
          box-shadow: 0 0 20px rgba(0, 212, 255, 0.3);
        }
        .brand-name {
          font-size: 1.2rem; font-weight: 800;
          background: linear-gradient(90deg, #fff 0%, #00d4ff 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
          letter-spacing: -0.3px;
        }

        .header-right { display: flex; align-items: center; gap: 12px; }

        .status-pill {
          display: flex; align-items: center; gap: 8px;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 50px;
          padding: 6px 14px;
        }
        .status-dot {
          width: 8px; height: 8px; border-radius: 50%;
          background: #34d399;
          box-shadow: 0 0 8px #34d399;
          animation: pulse-dot 2s ease-in-out infinite;
        }
        @keyframes pulse-dot {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }

        .user-chip {
          display: flex; align-items: center; gap: 8px;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 50px;
          padding: 6px 14px 6px 8px;
        }
        .user-avatar {
          width: 28px; height: 28px;
          background: linear-gradient(135deg, #00d4ff, #6366f1);
          border-radius: 50%;
          display: flex; align-items: center; justify-content: center;
        }
        .user-email {
          font-size: 0.82rem;
          color: rgba(255,255,255,0.7);
          max-width: 180px;
          overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
        }

        .btn-logout {
          display: flex; align-items: center; gap: 7px;
          background: rgba(239,68,68,0.1);
          border: 1px solid rgba(239,68,68,0.25);
          border-radius: 50px;
          padding: 7px 16px;
          color: #fca5a5;
          font-family: 'Outfit', sans-serif;
          font-size: 0.85rem; font-weight: 600;
          cursor: pointer;
          transition: all 0.25s ease;
        }
        .btn-logout:hover {
          background: rgba(239,68,68,0.2);
          border-color: rgba(239,68,68,0.4);
          color: #fff;
        }

        /* MAIN CONTENT */
        .main-content {
          position: relative; z-index: 1;
          max-width: 1400px;
          margin: 0 auto;
          padding: 2.5rem 2.5rem 4rem;
        }

        /* Hero stats bar */
        .stats-bar {
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          gap: 1rem;
          margin-bottom: 2rem;
        }
        .stat-card {
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 16px;
          padding: 1.25rem 1.5rem;
          display: flex; align-items: center; gap: 1rem;
          transition: all 0.3s ease;
        }
        .stat-card:hover {
          border-color: rgba(0, 212, 255, 0.25);
          background: rgba(0, 212, 255, 0.04);
          transform: translateY(-2px);
        }
        .stat-icon {
          width: 44px; height: 44px; border-radius: 12px;
          display: flex; align-items: center; justify-content: center;
          flex-shrink: 0;
        }
        .stat-icon-cyan { background: rgba(0,212,255,0.15); color: #00d4ff; }
        .stat-icon-purple { background: rgba(99,102,241,0.15); color: #818cf8; }
        .stat-icon-green { background: rgba(52,211,153,0.15); color: #34d399; }
        .stat-label { font-size: 0.8rem; color: rgba(255,255,255,0.45); margin-bottom: 3px; }
        .stat-value { font-size: 1.5rem; font-weight: 700; color: #fff; letter-spacing: -0.5px; }

        /* Grid layout */
        .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; margin-bottom: 1.5rem; }
        @media (max-width: 1024px) { .two-col { grid-template-columns: 1fr; } }

        /* Section panel base styles - children panels use these */
        :global(.panel) {
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 20px;
          overflow: hidden;
        }
      `}</style>

      <div className="dash-root">
        <div className="bg-mesh" />
        <div className="bg-orb-1" />
        <div className="bg-orb-2" />

        <header className="header">
          <div className="header-inner">
            <div className="brand">
              <div className="brand-icon">
                <Zap size={20} color="#fff" strokeWidth={2.5} />
              </div>
              <span className="brand-name">TestFlow AI</span>
            </div>

            <div className="header-right">
              <div className="status-pill">
                <div className="status-dot" />
                <span style={{ fontSize: '0.8rem', color: 'rgba(255,255,255,0.5)' }}>System Online</span>
              </div>

              <div className="user-chip">
                <div className="user-avatar">
                  <User size={14} color="#fff" />
                </div>
                <span className="user-email">{user?.email}</span>
              </div>

              <button className="btn-logout" onClick={handleLogout}>
                <LogOut size={14} />
                Logout
              </button>
            </div>
          </div>
        </header>

        <main className="main-content">
          <div className="stats-bar">
            <div className="stat-card">
              <div className="stat-icon stat-icon-cyan">
                <Activity size={22} />
              </div>
              <div>
                <div className="stat-label">Test Cases</div>
                <div className="stat-value">{testCases.length}</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon stat-icon-purple">
                <Zap size={22} />
              </div>
              <div>
                <div className="stat-label">Status</div>
                <div className="stat-value" style={{ fontSize: '1rem', paddingTop: '4px', color: isRunning ? '#34d399' : 'rgba(255,255,255,0.5)' }}>
                  {isRunning ? '● Running' : '○ Idle'}
                </div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon stat-icon-green">
                <User size={22} />
              </div>
              <div>
                <div className="stat-label">Workspace</div>
                <div className="stat-value" style={{ fontSize: '1rem', paddingTop: '4px' }}>Active</div>
              </div>
            </div>
          </div>

          <div className="two-col">
            <ConfigurationPanel config={config} setConfig={setConfig} />
            <TestCaseManager testCases={testCases} setTestCases={setTestCases} />
          </div>

          <TestRunner
            config={config}
            testCases={testCases}
            isRunning={isRunning}
            setIsRunning={setIsRunning}
            onShowPreview={() => setShowPreview(true)}
          />
        </main>

        {showPreview && config.frontend_url && (
          <FrontendPreview url={config.frontend_url} onClose={() => setShowPreview(false)} />
        )}
      </div>
    </>
  );
}