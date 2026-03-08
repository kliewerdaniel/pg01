import React, { useState } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { Brain, Send, Sparkles, Loader2, History, Info } from 'lucide-react';
import ResultsDashboard from './components/ResultsDashboard';

const App = () => {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState(0);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  const [availableModels, setAvailableModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState('qwen3.5:9b');

  const thinkingSteps = [
    "Analyzing rhetorical patterns...",
    "Extracting linguistic markers...",
    "Local AI is conducting deep psychological profiling...",
    "Mapping persona traits (this may take 2-3 minutes on local hardware)...",
    "Finalizing archetype classification...",
    "Still processing... Large models require patience...",
    "Synthesizing results into your profile..."
  ];

  React.useEffect(() => {
    const fetchModels = async () => {
      try {
        const response = await axios.get('http://127.0.0.1:8000/api/models/');
        if (response.data.models) {
          setAvailableModels(response.data.models);
          // If our default isn't there, pick the first one
          if (!response.data.models.includes('qwen3.5:9b')) {
            setSelectedModel(response.data.models[0]);
          }
        }
      } catch (err) {
        console.error('Failed to fetch models:', err);
      }
    };
    fetchModels();
  }, []);

  const handleAnalyze = async () => {
    if (!text.trim()) return;
    
    setLoading(true);
    setLoadingStep(0);
    setError(null);
    setResults(null);

    // Progress timer for loading steps
    const interval = setInterval(() => {
      setLoadingStep(prev => (prev < thinkingSteps.length - 1 ? prev + 1 : prev));
    }, 15000); // Change every 15s since it takes ~2 mins
    
    try {
      const response = await axios.post('http://127.0.0.1:8000/api/analyze/', { 
        text,
        model: selectedModel
      }, {
        timeout: 600000 // 10 minute timeout to match backend
      });
      setResults(response.data);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to analyze text. Please ensure the backend and Ollama are running.');
    } finally {
      clearInterval(interval);
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <header style={{ textAlign: 'center', marginBottom: '4rem', marginTop: '2rem' }}>
        <motion.div 
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ duration: 0.5 }}
          style={{ display: 'inline-flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}
        >
          <div style={{ background: 'var(--primary)', padding: '0.75rem', borderRadius: '16px', display: 'flex' }}>
            <Brain size={32} color="white" />
          </div>
          <h1 className="gradient-text" style={{ fontSize: '2.5rem' }}>Writing Persona</h1>
        </motion.div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.2rem' }}>
          Uncover the psychological and rhetorical essence of your writing.
        </p>
      </header>

      <main>
        <div className="glass-card" style={{ marginBottom: '3rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <Sparkles size={20} color="var(--primary)" />
              <h2 style={{ fontSize: '1.25rem' }}>Enter text for analysis</h2>
            </div>
            
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>Model:</span>
              <select 
                value={selectedModel} 
                onChange={(e) => setSelectedModel(e.target.value)}
                disabled={loading}
                style={{
                  background: 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '8px',
                  color: 'white',
                  padding: '0.4rem 0.8rem',
                  fontSize: '0.9rem',
                  outline: 'none',
                  cursor: 'pointer'
                }}
              >
                {availableModels.length > 0 ? (
                  availableModels.map(m => (
                    <option key={m} value={m}>{m}</option>
                  ))
                ) : (
                  <option value="qwen3.5:9b">qwen3.5:9b (default)</option>
                )}
              </select>
            </div>
          </div>
          
          <textarea
            placeholder="Paste your text here (minimum 50 words recommended for best results)..."
            value={text}
            onChange={(e) => setText(e.target.value)}
            disabled={loading}
          />
          
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              <Info size={16} />
              <span>Max 1500 words supported</span>
            </div>
            <button 
              className={`btn-primary ${loading ? 'loading' : ''}`}
              onClick={handleAnalyze}
              disabled={loading || !text.trim()}
            >
              {loading ? (
                <>
                  <Loader2 className="animate-spin" size={20} />
                  <span>{thinkingSteps[loadingStep]}</span>
                </>
              ) : (
                <>
                  <Send size={20} />
                  <span>Analyze Persona</span>
                </>
              )}
            </button>
          </div>

          <AnimatePresence>
            {error && (
              <motion.div 
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                style={{ 
                  marginTop: '1.5rem', 
                  padding: '1rem', 
                  background: 'rgba(239, 68, 68, 0.1)', 
                  border: '1px solid rgba(239, 68, 68, 0.2)',
                  borderRadius: '12px',
                  color: '#fca5a5',
                  fontSize: '0.9rem'
                }}
              >
                {error}
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <AnimatePresence>
          {results && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
            >
              <ResultsDashboard results={results} />
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      <footer style={{ textAlign: 'center', marginTop: '4rem', paddingBottom: '3rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
        <p>© 2026 Writing Persona Analyzer • Powered by Local AI</p>
      </footer>
    </div>
  );
};

export default App;
