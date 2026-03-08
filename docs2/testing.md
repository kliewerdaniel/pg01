# Testing Strategy

## Overview

This document outlines the comprehensive testing strategy for the Writing Persona Analyzer project. Based on real-world implementation experience, it provides detailed testing procedures, test coverage requirements, and quality assurance practices to ensure system reliability and maintainability.

## 🎯 Testing Philosophy

### Testing Pyramid

Our testing strategy follows the testing pyramid approach with three levels:

1. **Unit Tests (70%)**: Fast, isolated tests for individual components
2. **Integration Tests (20%)**: Tests for component interactions and API endpoints
3. **End-to-End Tests (10%)**: Full user workflow testing

### Quality Goals

- **Test Coverage**: 85%+ across all components
- **Test Speed**: Unit tests complete in <30 seconds
- **Test Reliability**: 99%+ test pass rate in CI/CD
- **Test Maintainability**: Tests remain valid after refactoring

## 📊 Test Coverage Requirements

### Backend Test Coverage

#### Core Analysis Engine
```python
# Required test coverage for persona_engine.py
class PersonaEngineTest(TestCase):
    """Comprehensive test suite for PersonaEngine."""
    
    # Unit tests (70% of coverage)
    def test_trait_scoring_consistency(self):
        """Ensure identical inputs produce identical results."""
    
    def test_trait_score_bounds(self):
        """Verify trait scores are within 1-9 range."""
    
    def test_archetype_classification(self):
        """Test archetype classification accuracy."""
    
    def test_analysis_performance(self):
        """Ensure analysis completes within time limits."""
    
    def test_cache_functionality(self):
        """Verify caching works correctly."""
    
    # Integration tests (20% of coverage)
    def test_database_integration(self):
        """Test saving/loading from database."""
    
    def test_llm_integration(self):
        """Test AI model integration."""
    
    def test_api_integration(self):
        """Test API endpoint integration."""
    
    # Edge case tests (10% of coverage)
    def test_empty_text_handling(self):
        """Handle empty or invalid input."""
    
    def test_large_text_handling(self):
        """Handle maximum text length."""
    
    def test_special_characters(self):
        """Handle Unicode and special characters."""
```

#### API Endpoints
```python
# Required test coverage for views.py
class AnalysisAPITest(TestCase):
    """Test API endpoints for text analysis."""
    
    # Functional tests
    def test_analyze_endpoint_success(self):
        """Test successful analysis request."""
    
    def test_analyze_endpoint_validation(self):
        """Test input validation."""
    
    def test_analyze_endpoint_rate_limiting(self):
        """Test rate limiting functionality."""
    
    def test_analyze_endpoint_authentication(self):
        """Test authentication requirements."""
    
    # Error handling tests
    def test_analyze_endpoint_error_handling(self):
        """Test error response formats."""
    
    def test_analyze_endpoint_timeout(self):
        """Test timeout handling."""
    
    def test_analyze_endpoint_llm_failure(self):
        """Test LLM service failure handling."""
```

#### Database Models
```python
# Required test coverage for models.py
class AnalysisModelTest(TestCase):
    """Test database models and relationships."""
    
    # Model validation tests
    def test_analysis_model_validation(self):
        """Test model field validation."""
    
    def test_trait_score_validation(self):
        """Test trait score constraints."""
    
    def test_unique_constraints(self):
        """Test database constraints."""
    
    # Database operation tests
    def test_analysis_creation(self):
        """Test analysis record creation."""
    
    def test_trait_score_relationships(self):
        """Test model relationships."""
    
    def test_database_queries(self):
        """Test query performance and correctness."""
```

### Frontend Test Coverage

#### React Components
```javascript
// Required test coverage for React components
describe('AnalysisPage Component', () => {
    // Unit tests
    test('renders correctly', () => {
        // Test component rendering
    });
    
    test('handles text input', () => {
        // Test text input functionality
    });
    
    test('validates input', () => {
        // Test input validation
    });
    
    test('displays results', () => {
        // Test result display
    });
    
    test('shows loading state', () => {
        // Test loading state
    });
    
    test('handles errors', () => {
        // Test error handling
    });
});

describe('TraitRadarChart Component', () => {
    // Visualization tests
    test('renders radar chart', () => {
        // Test chart rendering
    });
    
    test('displays trait scores', () => {
        // Test data display
    });
    
    test('handles empty data', () => {
        // Test empty data handling
    });
});
```

#### API Integration
```javascript
// Required test coverage for API services
describe('Analysis Service', () => {
    // API call tests
    test('analyzes text successfully', async () => {
        // Test successful API call
    });
    
    test('handles API errors', async () => {
        // Test error handling
    });
    
    test('validates response format', () => {
        // Test response validation
    });
    
    test('handles authentication', () => {
        // Test auth token handling
    });
});
```

#### User Workflows
```javascript
// Required test coverage for user workflows
describe('User Analysis Workflow', () => {
    // End-to-end tests
    test('completes full analysis workflow', () => {
        // Test complete user journey
    });
    
    test('handles analysis history', () => {
        // Test history functionality
    });
    
    test('manages user preferences', () => {
        // Test preference management
    });
    
    test('handles navigation', () => {
        // Test navigation flows
    });
});
```

## 🧪 Test Implementation

### Unit Testing Framework

#### Backend (Django)
```python
# backend/analysis/tests/test_persona_engine.py
import unittest
from django.test import TestCase
from django.core.exceptions import ValidationError
from analysis.persona_engine import PersonaEngine
from analysis.models import Analysis, TraitScore
from analysis.llm_interface import LLMInterface
import time
import psutil
import os


class PersonaEngineTest(TestCase):
    """Comprehensive test suite for PersonaEngine."""
    
    def setUp(self):
        """Set up test data."""
        self.engine = PersonaEngine()
        self.sample_text = """
        The quick brown fox jumps over the lazy dog. 
        This is a simple sentence for testing purposes.
        Analytical writing requires clear thinking and logical structure.
        """
    
    def test_trait_scoring_consistency(self):
        """Test that identical inputs produce identical results."""
        result1 = self.engine.analyze(self.sample_text)
        result2 = self.engine.analyze(self.sample_text)
        
        self.assertEqual(result1['traits'], result2['traits'])
        self.assertEqual(result1['archetype']['name'], result2['archetype']['name'])
        self.assertEqual(result1['explanation'], result2['explanation'])
    
    def test_trait_score_bounds(self):
        """Test that trait scores are within valid bounds."""
        result = self.engine.analyze(self.sample_text)
        
        for trait, score in result['traits'].items():
            self.assertGreaterEqual(score, 1, f"Trait {trait} score too low: {score}")
            self.assertLessEqual(score, 9, f"Trait {trait} score too high: {score}")
            self.assertIsInstance(score, (int, float), f"Trait {trait} score not numeric: {score}")
    
    def test_archetype_classification(self):
        """Test archetype classification logic."""
        # Test analytical text
        analytical_text = """
        Logical reasoning and structured analysis are essential for understanding
        complex systems and making informed decisions based on evidence.
        """
        
        result = self.engine.analyze(analytical_text)
        archetype = result['archetype']['name']
        
        # Should classify as Analyst or Philosopher
        self.assertIn(archetype, ['Analyst', 'Philosopher'])
        self.assertGreater(result['archetype']['confidence'], 0.5)
    
    def test_analysis_performance(self):
        """Test that analysis completes within time limits."""
        import time
        
        start_time = time.time()
        result = self.engine.analyze(self.sample_text)
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # Should complete within 10 seconds
        self.assertLess(response_time, 10, f"Analysis took too long: {response_time:.2f} seconds")
        self.assertIsNotNone(result)
        self.assertIn('traits', result)
        self.assertIn('archetype', result)
    
    def test_cache_functionality(self):
        """Test caching functionality."""
        # First analysis
        result1 = self.engine.analyze(self.sample_text)
        
        # Second analysis (should be cached)
        result2 = self.engine.analyze(self.sample_text)
        
        # Results should be identical
        self.assertEqual(result1, result2)
        
        # Test cache key generation
        import hashlib
        expected_key = f"analysis_{hashlib.sha256(self.sample_text.encode()).hexdigest()}"
        self.assertTrue(hasattr(self.engine, '_get_cache_key'))
    
    def test_empty_text_handling(self):
        """Test handling of empty or invalid input."""
        with self.assertRaises(ValueError):
            self.engine.analyze("")
        
        with self.assertRaises(ValueError):
            self.engine.analyze("   ")
        
        with self.assertRaises(ValueError):
            self.engine.analyze(None)
    
    def test_large_text_handling(self):
        """Test handling of large text inputs."""
        large_text = "This is a test sentence. " * 1000  # 2000 words
        
        # Should handle gracefully
        result = self.engine.analyze(large_text)
        
        self.assertIsNotNone(result)
        self.assertIn('traits', result)
        self.assertIn('archetype', result)
    
    def test_special_characters(self):
        """Test handling of Unicode and special characters."""
        special_text = """
        Héllo wørld! 🌍 This text contains:
        - Unicode characters: ñ, ü, ç
        - Special symbols: @#$%^&*()
        - Mathematical symbols: ∑, ∫, ∞
        - Currency symbols: $, €, £, ¥
        """
        
        result = self.engine.analyze(special_text)
        
        self.assertIsNotNone(result)
        self.assertIn('traits', result)
        self.assertIn('archetype', result)
    
    def test_database_integration(self):
        """Test database integration."""
        # Analyze text with database save
        result = self.engine.analyze(self.sample_text, save_to_db=True)
        
        # Check that analysis was saved
        self.assertIn('analysis_id', result)
        
        analysis = Analysis.objects.get(id=result['analysis_id'])
        self.assertIsNotNone(analysis)
        self.assertEqual(len(analysis.trait_scores.all()), 12)  # All traits should be saved
    
    def test_llm_integration(self):
        """Test LLM integration."""
        # Test that LLM interface is called
        llm_interface = LLMInterface()
        
        # Mock LLM response
        import unittest.mock
        with unittest.mock.patch.object(llm_interface, 'analyze_text') as mock_analyze:
            mock_analyze.return_value = {
                'analytical': 7,
                'emotional': 3,
                'narrative': 4,
                'persuasive': 5,
                'confrontational': 2,
                'empathetic': 4,
                'formal': 6,
                'abstract': 5,
                'humorous': 2,
                'direct': 6,
                'intellectual': 7,
                'reflective': 4
            }
            
            result = self.engine.analyze(self.sample_text)
            
            # Verify LLM was called
            mock_analyze.assert_called_once()
            self.assertIn('traits', result)
    
    def test_memory_usage(self):
        """Test memory usage with multiple analyses."""
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process many texts
        for i in range(50):
            text = f"Test text {i} with some content for memory testing."
            self.engine.analyze(text)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 50MB)
        self.assertLess(memory_increase, 50, f"Memory increased by {memory_increase:.2f}MB")
    
    def test_error_handling(self):
        """Test error handling in analysis pipeline."""
        # Test LLM failure handling
        with unittest.mock.patch.object(LLMInterface, 'analyze_text') as mock_llm:
            mock_llm.side_effect = Exception("LLM service unavailable")
            
            # Should still return results with fallback scores
            result = self.engine.analyze(self.sample_text)
            
            self.assertIsNotNone(result)
            self.assertIn('traits', result)
            self.assertIn('archetype', result)
            self.assertIn('warning', result)  # Should have warning about fallback


class AnalysisModelTest(TestCase):
    """Test database models and relationships."""
    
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
        self.assertEqual(len(self.analysis.text_hash), 64)  # SHA256 length
    
    def test_trait_score_creation(self):
        """Test trait score creation and validation."""
        trait_score = TraitScore.objects.create(
            analysis=self.analysis,
            trait='analytical',
            score=7
        )
        
        self.assertEqual(trait_score.analysis, self.analysis)
        self.assertEqual(trait_score.trait, 'analytical')
        self.assertEqual(trait_score.score, 7)
        
        # Test unique constraint
        with self.assertRaises(Exception):
            TraitScore.objects.create(
                analysis=self.analysis,
                trait='analytical',
                score=8
            )
    
    def test_model_validation(self):
        """Test model field validation."""
        # Test trait score bounds
        with self.assertRaises(ValidationError):
            TraitScore.objects.create(
                analysis=self.analysis,
                trait='analytical',
                score=10  # Invalid score
            )
        
        with self.assertRaises(ValidationError):
            TraitScore.objects.create(
                analysis=self.analysis,
                trait='analytical',
                score=0   # Invalid score
            )
    
    def test_database_queries(self):
        """Test database query performance and correctness."""
        # Create multiple analyses
        for i in range(10):
            analysis = Analysis.objects.create(
                text_preview=f"Test analysis {i}"
            )
            TraitScore.objects.create(
                analysis=analysis,
                trait='analytical',
                score=7
            )
        
        # Test query performance
        import time
        start_time = time.time()
        
        analyses = Analysis.objects.all().prefetch_related('trait_scores')
        count = analyses.count()
        
        end_time = time.time()
        query_time = end_time - start_time
        
        # Should be fast (less than 1 second for 10 records)
        self.assertLess(query_time, 1.0)
        self.assertEqual(count, 10)
```

#### Frontend (React with Jest)
```javascript
// frontend/src/__tests__/AnalysisPage.test.js
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import AnalysisPage from '../components/AnalysisPage';
import { AnalysisProvider } from '../contexts/AnalysisContext';
import * as analysisService from '../services/analysis';

// Mock the analysis service
jest.mock('../services/analysis');

const mockOnAnalysisComplete = jest.fn();

const renderWithContext = (component) => {
    return render(
        <AnalysisProvider>
            {component}
        </AnalysisProvider>
    );
};

describe('AnalysisPage Component', () => {
    beforeEach(() => {
        jest.clearAllMocks();
    });

    test('renders correctly', () => {
        renderWithContext(<AnalysisPage onAnalysisComplete={mockOnAnalysisComplete} />);
        
        expect(screen.getByPlaceholderText('Paste your text here...')).toBeInTheDocument();
        expect(screen.getByText('Analyze Writing')).toBeInTheDocument();
        expect(screen.getByText('0 / 1500 words')).toBeInTheDocument();
    });

    test('handles text input', () => {
        renderWithContext(<AnalysisPage onAnalysisComplete={mockOnAnalysisComplete} />);
        
        const textarea = screen.getByPlaceholderText('Paste your text here...');
        const wordCount = screen.getByText('0 / 1500 words');
        
        fireEvent.change(textarea, { target: { value: 'Hello world test' } });
        
        expect(textarea.value).toBe('Hello world test');
        expect(wordCount).toHaveTextContent('3 / 1500 words');
    });

    test('validates input', () => {
        renderWithContext(<AnalysisPage onAnalysisComplete={mockOnAnalysisComplete} />);
        
        const textarea = screen.getByPlaceholderText('Paste your text here...');
        const analyzeButton = screen.getByText('Analyze Writing');
        
        // Test empty input
        fireEvent.change(textarea, { target: { value: '' } });
        fireEvent.click(analyzeButton);
        
        expect(screen.getByText('Please enter text between 1 and 1500 words')).toBeInTheDocument();
    });

    test('displays loading state', async () => {
        // Mock successful analysis
        analysisService.analyzeText.mockResolvedValue({
            traits: { analytical: 7.5, emotional: 3.2 },
            archetype: { name: 'Analyst', confidence: 0.85 },
            explanation: 'This is a test explanation.'
        });

        renderWithContext(<AnalysisPage onAnalysisComplete={mockOnAnalysisComplete} />);
        
        const textarea = screen.getByPlaceholderText('Paste your text here...');
        const analyzeButton = screen.getByText('Analyze Writing');
        
        fireEvent.change(textarea, { target: { value: 'Test text for analysis.' } });
        fireEvent.click(analyzeButton);
        
        // Should show loading state
        expect(screen.getByText('Analyzing...')).toBeInTheDocument();
        expect(analyzeButton).toBeDisabled();
        
        // Wait for analysis to complete
        await waitFor(() => {
            expect(screen.getByText('Analyze Writing')).toBeInTheDocument();
        });
    });

    test('handles analysis results', async () => {
        const mockResults = {
            traits: { analytical: 7.5, emotional: 3.2, narrative: 4.8 },
            archetype: { name: 'Analyst', confidence: 0.85 },
            explanation: 'This is a test explanation.'
        };

        analysisService.analyzeText.mockResolvedValue(mockResults);

        renderWithContext(<AnalysisPage onAnalysisComplete={mockOnAnalysisComplete} />);
        
        const textarea = screen.getByPlaceholderText('Paste your text here...');
        const analyzeButton = screen.getByText('Analyze Writing');
        
        fireEvent.change(textarea, { target: { value: 'Test text for analysis.' } });
        fireEvent.click(analyzeButton);
        
        await waitFor(() => {
            expect(screen.queryByText('Analyzing...')).not.toBeInTheDocument();
        });
        
        // Should call onAnalysisComplete with results
        expect(mockOnAnalysisComplete).toHaveBeenCalledWith(mockResults);
    });

    test('handles errors', async () => {
        analysisService.analyzeText.mockRejectedValue(new Error('Analysis failed'));

        renderWithContext(<AnalysisPage onAnalysisComplete={mockOnAnalysisComplete} />);
        
        const textarea = screen.getByPlaceholderText('Paste your text here...');
        const analyzeButton = screen.getByText('Analyze Writing');
        
        fireEvent.change(textarea, { target: { value: 'Test text for analysis.' } });
        fireEvent.click(analyzeButton);
        
        await waitFor(() => {
            expect(screen.getByText('Analysis failed. Please try again.')).toBeInTheDocument();
        });
    });

    test('disables button for invalid input', () => {
        renderWithContext(<AnalysisPage onAnalysisComplete={mockOnAnalysisComplete} />);
        
        const analyzeButton = screen.getByText('Analyze Writing');
        
        // Button should be disabled initially (empty text)
        expect(analyzeButton).toBeDisabled();
        
        const textarea = screen.getByPlaceholderText('Paste your text here...');
        fireEvent.change(textarea, { target: { value: 'Valid text input.' } });
        
        // Button should be enabled
        expect(analyzeButton).not.toBeDisabled();
    });
});

// frontend/src/__tests__/services/analysis.test.js
describe('Analysis Service', () => {
    beforeEach(() => {
        jest.clearAllMocks();
    });

    test('analyzes text successfully', async () => {
        const mockResponse = {
            traits: { analytical: 7.5, emotional: 3.2 },
            archetype: { name: 'Analyst', confidence: 0.85 },
            explanation: 'This is a test explanation.'
        };

        global.fetch = jest.fn(() =>
            Promise.resolve({
                ok: true,
                json: () => Promise.resolve(mockResponse),
            })
        );

        const result = await analysisService.analyzeText('Test text');
        
        expect(result).toEqual(mockResponse);
        expect(global.fetch).toHaveBeenCalledWith(
            'http://localhost:8000/api/analyze/',
            expect.objectContaining({
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ text: 'Test text' }),
            })
        );
    });

    test('handles API errors', async () => {
        global.fetch = jest.fn(() =>
            Promise.resolve({
                ok: false,
                status: 500,
                json: () => Promise.resolve({ error: 'Internal server error' }),
            })
        );

        await expect(analysisService.analyzeText('Test text'))
            .rejects.toThrow('Analysis failed');
    });

    test('validates response format', async () => {
        const invalidResponse = { invalid: 'format' };

        global.fetch = jest.fn(() =>
            Promise.resolve({
                ok: true,
                json: () => Promise.resolve(invalidResponse),
            })
        );

        const result = await analysisService.analyzeText('Test text');
        
        // Should handle invalid response gracefully
        expect(result).toEqual(invalidResponse);
    });
});
```

## 🚀 Continuous Integration Testing

### GitHub Actions Workflow
```yaml
# .github/workflows/test.yml
name: Test Suite

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:14
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      redis:
        image: redis:7
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r backend/requirements.txt
    
    - name: Run migrations
      run: |
        cd backend
        python manage.py migrate
      env:
        DATABASE_URL: postgresql://postgres:postgres@localhost:5432/test_db
        REDIS_URL: redis://localhost:6379/0
    
    - name: Run backend tests
      run: |
        cd backend
        python manage.py test --verbosity=2
      env:
        DATABASE_URL: postgresql://postgres:postgres@localhost:5432/test_db
        REDIS_URL: redis://localhost:6379/0
        OLLAMA_HOST: http://localhost:11434
    
    - name: Run coverage
      run: |
        cd backend
        coverage run --source='.' manage.py test
        coverage report --show-missing
        coverage xml
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./backend/coverage.xml
        flags: backend
        name: backend-coverage

  frontend-tests:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
        cache: 'npm'
    
    - name: Install dependencies
      run: |
        cd frontend
        npm install
    
    - name: Run linting
      run: npm run lint
    
    - name: Run type checking
      run: npm run typecheck
    
    - name: Run frontend tests
      run: npm test -- --coverage --watchAll=false
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./frontend/coverage/lcov.info
        flags: frontend
        name: frontend-coverage

  e2e-tests:
    runs-on: ubuntu-latest
    needs: [backend-tests, frontend-tests]
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
        cache: 'npm'
    
    - name: Install dependencies
      run: |
        cd frontend
        npm install
    
    - name: Build frontend
      run: npm run build
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install backend dependencies
      run: |
        cd backend
        pip install -r requirements.txt
    
    - name: Run E2E tests
      run: |
        # Start services
        cd backend
        python manage.py runserver &
        sleep 10
        
        cd ../frontend
        npm start &
        sleep 10
        
        # Run E2E tests
        npm run test:e2e
    
    - name: Stop services
      run: |
        pkill -f "python manage.py runserver"
        pkill -f "npm start"
```

### Test Configuration Files

#### Backend (pytest.ini)
```ini
# backend/pytest.ini
[pytest]
DJANGO_SETTINGS_MODULE = persona_analyzer.settings.test
python_files = tests.py test_*.py *_tests.py
python_classes = Test*
python_functions = test_*
addopts = 
    --verbose
    --tb=short
    --cov=.
    --cov-report=html
    --cov-report=xml
    --cov-report=term-missing
    --cov-fail-under=85
    --reuse-db
    --no-migrations
filterwarnings =
    ignore::UserWarning
    ignore::DeprecationWarning
markers =
    slow: marks tests as slow (deselect with '-m "not slow"')
    integration: marks tests as integration tests
    unit: marks tests as unit tests
```

#### Frontend (jest.config.js)
```javascript
// frontend/jest.config.js
module.exports = {
  testEnvironment: 'jsdom',
  setupFilesAfterEnv: ['<rootDir>/src/setupTests.js'],
  moduleNameMapping: {
    '^@/(.*)$': '<rootDir>/src/$1',
  },
  collectCoverageFrom: [
    'src/**/*.{js,jsx}',
    '!src/index.js',
    '!src/setupTests.js',
    '!src/**/*.test.{js,jsx}',
    '!src/**/*.spec.{js,jsx}',
  ],
  coverageThreshold: {
    global: {
      branches: 80,
      functions: 80,
      lines: 85,
      statements: 85,
    },
  },
  testMatch: [
    '<rootDir>/src/**/__tests__/**/*.{js,jsx}',
    '<rootDir>/src/**/*.{test,spec}.{js,jsx}',
  ],
  transform: {
    '^.+\\.(js|jsx)$': 'babel-jest',
  },
  moduleFileExtensions: ['js', 'jsx', 'json'],
};
```

## 📊 Test Metrics and Monitoring

### Coverage Reporting
```bash
# Generate coverage reports
cd backend
coverage run --source='.' manage.py test
coverage report --show-missing
coverage html  # Generate HTML report

cd ../frontend
npm test -- --coverage --watchAll=false
```

### Performance Testing
```python
# backend/analysis/tests/test_performance.py
import time
import psutil
import os
from django.test import TestCase
from analysis.persona_engine import PersonaEngine


class PerformanceTest(TestCase):
    """Performance testing for analysis engine."""
    
    def setUp(self):
        self.engine = PersonaEngine()
    
    def test_analysis_response_time(self):
        """Test analysis response time requirements."""
        test_text = "This is a test sentence for performance testing. " * 100
        
        times = []
        for _ in range(10):
            start_time = time.time()
            result = self.engine.analyze(test_text)
            end_time = time.time()
            
            response_time = end_time - start_time
            times.append(response_time)
            
            self.assertIsNotNone(result)
            self.assertLess(response_time, 10)  # Should complete within 10 seconds
        
        avg_time = sum(times) / len(times)
        self.assertLess(avg_time, 5)  # Average should be under 5 seconds
    
    def test_memory_usage(self):
        """Test memory usage during analysis."""
        process = psutil.Process(os.getpid())
        
        # Measure initial memory
        initial_memory = process.memory_info().rss / 1024 / 1024
        
        # Process multiple analyses
        for i in range(100):
            text = f"Test text {i} for memory testing. " * 50
            self.engine.analyze(text)
        
        # Measure final memory
        final_memory = process.memory_info().rss / 1024 / 1024
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable
        self.assertLess(memory_increase, 100)  # Less than 100MB increase
    
    def test_concurrent_analysis(self):
        """Test concurrent analysis handling."""
        import threading
        import queue
        
        results = queue.Queue()
        errors = queue.Queue()
        
        def analyze_worker(text, worker_id):
            try:
                result = self.engine.analyze(text)
                results.put((worker_id, result))
            except Exception as e:
                errors.put((worker_id, str(e)))
        
        # Start multiple concurrent analyses
        threads = []
        for i in range(10):
            text = f"Concurrent test text {i}. " * 100
            thread = threading.Thread(target=analyze_worker, args=(text, i))
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join(timeout=30)  # 30 second timeout
        
        # Check results
        completed_results = []
        while not results.empty():
            completed_results.append(results.get())
        
        error_results = []
        while not errors.empty():
            error_results.append(errors.get())
        
        # Should have 10 successful results
        self.assertEqual(len(completed_results), 10)
        self.assertEqual(len(error_results), 0)
```

### Load Testing
```python
# backend/analysis/tests/test_load.py
import time
import requests
from django.test import TestCase, Client


class LoadTest(TestCase):
    """Load testing for API endpoints."""
    
    def setUp(self):
        self.client = Client()
        self.analyze_url = '/api/analyze/'
    
    def test_api_load_handling(self):
        """Test API handling under load."""
        test_data = {'text': 'Load test text for analysis. ' * 100}
        
        # Test concurrent requests
        import threading
        import queue
        
        results = queue.Queue()
        
        def make_request(request_id):
            try:
                start_time = time.time()
                response = self.client.post(
                    self.analyze_url,
                    data=test_data,
                    content_type='application/json'
                )
                end_time = time.time()
                
                results.put({
                    'id': request_id,
                    'status': response.status_code,
                    'time': end_time - start_time,
                    'success': response.status_code == 200
                })
            except Exception as e:
                results.put({
                    'id': request_id,
                    'status': 0,
                    'time': 0,
                    'success': False,
                    'error': str(e)
                })
        
        # Make 50 concurrent requests
        threads = []
        for i in range(50):
            thread = threading.Thread(target=make_request, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join(timeout=60)  # 60 second timeout
        
        # Analyze results
        all_results = []
        while not results.empty():
            all_results.append(results.get())
        
        # Calculate success rate
        successful_requests = [r for r in all_results if r['success']]
        success_rate = len(successful_requests) / len(all_results)
        
        # Should have high success rate (90%+)
        self.assertGreater(success_rate, 0.9)
        
        # Calculate average response time
        avg_response_time = sum(r['time'] for r in successful_requests) / len(successful_requests)
        
        # Should be reasonably fast (under 10 seconds average)
        self.assertLess(avg_response_time, 10)
```

## 🔧 Test Utilities and Helpers

### Test Fixtures
```python
# backend/analysis/tests/fixtures.py
from analysis.models import Analysis, TraitScore, Archetype


def create_test_analysis(text="Test analysis text", traits=None):
    """Create a test analysis with optional trait scores."""
    analysis = Analysis.objects.create(
        text_preview=text[:500]
    )
    
    if traits:
        for trait, score in traits.items():
            TraitScore.objects.create(
                analysis=analysis,
                trait=trait,
                score=score
            )
    
    return analysis


def create_test_archetype(name="Test Archetype", description="Test description"):
    """Create a test archetype."""
    return Archetype.objects.create(
        name=name,
        description=description,
        color="#3b82f6"
    )


# Sample test data
SAMPLE_ANALYTICAL_TEXT = """
Logical reasoning and structured analysis are essential for understanding
complex systems and making informed decisions based on evidence.
The scientific method provides a systematic approach to inquiry that
emphasizes objectivity and reproducibility.
"""

SAMPLE_EMOTIONAL_TEXT = """
I feel deeply moved by the beauty of nature and the kindness of strangers.
Life is full of wonderful moments that touch our hearts and souls.
Every experience shapes who we are and how we see the world.
"""

SAMPLE_NARRATIVE_TEXT = """
Once upon a time, in a small village nestled between rolling hills,
there lived a young girl named Elara who dreamed of adventure.
Every morning, she would climb to the top of the highest hill
to watch the sunrise and imagine faraway lands.
"""

TRAIT_SCORES_ANALYTICAL = {
    'analytical': 8,
    'emotional': 3,
    'narrative': 4,
    'persuasive': 6,
    'confrontational': 2,
    'empathetic': 3,
    'formal': 8,
    'abstract': 7,
    'humorous': 2,
    'direct': 7,
    'intellectual': 8,
    'reflective': 5
}

TRAIT_SCORES_EMOTIONAL = {
    'analytical': 3,
    'emotional': 8,
    'narrative': 6,
    'persuasive': 4,
    'confrontational': 3,
    'empathetic': 7,
    'formal': 4,
    'abstract': 3,
    'humorous': 5,
    'direct': 4,
    'intellectual': 4,
    'reflective': 7
}
```

### Test Helpers
```python
# backend/analysis/tests/helpers.py
import json
from django.test import Client
from django.core.cache import cache


class APITestHelper:
    """Helper class for API testing."""
    
    def __init__(self):
        self.client = Client()
    
    def analyze_text(self, text, expected_status=200):
        """Make an analysis request and return the response."""
        response = self.client.post('/api/analyze/', {
            'text': text
        }, content_type='application/json')
        
        self.assertEqual(response.status_code, expected_status)
        
        if expected_status == 200:
            result = json.loads(response.content)
            self.assertIn('traits', result)
            self.assertIn('archetype', result)
            self.assertIn('explanation', result)
            return result
        
        return None
    
    def get_archetypes(self, expected_status=200):
        """Get archetypes and return the response."""
        response = self.client.get('/api/archetypes/')
        self.assertEqual(response.status_code, expected_status)
        
        if expected_status == 200:
            return json.loads(response.content)
        
        return None
    
    def clear_cache(self):
        """Clear all cache for testing."""
        cache.clear()


class AnalysisTestHelper:
    """Helper class for analysis testing."""
    
    @staticmethod
    def validate_trait_scores(trait_scores):
        """Validate that trait scores are within expected ranges."""
        for trait, score in trait_scores.items():
            # Check score is numeric
            assert isinstance(score, (int, float)), f"Trait {trait} score not numeric: {score}"
            
            # Check score bounds
            assert 1 <= score <= 9, f"Trait {trait} score out of bounds: {score}"
    
    @staticmethod
    def validate_archetype(archetype):
        """Validate archetype structure."""
        assert 'name' in archetype, "Archetype missing name"
        assert 'confidence' in archetype, "Archetype missing confidence"
        assert 'distance' in archetype, "Archetype missing distance"
        
        assert isinstance(archetype['confidence'], (int, float)), "Confidence not numeric"
        assert 0 <= archetype['confidence'] <= 1, f"Confidence out of bounds: {archetype['confidence']}"
        
        assert isinstance(archetype['distance'], (int, float)), "Distance not numeric"
        assert archetype['distance'] >= 0, f"Distance negative: {archetype['distance']}"
    
    @staticmethod
    def validate_analysis_result(result):
        """Validate complete analysis result structure."""
        assert 'traits' in result, "Result missing traits"
        assert 'archetype' in result, "Result missing archetype"
        assert 'metrics' in result, "Result missing metrics"
        assert 'explanation' in result, "Result missing explanation"
        
        AnalysisTestHelper.validate_trait_scores(result['traits'])
        AnalysisTestHelper.validate_archetype(result['archetype'])
        
        # Check explanation is non-empty string
        assert isinstance(result['explanation'], str), "Explanation not string"
        assert len(result['explanation']) > 0, "Explanation empty"
```

## 🎯 Test Execution and Reporting

### Running Tests
```bash
# Run all backend tests
cd backend
python manage.py test

# Run specific test class
python manage.py test analysis.tests.test_persona_engine.PersonaEngineTest

# Run tests with coverage
coverage run --source='.' manage.py test
coverage report

# Run frontend tests
cd ../frontend
npm test

# Run all tests (backend + frontend)
npm run test:all
```

### Test Reporting
```bash
# Generate detailed test reports
cd backend
python manage.py test --verbosity=2 --debug-mode

# Generate coverage reports
coverage html
open htmlcov/index.html

# Generate test results XML for CI/CD
python manage.py test --xml=test-results.xml
```

This comprehensive testing strategy ensures the Writing Persona Analyzer maintains high quality, reliability, and performance throughout its development lifecycle. The strategy covers all aspects of testing from unit tests to load testing, with clear metrics and reporting mechanisms.