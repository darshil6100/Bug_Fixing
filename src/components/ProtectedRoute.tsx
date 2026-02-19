import { ReactNode } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Zap } from 'lucide-react';

interface ProtectedRouteProps {
  children: ReactNode;
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <>
        <style>{`
          @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700;800&display=swap');

          .loading-root {
            font-family: 'Outfit', sans-serif;
            min-height: 100vh;
            background: #080c14;
            display: flex; flex-direction: column;
            align-items: center; justify-content: center;
            gap: 1.5rem;
            position: relative; overflow: hidden;
          }

          .loading-orb {
            position: absolute; border-radius: 50%; filter: blur(80px); opacity: 0.2;
            pointer-events: none;
          }
          .loading-orb-1 {
            width: 400px; height: 400px;
            background: radial-gradient(circle, #00d4ff, transparent 70%);
            top: -100px; left: -100px;
            animation: lo1 8s ease-in-out infinite alternate;
          }
          .loading-orb-2 {
            width: 350px; height: 350px;
            background: radial-gradient(circle, #6366f1, transparent 70%);
            bottom: -100px; right: -100px;
            animation: lo2 10s ease-in-out infinite alternate;
          }
          @keyframes lo1 { to { transform: translate(30px, 30px); } }
          @keyframes lo2 { to { transform: translate(-30px, -30px); } }

          .loading-card {
            position: relative; z-index: 1;
            display: flex; flex-direction: column; align-items: center; gap: 1.25rem;
          }

          .loading-logo {
            width: 64px; height: 64px;
            background: linear-gradient(135deg, #00d4ff, #6366f1);
            border-radius: 18px;
            display: flex; align-items: center; justify-content: center;
            box-shadow: 0 0 40px rgba(0,212,255,0.4);
            animation: pulse-logo 2s ease-in-out infinite;
          }
          @keyframes pulse-logo {
            0%, 100% { box-shadow: 0 0 40px rgba(0,212,255,0.4); }
            50% { box-shadow: 0 0 60px rgba(0,212,255,0.7), 0 0 80px rgba(99,102,241,0.3); }
          }

          .loading-text {
            font-size: 1rem; font-weight: 600;
            color: rgba(255,255,255,0.4);
            letter-spacing: 0.05em;
          }

          .loading-dots { display: flex; gap: 6px; }
          .loading-dot {
            width: 6px; height: 6px; border-radius: 50%;
            background: rgba(0,212,255,0.6);
            animation: dot-bounce 1.4s ease-in-out infinite;
          }
          .loading-dot:nth-child(2) { animation-delay: 0.2s; }
          .loading-dot:nth-child(3) { animation-delay: 0.4s; }
          @keyframes dot-bounce {
            0%, 80%, 100% { transform: scale(0.8); opacity: 0.5; }
            40% { transform: scale(1.2); opacity: 1; }
          }
        `}</style>

        <div className="loading-root">
          <div className="loading-orb loading-orb-1" />
          <div className="loading-orb loading-orb-2" />
          <div className="loading-card">
            <div className="loading-logo">
              <Zap size={30} color="#fff" strokeWidth={2.5} />
            </div>
            <span className="loading-text">Authenticating</span>
            <div className="loading-dots">
              <div className="loading-dot" />
              <div className="loading-dot" />
              <div className="loading-dot" />
            </div>
          </div>
        </div>
      </>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}