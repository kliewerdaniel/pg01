# Coding Standards

## Overview

This document establishes comprehensive coding standards and conventions for the Writing Persona Analyzer project. These standards ensure code quality, maintainability, and consistency across the development team based on lessons learned during implementation.

## 🐍 Python Standards (Backend)

### Code Style Guidelines

#### PEP 8 Compliance
All Python code must follow PEP 8 style guidelines with the following project-specific extensions:

```python
# ✅ Good: Following PEP 8 and project standards
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError

from analysis.llm_interface import LLMInterface
from analysis.nlp_metrics import extract_all_features


class Analysis(models.Model):
    """Text analysis record with optimized storage for privacy and performance."""
    
    # Fields
    text_hash = models.CharField(
        max_length=64,
        editable=False,
        db_index=True,
        help_text="SHA256 hash of the analyzed text for deduplication"
    )
    text_preview = models.TextField(
        max_length=500,
        blank=True,
        null=True,
        help_text="Preview of the analyzed text (first 500 characters)"
    )
    created = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        help_text="When the analysis was created"
    )
    
    # Metadata
    class Meta:
        ordering = ['-created']
        indexes = [
            models.Index(fields=['text_hash']),
            models.Index(fields=['created']),
        ]
        verbose_name = "Analysis"
        verbose_name_plural = "Analyses"
        constraints = [
            models.CheckConstraint(
                check=models.Q(text_preview__length__lte=500),
                name='text_preview_max_length'
            )
        ]
    
    def __str__(self):
        """String representation of the analysis."""
        return f"Analysis {self.id} - {self.created.strftime('%Y-%m-%d %H:%M')}"
    
    def clean(self):
        """Validate model data."""
        if self.text_preview and len(self.text_preview) > 500:
            raise ValidationError("Text preview cannot exceed 500 characters")
    
    def save(self, *args, **kwargs):
        """Override save to generate hash and validate data."""
        if self.text_preview and not self.text_hash:
            import hashlib
            self.text_hash = hashlib.sha256(self.text_preview.encode()).hexdigest()
        
        self.full_clean()  # Run validation
        super().save(*args, **kwargs)
```

#### Naming Conventions

```python
# ✅ Good: Following project naming conventions

# Modules and packages (snake_case)
analysis/
nlp_metrics.py
persona_engine.py
llm_interface.py

# Classes (PascalCase)
class AnalysisEngine:
    pass

class TraitScore:
    pass

# Functions and methods (snake_case)
def extract_statistical_features(doc):
    pass

def calculate_trait_score(text):
    pass

# Constants (UPPER_SNAKE_CASE)
MAX_TEXT_LENGTH = 1500
DEFAULT_MODEL = "qwen:7b"
CACHE_TIMEOUT = 1800  # 30 minutes

# Variables (snake_case)
text_input = "user text"
trait_scores = {}
analysis_result = {}

# Private methods (leading underscore)
def _validate_and_clean_text(self, text):
    pass

def _calculate_trait_scores(self, features, llm_scores):
    pass
```

#### Import Organization

```python
# ✅ Good: Proper import organization
import os
import re
import time
import hashlib
from typing import Dict, Any, List, Tuple

# Standard library imports
from datetime import datetime, timedelta
from collections import Counter
from dataclasses import dataclass

# Third-party imports
import requests
import redis
import spacy
from django.db import models
from django.utils import timezone
from django.core.cache import cache
from django.core.exceptions import ValidationError

# Local application imports
from analysis.nlp_metrics import extract_all_features
from analysis.llm_interface import LLMInterface
from analysis.models import Analysis, TraitScore, Archetype
```

### Function and Method Standards

#### Function Length and Complexity
- **Maximum lines**: 20 lines per function
- **Maximum parameters**: 5 parameters per function
- **Single responsibility**: Each function should do one thing well

```python
# ✅ Good: Well-structured function
def extract_statistical_features(doc) -> Dict[str, float]:
    """
    Extract objective, measurable metrics from text.
    
    Args:
        doc: spaCy document object
        
    Returns:
        Dictionary containing statistical features
        
    Example:
        >>> features = extract_statistical_features(doc)
        >>> print(features['lexical_diversity'])
        0.75
    """
    sentences = [sent.text for sent in doc.sents]
    tokens = [token.text.lower() for token in doc if not token.is_punct]
    
    # Calculate metrics
    sentence_lengths = [len(sent.split()) for sent in sentences]
    avg_sentence_length = sum(sentence_lengths) / len(sentence_lengths) if sentences else 0
    lexical_diversity = len(set(tokens)) / len(tokens) if tokens else 0
    
    return {
        'avg_sentence_length': avg_sentence_length,
        'lexical_diversity': lexical_diversity,
        'total_words': len(tokens),
        'sentence_count': len(sentences)
    }


# ❌ Bad: Too complex and long
def extract_all_features(doc):
    # ... 50+ lines of mixed functionality
    pass
```

#### Error Handling
```python
# ✅ Good: Comprehensive error handling
def analyze_text_with_llm(text: str) -> Dict[str, int]:
    """
    Analyze text using local LLM with comprehensive error handling.
    
    Args:
        text: Input text to analyze
        
    Returns:
        Dictionary of trait scores from LLM
        
    Raises:
        ValueError: If text is invalid
        RuntimeError: If LLM service is unavailable
    """
    if not text or not isinstance(text, str):
        raise ValueError("Invalid text input")
    
    if len(text.split()) > 1500:
        raise ValueError("Text too long for LLM analysis")
    
    try:
        llm_interface = LLMInterface()
        return llm_interface.analyze_text(text)
    except requests.exceptions.Timeout:
        logger.warning("LLM request timed out, using fallback scores")
        return get_fallback_scores()
    except requests.exceptions.ConnectionError:
        logger.error("LLM service unavailable")
        raise RuntimeError("AI analysis service is currently unavailable")
    except Exception as e:
        logger.error(f"LLM analysis failed: {e}")
        return get_fallback_scores()


# ❌ Bad: Poor error handling
def analyze_text(text):
    try:
        # ... analysis code
        pass
    except:
        return {}
```

### Django-Specific Standards

#### Model Design
```python
# ✅ Good: Well-designed Django model
class TraitScore(models.Model):
    """Trait scores for an analysis with proper constraints."""
    
    TRAIT_CHOICES = [
        ('analytical', 'Analytical'),
        ('emotional', 'Emotional'),
        ('narrative', 'Narrative'),
        ('persuasive', 'Persuasive'),
        ('confrontational', 'Confrontational'),
        ('empathetic', 'Empathetic'),
        ('formal', 'Formal'),
        ('abstract', 'Abstract'),
        ('humorous', 'Humorous'),
        ('direct', 'Direct'),
        ('intellectual', 'Intellectual'),
        ('reflective', 'Reflective'),
    ]
    
    analysis = models.ForeignKey(
        Analysis,
        on_delete=models.CASCADE,
        related_name='trait_scores',
        help_text="Analysis this trait score belongs to"
    )
    trait = models.CharField(
        max_length=20,
        choices=TRAIT_CHOICES,
        help_text="Trait being scored"
    )
    score = models.IntegerField(
        choices=[(i, i) for i in range(1, 10)],
        help_text="Trait score from 1 to 9"
    )
    
    class Meta:
        unique_together = ['analysis', 'trait']
        indexes = [
            models.Index(fields=['analysis', 'trait']),
            models.Index(fields=['trait', 'score']),
        ]
        verbose_name = "Trait Score"
        verbose_name_plural = "Trait Scores"
    
    def clean(self):
        """Validate trait score."""
        if not 1 <= self.score <= 9:
            raise ValidationError("Trait score must be between 1 and 9")
    
    def __str__(self):
        return f"{self.analysis} - {self.trait}: {self.score}"
```

#### View Design
```python
# ✅ Good: Well-structured Django view
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import cache_page
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
import json


@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(cache_page(60 * 15), name='dispatch')  # Cache for 15 minutes
class AnalyzeTextView(View):
    """API endpoint for text analysis with comprehensive error handling."""
    
    @require_http_methods(["POST"])
    def post(self, request):
        """Handle POST requests for text analysis."""
        try:
            # Parse request data
            data = json.loads(request.body)
            text = data.get('text', '')
            
            # Validate input
            if not text.strip():
                return JsonResponse(
                    {'error': 'Text cannot be empty'}, 
                    status=400
                )
            
            # Process analysis
            from analysis.persona_engine import persona_engine
            result = persona_engine.analyze(text)
            
            return JsonResponse(result)
            
        except json.JSONDecodeError:
            return JsonResponse(
                {'error': 'Invalid JSON format'}, 
                status=400
            )
        except ValidationError as e:
            return JsonResponse(
                {'error': str(e)}, 
                status=400
            )
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            return JsonResponse(
                {'error': 'Internal server error'}, 
                status=500
            )
```

### Testing Standards

#### Test Organization
```python
# ✅ Good: Well-organized test file
import unittest
from django.test import TestCase, Client
from django.core.exceptions import ValidationError
from analysis.models import Analysis, TraitScore
from analysis.persona_engine import PersonaEngine
from analysis.nlp_metrics import extract_statistical_features


class AnalysisModelTest(TestCase):
    """Test cases for Analysis model."""
    
    def setUp(self):
        """Set up test data."""
        self.analysis = Analysis.objects.create(
            text_preview="Test analysis text"
        )
    
    def test_analysis_creation(self):
        """Test that analysis is created correctly."""
        self.assertEqual(self.analysis.text_preview, "Test analysis text")
        self.assertIsNotNone(self.analysis.created)
        self.assertIsNotNone(self.analysis.text_hash)
    
    def test_text_hash_generation(self):
        """Test that text hash is generated automatically."""
        self.assertEqual(len(self.analysis.text_hash), 64)  # SHA256 length
        self.assertTrue(self.analysis.text_hash.startswith('a'))  # Hash of "Test analysis text"
    
    def test_unique_constraint(self):
        """Test unique constraint on trait scores."""
        TraitScore.objects.create(
            analysis=self.analysis,
            trait='analytical',
            score=7
        )
        
        # Attempting to create duplicate should raise IntegrityError
        with self.assertRaises(Exception):
            TraitScore.objects.create(
                analysis=self.analysis,
                trait='analytical',
                score=8
            )


class PersonaEngineTest(TestCase):
    """Test cases for PersonaEngine."""
    
    def setUp(self):
        """Set up test data."""
        self.engine = PersonaEngine()
    
    def test_trait_scoring_consistency(self):
        """Test that identical inputs produce identical results."""
        text = "This is a test sentence for analysis."
        
        result1 = self.engine.analyze(text)
        result2 = self.engine.analyze(text)
        
        self.assertEqual(result1['traits'], result2['traits'])
        self.assertEqual(result1['archetype']['name'], result2['archetype']['name'])
    
    def test_archetype_classification(self):
        """Test archetype classification logic."""
        analytical_text = """
        Logical reasoning and structured analysis are essential for understanding
        complex systems and making informed decisions based on evidence.
        """
        
        result = self.engine.analyze(analytical_text)
        archetype = result['archetype']['name']
        
        # Should classify as Analyst or Philosopher
        self.assertIn(archetype, ['Analyst', 'Philosopher'])
    
    def test_trait_score_bounds(self):
        """Test that trait scores are within valid bounds."""
        text = "This is some test text for analysis."
        result = self.engine.analyze(text)
        
        for trait, score in result['traits'].items():
            self.assertGreaterEqual(score, 1, f"Trait {trait} score too low: {score}")
            self.assertLessEqual(score, 9, f"Trait {trait} score too high: {score}")


class AnalysisViewTest(TestCase):
    """Test cases for analysis API views."""
    
    def setUp(self):
        """Set up test client."""
        self.client = Client()
        self.analyze_url = '/api/analyze/'
    
    def test_analyze_endpoint_success(self):
        """Test successful analysis request."""
        data = {'text': 'This is a test sentence for analysis.'}
        response = self.client.post(
            self.analyze_url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.content)
        self.assertIn('traits', result)
        self.assertIn('archetype', result)
        self.assertIn('explanation', result)
    
    def test_analyze_endpoint_validation_error(self):
        """Test validation error handling."""
        data = {'text': ''}  # Empty text should fail validation
        response = self.client.post(
            self.analyze_url,
            data=json.dumps(data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        result = json.loads(response.content)
        self.assertIn('error', result)
    
    def test_analyze_endpoint_rate_limiting(self):
        """Test API rate limiting."""
        data = {'text': 'Test text for rate limiting.'}
        
        # Make multiple requests quickly
        for _ in range(100):  # Should exceed rate limit
            response = self.client.post(
                self.analyze_url,
                data=json.dumps(data),
                content_type='application/json'
            )
            
            if response.status_code == 429:
                self.assertEqual(response.status_code, 429)
                break
        else:
            self.fail("Rate limiting not triggered")
```

## 🎨 JavaScript/React Standards (Frontend)

### Code Style Guidelines

#### ES6+ Standards
```javascript
// ✅ Good: Following modern JavaScript standards
import React, { useState, useEffect, useCallback, useMemo } from 'react';
import PropTypes from 'prop-types';
import { analyzeText, getArchetypes } from '../services/analysis';
import { sanitizeDisplayText } from '../utils/formatters';
import { TraitRadarChart } from '../components/charts';

/**
 * AnalysisPage component for text analysis.
 * 
 * @param {Object} props - Component props
 * @param {Function} props.onAnalysisComplete - Callback when analysis is complete
 * @returns {JSX.Element} Analysis page component
 */
const AnalysisPage = ({ onAnalysisComplete }) => {
    // State management
    const [text, setText] = useState('');
    const [results, setResults] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [archetypes, setArchetypes] = useState([]);

    // Memoized validation
    const isValidText = useMemo(() => {
        return text.trim().length > 0 && text.split(' ').length <= 1500;
    }, [text]);

    // Memoized analysis handler
    const handleAnalyze = useCallback(async () => {
        if (!isValidText) {
            setError('Please enter text between 1 and 1500 words');
            return;
        }

        setLoading(true);
        setError('');

        try {
            const analysisResult = await analyzeText(text);
            setResults(analysisResult);
            onAnalysisComplete(analysisResult);
        } catch (err) {
            setError(err.message || 'Analysis failed. Please try again.');
        } finally {
            setLoading(false);
        }
    }, [text, isValidText, onAnalysisComplete]);

    // Load archetypes on mount
    useEffect(() => {
        const loadArchetypes = async () => {
            try {
                const data = await getArchetypes();
                setArchetypes(data);
            } catch (err) {
                console.error('Failed to load archetypes:', err);
            }
        };

        loadArchetypes();
    }, []);

    return (
        <div className="analysis-page">
            <div className="input-section">
                <textarea
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    placeholder="Paste your text here..."
                    rows={10}
                    className="text-input"
                    disabled={loading}
                />
                
                <div className="input-actions">
                    <span className="word-count">
                        {text.split(' ').length} / 1500 words
                    </span>
                    <button 
                        onClick={handleAnalyze}
                        disabled={loading || !isValidText}
                        className="analyze-button"
                    >
                        {loading ? 'Analyzing...' : 'Analyze Writing'}
                    </button>
                </div>
                
                {error && (
                    <div className="error-message" role="alert">
                        {error}
                    </div>
                )}
            </div>

            {results && (
                <ResultsDashboard 
                    results={results} 
                    archetypes={archetypes}
                />
            )}
        </div>
    );
};

// PropTypes validation
AnalysisPage.propTypes = {
    onAnalysisComplete: PropTypes.func.isRequired,
};

// Default props
AnalysisPage.defaultProps = {
    onAnalysisComplete: () => {},
};

export default AnalysisPage;
```

#### Component Structure
```javascript
// ✅ Good: Well-structured React component
import React from 'react';
import { Radar } from 'recharts';

/**
 * TraitRadarChart component for visualizing trait scores.
 * 
 * @param {Object} props - Component props
 * @param {Object} props.traits - Trait scores object
 * @param {string} props.title - Chart title
 * @returns {JSX.Element} Radar chart component
 */
const TraitRadarChart = ({ traits, title = 'Writing Traits' }) => {
    // Transform data for radar chart
    const chartData = useMemo(() => {
        return Object.entries(traits).map(([trait, score]) => ({
            trait: trait.charAt(0).toUpperCase() + trait.slice(1),
            score: score,
            fullMark: 9
        }));
    }, [traits]);

    // Chart configuration
    const chartConfig = {
        width: 500,
        height: 400,
        cx: 250,
        cy: 200,
        outerRadius: 150,
        data: chartData
    };

    return (
        <div className="radar-chart-container">
            <h3 className="chart-title">{title}</h3>
            <RadarChart {...chartConfig}>
                <Radar
                    name="Traits"
                    dataKey="score"
                    stroke="#3b82f6"
                    fill="#3b82f6"
                    fillOpacity={0.6}
                />
                <PolarGrid />
                <PolarAngleAxis dataKey="trait" />
                <PolarRadiusAxis angle={30} domain={[0, 9]} />
            </RadarChart>
        </div>
    );
};

export default TraitRadarChart;
```

### State Management

#### Redux/Context Patterns
```javascript
// ✅ Good: Context-based state management
import React, { createContext, useContext, useReducer } from 'react';

// Action types
const ANALYSIS_ACTIONS = {
    SET_LOADING: 'SET_LOADING',
    SET_RESULTS: 'SET_RESULTS',
    SET_ERROR: 'SET_ERROR',
    CLEAR_RESULTS: 'CLEAR_RESULTS',
    ADD_TO_HISTORY: 'ADD_TO_HISTORY'
};

// Initial state
const initialState = {
    loading: false,
    results: null,
    error: null,
    history: []
};

// Reducer
const analysisReducer = (state, action) => {
    switch (action.type) {
        case ANALYSIS_ACTIONS.SET_LOADING:
            return { ...state, loading: action.payload };
        
        case ANALYSIS_ACTIONS.SET_RESULTS:
            return { 
                ...state, 
                results: action.payload, 
                loading: false, 
                error: null 
            };
        
        case ANALYSIS_ACTIONS.SET_ERROR:
            return { 
                ...state, 
                error: action.payload, 
                loading: false 
            };
        
        case ANALYSIS_ACTIONS.CLEAR_RESULTS:
            return { ...state, results: null, error: null };
        
        case ANALYSIS_ACTIONS.ADD_TO_HISTORY:
            return {
                ...state,
                history: [action.payload, ...state.history.slice(0, 99)] // Keep last 100
            };
        
        default:
            return state;
    }
};

// Context
const AnalysisContext = createContext();

// Provider component
export const AnalysisProvider = ({ children }) => {
    const [state, dispatch] = useReducer(analysisReducer, initialState);

    // Action creators
    const setLoading = (loading) => {
        dispatch({ type: ANALYSIS_ACTIONS.SET_LOADING, payload: loading });
    };

    const setResults = (results) => {
        dispatch({ type: ANALYSIS_ACTIONS.SET_RESULTS, payload: results });
        dispatch({ 
            type: ANALYSIS_ACTIONS.ADD_TO_HISTORY, 
            payload: { ...results, timestamp: new Date() } 
        });
    };

    const setError = (error) => {
        dispatch({ type: ANALYSIS_ACTIONS.SET_ERROR, payload: error });
    };

    const clearResults = () => {
        dispatch({ type: ANALYSIS_ACTIONS.CLEAR_RESULTS });
    };

    const value = {
        ...state,
        setLoading,
        setResults,
        setError,
        clearResults
    };

    return (
        <AnalysisContext.Provider value={value}>
            {children}
        </AnalysisContext.Provider>
    );
};

// Custom hook
export const useAnalysis = () => {
    const context = useContext(AnalysisContext);
    if (!context) {
        throw new Error('useAnalysis must be used within an AnalysisProvider');
    }
    return context;
};
```

### API Integration

#### Service Layer
```javascript
// ✅ Good: Well-structured API service
import axios from 'axios';

// API configuration
const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';
const TIMEOUT = 30000; // 30 seconds

// Create axios instance
const api = axios.create({
    baseURL: API_BASE,
    timeout: TIMEOUT,
    headers: {
        'Content-Type': 'application/json',
    }
});

// Request interceptor
api.interceptors.request.use(
    (config) => {
        // Add auth token if available
        const token = localStorage.getItem('auth_token');
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor
api.interceptors.response.use(
    (response) => response.data,
    (error) => {
        console.error('API Error:', error);
        
        if (error.response?.status === 401) {
            // Handle unauthorized access
            localStorage.removeItem('auth_token');
            window.location.href = '/login';
        }
        
        throw error;
    }
);

// API endpoints
export const analysisService = {
    /**
     * Analyze text and return writing persona analysis.
     * @param {string} text - Text to analyze
     * @returns {Promise<Object>} Analysis results
     */
    analyzeText: async (text) => {
        try {
            const response = await api.post('/analyze/', { text });
            return response;
        } catch (error) {
            throw new Error(error.response?.data?.error || 'Analysis failed');
        }
    },

    /**
     * Get available archetypes.
     * @returns {Promise<Array>} List of archetypes
     */
    getArchetypes: async () => {
        try {
            const response = await api.get('/archetypes/');
            return response;
        } catch (error) {
            throw new Error('Failed to load archetypes');
        }
    },

    /**
     * Get analysis history for authenticated user.
     * @returns {Promise<Array>} Analysis history
     */
    getHistory: async () => {
        try {
            const response = await api.get('/history/');
            return response;
        } catch (error) {
            throw new Error('Failed to load history');
        }
    },

    /**
     * Health check endpoint.
     * @returns {Promise<Object>} Health status
     */
    healthCheck: async () => {
        try {
            const response = await api.get('/health/');
            return response;
        } catch (error) {
            throw new Error('Service unavailable');
        }
    }
};

export default api;
```

### Utility Functions

#### Formatters and Helpers
```javascript
// ✅ Good: Utility functions with proper validation
/**
 * Format trait score for display.
 * @param {number} score - Trait score (1-9)
 * @returns {string} Formatted score
 */
export const formatTraitScore = (score) => {
    if (typeof score !== 'number' || score < 1 || score > 9) {
        return 'N/A';
    }
    return score.toFixed(1);
};

/**
 * Get trait description based on score.
 * @param {string} trait - Trait name
 * @param {number} score - Trait score
 * @returns {string} Trait description
 */
export const getTraitDescription = (trait, score) => {
    const descriptions = {
        analytical: score >= 7 ? 'Highly analytical' : score >= 4 ? 'Moderately analytical' : 'Low analytical tendency',
        emotional: score >= 7 ? 'Highly emotional' : score >= 4 ? 'Moderately emotional' : 'Low emotional expression',
        // ... other traits
    };
    
    return descriptions[trait] || 'Trait description not available';
};

/**
 * Sanitize text for display to prevent XSS.
 * @param {string} text - Text to sanitize
 * @returns {string} Sanitized text
 */
export const sanitizeDisplayText = (text) => {
    if (!text || typeof text !== 'string') {
        return '';
    }
    
    // Basic HTML escaping
    return text
        .replace(/&/g, '&')
        .replace(/</g, '<')
        .replace(/>/g, '>')
        .replace(/"/g, '"')
        .replace(/'/g, '&#039;');
};

/**
 * Validate text input for analysis.
 * @param {string} text - Text to validate
 * @returns {Object} Validation result
 */
export const validateText = (text) => {
    const result = {
        isValid: false,
        errors: [],
        warnings: []
    };
    
    if (!text || typeof text !== 'string') {
        result.errors.push('Text is required');
        return result;
    }
    
    const wordCount = text.trim().split(/\s+/).length;
    
    if (wordCount === 0) {
        result.errors.push('Text cannot be empty');
    }
    
    if (wordCount > 1500) {
        result.errors.push('Text too long. Maximum 1500 words.');
    }
    
    if (wordCount < 1) {
        result.errors.push('Text too short. Minimum 1 word.');
    }
    
    // Check for potentially harmful content
    const dangerousPatterns = [
        /<script/i,
        /javascript:/i,
        /on\w+\s*=/i
    ];
    
    for (const pattern of dangerousPatterns) {
        if (pattern.test(text)) {
            result.warnings.push('Text contains potentially harmful content');
        }
    }
    
    result.isValid = result.errors.length === 0;
    return result;
};
```

## 🔒 Security Standards

### Input Validation
```python
# ✅ Good: Comprehensive input validation
import re
import html
from django.core.exceptions import ValidationError

class InputValidator:
    """Comprehensive input validation for all user inputs."""
    
    MAX_TEXT_LENGTH = 1500
    MAX_TEXT_SIZE = 50000  # characters
    
    @classmethod
    def validate_text_input(cls, text):
        """Validate and sanitize user text input."""
        if not text or not isinstance(text, str):
            raise ValidationError("Text cannot be empty or invalid type")
        
        # Length validation
        word_count = len(text.split())
        if word_count > cls.MAX_TEXT_LENGTH:
            raise ValidationError(f"Text too long. Maximum {cls.MAX_TEXT_LENGTH} words, got {word_count}")
        
        # Size validation
        if len(text) > cls.MAX_TEXT_SIZE:
            raise ValidationError(f"Text too large. Maximum {cls.MAX_TEXT_SIZE} characters.")
        
        # Content validation
        if cls._contains_malicious_content(text):
            raise ValidationError("Text contains potentially harmful content")
        
        # Character encoding validation
        try:
            text.encode('utf-8')
        except UnicodeEncodeError:
            raise ValidationError("Invalid character encoding")
        
        # Sanitize content
        sanitized = cls._sanitize_content(text)
        
        return sanitized.strip()
    
    @classmethod
    def _contains_malicious_content(cls, text):
        """Check for malicious content patterns."""
        malicious_patterns = [
            r'<script.*?</script>',
            r'javascript:',
            r'data:',
            r'vbscript:',
            r'on\w+\s*=',
            r'eval\s*\(',
            r'exec\s*\(',
            r'__import__',
            r'os\.system',
            r'shell_exec'
        ]
        
        for pattern in malicious_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    @classmethod
    def _sanitize_content(cls, text):
        """Sanitize content for safe processing."""
        # Remove potentially harmful content
        for pattern in cls._get_sanitization_patterns():
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # HTML encode for display
        text = html.escape(text)
        
        return text.strip()
    
    @classmethod
    def _get_sanitization_patterns(cls):
        """Get patterns for content sanitization."""
        return [
            r'<script.*?</script>',
            r'javascript:',
            r'data:',
            r'vbscript:',
            r'on\w+\s*=',
        ]
```

### Authentication and Authorization
```python
# ✅ Good: Secure authentication patterns
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

# Django view with security decorators
@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(login_required, name='dispatch')
class SecureAnalysisView(View):
    """Secure analysis endpoint with authentication."""
    
    def post(self, request):
        # Additional permission checks can go here
        if not request.user.has_perm('analysis.can_analyze'):
            return JsonResponse(
                {'error': 'Permission denied'}, 
                status=403
            )
        
        # Process analysis
        # ...

# Django REST Framework with permissions
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def secure_analyze_text(request):
    """Secure API endpoint with DRF permissions."""
    # Additional validation
    if not request.user.is_active:
        return Response(
            {'error': 'Account inactive'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Process analysis
    # ...

# Custom permission class
from rest_framework.permissions import BasePermission

class CanAnalyzeText(BasePermission):
    """Custom permission for text analysis."""
    
    def has_permission(self, request, view):
        # Check if user has analysis permissions
        return (
            request.user and 
            request.user.is_authenticated and
            request.user.has_perm('analysis.can_analyze') and
            not request.user.is_blocked
        )
```

## 📊 Performance Standards

### Database Optimization
```python
# ✅ Good: Optimized database queries
from django.db import models
from django.db.models import Q, Count, Avg
from django.core.cache import cache

class AnalysisQuerySet(models.QuerySet):
    """Optimized queryset for Analysis model."""
    
    def with_trait_scores(self):
        """Prefetch trait scores for better performance."""
        return self.prefetch_related('trait_scores')
    
    def with_archetypes(self):
        """Prefetch archetypes for better performance."""
        return self.prefetch_related('archetypes')
    
    def recent(self, days=30):
        """Get analyses from the last N days."""
        from django.utils import timezone
        cutoff = timezone.now() - timezone.timedelta(days=days)
        return self.filter(created__gte=cutoff)
    
    def by_user(self, user):
        """Get analyses by specific user."""
        return self.filter(user=user)
    
    def popular_traits(self):
        """Get most popular trait combinations."""
        return self.annotate(
            trait_count=Count('trait_scores')
        ).filter(trait_count__gte=12).order_by('-created')

class AnalysisManager(models.Manager):
    """Custom manager for Analysis model."""
    
    def get_queryset(self):
        return AnalysisQuerySet(self.model, using=self._db)
    
    def get_or_create_cached(self, text_hash):
        """Get or create analysis with caching."""
        cache_key = f"analysis_{text_hash}"
        cached = cache.get(cache_key)
        
        if cached:
            return cached, False
        
        try:
            analysis = self.get(text_hash=text_hash)
            cache.set(cache_key, analysis, timeout=1800)  # 30 minutes
            return analysis, False
        except self.model.DoesNotExist:
            analysis = self.create(text_hash=text_hash)
            cache.set(cache_key, analysis, timeout=1800)
            return analysis, True

class Analysis(models.Model):
    # ... existing fields
    
    objects = AnalysisManager()
    
    class Meta:
        indexes = [
            models.Index(fields=['text_hash']),
            models.Index(fields=['created']),
            models.Index(fields=['user', 'created']),
        ]
```

### Caching Strategies
```python
# ✅ Good: Multi-level caching implementation
from django.core.cache import cache
import hashlib
import time
from functools import wraps

def cache_result(timeout=3600, key_func=None):
    """Decorator for caching function results."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                key_data = str(args) + str(sorted(kwargs.items()))
                cache_key = f"{func.__name__}_{hashlib.md5(key_data.encode()).hexdigest()}"
            
            # Try to get from cache
            cached = cache.get(cache_key)
            if cached:
                return cached
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache.set(cache_key, result, timeout)
            return result
        return wrapper
    return decorator

def get_cache_key(text):
    """Generate cache key for text analysis."""
    return f"analysis_{hashlib.sha256(text.encode()).hexdigest()}"

class OptimizedPersonaEngine:
    """Optimized persona engine with caching."""
    
    def __init__(self):
        self._memory_cache = {}
        self._cache_hits = 0
        self._cache_misses = 0
    
    @cache_result(timeout=1800, key_func=get_cache_key)  # 30 minutes
    def analyze(self, text):
        """Analyze text with caching."""
        # Check memory cache first
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        if text_hash in self._memory_cache:
            self._cache_hits += 1
            return self._memory_cache[text_hash]
        
        self._cache_misses += 1
        
        # Process analysis
        result = self._process_analysis(text)
        
        # Store in memory cache
        self._memory_cache[text_hash] = result
        
        return result
    
    def get_cache_stats(self):
        """Get cache performance statistics."""
        total_requests = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / max(total_requests, 1)
        
        return {
            'cache_hits': self._cache_hits,
            'cache_misses': self._cache_misses,
            'hit_rate': hit_rate,
            'memory_cache_size': len(self._memory_cache)
        }
```

## 🧪 Testing Standards

### Test Organization
```python
# ✅ Good: Comprehensive test organization
import pytest
from django.test import TestCase, Client
from django.contrib.auth.models import User
from analysis.models import Analysis, TraitScore, Archetype
from analysis.persona_engine import PersonaEngine
from analysis.llm_interface import LLMInterface

# Test fixtures
@pytest.fixture
def sample_text():
    """Sample text for testing."""
    return """
    The quick brown fox jumps over the lazy dog. 
    This is a simple sentence for testing purposes.
    Analytical writing requires clear thinking and logical structure.
    """

@pytest.fixture
def persona_engine():
    """Persona engine instance for testing."""
    return PersonaEngine()

@pytest.fixture
def authenticated_user(db):
    """Create and return an authenticated user."""
    user = User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )
    return user

# Unit tests
class TestPersonaEngine:
    """Test the persona engine functionality."""
    
    def test_trait_scoring_consistency(self, persona_engine, sample_text):
        """Test that identical inputs produce identical results."""
        result1 = persona_engine.analyze(sample_text)
        result2 = persona_engine.analyze(sample_text)
        
        assert result1['traits'] == result2['traits']
        assert result1['archetype']['name'] == result2['archetype']['name']
    
    def test_trait_score_bounds(self, persona_engine, sample_text):
        """Test that trait scores are within valid bounds."""
        result = persona_engine.analyze(sample_text)
        
        for trait, score in result['traits'].items():
            assert 1 <= score <= 9, f"Trait {trait} score {score} out of bounds"
    
    def test_archetype_classification(self, persona_engine):
        """Test archetype classification logic."""
        analytical_text = """
        Logical reasoning and structured analysis are essential for understanding
        complex systems and making informed decisions based on evidence.
        """
        
        result = persona_engine.analyze(analytical_text)
        archetype = result['archetype']['name']
        
        assert archetype in ['Analyst', 'Philosopher']

# Integration tests
class TestAnalysisAPI:
    """Test the analysis API endpoints."""
    
    def test_analyze_endpoint_success(self, client, sample_text):
        """Test successful analysis request."""
        response = client.post('/api/analyze/', {
            'text': sample_text
        }, content_type='application/json')
        
        assert response.status_code == 200
        result = response.json()
        assert 'traits' in result
        assert 'archetype' in result
        assert 'explanation' in result
    
    def test_analyze_endpoint_validation_error(self, client):
        """Test validation error handling."""
        response = client.post('/api/analyze/', {
            'text': ''
        }, content_type='application/json')
        
        assert response.status_code == 400
        result = response.json()
        assert 'error' in result
    
    @pytest.mark.django_db
    def test_analyze_endpoint_authenticated(self, client, authenticated_user):
        """Test analysis endpoint with authentication."""
        client.force_login(authenticated_user)
        
        response = client.post('/api/analyze/', {
            'text': 'Test text for authenticated analysis.'
        }, content_type='application/json')
        
        assert response.status_code == 200
        # Check that analysis was saved to database
        assert Analysis.objects.filter(user=authenticated_user).exists()

# Performance tests
class TestPerformance:
    """Test performance characteristics."""
    
    def test_analysis_response_time(self, persona_engine, sample_text):
        """Test that analysis completes within time limits."""
        import time
        
        start_time = time.time()
        result = persona_engine.analyze(sample_text)
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # Should complete within 10 seconds
        assert response_time < 10, f"Analysis took too long: {response_time:.2f} seconds"
        assert result is not None
    
    def test_memory_usage(self, persona_engine):
        """Test memory usage with large texts."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process many texts
        for i in range(100):
            text = f"Test text {i} with some content for memory testing."
            persona_engine.analyze(text)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB)
        assert memory_increase < 100, f"Memory increased by {memory_increase:.2f}MB"
```

## 📝 Documentation Standards

### Code Documentation
```python
# ✅ Good: Comprehensive code documentation
"""
Analysis Engine Module

This module provides the core analysis functionality for the Writing Persona Analyzer.
It combines statistical NLP, linguistic analysis, rhetorical pattern detection, and
AI interpretation to generate comprehensive writing persona profiles.

Example:
    >>> from analysis.persona_engine import PersonaEngine
    >>> engine = PersonaEngine()
    >>> result = engine.analyze("This is a test text.")
    >>> print(result['traits']['analytical'])
    7.2
"""

import logging
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from django.core.cache import cache
import hashlib

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    """
    Data class for analysis results.
    
    Attributes:
        traits: Dictionary of trait scores (1-9 scale)
        archetype: Archetype classification with confidence
        metrics: Raw statistical and linguistic metrics
        explanation: Human-readable explanation of results
        analysis_time: Time taken for analysis
    """
    traits: Dict[str, float]
    archetype: Dict[str, Any]
    metrics: Dict[str, Any]
    explanation: str
    analysis_time: float


class PersonaEngine:
    """
    Main analysis engine for writing persona analysis.
    
    This class combines multiple analysis approaches:
    1. Statistical NLP features (lexical diversity, sentence complexity)
    2. Linguistic analysis (POS ratios, pronoun usage)
    3. Rhetorical pattern detection (emotional triggers, persuasion techniques)
    4. AI interpretation via local models
    
    The engine uses an ensemble approach to combine these signals into
    robust trait scores that are resistant to overfitting and LLM hallucination.
    
    Example:
        >>> engine = PersonaEngine()
        >>> result = engine.analyze("Your text here")
        >>> print(result['traits']['analytical'])
        7.5
    """
    
    def __init__(self):
        """
        Initialize the persona engine.
        
        Sets up:
        - Archetype definitions and trait vectors
        - Trait scoring weights for ensemble method
        - Caching configuration
        - AI model interface
        """
        self.archetypes = self._load_archetypes()
        self.trait_weights = self._load_trait_weights()
        self.cache_timeout = 1800  # 30 minutes
        self.llm_interface = LLMInterface()
    
    def analyze(self, text: str, save_to_db: bool = True) -> Dict[str, Any]:
        """
        Complete analysis pipeline for text.
        
        Args:
            text: Input text to analyze (max 1500 words)
            save_to_db: Whether to save results to database (default: True)
        
        Returns:
            Complete analysis results including traits, archetype, and explanation
        
        Raises:
            ValueError: If text input is invalid
            RuntimeError: If analysis fails due to system issues
        
        Example:
            >>> result = engine.analyze("This is a test sentence.")
            >>> print(result['archetype']['name'])
            'Analyst'
        """
        # Input validation and cleaning
        text = self._validate_and_clean_text(text)
        if not text:
            raise ValueError("Invalid text input")
        
        # Create cache key and check cache
        cache_key = self._get_cache_key(text)
        cached_result = cache.get(cache_key)
        if cached_result:
            logger.info("Returning cached analysis result")
            return cached_result
        
        # Extract all features
        features = extract_all_features(text)
        
        # Get AI analysis
        llm_scores = self.llm_interface.analyze_text(text)
        
        # Calculate trait scores using ensemble method
        trait_scores = self._calculate_trait_scores(features, llm_scores)
        
        # Classify archetype
        archetype = self._classify_archetype(trait_scores)
        
        # Generate explanation
        explanation = self._generate_explanation(trait_scores, archetype, features)
        
        # Create result dictionary
        result = {
            'traits': trait_scores,
            'archetype': archetype,
            'metrics': features,
            'explanation': explanation,
            'analysis_time': 'N/A'  # Will be calculated
        }
        
        # Save to database if requested
        if save_to_db:
            analysis_record = self._save_analysis_to_db(text, result)
            result['analysis_id'] = analysis_record.id
        
        # Cache result
        cache.set(cache_key, result, timeout=self.cache_timeout)
        
        logger.info(f"Analysis completed for text with {len(text.split())} words")
        return result
```

This coding standards document provides comprehensive guidelines for maintaining code quality, security, and performance across the Writing Persona Analyzer project. It includes practical examples, testing strategies, and best practices learned from real-world implementation.