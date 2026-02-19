import { X, RefreshCw, ExternalLink, Monitor } from 'lucide-react';

interface FrontendPreviewProps {
  url: string;
  onClose: () => void;
}

export default function FrontendPreview({ url, onClose }: FrontendPreviewProps) {
  const handleRefresh = () => {
    const iframe = document.getElementById('preview-iframe') as HTMLIFrameElement;
    if (iframe) { iframe.src = iframe.src; }
  };

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

        @keyframes backdropIn { from { opacity: 0; } to { opacity: 1; } }
        @keyframes modalSlide { from { opacity: 0; transform: scale(0.95) translateY(20px); } to { opacity: 1; transform: scale(1) translateY(0); } }

        .preview-backdrop {
          position: fixed; inset: 0; z-index: 9000;
          background: rgba(0,0,0,0.7);
          backdrop-filter: blur(12px);
          -webkit-backdrop-filter: blur(12px);
          display: flex; align-items: center; justify-content: center;
          padding: 2rem;
          animation: backdropIn 0.25s ease both;
        }

        .preview-modal {
          font-family: 'Outfit', sans-serif;
          background: #0d1117;
          border: 1px solid rgba(255,255,255,0.1);
          border-radius: 22px;
          width: 100%; max-width: 1100px;
          height: 80vh;
          display: flex; flex-direction: column;
          overflow: hidden;
          box-shadow:
            0 0 0 1px rgba(0,212,255,0.08),
            0 40px 80px rgba(0,0,0,0.7),
            inset 0 1px 0 rgba(255,255,255,0.06);
          animation: modalSlide 0.35s cubic-bezier(0.16, 1, 0.3, 1) both;
        }

        .modal-header {
          background: linear-gradient(135deg, rgba(13,17,23,0.95), rgba(20,27,40,0.95));
          border-bottom: 1px solid rgba(255,255,255,0.07);
          padding: 1rem 1.4rem;
          display: flex; align-items: center; justify-content: space-between;
          flex-shrink: 0;
        }

        .modal-header-left { display: flex; align-items: center; gap: 12px; }
        .modal-icon {
          width: 36px; height: 36px;
          background: linear-gradient(135deg, #00d4ff30, #6366f120);
          border: 1px solid rgba(0,212,255,0.2);
          border-radius: 10px;
          display: flex; align-items: center; justify-content: center;
          color: #00d4ff;
        }
        .modal-title { font-size: 1rem; font-weight: 700; color: #fff; }
        .url-chip {
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 8px;
          padding: 4px 12px;
          font-family: 'JetBrains Mono', monospace;
          font-size: 0.75rem; color: rgba(255,255,255,0.4);
          max-width: 340px;
          overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
        }

        .modal-actions { display: flex; align-items: center; gap: 8px; }

        .action-btn {
          width: 36px; height: 36px;
          background: rgba(255,255,255,0.06);
          border: 1px solid rgba(255,255,255,0.09);
          border-radius: 10px;
          display: flex; align-items: center; justify-content: center;
          color: rgba(255,255,255,0.55);
          cursor: pointer; transition: all 0.2s ease;
        }
        .action-btn:hover { background: rgba(255,255,255,0.12); color: #fff; }

        .close-btn {
          width: 36px; height: 36px;
          background: rgba(239,68,68,0.08);
          border: 1px solid rgba(239,68,68,0.18);
          border-radius: 10px;
          display: flex; align-items: center; justify-content: center;
          color: rgba(239,68,68,0.7);
          cursor: pointer; transition: all 0.2s ease;
        }
        .close-btn:hover { background: rgba(239,68,68,0.18); color: #fca5a5; }

        .browser-chrome {
          background: rgba(255,255,255,0.03);
          border-bottom: 1px solid rgba(255,255,255,0.06);
          padding: 0.55rem 1rem;
          display: flex; align-items: center; gap: 10px;
          flex-shrink: 0;
        }
        .chrome-dots { display: flex; gap: 6px; }
        .chrome-dot { width: 10px; height: 10px; border-radius: 50%; }
        .chrome-bar {
          flex: 1;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.07);
          border-radius: 6px;
          padding: 4px 10px;
          font-family: 'JetBrains Mono', monospace;
          font-size: 0.72rem;
          color: rgba(255,255,255,0.3);
          display: flex; align-items: center; gap: 6px;
        }
        .chrome-dot-lock { color: #34d399; font-size: 0.6rem; }

        .iframe-wrap {
          flex: 1;
          background: #fff;
          position: relative;
          overflow: hidden;
        }
        .preview-iframe {
          width: 100%; height: 100%; border: none; display: block;
        }
      `}</style>

      <div className="preview-backdrop" onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
        <div className="preview-modal">
          <div className="modal-header">
            <div className="modal-header-left">
              <div className="modal-icon">
                <Monitor size={18} />
              </div>
              <span className="modal-title">Frontend Preview</span>
              <div className="url-chip">{url}</div>
            </div>

            <div className="modal-actions">
              <button className="action-btn" title="Refresh" onClick={handleRefresh}>
                <RefreshCw size={15} />
              </button>
              <button className="action-btn" title="Open in new tab" onClick={() => window.open(url, '_blank')}>
                <ExternalLink size={15} />
              </button>
              <button className="close-btn" title="Close" onClick={onClose}>
                <X size={15} />
              </button>
            </div>
          </div>

          <div className="browser-chrome">
            <div className="chrome-dots">
              <div className="chrome-dot" style={{ background: '#ff5f57' }} />
              <div className="chrome-dot" style={{ background: '#fbbf24' }} />
              <div className="chrome-dot" style={{ background: '#34d399' }} />
            </div>
            <div className="chrome-bar">
              <span className="chrome-dot-lock">🔒</span>
              {url}
            </div>
          </div>

          <div className="iframe-wrap">
            <iframe id="preview-iframe" src={url} className="preview-iframe" title="Frontend Preview" />
          </div>
        </div>
      </div>
    </>
  );
}