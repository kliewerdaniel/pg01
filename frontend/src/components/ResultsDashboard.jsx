import React from 'react';
import {
  Chart as ChartJS,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from 'chart.js';
import { Radar } from 'react-chartjs-2';
import { motion } from 'framer-motion';
import { Target, MessageSquare, Quote, BarChart3, TrendingUp, User, Brain } from 'lucide-react';

ChartJS.register(
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend
);

const StatCard = ({ icon, label, value, color }) => (
  <div className="glass-card" style={{ padding: '1.5rem', textAlign: 'center' }}>
    <div style={{ color, marginBottom: '0.75rem', display: 'flex', justifyContent: 'center' }}>{icon}</div>
    <div style={{ fontSize: '1.5rem', fontWeight: '700', marginBottom: '0.25rem' }}>{value}</div>
    <div style={{ color: 'var(--text-secondary)', fontSize: '0.8rem' }}>{label}</div>
  </div>
);

const ResultsDashboard = ({ results }) => {
  // Defensive check for results prop
  if (!results) return null;

  const { 
    traits = {}, 
    archetype = { name: 'Unknown', confidence: 0 }, 
    explanation = '', 
    stats = { lexical_diversity: 0, word_count: 0 }, 
    readability = { reading_ease: 0 }, 
    rhetoric = {},
    system_prompt = '', 
    detailed_psychology = '' 
  } = results;

  const [copied, setCopied] = React.useState(false);

  const copyToClipboard = () => {
    if (!system_prompt) return;
    navigator.clipboard.writeText(system_prompt).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }).catch(err => console.error('Failed to copy text: ', err));
  };

  const traitKeys = Object.keys(traits);
  const radarData = {
    labels: traitKeys.map(t => t.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')),
    datasets: [
      {
        label: 'Persona Traits',
        data: traitKeys.map(k => traits[k]),
        backgroundColor: 'rgba(99, 102, 241, 0.2)',
        borderColor: '#6366f1',
        borderWidth: 2,
        pointBackgroundColor: '#6366f1',
        pointBorderColor: '#fff',
        pointHoverBackgroundColor: '#fff',
        pointHoverBorderColor: '#6366f1',
      },
    ],
  };

  const radarOptions = {
    scales: {
      r: {
        angleLines: { color: 'rgba(255, 255, 255, 0.1)' },
        grid: { color: 'rgba(255, 255, 255, 0.1)' },
        pointLabels: { color: '#94a3b8', font: { size: 10 } },
        ticks: { display: false, stepSize: 0.2 },
        suggestedMin: 0,
        suggestedMax: 1,
      },
    },
    plugins: {
      legend: { display: false },
    },
    maintainAspectRatio: false
  };

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
      {/* Top Section: Archetype and Radar Chart */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) minmax(0, 1fr)', gap: '2rem' }}>
        {/* Archetype Profile */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          <div className="glass-card" style={{ flex: 1 }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '1.5rem' }}>
              <div style={{ 
                background: 'linear-gradient(135deg, var(--primary), var(--secondary))', 
                padding: '1.5rem', 
                borderRadius: '20px',
                display: 'flex'
              }}>
                <User size={40} color="white" />
              </div>
              <div style={{ overflow: 'hidden' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '0.5rem', flexWrap: 'wrap' }}>
                  <h3 style={{ fontSize: '2rem' }}>{archetype.name}</h3>
                  <span style={{ 
                    background: 'rgba(99, 102, 241, 0.1)', 
                    color: 'var(--primary)', 
                    padding: '0.25rem 0.75rem', 
                    borderRadius: '100px',
                    fontSize: '0.8rem',
                    fontWeight: '600',
                    border: '1px solid var(--primary-glow)'
                  }}>
                    {Math.round((archetype.confidence || 0) * 100)}% Match
                  </span>
                </div>
                <p style={{ color: 'var(--text-secondary)', lineHeight: '1.6', fontSize: '1.1rem' }}>
                  {explanation}
                </p>
              </div>
            </div>
          </div>

          {/* Stats Row */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
            <StatCard 
              icon={<Target size={18} />} 
              label="Lexical" 
              value={`${Math.round((stats.lexical_diversity || 0) * 100)}%`} 
              color="#6366f1"
            />
            <StatCard 
              icon={<TrendingUp size={18} />} 
              label="Ease" 
              value={Math.round(readability.reading_ease || 0)} 
              color="#ec4899"
            />
            <StatCard 
              icon={<MessageSquare size={18} />} 
              label="Words" 
              value={stats.word_count || 0} 
              color="#8b5cf6"
            />
          </div>
        </div>

        {/* Radar Chart */}
        <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', height: '100%' }}>
          <h3 style={{ marginBottom: '1rem', fontSize: '1.1rem' }}>Psychological Profile</h3>
          <div style={{ width: '100%', height: '300px', position: 'relative' }}>
            {traitKeys.length > 0 ? (
              <Radar data={radarData} options={radarOptions} />
            ) : (
              <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>
                No traits detected
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Middle Section: Detailed Psychology */}
      <div className="glass-card">
        <h3 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <Brain size={20} color="var(--primary)" />
          Psychological Deep-Dive
        </h3>
        <div style={{ 
          color: 'var(--text-secondary)', 
          lineHeight: '1.8', 
          fontSize: '1.05rem',
          whiteSpace: 'pre-line' 
        }}>
          {detailed_psychology || explanation || "Analyzing deeper psychological patterns..."}
        </div>
      </div>

      {/* Bottom Section: Style Prompt and Rhetoric */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.5fr) minmax(0, 1fr)', gap: '2rem' }}>
        {/* System Prompt */}
        <div className="glass-card" style={{ position: 'relative' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <Quote size={20} color="var(--secondary)" />
              Style Mimicry Prompt
            </h3>
            <button 
              onClick={copyToClipboard}
              disabled={!system_prompt}
              style={{
                background: copied ? 'var(--success, #10b981)' : 'rgba(255,255,255,0.05)',
                border: '1px solid rgba(255,255,255,0.1)',
                padding: '0.4rem 0.8rem',
                borderRadius: '8px',
                color: 'white',
                fontSize: '0.8rem',
                cursor: system_prompt ? 'pointer' : 'not-allowed',
                transition: 'all 0.2s'
              }}
            >
              {copied ? 'Copied!' : 'Copy Prompt'}
            </button>
          </div>
          <div style={{ 
            background: 'rgba(0,0,0,0.2)', 
            padding: '1.25rem', 
            borderRadius: '12px', 
            fontFamily: 'monospace',
            fontSize: '0.9rem',
            color: '#94a3b8',
            border: '1px solid rgba(255,255,255,0.05)',
            maxHeight: '200px',
            overflowY: 'auto'
          }}>
            {system_prompt || "Generating style guidelines..."}
          </div>
        </div>

        {/* Rhetoric Patterns */}
        <div className="glass-card">
          <h3 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <BarChart3 size={20} />
            Rhetorical Markers
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '0.75rem' }}>
            {Object.entries(rhetoric).length > 0 ? (
              Object.entries(rhetoric).map(([key, val]) => (
                <div key={key} style={{ display: 'flex', justifyContent: 'space-between', padding: '0.6rem 0.75rem', borderRadius: '10px', background: 'rgba(255,255,255,0.02)' }}>
                  <span style={{ color: 'var(--text-secondary)', textTransform: 'capitalize', fontSize: '0.9rem' }}>{key.replace(/_/g, ' ')}</span>
                  <span style={{ fontWeight: '600', fontSize: '0.9rem' }}>{val}</span>
                </div>
              ))
            ) : (
              <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>No rhetorical markers detected</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ResultsDashboard;
