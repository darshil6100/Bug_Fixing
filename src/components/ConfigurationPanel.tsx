import { Settings, Database, Globe, Key, Code, Folder } from 'lucide-react';

interface ConfigProps {
  config: {
    frontend_url: string;
    frontend_path: string;
    backend_path: string;
    llm_api_key: string;
    programming_language_frontend: string;
    programming_language_backend: string;
    backend_target_files: string[];
    frontend_target_files: string[];
  };
  setConfig: (config: any) => void;
}

export default function ConfigurationPanel({ config, setConfig }: ConfigProps) {
  const updateConfig = (key: string, value: any) => setConfig({ ...config, [key]: value });
  const updateArrayField = (key: string, value: string) => {
    const items = value.split('\n').filter(line => line.trim());
    updateConfig(key, items);
  };

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

        .config-panel {
          font-family: 'Outfit', sans-serif;
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 20px;
          overflow: hidden;
        }

        .panel-header {
          background: linear-gradient(135deg, rgba(0,212,255,0.15), rgba(99,102,241,0.1));
          border-bottom: 1px solid rgba(0,212,255,0.15);
          padding: 1.25rem 1.5rem;
          display: flex;
          align-items: center;
          gap: 12px;
        }
        .panel-header-icon {
          width: 38px; height: 38px;
          background: linear-gradient(135deg, #00d4ff, #6366f1);
          border-radius: 10px;
          display: flex; align-items: center; justify-content: center;
          box-shadow: 0 0 16px rgba(0,212,255,0.3);
        }
        .panel-title {
          font-size: 1.05rem; font-weight: 700;
          color: #fff; letter-spacing: -0.2px;
        }

        .panel-body {
          padding: 1.5rem;
          max-height: 580px;
          overflow-y: auto;
          scrollbar-width: thin;
          scrollbar-color: rgba(255,255,255,0.1) transparent;
        }
        .panel-body::-webkit-scrollbar { width: 4px; }
        .panel-body::-webkit-scrollbar-track { background: transparent; }
        .panel-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 2px; }

        .field-group { margin-bottom: 1.1rem; }

        .field-label {
          display: flex; align-items: center; gap: 7px;
          font-size: 0.78rem; font-weight: 600;
          color: rgba(255,255,255,0.5);
          text-transform: uppercase; letter-spacing: 0.09em;
          margin-bottom: 0.45rem;
        }

        .field-input, .field-textarea, .field-select {
          width: 100%;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.09);
          border-radius: 11px;
          padding: 0.7rem 0.9rem;
          color: #e2e8f0;
          font-family: 'Outfit', sans-serif;
          font-size: 0.9rem;
          outline: none;
          transition: all 0.25s ease;
          box-sizing: border-box;
        }
        .field-input::placeholder, .field-textarea::placeholder { color: rgba(255,255,255,0.18); }
        .field-input:focus, .field-textarea:focus, .field-select:focus {
          border-color: rgba(0, 212, 255, 0.45);
          background: rgba(0, 212, 255, 0.05);
          box-shadow: 0 0 0 3px rgba(0, 212, 255, 0.08);
        }

        .field-textarea {
          font-family: 'JetBrains Mono', monospace;
          font-size: 0.8rem; resize: vertical;
          line-height: 1.6;
        }

        .field-select {
          appearance: none;
          cursor: pointer;
        }
        .field-select option { background: #13192a; color: #e2e8f0; }

        .two-col-fields {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 0.8rem;
        }

        .section-divider {
          height: 1px;
          background: rgba(255,255,255,0.06);
          margin: 1.25rem 0;
        }

        .section-label {
          font-size: 0.72rem; font-weight: 700;
          color: rgba(0,212,255,0.6);
          text-transform: uppercase; letter-spacing: 0.12em;
          margin-bottom: 0.9rem;
        }
      `}</style>

      <div className="config-panel">
        <div className="panel-header">
          <div className="panel-header-icon">
            <Settings size={18} color="#fff" />
          </div>
          <span className="panel-title">Configuration</span>
        </div>

        <div className="panel-body">
          <div className="section-label">Connection</div>

          <div className="field-group">
            <label className="field-label"><Globe size={11} /> Frontend URL</label>
            <input type="text" value={config.frontend_url}
              onChange={(e) => updateConfig('frontend_url', e.target.value)}
              className="field-input" placeholder="http://localhost:8100/dashboard" />
          </div>

          <div className="section-divider" />
          <div className="section-label">Paths</div>

          <div className="field-group">
            <label className="field-label"><Folder size={11} /> Frontend Path</label>
            <input type="text" value={config.frontend_path}
              onChange={(e) => updateConfig('frontend_path', e.target.value)}
              className="field-input" placeholder="D:/Project/Frontend" />
          </div>

          <div className="field-group">
            <label className="field-label"><Database size={11} /> Backend Path</label>
            <input type="text" value={config.backend_path}
              onChange={(e) => updateConfig('backend_path', e.target.value)}
              className="field-input" placeholder="D:/Project/Backend" />
          </div>

          <div className="section-divider" />
          <div className="section-label">Credentials</div>

          <div className="field-group">
            <label className="field-label"><Key size={11} /> LLM API Key</label>
            <input type="password" value={config.llm_api_key}
              onChange={(e) => updateConfig('llm_api_key', e.target.value)}
              className="field-input" placeholder="sk-••••••••••••••••" />
          </div>

          <div className="section-divider" />
          <div className="section-label">Languages</div>

          <div className="two-col-fields" style={{ marginBottom: '1.1rem' }}>
            <div className="field-group" style={{ marginBottom: 0 }}>
              <label className="field-label"><Code size={11} /> Frontend</label>
              <input type="text" value={config.programming_language_frontend}
                onChange={(e) => updateConfig('programming_language_frontend', e.target.value)}
                className="field-input" placeholder="angular + ionic" />
            </div>
            <div className="field-group" style={{ marginBottom: 0 }}>
              <label className="field-label"><Code size={11} /> Backend</label>
              <input type="text" value={config.programming_language_backend}
                onChange={(e) => updateConfig('programming_language_backend', e.target.value)}
                className="field-input" placeholder="python" />
            </div>
          </div>

          <div className="section-divider" />
          <div className="section-label">Target Files</div>

          <div className="field-group">
            <label className="field-label">Backend Target Files</label>
            <textarea
              value={config.backend_target_files.join('\n')}
              onChange={(e) => updateArrayField('backend_target_files', e.target.value)}
              className="field-textarea" rows={3}
              placeholder={"app/routes/auth.py\napp/services/auth_service.py"}
            />
          </div>

          <div className="field-group">
            <label className="field-label">Frontend Target Files</label>
            <textarea
              value={config.frontend_target_files.join('\n')}
              onChange={(e) => updateArrayField('frontend_target_files', e.target.value)}
              className="field-textarea" rows={3}
              placeholder={"src/app/pages/dashboard/dashboard.component.ts\nsrc/app/pages/dashboard/dashboard.component.html"}
            />
          </div>
        </div>
      </div>
    </>
  );
}