import { useState } from 'react';
import { Plus, Trash2, TestTube, ChevronDown, ChevronUp, Pencil } from 'lucide-react';

interface TestCase {
  name: string;
  description: string;
  steps: string[];
  expected_outcome: string;
}

interface TestCaseManagerProps {
  testCases: TestCase[];
  setTestCases: (testCases: TestCase[]) => void;
}

export default function TestCaseManager({ testCases, setTestCases }: TestCaseManagerProps) {
  const [isExpanded, setIsExpanded] = useState(true);
  const [editingIndex, setEditingIndex] = useState<number | null>(null);
  const [currentTestCase, setCurrentTestCase] = useState<TestCase>({
    name: '', description: '', steps: [''], expected_outcome: 'success'
  });

  const addTestCase = () => {
    if (currentTestCase.name && currentTestCase.steps.some(s => s.trim())) {
      if (editingIndex !== null) {
        const updated = [...testCases];
        updated[editingIndex] = currentTestCase;
        setTestCases(updated);
        setEditingIndex(null);
      } else {
        setTestCases([...testCases, currentTestCase]);
      }
      setCurrentTestCase({ name: '', description: '', steps: [''], expected_outcome: 'success' });
    }
  };

  const removeTestCase = (index: number) => setTestCases(testCases.filter((_, i) => i !== index));

  const editTestCase = (index: number) => {
    setCurrentTestCase(testCases[index]);
    setEditingIndex(index);
  };

  const updateStep = (index: number, value: string) => {
    const newSteps = [...currentTestCase.steps];
    newSteps[index] = value;
    setCurrentTestCase({ ...currentTestCase, steps: newSteps });
  };

  const addStep = () => setCurrentTestCase({ ...currentTestCase, steps: [...currentTestCase.steps, ''] });

  const removeStep = (index: number) => {
    if (currentTestCase.steps.length > 1)
      setCurrentTestCase({ ...currentTestCase, steps: currentTestCase.steps.filter((_, i) => i !== index) });
  };

  return (
    <>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

        .tc-panel {
          font-family: 'Outfit', sans-serif;
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 20px;
          overflow: hidden;
        }

        .tc-header {
          background: linear-gradient(135deg, rgba(52,211,153,0.15), rgba(16,185,129,0.08));
          border-bottom: 1px solid rgba(52,211,153,0.15);
          padding: 1.25rem 1.5rem;
          display: flex; align-items: center; justify-content: space-between;
          cursor: pointer;
          user-select: none;
        }
        .tc-header-left { display: flex; align-items: center; gap: 12px; }
        .tc-header-icon {
          width: 38px; height: 38px;
          background: linear-gradient(135deg, #34d399, #059669);
          border-radius: 10px;
          display: flex; align-items: center; justify-content: center;
          box-shadow: 0 0 16px rgba(52,211,153,0.3);
        }
        .tc-title { font-size: 1.05rem; font-weight: 700; color: #fff; letter-spacing: -0.2px; }
        .tc-count {
          background: rgba(52,211,153,0.2);
          border: 1px solid rgba(52,211,153,0.3);
          color: #34d399;
          border-radius: 50px;
          padding: 2px 10px;
          font-size: 0.78rem; font-weight: 700;
        }
        .tc-toggle {
          background: rgba(255,255,255,0.08);
          border: none; border-radius: 8px;
          width: 32px; height: 32px;
          display: flex; align-items: center; justify-content: center;
          color: rgba(255,255,255,0.6);
          cursor: pointer; transition: all 0.2s;
        }
        .tc-toggle:hover { background: rgba(255,255,255,0.14); color: #fff; }

        .tc-body {
          padding: 1.5rem;
          max-height: 580px;
          overflow-y: auto;
          scrollbar-width: thin;
          scrollbar-color: rgba(255,255,255,0.1) transparent;
        }
        .tc-body::-webkit-scrollbar { width: 4px; }
        .tc-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 2px; }

        .form-card {
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 14px;
          padding: 1.25rem;
          margin-bottom: 1.5rem;
        }

        .field-label {
          font-size: 0.78rem; font-weight: 600;
          color: rgba(255,255,255,0.5);
          text-transform: uppercase; letter-spacing: 0.09em;
          margin-bottom: 0.45rem; display: block;
        }

        .field-input, .field-textarea {
          width: 100%;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.09);
          border-radius: 10px;
          padding: 0.65rem 0.85rem;
          color: #e2e8f0;
          font-family: 'Outfit', sans-serif;
          font-size: 0.88rem; outline: none;
          transition: all 0.25s ease;
          box-sizing: border-box;
        }
        .field-input::placeholder, .field-textarea::placeholder { color: rgba(255,255,255,0.18); }
        .field-input:focus, .field-textarea:focus {
          border-color: rgba(52,211,153,0.45);
          background: rgba(52,211,153,0.05);
          box-shadow: 0 0 0 3px rgba(52,211,153,0.08);
        }
        .field-textarea { resize: vertical; }
        .field-group { margin-bottom: 1rem; }

        .field-select {
          width: 100%;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.09);
          border-radius: 10px;
          padding: 0.65rem 0.85rem;
          color: #e2e8f0;
          font-family: 'Outfit', sans-serif;
          font-size: 0.88rem; outline: none;
          box-sizing: border-box;
          cursor: pointer;
          appearance: none;
        }
        .field-select option { background: #13192a; }

        .steps-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.6rem; }
        .add-step-btn {
          display: flex; align-items: center; gap: 5px;
          background: none; border: none;
          color: #34d399; font-family: 'Outfit', sans-serif;
          font-size: 0.82rem; font-weight: 600; cursor: pointer;
          transition: color 0.2s;
        }
        .add-step-btn:hover { color: #6ee7b7; }

        .step-row { display: flex; gap: 8px; margin-bottom: 7px; align-items: center; }
        .step-num {
          width: 28px; height: 36px; flex-shrink: 0;
          background: rgba(52,211,153,0.12);
          border-radius: 8px;
          display: flex; align-items: center; justify-content: center;
          color: #34d399; font-size: 0.78rem; font-weight: 700;
        }
        .step-del {
          background: none; border: none;
          color: rgba(239,68,68,0.5);
          cursor: pointer; padding: 6px;
          border-radius: 7px; transition: all 0.2s;
          flex-shrink: 0;
        }
        .step-del:hover { background: rgba(239,68,68,0.1); color: #fca5a5; }

        .btn-add-tc {
          width: 100%;
          background: linear-gradient(135deg, #34d399, #059669);
          border: none; border-radius: 11px;
          padding: 0.75rem; color: #fff;
          font-family: 'Outfit', sans-serif;
          font-size: 0.9rem; font-weight: 700;
          cursor: pointer; display: flex;
          align-items: center; justify-content: center; gap: 7px;
          transition: all 0.3s ease; letter-spacing: 0.02em;
          margin-top: 0.25rem; position: relative; overflow: hidden;
        }
        .btn-add-tc:hover {
          transform: translateY(-2px);
          box-shadow: 0 10px 28px rgba(52,211,153,0.3);
        }

        .saved-header {
          font-size: 0.78rem; font-weight: 700;
          color: rgba(255,255,255,0.45);
          text-transform: uppercase; letter-spacing: 0.1em;
          margin-bottom: 0.85rem;
        }

        .tc-item {
          background: rgba(255,255,255,0.04);
          border: 1px solid rgba(255,255,255,0.07);
          border-radius: 13px; padding: 1rem 1.1rem;
          margin-bottom: 0.75rem;
          transition: all 0.25s ease;
        }
        .tc-item:hover {
          border-color: rgba(52,211,153,0.25);
          background: rgba(52,211,153,0.04);
        }
        .tc-item-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.5rem; }
        .tc-item-name { font-size: 0.92rem; font-weight: 600; color: #fff; }
        .tc-item-desc { font-size: 0.8rem; color: rgba(255,255,255,0.4); margin-top: 2px; }
        .tc-item-actions { display: flex; gap: 5px; flex-shrink: 0; margin-left: 0.75rem; }
        .tc-btn-edit {
          background: rgba(99,102,241,0.12);
          border: 1px solid rgba(99,102,241,0.2);
          border-radius: 7px; padding: 5px 10px;
          color: #818cf8; font-family: 'Outfit', sans-serif;
          font-size: 0.78rem; font-weight: 600; cursor: pointer;
          transition: all 0.2s; display: flex; align-items: center; gap: 4px;
        }
        .tc-btn-edit:hover { background: rgba(99,102,241,0.2); color: #fff; }
        .tc-btn-del {
          background: rgba(239,68,68,0.08);
          border: 1px solid rgba(239,68,68,0.15);
          border-radius: 7px; padding: 5px 8px;
          color: rgba(239,68,68,0.6); cursor: pointer;
          transition: all 0.2s;
        }
        .tc-btn-del:hover { background: rgba(239,68,68,0.15); color: #fca5a5; }
        .tc-meta { display: flex; align-items: center; gap: 8px; margin-top: 0.5rem; }
        .meta-steps {
          font-size: 0.75rem; color: rgba(255,255,255,0.3);
        }
        .outcome-badge {
          font-size: 0.72rem; font-weight: 700;
          border-radius: 50px; padding: 2px 9px;
          text-transform: uppercase; letter-spacing: 0.06em;
        }
        .outcome-success {
          background: rgba(52,211,153,0.12);
          border: 1px solid rgba(52,211,153,0.25);
          color: #34d399;
        }
        .outcome-error {
          background: rgba(251,191,36,0.12);
          border: 1px solid rgba(251,191,36,0.25);
          color: #fbbf24;
        }
      `}</style>

      <div className="tc-panel">
        <div className="tc-header" onClick={() => setIsExpanded(!isExpanded)}>
          <div className="tc-header-left">
            <div className="tc-header-icon">
              <TestTube size={18} color="#fff" />
            </div>
            <span className="tc-title">Test Cases</span>
            <span className="tc-count">{testCases.length}</span>
          </div>
          <button className="tc-toggle" onClick={(e) => { e.stopPropagation(); setIsExpanded(!isExpanded); }}>
            {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>

        {isExpanded && (
          <div className="tc-body">
            <div className="form-card">
              <div className="field-group">
                <label className="field-label">Test Case Name</label>
                <input type="text" value={currentTestCase.name}
                  onChange={(e) => setCurrentTestCase({ ...currentTestCase, name: e.target.value })}
                  className="field-input" placeholder="Complete Login Flow Test" />
              </div>

              <div className="field-group">
                <label className="field-label">Description</label>
                <textarea value={currentTestCase.description}
                  onChange={(e) => setCurrentTestCase({ ...currentTestCase, description: e.target.value })}
                  className="field-textarea" rows={2}
                  placeholder="Test login functionality with valid credentials" />
              </div>

              <div className="field-group">
                <div className="steps-header">
                  <label className="field-label" style={{ marginBottom: 0 }}>Test Steps</label>
                  <button className="add-step-btn" onClick={addStep}>
                    <Plus size={13} /> Add Step
                  </button>
                </div>
                {currentTestCase.steps.map((step, index) => (
                  <div key={index} className="step-row">
                    <div className="step-num">{index + 1}</div>
                    <input type="text" value={step}
                      onChange={(e) => updateStep(index, e.target.value)}
                      className="field-input" placeholder="Enter step description" />
                    {currentTestCase.steps.length > 1 && (
                      <button className="step-del" onClick={() => removeStep(index)}>
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                ))}
              </div>

              <div className="field-group">
                <label className="field-label">Expected Outcome</label>
                <select value={currentTestCase.expected_outcome}
                  onChange={(e) => setCurrentTestCase({ ...currentTestCase, expected_outcome: e.target.value })}
                  className="field-select">
                  <option value="success">✓ Success</option>
                  <option value="error">✗ Error</option>
                </select>
              </div>

              <button className="btn-add-tc" onClick={addTestCase}>
                {editingIndex !== null ? <><Pencil size={16} /> Update Test Case</> : <><Plus size={16} /> Add Test Case</>}
              </button>
            </div>

            {testCases.length > 0 && (
              <div>
                <div className="saved-header">Saved Test Cases</div>
                {testCases.map((tc, index) => (
                  <div key={index} className="tc-item">
                    <div className="tc-item-header">
                      <div>
                        <div className="tc-item-name">{tc.name}</div>
                        {tc.description && <div className="tc-item-desc">{tc.description}</div>}
                      </div>
                      <div className="tc-item-actions">
                        <button className="tc-btn-edit" onClick={() => editTestCase(index)}>
                          <Pencil size={11} /> Edit
                        </button>
                        <button className="tc-btn-del" onClick={() => removeTestCase(index)}>
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </div>
                    <div className="tc-meta">
                      <span className="meta-steps">{tc.steps.length} step{tc.steps.length !== 1 ? 's' : ''}</span>
                      <span className={`outcome-badge ${tc.expected_outcome === 'success' ? 'outcome-success' : 'outcome-error'}`}>
                        {tc.expected_outcome}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}