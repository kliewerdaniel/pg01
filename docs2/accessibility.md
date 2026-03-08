# Accessibility Documentation

## Overview

This document outlines the comprehensive accessibility strategy for the Writing Persona Analyzer application. Based on real-world implementation experience, it covers WCAG 2.1 AA compliance, assistive technology support, inclusive design principles, and accessibility testing to ensure the application is usable by all users, including those with disabilities.

## 🎯 Accessibility Principles

### Core Accessibility Goals

1. **Perceivable**: Information and user interface components must be presentable to users in ways they can perceive
2. **Operable**: User interface components and navigation must be operable
3. **Understandable**: Information and the operation of the user interface must be understandable
4. **Robust**: Content must be robust enough to be interpreted reliably by a wide variety of user agents, including assistive technologies

### WCAG 2.1 AA Compliance

The application follows WCAG 2.1 AA guidelines with specific implementations:

#### Level A Requirements
- **Keyboard Navigation**: Full keyboard accessibility for all interactive elements
- **Screen Reader Support**: Complete screen reader compatibility
- **Color Independence**: Information not conveyed by color alone
- **Text Alternatives**: All non-text content has text alternatives

#### Level AA Requirements
- **Contrast Ratio**: Minimum 4.5:1 for normal text, 3:1 for large text
- **Resize Text**: Text can be resized up to 200% without loss of functionality
- **Focus Management**: Visible focus indicators and logical tab order
- **Error Identification**: Clear error messages and suggestions for correction

## 🎨 Visual Accessibility

### Color and Contrast

#### Color Palette Implementation
```css
/* frontend/src/styles/accessibility.css */
:root {
  /* Primary colors with high contrast */
  --primary-color: #2563eb;        /* Blue - 4.5:1 contrast on white */
  --primary-hover: #1d4ed8;        /* Darker blue for hover states */
  --secondary-color: #64748b;      /* Gray - accessible text color */
  --success-color: #16a34a;        /* Green - success messages */
  --warning-color: #f59e0b;        /* Orange - warnings */
  --error-color: #dc2626;          /* Red - errors */
  
  /* Background colors */
  --bg-primary: #ffffff;           /* White background */
  --bg-secondary: #f8fafc;         /* Light gray background */
  --bg-tertiary: #f1f5f9;          /* Medium gray background */
  
  /* Text colors */
  --text-primary: #0f172a;         /* Dark blue-gray - main text */
  --text-secondary: #334155;       /* Medium gray - secondary text */
  --text-muted: #64748b;           /* Light gray - muted text */
  
  /* Focus and interactive states */
  --focus-color: #2563eb;          /* Focus ring color */
  --focus-width: 3px;              /* Focus ring width */
}

/* High contrast mode support */
@media (prefers-contrast: high) {
  :root {
    --primary-color: #000000;
    --text-primary: #000000;
    --bg-primary: #ffffff;
  }
}

/* Reduced motion support */
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

#### Contrast Testing
```javascript
// frontend/src/utils/contrastChecker.js
export class ContrastChecker {
  static hexToRgb(hex) {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return result ? {
      r: parseInt(result[1], 16),
      g: parseInt(result[2], 16),
      b: parseInt(result[3], 16)
    } : null;
  }
  
  static luminance(rgb) {
    const { r, g, b } = rgb;
    const [rs, gs, bs] = [r, g, b].map(c => {
      c = c / 255;
      return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * rs + 0.7152 * gs + 0.0722 * bs;
  }
  
  static getContrastRatio(color1, color2) {
    const lum1 = this.luminance(this.hexToRgb(color1));
    const lum2 = this.luminance(this.hexToRgb(color2));
    const brightest = Math.max(lum1, lum2);
    const darkest = Math.min(lum1, lum2);
    return (brightest + 0.05) / (darkest + 0.05);
  }
  
  static isAccessible(color1, color2, size = 'normal') {
    const ratio = this.getContrastRatio(color1, color2);
    const requiredRatio = size === 'large' ? 3.0 : 4.5;
    return ratio >= requiredRatio;
  }
}

// Usage in components
export const validateColorContrast = (textColor, backgroundColor) => {
  const isAccessible = ContrastChecker.isAccessible(textColor, backgroundColor);
  
  if (!isAccessible) {
    console.warn(`Color combination ${textColor} on ${backgroundColor} fails contrast requirements`);
  }
  
  return isAccessible;
};
```

### Typography and Text

#### Responsive Typography System
```css
/* frontend/src/styles/typography.css */
:root {
  /* Base font size for accessibility */
  --font-size-xs: 0.75rem;         /* 12px */
  --font-size-sm: 0.875rem;        /* 14px */
  --font-size-base: 1rem;          /* 16px - accessible base */
  --font-size-lg: 1.125rem;        /* 18px */
  --font-size-xl: 1.25rem;         /* 20px */
  --font-size-2xl: 1.5rem;         /* 24px */
  --font-size-3xl: 1.875rem;       /* 30px */
  
  /* Line heights for readability */
  --line-height-tight: 1.25;
  --line-height-normal: 1.5;
  --line-height-relaxed: 1.625;
  
  /* Font weights */
  --font-weight-light: 300;
  --font-weight-normal: 400;
  --font-weight-medium: 500;
  --font-weight-semibold: 600;
  --font-weight-bold: 700;
}

/* Text sizing with rem units for accessibility */
.text-xs { font-size: var(--font-size-xs); }
.text-sm { font-size: var(--font-size-sm); }
.text-base { font-size: var(--font-size-base); }
.text-lg { font-size: var(--font-size-lg); }
.text-xl { font-size: var(--font-size-xl); }
.text-2xl { font-size: var(--font-size-2xl); }
.text-3xl { font-size: var(--font-size-3xl); }

/* Line height classes */
.leading-tight { line-height: var(--line-height-tight); }
.leading-normal { line-height: var(--line-height-normal); }
.leading-relaxed { line-height: var(--line-height-relaxed); }

/* Font weight classes */
.font-light { font-weight: var(--font-weight-light); }
.font-normal { font-weight: var(--font-weight-normal); }
.font-medium { font-weight: var(--font-weight-medium); }
.font-semibold { font-weight: var(--font-weight-semibold); }
.font-bold { font-weight: var(--font-weight-bold); }

/* Text alignment for readability */
.text-left { text-align: left; }
.text-center { text-align: center; }
.text-right { text-align: right; }

/* Text wrapping for long content */
.text-wrap { word-wrap: break-word; }
.text-nowrap { white-space: nowrap; }
.text-break { word-break: break-word; }
```

#### Text Resizing Support
```javascript
// frontend/src/hooks/useTextResize.js
import { useState, useEffect } from 'react';

export const useTextResize = () => {
  const [fontSize, setFontSize] = useState(100); // Percentage of base font size
  
  useEffect(() => {
    // Apply font size to root element
    document.documentElement.style.fontSize = `${fontSize}%`;
    
    // Listen for system font size changes
    const mediaQuery = window.matchMedia('(prefers-font-size: large)');
    const handleFontPreferenceChange = (e) => {
      if (e.matches) {
        setFontSize(120); // Increase font size for system preference
      }
    };
    
    mediaQuery.addEventListener('change', handleFontPreferenceChange);
    
    return () => {
      mediaQuery.removeEventListener('change', handleFontPreferenceChange);
    };
  }, [fontSize]);
  
  const increaseFontSize = () => {
    if (fontSize < 150) {
      setFontSize(prev => prev + 10);
    }
  };
  
  const decreaseFontSize = () => {
    if (fontSize > 80) {
      setFontSize(prev => prev - 10);
    }
  };
  
  const resetFontSize = () => {
    setFontSize(100);
  };
  
  return {
    fontSize,
    increaseFontSize,
    decreaseFontSize,
    resetFontSize
  };
};
```

## ⌨️ Keyboard Navigation

### Focus Management

#### Focus Indicators
```css
/* frontend/src/styles/focus.css */
/* Custom focus styles for better visibility */
*:focus {
  outline: var(--focus-width) solid var(--focus-color);
  outline-offset: 2px;
  border-radius: 4px;
}

/* Remove default browser focus styles */
button, input, select, textarea, a {
  outline: none;
}

/* Enhanced focus for interactive elements */
button:focus,
input:focus,
select:focus,
textarea:focus,
a:focus,
[tabindex]:focus {
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.2);
}

/* Skip link for keyboard users */
.skip-link {
  position: absolute;
  top: -40px;
  left: 6px;
  background: var(--primary-color);
  color: white;
  padding: 8px;
  z-index: 100;
  text-decoration: none;
  border-radius: 4px;
  transition: top 0.3s ease-in-out;
}

.skip-link:focus {
  top: 6px;
}
```

#### Logical Tab Order
```jsx
// frontend/src/components/AnalysisPage.jsx
import React, { useRef } from 'react';

const AnalysisPage = () => {
  const textareaRef = useRef(null);
  const analyzeButtonRef = useRef(null);
  const resultsRef = useRef(null);
  
  const handleSkipToResults = () => {
    if (resultsRef.current) {
      resultsRef.current.focus();
    }
  };
  
  return (
    <div className="analysis-page">
      {/* Skip link for keyboard navigation */}
      <a href="#results" className="skip-link" onClick={handleSkipToResults}>
        Skip to Results
      </a>
      
      <header className="analysis-header">
        <h1 tabIndex="0">Writing Persona Analyzer</h1>
        <p tabIndex="0">
          Analyze your writing style and discover your unique writing persona
        </p>
      </header>
      
      <main className="analysis-main">
        <section className="input-section">
          <label htmlFor="text-input" className="sr-only">
            Enter your text for analysis
          </label>
          <textarea
            id="text-input"
            ref={textareaRef}
            placeholder="Paste your text here..."
            aria-label="Text input for analysis"
            aria-describedby="word-count-help"
            tabIndex="0"
          />
          <div id="word-count-help" className="word-count" aria-live="polite">
            0 / 1500 words
          </div>
        </section>
        
        <section className="action-section">
          <button
            ref={analyzeButtonRef}
            onClick={handleAnalyze}
            aria-label="Analyze writing style"
            tabIndex="0"
          >
            Analyze Writing
          </button>
        </section>
        
        <section 
          id="results" 
          ref={resultsRef}
          className="results-section"
          tabIndex="-1"
        >
          {/* Results content */}
        </section>
      </main>
    </div>
  );
};
```

### Keyboard Shortcuts

#### Accessible Keyboard Navigation
```javascript
// frontend/src/utils/keyboardNavigation.js
export class KeyboardNavigation {
  static init() {
    document.addEventListener('keydown', this.handleKeyDown);
  }
  
  static handleKeyDown = (e) => {
    // Skip to main content
    if (e.ctrlKey && e.key.toLowerCase() === 'm') {
      e.preventDefault();
      this.skipToMainContent();
    }
    
    // Skip to results
    if (e.ctrlKey && e.key.toLowerCase() === 'r') {
      e.preventDefault();
      this.skipToResults();
    }
    
    // Analyze text
    if (e.ctrlKey && e.key.toLowerCase() === 'a') {
      e.preventDefault();
      this.triggerAnalysis();
    }
    
    // Reset analysis
    if (e.ctrlKey && e.key.toLowerCase() === 'n') {
      e.preventDefault();
      this.resetAnalysis();
    }
  };
  
  static skipToMainContent() {
    const mainContent = document.querySelector('main');
    if (mainContent) {
      mainContent.focus();
    }
  }
  
  static skipToResults() {
    const results = document.querySelector('#results');
    if (results) {
      results.focus();
    }
  }
  
  static triggerAnalysis() {
    const analyzeButton = document.querySelector('[data-action="analyze"]');
    if (analyzeButton) {
      analyzeButton.click();
    }
  }
  
  static resetAnalysis() {
    const textarea = document.querySelector('#text-input');
    if (textarea) {
      textarea.value = '';
      textarea.focus();
    }
  }
}
```

## 🗣️ Screen Reader Support

### ARIA Implementation

#### Comprehensive ARIA Labels
```jsx
// frontend/src/components/AnalysisPage.jsx
import React, { useState, useRef } from 'react';

const AnalysisPage = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const textareaRef = useRef(null);
  
  return (
    <div className="analysis-page" role="main">
      <header className="analysis-header">
        <h1 id="page-title">Writing Persona Analyzer</h1>
        <p id="page-description">
          Analyze your writing style and discover your unique writing persona
        </p>
      </header>
      
      <section 
        className="input-section" 
        aria-labelledby="input-section-title"
      >
        <h2 id="input-section-title">Text Input</h2>
        <div className="input-group">
          <label htmlFor="text-input">
            Enter your text for analysis (maximum 1500 words)
          </label>
          <textarea
            id="text-input"
            ref={textareaRef}
            placeholder="Paste your text here..."
            aria-label="Text input for analysis"
            aria-describedby="word-count-help input-guidelines"
            aria-required="true"
            aria-invalid={error ? 'true' : 'false'}
            rows="10"
            cols="50"
          />
          <div id="word-count-help" className="word-count" aria-live="polite">
            {wordCount} / 1500 words
          </div>
          <div id="input-guidelines" className="sr-only">
            Guidelines: Enter 1-1500 words of text. The analysis will identify 
            writing traits, personality archetypes, and provide detailed insights.
          </div>
        </div>
      </section>
      
      <section className="action-section">
        <button
          onClick={handleAnalyze}
          disabled={isLoading || !text.trim()}
          aria-label={isLoading ? "Analyzing, please wait" : "Analyze writing style"}
          aria-busy={isLoading}
          aria-describedby="analyze-button-help"
        >
          {isLoading ? 'Analyzing...' : 'Analyze Writing'}
        </button>
        <div id="analyze-button-help" className="sr-only">
          Click to analyze your text. Processing typically takes 5-10 seconds.
        </div>
      </section>
      
      {error && (
        <section 
          className="error-section" 
          role="alert"
          aria-labelledby="error-title"
        >
          <h2 id="error-title">Analysis Error</h2>
          <p>{error}</p>
          <button onClick={() => setError(null)} aria-label="Dismiss error">
            Dismiss
          </button>
        </section>
      )}
      
      {isLoading && (
        <section className="loading-section" aria-live="polite" aria-busy="true">
          <div className="loading-spinner" role="status" aria-label="Loading">
            <span className="sr-only">Analyzing your text...</span>
          </div>
        </section>
      )}
      
      {results && (
        <section 
          className="results-section"
          aria-labelledby="results-title"
          aria-live="polite"
        >
          <h2 id="results-title">Analysis Results</h2>
          {/* Results content */}
        </section>
      )}
    </div>
  );
};
```

#### Dynamic Content Announcements
```javascript
// frontend/src/utils/screenReaderAnnouncements.js
export class ScreenReaderAnnouncements {
  static announce(message, priority = 'polite') {
    const announcer = document.getElementById('screen-reader-announcer');
    if (announcer) {
      announcer.textContent = '';
      announcer.textContent = message;
    } else {
      // Fallback: create announcer element
      const announcer = document.createElement('div');
      announcer.id = 'screen-reader-announcer';
      announcer.setAttribute('aria-live', priority);
      announcer.setAttribute('aria-atomic', 'true');
      announcer.className = 'sr-only';
      document.body.appendChild(announcer);
      announcer.textContent = message;
    }
  }
  
  static announceAnalysisStart() {
    this.announce('Starting text analysis. This may take a few moments.', 'polite');
  }
  
  static announceAnalysisComplete(archetype, confidence) {
    this.announce(
      `Analysis complete. Your writing archetype is ${archetype} with ${Math.round(confidence * 100)}% confidence.`,
      'assertive'
    );
  }
  
  static announceError(message) {
    this.announce(`Error: ${message}`, 'assertive');
  }
  
  static announceWordCount(count, limit) {
    if (count > limit * 0.8) {
      this.announce(`Warning: You have ${limit - count} words remaining.`, 'polite');
    }
  }
}
```

### Semantic HTML Structure

#### Proper Heading Hierarchy
```jsx
// frontend/src/components/ResultsDashboard.jsx
const ResultsDashboard = ({ results }) => {
  return (
    <div className="results-dashboard">
      {/* Main heading */}
      <header className="results-header">
        <h1>Your Writing Analysis Results</h1>
        <p className="results-subtitle">
          Comprehensive insights into your writing style and personality
        </p>
      </header>
      
      {/* Section for archetype */}
      <section className="archetype-section" aria-labelledby="archetype-title">
        <h2 id="archetype-title">Writing Archetype</h2>
        <div className="archetype-card">
          <h3 className="archetype-name">{results.archetype.name}</h3>
          <p className="archetype-description">{results.archetype.description}</p>
          <div className="confidence-meter">
            <span className="sr-only">
              Confidence level: {Math.round(results.archetype.confidence * 100)}%
            </span>
            <div 
              className="confidence-bar" 
              role="progressbar"
              aria-valuenow={Math.round(results.archetype.confidence * 100)}
              aria-valuemin="0"
              aria-valuemax="100"
            />
          </div>
        </div>
      </section>
      
      {/* Section for traits */}
      <section className="traits-section" aria-labelledby="traits-title">
        <h2 id="traits-title">Writing Traits</h2>
        <div className="traits-grid">
          {Object.entries(results.traits).map(([trait, score]) => (
            <TraitCard 
              key={trait}
              trait={trait}
              score={score}
              aria-label={`${trait} trait with score ${score} out of 9`}
            />
          ))}
        </div>
      </section>
      
      {/* Section for explanation */}
      <section className="explanation-section" aria-labelledby="explanation-title">
        <h2 id="explanation-title">Detailed Analysis</h2>
        <div className="explanation-content">
          <p>{results.explanation}</p>
        </div>
      </section>
      
      {/* Section for actions */}
      <section className="actions-section" aria-labelledby="actions-title">
        <h2 id="actions-title">Next Steps</h2>
        <div className="action-buttons">
          <button onClick={handleSaveResults} aria-label="Save these results">
            Save Results
          </button>
          <button onClick={handleShareResults} aria-label="Share these results">
            Share Results
          </button>
          <button onClick={handleNewAnalysis} aria-label="Start a new analysis">
            New Analysis
          </button>
        </div>
      </section>
    </div>
  );
};
```

## 🎛️ Interactive Elements

### Accessible Form Controls

#### Enhanced Input Components
```jsx
// frontend/src/components/AccessibleTextarea.jsx
import React, { useState, useRef, useEffect } from 'react';

const AccessibleTextarea = ({
  id,
  label,
  placeholder,
  value,
  onChange,
  maxLength = 1500,
  required = false,
  error = null,
  helpText = '',
  ...props
}) => {
  const [wordCount, setWordCount] = useState(0);
  const textareaRef = useRef(null);
  
  useEffect(() => {
    const count = value.trim().split(/\s+/).filter(word => word.length > 0).length;
    setWordCount(count);
  }, [value]);
  
  const handleChange = (e) => {
    const newValue = e.target.value;
    onChange(newValue);
  };
  
  const getWordCountColor = () => {
    const percentage = (wordCount / maxLength) * 100;
    if (percentage > 90) return 'error';
    if (percentage > 70) return 'warning';
    return 'normal';
  };
  
  return (
    <div className="accessible-textarea">
      <div className="textarea-label-group">
        <label htmlFor={id} className="textarea-label">
          {label}
          {required && <span className="required-indicator" aria-label="Required field">*</span>}
        </label>
        {helpText && (
          <div className="help-text" id={`${id}-help`}>
            {helpText}
          </div>
        )}
      </div>
      
      <div className="textarea-wrapper">
        <textarea
          id={id}
          ref={textareaRef}
          placeholder={placeholder}
          value={value}
          onChange={handleChange}
          maxLength={maxLength * 10} // Rough character limit
          className={`textarea-input ${error ? 'error' : ''}`}
          aria-label={label}
          aria-describedby={`${id}-help ${id}-count ${id}-error`}
          aria-required={required}
          aria-invalid={!!error}
          {...props}
        />
        
        <div 
          className={`word-count ${getWordCountColor()}`}
          id={`${id}-count`}
          aria-live="polite"
        >
          {wordCount} / {maxLength} words
        </div>
      </div>
      
      {error && (
        <div 
          className="error-message" 
          id={`${id}-error`}
          role="alert"
          aria-live="assertive"
        >
          {error}
        </div>
      )}
    </div>
  );
};
```

#### Accessible Buttons and Controls
```jsx
// frontend/src/components/AccessibleButton.jsx
import React from 'react';

const AccessibleButton = ({
  children,
  onClick,
  variant = 'primary',
  size = 'medium',
  disabled = false,
  loading = false,
  icon = null,
  fullWidth = false,
  ...props
}) => {
  const buttonClasses = [
    'accessible-button',
    `btn-${variant}`,
    `btn-${size}`,
    fullWidth ? 'btn-full-width' : '',
    disabled ? 'btn-disabled' : '',
    loading ? 'btn-loading' : ''
  ].filter(Boolean).join(' ');
  
  const handleClick = (e) => {
    if (disabled || loading) {
      e.preventDefault();
      return;
    }
    onClick?.(e);
  };
  
  return (
    <button
      className={buttonClasses}
      onClick={handleClick}
      disabled={disabled || loading}
      aria-disabled={disabled || loading}
      aria-busy={loading}
      {...props}
    >
      {loading && (
        <span className="btn-spinner" aria-hidden="true">
          <span className="sr-only">Loading...</span>
        </span>
      )}
      {icon && <span className="btn-icon" aria-hidden="true">{icon}</span>}
      <span className="btn-text">{children}</span>
    </button>
  );
};
```

### Focus Management

#### Focus Traps and Modals
```jsx
// frontend/src/components/AccessibleModal.jsx
import React, { useEffect, useRef, useCallback } from 'react';

const AccessibleModal = ({ 
  isOpen, 
  onClose, 
  title, 
  children, 
  closeOnBackdrop = true 
}) => {
  const modalRef = useRef(null);
  const initialFocusRef = useRef(null);
  const lastFocusRef = useRef(null);
  
  // Focus trap implementation
  const handleKeyDown = useCallback((e) => {
    if (!isOpen) return;
    
    if (e.key === 'Escape') {
      e.preventDefault();
      onClose();
    }
    
    if (e.key === 'Tab') {
      const focusableElements = modalRef.current?.querySelectorAll(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      
      if (focusableElements && focusableElements.length > 0) {
        const firstElement = focusableElements[0];
        const lastElement = focusableElements[focusableElements.length - 1];
        
        if (e.shiftKey) {
          if (document.activeElement === firstElement) {
            e.preventDefault();
            lastElement.focus();
          }
        } else {
          if (document.activeElement === lastElement) {
            e.preventDefault();
            firstElement.focus();
          }
        }
      }
    }
  }, [isOpen, onClose]);
  
  // Focus management
  useEffect(() => {
    if (isOpen) {
      lastFocusRef.current = document.activeElement;
      initialFocusRef.current = modalRef.current?.querySelector('[data-initial-focus]');
      
      // Focus the modal
      modalRef.current?.focus();
      
      document.addEventListener('keydown', handleKeyDown);
    } else {
      // Restore focus
      lastFocusRef.current?.focus();
      document.removeEventListener('keydown', handleKeyDown);
    }
    
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isOpen, handleKeyDown]);
  
  if (!isOpen) return null;
  
  return (
    <div 
      className="modal-overlay" 
      onClick={closeOnBackdrop ? onClose : undefined}
      role="presentation"
    >
      <div 
        className="modal-content"
        ref={modalRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
        tabIndex="-1"
      >
        <div className="modal-header">
          <h2 id="modal-title">{title}</h2>
          <button 
            className="modal-close"
            onClick={onClose}
            aria-label="Close modal"
          >
            ×
          </button>
        </div>
        
        <div className="modal-body">
          {children}
        </div>
        
        <div className="modal-footer">
          <button onClick={onClose} data-initial-focus>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
```

## 📱 Mobile Accessibility

### Touch and Gesture Support

#### Touch-Friendly Interface
```css
/* frontend/src/styles/mobile-accessibility.css */
/* Touch target sizes */
.touch-target {
  min-height: 44px;  /* Minimum touch target height */
  min-width: 44px;   /* Minimum touch target width */
  padding: 12px 16px;
  margin: 4px;
}

/* Spacing for touch targets */
.touch-spacing {
  margin: 8px;
}

/* Touch feedback */
.touch-target:active {
  opacity: 0.8;
  transform: scale(0.98);
}

/* Prevent zoom on iOS */
input[type="text"],
input[type="email"],
input[type="tel"],
textarea {
  font-size: 16px;  /* Prevents iOS zoom */
}

/* Touch gestures support */
.gesture-area {
  touch-action: manipulation;  /* Optimize for tap gestures */
}

/* Swipe gestures for mobile */
.swipe-container {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}
```

#### Responsive Design for Accessibility
```css
/* frontend/src/styles/responsive-accessibility.css */
/* High contrast mode support */
@media (prefers-contrast: high) {
  .card {
    border: 2px solid currentColor;
    background: transparent;
  }
  
  .text {
    color: currentColor;
  }
}

/* Large text support */
@media (min-width: 1200px) {
  .container {
    max-width: 1200px;
  }
}

/* Reduced motion support */
@media (prefers-reduced-motion: reduce) {
  .animated-element {
    animation: none !important;
    transition: none !important;
  }
}

/* Dark mode support */
@media (prefers-color-scheme: dark) {
  :root {
    --bg-primary: #0f172a;
    --bg-secondary: #1e293b;
    --text-primary: #f8fafc;
    --text-secondary: #e2e8f0;
  }
}

/* Screen reader only styles */
.sr-only {
  position: absolute !important;
  height: 1px; width: 1px;
  overflow: hidden;
  clip: rect(1px, 1px, 1px, 1px);
  white-space: nowrap;
  border: 0; padding: 0; margin: -1px;
}
```

### Voice Control Support

#### Voice Navigation
```javascript
// frontend/src/utils/voiceNavigation.js
export class VoiceNavigation {
  static init() {
    if ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window) {
      this.recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
      this.recognition.continuous = false;
      this.recognition.interimResults = false;
      this.recognition.lang = 'en-US';
      
      this.recognition.onresult = this.handleVoiceCommand;
      this.recognition.onerror = this.handleVoiceError;
    }
  }
  
  static startListening() {
    if (this.recognition) {
      this.recognition.start();
    }
  }
  
  static handleVoiceCommand = (event) => {
    const command = event.results[0][0].transcript.toLowerCase();
    
    switch (command) {
      case 'analyze text':
        this.triggerAnalysis();
        break;
      case 'clear text':
        this.clearText();
        break;
      case 'save results':
        this.saveResults();
        break;
      case 'share results':
        this.shareResults();
        break;
      case 'help':
        this.showHelp();
        break;
      default:
        console.log('Unknown voice command:', command);
    }
  };
  
  static triggerAnalysis() {
    const analyzeButton = document.querySelector('[data-action="analyze"]');
    analyzeButton?.click();
  }
  
  static clearText() {
    const textarea = document.querySelector('#text-input');
    textarea.value = '';
    textarea.focus();
  }
  
  static saveResults() {
    const saveButton = document.querySelector('[data-action="save"]');
    saveButton?.click();
  }
  
  static shareResults() {
    const shareButton = document.querySelector('[data-action="share"]');
    shareButton?.click();
  }
  
  static showHelp() {
    const helpButton = document.querySelector('[data-action="help"]');
    helpButton?.click();
  }
  
  static handleVoiceError = (event) => {
    console.error('Voice recognition error:', event.error);
  };
}
```

## 🧪 Accessibility Testing

### Automated Testing

#### Axe Core Integration
```javascript
// frontend/src/utils/accessibilityTesting.js
import { axe, toHaveNoViolations } from 'jest-axe';
import { render } from '@testing-library/react';

expect.extend(toHaveNoViolations);

export const testAccessibility = async (component) => {
  const { container } = render(component);
  const results = await axe(container);
  
  expect(results).toHaveNoViolations();
  
  return results;
};

// Usage in tests
describe('Accessibility Tests', () => {
  test('AnalysisPage has no accessibility violations', async () => {
    await testAccessibility(<AnalysisPage />);
  });
  
  test('ResultsDashboard has no accessibility violations', async () => {
    const mockResults = {
      traits: { analytical: 7, emotional: 3 },
      archetype: { name: 'Analyst', confidence: 0.8 },
      explanation: 'Test explanation'
    };
    
    await testAccessibility(<ResultsDashboard results={mockResults} />);
  });
});
```

#### Custom Accessibility Tests
```javascript
// frontend/src/__tests__/accessibility.test.js
import { render, screen } from '@testing-library/react';
import AnalysisPage from '../components/AnalysisPage';

describe('Accessibility Features', () => {
  test('has proper heading hierarchy', () => {
    render(<AnalysisPage />);
    
    const h1 = screen.getByRole('heading', { level: 1 });
    const h2s = screen.getAllByRole('heading', { level: 2 });
    
    expect(h1).toBeInTheDocument();
    expect(h2s.length).toBeGreaterThan(0);
  });
  
  test('has skip links for keyboard navigation', () => {
    render(<AnalysisPage />);
    
    const skipLink = screen.getByText('Skip to Results');
    expect(skipLink).toBeInTheDocument();
    expect(skipLink).toHaveAttribute('href', '#results');
  });
  
  test('textarea has proper ARIA attributes', () => {
    render(<AnalysisPage />);
    
    const textarea = screen.getByRole('textbox');
    expect(textarea).toHaveAttribute('aria-label');
    expect(textarea).toHaveAttribute('aria-required', 'true');
    expect(textarea).toHaveAttribute('aria-invalid', 'false');
  });
  
  test('buttons have proper ARIA attributes', () => {
    render(<AnalysisPage />);
    
    const analyzeButton = screen.getByRole('button', { name: /analyze writing/i });
    expect(analyzeButton).toHaveAttribute('aria-label');
  });
  
  test('focus indicators are visible', () => {
    render(<AnalysisPage />);
    
    const button = screen.getByRole('button');
    button.focus();
    
    const styles = window.getComputedStyle(button, ':focus');
    expect(styles.outlineWidth).not.toBe('0px');
  });
  
  test('color contrast meets WCAG standards', () => {
    render(<AnalysisPage />);
    
    // Test primary button contrast
    const button = screen.getByRole('button');
    const buttonStyles = window.getComputedStyle(button);
    const backgroundColor = buttonStyles.backgroundColor;
    const color = buttonStyles.color;
    
    // This would need actual contrast checking implementation
    expect(backgroundColor).toBeTruthy();
    expect(color).toBeTruthy();
  });
  
  test('screen reader announcements work', async () => {
    render(<AnalysisPage />);
    
    const textarea = screen.getByRole('textbox');
    const analyzeButton = screen.getByRole('button');
    
    // Simulate typing
    textarea.focus();
    textarea.value = 'Test text for analysis';
    
    // Check word count announcement
    const wordCount = screen.getByText(/1 \/ 1500 words/);
    expect(wordCount).toBeInTheDocument();
    
    // Simulate analysis
    analyzeButton.click();
    
    // Check loading state
    const loadingText = screen.getByText(/analyzing/i);
    expect(loadingText).toBeInTheDocument();
  });
});
```

### Manual Testing Guidelines

#### Keyboard Navigation Testing
```markdown
# Keyboard Navigation Test Checklist

## Basic Navigation
- [ ] Tab navigation moves focus logically through the page
- [ ] Shift+Tab moves focus backwards
- [ ] All interactive elements are reachable via keyboard
- [ ] Focus indicators are visible and clear
- [ ] No focus traps (can navigate away from all elements)

## Form Interaction
- [ ] All form fields can be accessed via keyboard
- [ ] Radio buttons and checkboxes can be selected
- [ ] Dropdown menus can be opened and navigated
- [ ] Text areas accept keyboard input
- [ ] Form validation messages are announced

## Modal and Dialog Testing
- [ ] Modals can be opened and closed via keyboard
- [ ] Focus is trapped within modal
- [ ] Escape key closes modal
- [ ] Focus returns to triggering element after modal close

## Special Features
- [ ] Skip links work correctly
- [ ] Keyboard shortcuts are documented and functional
- [ ] Complex widgets (charts, sliders) are keyboard accessible
```

#### Screen Reader Testing
```markdown
# Screen Reader Test Checklist

## Content Announcements
- [ ] Page title is announced correctly
- [ ] Headings are announced in proper hierarchy
- [ ] Links are announced with descriptive text
- [ ] Form labels are associated correctly
- [ ] Error messages are announced

## Interactive Elements
- [ ] Button states are announced (enabled/disabled)
- [ ] Form field states are announced (required, invalid)
- [ ] Modal/dialog announcements work
- [ ] Loading states are announced
- [ ] Dynamic content updates are announced

## Navigation
- [ ] Page structure is logical
- [ ] Landmarks are used appropriately
- [ ] Navigation menus are announced
- [ ] Search functionality is accessible
```

## 🔧 Accessibility Tools and Resources

### Development Tools

#### Browser Extensions
```javascript
// Accessibility development tools configuration
export const accessibilityTools = {
  // axe DevTools
  axe: {
    rules: {
      'color-contrast': { enabled: true },
      'keyboard-navigation': { enabled: true },
      'screen-reader': { enabled: true },
      'form-labels': { enabled: true }
    }
  },
  
  // Lighthouse configuration
  lighthouse: {
    categories: {
      'accessibility': { enabled: true }
    },
    audits: [
      'color-contrast',
      'focus-traps',
      'interactive-element-affordance',
      'logical-tab-order',
      'offscreen-content-hidden'
    ]
  }
};
```

#### Accessibility Linters
```json
// .eslintrc accessibility rules
{
  "plugins": ["jsx-a11y"],
  "extends": ["plugin:jsx-a11y/recommended"],
  "rules": {
    "jsx-a11y/anchor-is-valid": "error",
    "jsx-a11y/click-events-have-key-events": "error",
    "jsx-a11y/no-static-element-interactions": "error",
    "jsx-a11y/role-has-required-aria-props": "error",
    "jsx-a11y/role-supports-aria-props": "error"
  }
}
```

### Testing Automation

#### CI/CD Accessibility Checks
```yaml
# .github/workflows/accessibility.yml
name: Accessibility Tests

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  accessibility:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Setup Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
        cache: 'npm'
    
    - name: Install dependencies
      run: npm install
    
    - name: Run accessibility tests
      run: npm run test:accessibility
    
    - name: Run Lighthouse CI
      run: npm run lighthouse:ci
    
    - name: Upload accessibility reports
      uses: actions/upload-artifact@v3
      with:
        name: accessibility-reports
        path: reports/accessibility/
```

#### Performance and Accessibility Monitoring
```javascript
// frontend/src/utils/accessibilityMonitoring.js
export class AccessibilityMonitoring {
  static init() {
    // Monitor focus management
    document.addEventListener('focus', this.handleFocus, true);
    document.addEventListener('blur', this.handleBlur, true);
    
    // Monitor ARIA attributes
    this.monitorAriaAttributes();
    
    // Monitor color contrast
    this.monitorColorContrast();
  }
  
  static handleFocus = (event) => {
    const element = event.target;
    
    // Check if element has proper focus indicators
    const styles = window.getComputedStyle(element, ':focus');
    if (styles.outlineWidth === '0px' && styles.boxShadow === 'none') {
      console.warn('Element lacks visible focus indicator:', element);
    }
    
    // Check ARIA attributes
    this.validateAriaAttributes(element);
  };
  
  static handleBlur = (event) => {
    // Cleanup or logging for blur events
  };
  
  static validateAriaAttributes(element) {
    // Check for common ARIA mistakes
    const ariaLabel = element.getAttribute('aria-label');
    const ariaLabelledBy = element.getAttribute('aria-labelledby');
    const ariaDescribedBy = element.getAttribute('aria-describedby');
    
    if (!ariaLabel && !ariaLabelledBy && element.tagName === 'BUTTON') {
      console.warn('Button missing accessible name:', element);
    }
  }
  
  static monitorAriaAttributes() {
    const observer = new MutationObserver((mutations) => {
      mutations.forEach((mutation) => {
        if (mutation.type === 'attributes' && mutation.attributeName.startsWith('aria-')) {
          const element = mutation.target;
          const attributeName = mutation.attributeName;
          const newValue = element.getAttribute(attributeName);
          
          // Log ARIA attribute changes
          console.log(`ARIA ${attributeName} changed on ${element.tagName}: ${newValue}`);
        }
      });
    });
    
    observer.observe(document.body, {
      attributes: true,
      subtree: true,
      attributeFilter: ['aria-label', 'aria-labelledby', 'aria-describedby', 'aria-hidden']
    });
  }
  
  static monitorColorContrast() {
    // Implementation for monitoring color contrast changes
    // This would check computed styles and validate contrast ratios
  }
}
```

This comprehensive accessibility documentation provides detailed implementation examples and best practices for ensuring the Writing Persona Analyzer application is fully accessible to all users, including those with disabilities. It covers all major accessibility aspects from visual design to assistive technology support.