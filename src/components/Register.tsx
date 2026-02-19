import { useState } from 'react';
import { UserPlus, Mail, Lock, Zap } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

interface RegisterProps {
  onToggleMode: () => void;
}

export default function Register({ onToggleMode }: RegisterProps) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { signUp } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) { setError('Passwords do not match'); return; }
    if (password.length < 6) { setError('Password must be at least 6 characters'); return; }

    setLoading(true);
    const { error } = await signUp(email, password);
    if (error) setError(error.message);
    setLoading(false);
  };

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

        .register-root {
          font-family: 'Outfit', sans-serif;
          min-height: 100vh;
          background: #080c14;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 1.5rem;
          position: relative;
          overflow: hidden;
        }

        .orb {
          position: absolute;
          border-radius: 50%;
          filter: blur(80px);
          opacity: 0.35;
          pointer-events: none;
        }
        .orb-r1 {
          width: 500px; height: 500px;
          background: radial-gradient(circle, #a78bfa, transparent 70%);
          top: -150px; right: -100px;
          animation: rdrift1 14s ease-in-out infinite alternate;
        }
        .orb-r2 {
          width: 400px; height: 400px;
          background: radial-gradient(circle, #34d399, transparent 70%);
          bottom: -100px; left: -80px;
          animation: rdrift2 16s ease-in-out infinite alternate;
        }
        @keyframes rdrift1 { to { transform: translate(-40px, 50px); } }
        @keyframes rdrift2 { to { transform: translate(40px, -40px); } }

        .grid-bg {
          position: absolute;
          inset: 0;
          background-image:
            linear-gradient(rgba(167, 139, 250, 0.04) 1px, transparent 1px),
            linear-gradient(90deg, rgba(167, 139, 250, 0.04) 1px, transparent 1px);
          background-size: 60px 60px;
          pointer-events: none;
        }

        .card {
          background: rgba(255,255,255,0.04);
          backdrop-filter: blur(24px);
          -webkit-backdrop-filter: blur(24px);
          border: 1px solid rgba(255,255,255,0.1);
          border-radius: 24px;
          padding: 2.75rem;
          width: 100%;
          max-width: 440px;
          position: relative;
          z-index: 10;
          box-shadow:
            0 0 0 1px rgba(167, 139, 250, 0.08),
            0 32px 64px rgba(0,0,0,0.5),
            inset 0 1px 0 rgba(255,255,255,0.08);
          animation: slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
        }
        @keyframes slideUp {
          from { opacity: 0; transform: translateY(32px) scale(0.97); }
          to   { opacity: 1; transform: translateY(0) scale(1); }
        }

        .logo-wrap {
          display: flex; align-items: center; justify-content: center;
          margin-bottom: 2rem; gap: 12px;
        }
        .logo-icon {
          width: 52px; height: 52px;
          background: linear-gradient(135deg, #a78bfa, #34d399);
          border-radius: 14px;
          display: flex; align-items: center; justify-content: center;
          box-shadow: 0 0 30px rgba(167, 139, 250, 0.4);
        }
        .logo-text {
          font-size: 1.6rem; font-weight: 800;
          background: linear-gradient(90deg, #fff 0%, #a78bfa 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          background-clip: text;
          letter-spacing: -0.5px;
        }

        .card h1 {
          font-size: 1.75rem; font-weight: 700; color: #fff;
          text-align: center; margin-bottom: 0.4rem; letter-spacing: -0.5px;
        }
        .card .subtitle {
          text-align: center; color: rgba(255,255,255,0.45);
          font-size: 0.9rem; margin-bottom: 2rem;
        }

        .field-label {
          display: flex; align-items: center; gap: 6px;
          font-size: 0.8rem; font-weight: 600;
          color: rgba(255,255,255,0.6);
          text-transform: uppercase; letter-spacing: 0.08em;
          margin-bottom: 0.5rem;
        }
        .field-input {
          width: 100%;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.1);
          border-radius: 12px;
          padding: 0.8rem 1rem;
          color: #fff;
          font-family: 'Outfit', sans-serif;
          font-size: 0.95rem;
          outline: none;
          transition: all 0.25s ease;
          box-sizing: border-box;
        }
        .field-input::placeholder { color: rgba(255,255,255,0.2); }
        .field-input:focus {
          border-color: rgba(167, 139, 250, 0.5);
          background: rgba(167, 139, 250, 0.05);
          box-shadow: 0 0 0 3px rgba(167, 139, 250, 0.1);
        }
        .field-group { margin-bottom: 1.25rem; }

        .error-box {
          background: rgba(239, 68, 68, 0.12);
          border: 1px solid rgba(239, 68, 68, 0.3);
          border-radius: 10px; padding: 0.75rem 1rem;
          color: #fca5a5; font-size: 0.85rem; margin-bottom: 1.25rem;
        }

        .btn-primary {
          width: 100%;
          background: linear-gradient(135deg, #a78bfa, #34d399);
          border: none; border-radius: 12px;
          padding: 0.9rem 1.5rem; color: #fff;
          font-family: 'Outfit', sans-serif;
          font-size: 1rem; font-weight: 700; cursor: pointer;
          display: flex; align-items: center; justify-content: center;
          gap: 8px; transition: all 0.3s ease;
          margin-top: 0.5rem; letter-spacing: 0.02em;
          position: relative; overflow: hidden;
        }
        .btn-primary::before {
          content: ''; position: absolute; inset: 0;
          background: linear-gradient(135deg, rgba(255,255,255,0.15), transparent);
          opacity: 0; transition: opacity 0.3s;
        }
        .btn-primary:hover::before { opacity: 1; }
        .btn-primary:hover {
          transform: translateY(-2px);
          box-shadow: 0 12px 32px rgba(167, 139, 250, 0.35);
        }
        .btn-primary:active { transform: translateY(0); }
        .btn-primary:disabled { opacity: 0.5; cursor: not-allowed; transform: none; box-shadow: none; }

        .spinner {
          width: 18px; height: 18px;
          border: 2px solid rgba(255,255,255,0.3);
          border-top-color: #fff; border-radius: 50%;
          animation: spin 0.7s linear infinite;
        }
        @keyframes spin { to { transform: rotate(360deg); } }

        .toggle-text { text-align: center; margin-top: 1.75rem; color: rgba(255,255,255,0.4); font-size: 0.875rem; }
        .toggle-link {
          background: none; border: none; color: #a78bfa;
          font-family: 'Outfit', sans-serif; font-weight: 600;
          cursor: pointer; font-size: 0.875rem; transition: color 0.2s; padding: 0;
        }
        .toggle-link:hover { color: #fff; }
      `}</style>

      <div className="register-root">
        <div className="orb orb-r1" />
        <div className="orb orb-r2" />
        <div className="grid-bg" />

        <div className="card">
          <div className="logo-wrap">
            <div className="logo-icon">
              <Zap size={26} color="#fff" strokeWidth={2.5} />
            </div>
            <span className="logo-text">TestFlow AI</span>
          </div>

          <h1>Create account</h1>
          <p className="subtitle">Start automating your tests today</p>

          <form onSubmit={handleSubmit}>
            {error && <div className="error-box">{error}</div>}

            <div className="field-group">
              <label className="field-label"><Mail size={12} /> Email address</label>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                className="field-input" placeholder="you@example.com" required />
            </div>

            <div className="field-group">
              <label className="field-label"><Lock size={12} /> Password</label>
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                className="field-input" placeholder="At least 6 characters" required />
            </div>

            <div className="field-group">
              <label className="field-label"><Lock size={12} /> Confirm password</label>
              <input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)}
                className="field-input" placeholder="Re-enter your password" required />
            </div>

            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? (
                <><div className="spinner" /> Creating account...</>
              ) : (
                <><UserPlus size={18} /> Create Account</>
              )}
            </button>
          </form>

          <p className="toggle-text">
            Already have an account?{' '}
            <button className="toggle-link" onClick={onToggleMode}>Sign in</button>
          </p>
        </div>
      </div>
    </>
  );
}