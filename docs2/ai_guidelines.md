# AI Guidelines

## Overview

This document establishes comprehensive guidelines for the development, deployment, and operation of AI systems within the Writing Persona Analyzer project. Based on real-world implementation experience, it covers model selection, prompt engineering, bias mitigation, performance optimization, and ethical considerations to ensure responsible AI usage.

## 🤖 AI Model Selection and Management

### Model Selection Criteria

#### Primary Model: Qwen 7B
```python
# backend/analysis/llm_interface.py - Model configuration
class LLMInterface:
    """Interface for Large Language Model operations."""
    
    def __init__(self):
        self.model_config = {
            'name': 'qwen:7b',
            'provider': 'ollama',
            'max_tokens': 1500,
            'temperature': 0.1,  # Low temperature for consistent results
            'top_p': 0.9,
            'frequency_penalty': 0.0,
            'presence_penalty': 0.0,
        }
        
        self.fallback_models = [
            'llama2:7b',
            'mistral:7b',
            'gemma:2b',
        ]
    
    def select_model(self, text_length, analysis_type):
        """Select appropriate model based on text characteristics."""
        if text_length > 2000:
            # Use larger context window model for long texts
            return 'qwen:7b'
        elif analysis_type == 'detailed':
            # Use more sophisticated model for detailed analysis
            return 'qwen:7b'
        else:
            # Use smaller model for quick analysis
            return 'gemma:2b'
    
    def validate_model_availability(self, model_name):
        """Check if model is available and properly configured."""
        try:
            response = requests.get(f"{self.ollama_host}/api/tags")
            available_models = response.json().get('models', [])
            
            for model in available_models:
                if model['name'] == model_name:
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Model validation failed for {model_name}: {e}")
            return False
```

#### Model Performance Characteristics

| Model | Size | Context Window | Speed | Accuracy | Use Case |
|-------|------|----------------|-------|----------|----------|
| Qwen 7B | 7B | 4K tokens | Medium | High | Primary analysis |
| Llama2 7B | 7B | 4K tokens | Medium | Medium | Fallback |
| Mistral 7B | 7B | 32K tokens | Fast | High | Long texts |
| Gemma 2B | 2B | 8K tokens | Fast | Medium | Quick analysis |

### Model Management

#### Model Updates and Versioning
```python
# backend/analysis/model_manager.py
import json
import requests
from django.utils import timezone
from django.core.cache import cache

class ModelManager:
    """Manage AI model lifecycle and updates."""
    
    def __init__(self):
        self.model_registry = {}
        self.update_schedule = {
            'qwen:7b': 'monthly',
            'llama2:7b': 'quarterly',
            'mistral:7b': 'monthly',
            'gemma:2b': 'quarterly',
        }
    
    def check_model_updates(self):
        """Check for available model updates."""
        updates_available = []
        
        for model_name, schedule in self.update_schedule.items():
            if self._should_check_update(model_name, schedule):
                if self._check_for_update(model_name):
                    updates_available.append(model_name)
        
        return updates_available
    
    def _should_check_update(self, model_name, schedule):
        """Determine if model update should be checked."""
        last_check = cache.get(f"model_update_check_{model_name}")
        if not last_check:
            return True
        
        current_time = timezone.now()
        if schedule == 'monthly':
            return (current_time - last_check).days >= 30
        elif schedule == 'quarterly':
            return (current_time - last_check).days >= 90
        
        return False
    
    def _check_for_update(self, model_name):
        """Check if model update is available."""
        try:
            response = requests.get(f"{self.ollama_host}/api/tags")
            available_models = response.json().get('models', [])
            
            for model in available_models:
                if model['name'] == model_name:
                    current_version = self.model_registry.get(model_name, {}).get('version')
                    if current_version and model['digest'] != current_version:
                        cache.set(f"model_update_check_{model_name}", timezone.now())
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to check updates for {model_name}: {e}")
            return False
    
    def update_model(self, model_name):
        """Update model to latest version."""
        try:
            # Pull latest model
            response = requests.post(f"{self.ollama_host}/api/pull", 
                                   json={'name': model_name})
            
            if response.status_code == 200:
                # Update registry
                self.model_registry[model_name] = {
                    'version': response.json().get('digest'),
                    'updated_at': timezone.now(),
                }
                
                logger.info(f"Model {model_name} updated successfully")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to update model {model_name}: {e}")
            return False
```

## 📝 Prompt Engineering

### Core Analysis Prompts

#### Trait Analysis Prompt
```python
# backend/analysis/prompts.py
class AnalysisPrompts:
    """Collection of optimized prompts for text analysis."""
    
    TRAIT_ANALYSIS_PROMPT = """
    Analyze the following text for writing traits. Focus on identifying specific patterns and characteristics:

    Text: "{text}"

    Analyze and rate the following traits on a scale of 1-9 (1 = not present, 9 = very strong):

    1. Analytical: Logical reasoning, structured thinking, evidence-based arguments
    2. Emotional: Emotional expression, empathy, personal feelings
    3. Narrative: Storytelling elements, plot structure, character development
    4. Persuasive: Argumentation, convincing language, rhetorical devices
    5. Confrontational: Aggressive tone, conflict, challenge
    6. Empathetic: Understanding, compassion, emotional intelligence
    7. Formal: Professional language, structure, academic style
    8. Abstract: Conceptual thinking, theoretical ideas, complex concepts
    9. Humorous: Wit, sarcasm, comedic elements
    10. Direct: Clear, straightforward, no-nonsense communication
    11. Intellectual: Academic vocabulary, complex ideas, scholarly tone
    12. Reflective: Self-examination, introspection, thoughtful analysis

    For each trait, provide:
    - Score (1-9)
    - Specific examples from the text that support the score
    - Brief explanation of the scoring rationale

    Return the results in JSON format:
    {{
        "analytical": {{"score": X, "examples": [...], "rationale": "..."}},
        "emotional": {{"score": X, "examples": [...], "rationale": "..."}},
        ...
    }}
    """
    
    ARCHETYPE_CLASSIFICATION_PROMPT = """
    Based on the trait analysis results, classify the writing archetype:

    Trait Scores: {trait_scores}

    Available Archetypes:
    - Analyst: High analytical, intellectual, direct scores
    - Empath: High emotional, empathetic, reflective scores
    - Storyteller: High narrative, creative, emotional scores
    - Persuader: High persuasive, confrontational, direct scores
    - Scholar: High intellectual, analytical, formal scores
    - Creative: High abstract, narrative, humorous scores
    - Philosopher: High reflective, intellectual, abstract scores
    - Pragmatist: High direct, analytical, practical scores

    Determine:
    1. Primary archetype
    2. Confidence level (0-1)
    3. Supporting traits that led to this classification
    4. Alternative archetype (if applicable)

    Return in JSON format:
    {{
        "primary_archetype": "...",
        "confidence": X.X,
        "supporting_traits": [...],
        "alternative_archetype": "..."
    }}
    """
    
    EXPLANATION_GENERATION_PROMPT = """
    Generate a comprehensive explanation of the writing analysis:

    Analysis Results:
    - Traits: {trait_scores}
    - Archetype: {archetype}
    - Text Preview: "{text_preview}"

    Create a detailed explanation that includes:
    1. Summary of key writing characteristics
    2. Strengths and areas for development
    3. How the archetype manifests in the writing
    4. Practical implications for the writer
    5. Suggestions for improvement (if appropriate)

    The explanation should be:
    - Informative and educational
    - Non-judgmental and constructive
    - Approximately 3-5 paragraphs
    - Written in a professional, accessible tone

    Return the explanation as plain text.
    """
```

### Prompt Optimization

#### Dynamic Prompt Adjustment
```python
# backend/analysis/prompt_optimizer.py
class PromptOptimizer:
    """Optimize prompts based on performance and feedback."""
    
    def __init__(self):
        self.prompt_performance = {}
        self.feedback_data = []
    
    def analyze_prompt_performance(self, prompt_id, response_time, accuracy_score):
        """Analyze and track prompt performance."""
        if prompt_id not in self.prompt_performance:
            self.prompt_performance[prompt_id] = {
                'total_calls': 0,
                'avg_response_time': 0,
                'avg_accuracy': 0,
                'success_rate': 0,
            }
        
        performance = self.prompt_performance[prompt_id]
        performance['total_calls'] += 1
        
        # Update averages
        old_time = performance['avg_response_time']
        old_accuracy = performance['avg_accuracy']
        
        performance['avg_response_time'] = (
            (old_time * (performance['total_calls'] - 1) + response_time) 
            / performance['total_calls']
        )
        performance['avg_accuracy'] = (
            (old_accuracy * (performance['total_calls'] - 1) + accuracy_score) 
            / performance['total_calls']
        )
    
    def optimize_prompt(self, prompt_id, current_prompt):
        """Optimize prompt based on performance data."""
        if prompt_id not in self.prompt_performance:
            return current_prompt
        
        performance = self.prompt_performance[prompt_id]
        
        # Check if optimization is needed
        if (performance['avg_response_time'] > 10.0 or  # Slow response
            performance['avg_accuracy'] < 0.7):          # Low accuracy
            
            optimized_prompt = self._apply_optimizations(current_prompt, performance)
            return optimized_prompt
        
        return current_prompt
    
    def _apply_optimizations(self, prompt, performance):
        """Apply specific optimizations based on performance issues."""
        optimized_prompt = prompt
        
        # If response time is slow, make prompt more concise
        if performance['avg_response_time'] > 10.0:
            optimized_prompt = self._make_prompt_concise(optimized_prompt)
        
        # If accuracy is low, add more specific instructions
        if performance['avg_accuracy'] < 0.7:
            optimized_prompt = self._add_specific_instructions(optimized_prompt)
        
        return optimized_prompt
    
    def _make_prompt_concise(self, prompt):
        """Make prompt more concise for faster processing."""
        # Remove redundant instructions
        # Focus on essential requirements
        # Use bullet points instead of paragraphs
        return prompt.replace("Please provide a detailed analysis", "Analyze")
    
    def _add_specific_instructions(self, prompt):
        """Add specific instructions to improve accuracy."""
        # Add examples
        # Clarify expectations
        # Add validation criteria
        return prompt + "\n\nImportant: Ensure all scores are between 1-9 and provide specific examples."
```

### Prompt Caching and Reuse

```python
# backend/analysis/prompt_cache.py
import hashlib
import json
from django.core.cache import cache

class PromptCache:
    """Cache prompts and responses for performance optimization."""
    
    def __init__(self):
        self.cache_timeout = 1800  # 30 minutes
    
    def get_cached_response(self, prompt, text_hash):
        """Get cached response for prompt and text combination."""
        cache_key = self._generate_cache_key(prompt, text_hash)
        return cache.get(cache_key)
    
    def cache_response(self, prompt, text_hash, response):
        """Cache response for prompt and text combination."""
        cache_key = self._generate_cache_key(prompt, text_hash)
        cache.set(cache_key, response, self.cache_timeout)
    
    def _generate_cache_key(self, prompt, text_hash):
        """Generate cache key for prompt and text combination."""
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()
        return f"prompt_response_{prompt_hash}_{text_hash}"
    
    def invalidate_prompt_cache(self, prompt):
        """Invalidate cache for specific prompt."""
        # Implementation would require cache key scanning
        # For now, rely on cache timeout
        pass
```

## ⚖️ Bias Mitigation

### Bias Detection and Prevention

```python
# backend/analysis/bias_detection.py
import re
from collections import Counter
from django.utils import timezone

class BiasDetector:
    """Detect and mitigate bias in AI analysis."""
    
    def __init__(self):
        self.bias_indicators = {
            'gender_bias': [
                r'\bhe\b', r'\bshe\b', r'\bhis\b', r'\bher\b',
                r'\bman\b', r'\bwomen\b', r'\bmen\b', r'\bwoman\b'
            ],
            'cultural_bias': [
                r'\bwestern\b', r'\beastern\b', r'\namerican\b', r'\neuropean\b',
                r'\basian\b', r'\nafrican\b', r'\neuropean\b'
            ],
            'professional_bias': [
                r'\bexpert\b', r'\bamateur\b', r'\bprofessional\b', r'\bamateurish\b',
                r'\bqualified\b', r'\bunqualified\b'
            ],
            'age_bias': [
                r'\byoung\b', r'\bold\b', r'\byoungster\b', r'\belderly\b',
                r'\bchildish\b', r'\bmature\b'
            ]
        }
    
    def detect_bias(self, text, analysis_result):
        """Detect potential bias in analysis."""
        bias_report = {
            'timestamp': timezone.now().isoformat(),
            'text_length': len(text),
            'bias_indicators': {},
            'overall_bias_score': 0.0,
            'recommendations': []
        }
        
        # Analyze text for bias indicators
        for bias_type, patterns in self.bias_indicators.items():
            indicators = self._count_bias_indicators(text, patterns)
            bias_report['bias_indicators'][bias_type] = indicators
        
        # Analyze analysis result for bias
        analysis_bias = self._analyze_analysis_bias(analysis_result)
        bias_report['analysis_bias'] = analysis_bias
        
        # Calculate overall bias score
        bias_report['overall_bias_score'] = self._calculate_bias_score(bias_report)
        
        # Generate recommendations
        bias_report['recommendations'] = self._generate_bias_recommendations(bias_report)
        
        return bias_report
    
    def _count_bias_indicators(self, text, patterns):
        """Count bias indicators in text."""
        indicators = {}
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            indicators[pattern] = len(matches)
        return indicators
    
    def _analyze_analysis_bias(self, analysis_result):
        """Analyze bias in analysis results."""
        bias_analysis = {
            'trait_score_bias': self._check_trait_score_bias(analysis_result.get('traits', {})),
            'archetype_bias': self._check_archetype_bias(analysis_result.get('archetype', {})),
            'language_bias': self._check_language_bias(analysis_result.get('explanation', ''))
        }
        return bias_analysis
    
    def _check_trait_score_bias(self, traits):
        """Check for bias in trait scores."""
        # Check for extreme scores that might indicate bias
        extreme_scores = [trait for trait, score in traits.items() if score in [1, 9]]
        
        bias_indicators = {
            'extreme_scores': extreme_scores,
            'score_distribution': self._analyze_score_distribution(traits)
        }
        return bias_indicators
    
    def _check_archetype_bias(self, archetype):
        """Check for bias in archetype classification."""
        # Check if archetype classification seems biased
        primary_archetype = archetype.get('primary_archetype', '')
        confidence = archetype.get('confidence', 0)
        
        bias_indicators = {
            'archetype': primary_archetype,
            'confidence': confidence,
            'potential_bias': confidence > 0.9  # High confidence might indicate bias
        }
        return bias_indicators
    
    def _check_language_bias(self, explanation):
        """Check for bias in explanation language."""
        # Check for biased language patterns
        biased_terms = [
            'always', 'never', 'everyone', 'nobody',
            'should', 'must', 'obviously', 'clearly'
        ]
        
        bias_count = sum(1 for term in biased_terms if term.lower() in explanation.lower())
        
        bias_indicators = {
            'biased_terms_count': bias_count,
            'biased_terms': [term for term in biased_terms if term.lower() in explanation.lower()]
        }
        return bias_indicators
    
    def _analyze_score_distribution(self, traits):
        """Analyze distribution of trait scores."""
        scores = list(traits.values())
        score_counts = Counter(scores)
        
        distribution_analysis = {
            'mean_score': sum(scores) / len(scores) if scores else 0,
            'score_variance': self._calculate_variance(scores),
            'extreme_scores': len([s for s in scores if s in [1, 9]]),
            'balanced_scores': len([s for s in scores if 4 <= s <= 6])
        }
        return distribution_analysis
    
    def _calculate_variance(self, scores):
        """Calculate variance of scores."""
        if not scores:
            return 0
        
        mean = sum(scores) / len(scores)
        variance = sum((x - mean) ** 2 for x in scores) / len(scores)
        return variance
    
    def _calculate_bias_score(self, bias_report):
        """Calculate overall bias score."""
        # Weight different bias indicators
        weights = {
            'text_bias': 0.3,
            'analysis_bias': 0.7
        }
        
        text_bias_score = self._calculate_text_bias_score(bias_report['bias_indicators'])
        analysis_bias_score = self._calculate_analysis_bias_score(bias_report['analysis_bias'])
        
        overall_score = (text_bias_score * weights['text_bias'] + 
                        analysis_bias_score * weights['analysis_bias'])
        
        return min(overall_score, 1.0)  # Cap at 1.0
    
    def _calculate_text_bias_score(self, bias_indicators):
        """Calculate bias score from text analysis."""
        total_indicators = sum(sum(indicators.values()) for indicators in bias_indicators.values())
        return min(total_indicators / 100, 1.0)  # Normalize to 0-1
    
    def _calculate_analysis_bias_score(self, analysis_bias):
        """Calculate bias score from analysis."""
        trait_bias = analysis_bias['trait_score_bias']
        archetype_bias = analysis_bias['archetype_bias']
        
        # Calculate score based on extreme scores and high confidence
        extreme_score_penalty = len(trait_bias['extreme_scores']) * 0.1
        confidence_penalty = 0.5 if archetype_bias['potential_bias'] else 0
        
        return min(extreme_score_penalty + confidence_penalty, 1.0)
    
    def _generate_bias_recommendations(self, bias_report):
        """Generate recommendations to mitigate bias."""
        recommendations = []
        
        if bias_report['overall_bias_score'] > 0.5:
            recommendations.append("Consider reviewing analysis for potential bias")
            recommendations.append("Use multiple models for comparison")
            recommendations.append("Implement human review for high-bias cases")
        
        if bias_report['analysis_bias']['trait_score_bias']['extreme_scores']:
            recommendations.append("Review extreme trait scores for accuracy")
            recommendations.append("Consider using more nuanced scoring")
        
        if bias_report['analysis_bias']['archetype_bias']['potential_bias']:
            recommendations.append("Review archetype classification confidence")
            recommendations.append("Consider alternative archetype classifications")
        
        return recommendations
```

### Bias Mitigation Strategies

```python
# backend/analysis/bias_mitigation.py
class BiasMitigator:
    """Implement bias mitigation strategies."""
    
    def __init__(self):
        self.mitigation_strategies = {
            'diversity_sampling': self._apply_diversity_sampling,
            'ensemble_voting': self._apply_ensemble_voting,
            'threshold_adjustment': self._apply_threshold_adjustment,
            'human_review': self._apply_human_review
        }
    
    def mitigate_bias(self, analysis_result, bias_report):
        """Apply bias mitigation strategies."""
        if bias_report['overall_bias_score'] < 0.3:
            return analysis_result  # Low bias, no mitigation needed
        
        mitigated_result = analysis_result.copy()
        
        # Apply multiple mitigation strategies
        for strategy_name, strategy_func in self.mitigation_strategies.items():
            if self._should_apply_strategy(strategy_name, bias_report):
                mitigated_result = strategy_func(mitigated_result, bias_report)
        
        return mitigated_result
    
    def _should_apply_strategy(self, strategy_name, bias_report):
        """Determine if mitigation strategy should be applied."""
        strategy_requirements = {
            'diversity_sampling': bias_report['overall_bias_score'] > 0.5,
            'ensemble_voting': bias_report['analysis_bias']['archetype_bias']['potential_bias'],
            'threshold_adjustment': len(bias_report['analysis_bias']['trait_score_bias']['extreme_scores']) > 3,
            'human_review': bias_report['overall_bias_score'] > 0.8
        }
        
        return strategy_requirements.get(strategy_name, False)
    
    def _apply_diversity_sampling(self, analysis_result, bias_report):
        """Apply diversity sampling to reduce bias."""
        # Use multiple prompts with different perspectives
        diverse_results = []
        
        for perspective in ['neutral', 'inclusive', 'diverse']:
            diverse_result = self._analyze_with_perspective(analysis_result, perspective)
            diverse_results.append(diverse_result)
        
        # Combine results
        return self._combine_diverse_results(diverse_results)
    
    def _apply_ensemble_voting(self, analysis_result, bias_report):
        """Apply ensemble voting with multiple models."""
        ensemble_results = []
        
        models = ['qwen:7b', 'llama2:7b', 'mistral:7b']
        for model in models:
            result = self._analyze_with_model(analysis_result, model)
            ensemble_results.append(result)
        
        # Vote on archetype
        archetypes = [r['archetype']['primary_archetype'] for r in ensemble_results]
        most_common_archetype = max(set(archetypes), key=archetypes.count)
        
        # Average trait scores
        trait_scores = {}
        for trait in analysis_result['traits']:
            scores = [r['traits'][trait] for r in ensemble_results]
            trait_scores[trait] = sum(scores) / len(scores)
        
        analysis_result['traits'] = trait_scores
        analysis_result['archetype']['primary_archetype'] = most_common_archetype
        
        return analysis_result
    
    def _apply_threshold_adjustment(self, analysis_result, bias_report):
        """Adjust thresholds to reduce extreme scores."""
        extreme_traits = bias_report['analysis_bias']['trait_score_bias']['extreme_scores']
        
        for trait in extreme_traits:
            current_score = analysis_result['traits'][trait]
            
            # Adjust extreme scores towards center
            if current_score == 9:
                analysis_result['traits'][trait] = 7
            elif current_score == 1:
                analysis_result['traits'][trait] = 3
        
        return analysis_result
    
    def _apply_human_review(self, analysis_result, bias_report):
        """Flag for human review."""
        analysis_result['requires_human_review'] = True
        analysis_result['bias_score'] = bias_report['overall_bias_score']
        
        return analysis_result
```

## 📊 Performance Optimization

### Response Time Optimization

```python
# backend/analysis/performance_optimizer.py
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor
from django.core.cache import cache

class PerformanceOptimizer:
    """Optimize AI analysis performance."""
    
    def __init__(self):
        self.response_time_thresholds = {
            'fast': 5.0,    # seconds
            'medium': 15.0, # seconds
            'slow': 30.0    # seconds
        }
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def optimize_analysis(self, text, analysis_type='standard'):
        """Optimize analysis based on text characteristics."""
        text_length = len(text.split())
        
        if text_length < 500:
            return await self._fast_analysis(text)
        elif text_length < 1500:
            return await self._medium_analysis(text)
        else:
            return await self._slow_analysis(text)
    
    async def _fast_analysis(self, text):
        """Perform fast analysis for short texts."""
        # Use smaller model
        # Reduce prompt complexity
        # Enable aggressive caching
        
        start_time = time.time()
        
        # Check cache first
        cached_result = self._get_cached_result(text)
        if cached_result:
            return cached_result
        
        # Use optimized prompt
        optimized_prompt = self._get_fast_prompt(text)
        
        # Analyze with smaller model
        result = await self._analyze_with_model(text, 'gemma:2b', optimized_prompt)
        
        # Cache result
        self._cache_result(text, result)
        
        response_time = time.time() - start_time
        self._log_performance('fast', response_time)
        
        return result
    
    async def _medium_analysis(self, text):
        """Perform medium-speed analysis."""
        start_time = time.time()
        
        # Use standard model with optimized settings
        result = await self._analyze_with_model(text, 'qwen:7b', self._get_standard_prompt(text))
        
        response_time = time.time() - start_time
        self._log_performance('medium', response_time)
        
        return result
    
    async def _slow_analysis(self, text):
        """Perform thorough analysis for long texts."""
        start_time = time.time()
        
        # Process in chunks
        chunks = self._split_text_into_chunks(text)
        chunk_results = []
        
        for chunk in chunks:
            chunk_result = await self._analyze_with_model(chunk, 'mistral:7b', self._get_detailed_prompt(chunk))
            chunk_results.append(chunk_result)
        
        # Combine results
        result = self._combine_chunk_results(chunk_results)
        
        response_time = time.time() - start_time
        self._log_performance('slow', response_time)
        
        return result
    
    def _split_text_into_chunks(self, text, chunk_size=500):
        """Split text into manageable chunks."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size):
            chunk = ' '.join(words[i:i + chunk_size])
            chunks.append(chunk)
        
        return chunks
    
    def _combine_chunk_results(self, chunk_results):
        """Combine results from multiple text chunks."""
        combined_traits = {}
        all_archetypes = []
        
        for result in chunk_results:
            # Average trait scores
            for trait, score in result['traits'].items():
                if trait not in combined_traits:
                    combined_traits[trait] = []
                combined_traits[trait].append(score)
            
            all_archetypes.append(result['archetype']['primary_archetype'])
        
        # Calculate average scores
        final_traits = {}
        for trait, scores in combined_traits.items():
            final_traits[trait] = sum(scores) / len(scores)
        
        # Vote on archetype
        final_archetype = max(set(all_archetypes), key=all_archetypes.count)
        
        return {
            'traits': final_traits,
            'archetype': {'primary_archetype': final_archetype},
            'explanation': self._generate_combined_explanation(chunk_results)
        }
    
    def _get_cached_result(self, text):
        """Get cached result if available."""
        text_hash = self._get_text_hash(text)
        return cache.get(f"analysis_{text_hash}")
    
    def _cache_result(self, text, result):
        """Cache analysis result."""
        text_hash = self._get_text_hash(text)
        cache.set(f"analysis_{text_hash}", result, 1800)  # 30 minutes
    
    def _get_text_hash(self, text):
        """Generate hash for text."""
        import hashlib
        return hashlib.sha256(text.encode()).hexdigest()
    
    def _log_performance(self, analysis_type, response_time):
        """Log performance metrics."""
        performance_data = {
            'analysis_type': analysis_type,
            'response_time': response_time,
            'timestamp': time.time()
        }
        
        # Store in cache for monitoring
        cache.set(f"performance_{analysis_type}", performance_data, 3600)
    
    def get_performance_metrics(self):
        """Get performance metrics."""
        metrics = {}
        
        for analysis_type in ['fast', 'medium', 'slow']:
            metric = cache.get(f"performance_{analysis_type}")
            if metric:
                metrics[analysis_type] = metric
        
        return metrics
```

### Memory Optimization

```python
# backend/analysis/memory_optimizer.py
import gc
import tracemalloc
import psutil
from django.core.cache import cache

class MemoryOptimizer:
    """Optimize memory usage for AI analysis."""
    
    def __init__(self):
        self.memory_thresholds = {
            'warning': 0.8,  # 80% of available memory
            'critical': 0.9, # 90% of available memory
        }
        self.memory_usage_history = []
    
    def optimize_memory_usage(self):
        """Optimize memory usage across the application."""
        current_usage = self._get_memory_usage()
        
        if current_usage > self.memory_thresholds['critical']:
            self._perform_emergency_cleanup()
        elif current_usage > self.memory_thresholds['warning']:
            self._perform_standard_cleanup()
        
        self._update_memory_history(current_usage)
    
    def _get_memory_usage(self):
        """Get current memory usage percentage."""
        process = psutil.Process()
        memory_info = process.memory_info()
        
        # Get system memory info
        system_memory = psutil.virtual_memory()
        
        # Calculate usage percentage
        usage_percentage = memory_info.rss / system_memory.total
        return usage_percentage
    
    def _perform_emergency_cleanup(self):
        """Perform emergency memory cleanup."""
        # Clear all caches
        cache.clear()
        
        # Force garbage collection
        gc.collect()
        
        # Clear large objects
        self._clear_large_objects()
        
        logger.warning("Emergency memory cleanup performed")
    
    def _perform_standard_cleanup(self):
        """Perform standard memory cleanup."""
        # Clear old cache entries
        self._clear_old_cache_entries()
        
        # Force garbage collection
        gc.collect()
        
        logger.info("Standard memory cleanup performed")
    
    def _clear_large_objects(self):
        """Clear large objects from memory."""
        # Implementation would identify and clear large objects
        # This is a placeholder for actual implementation
        pass
    
    def _clear_old_cache_entries(self):
        """Clear old cache entries."""
        # Implementation would clear cache entries older than a certain age
        # This is a placeholder for actual implementation
        pass
    
    def _update_memory_history(self, usage):
        """Update memory usage history."""
        self.memory_usage_history.append({
            'timestamp': time.time(),
            'usage': usage
        })
        
        # Keep only last 100 entries
        if len(self.memory_usage_history) > 100:
            self.memory_usage_history.pop(0)
    
    def get_memory_recommendations(self):
        """Get memory optimization recommendations."""
        current_usage = self._get_memory_usage()
        recommendations = []
        
        if current_usage > self.memory_thresholds['critical']:
            recommendations.append("CRITICAL: Memory usage very high. Consider reducing concurrent analysis requests.")
            recommendations.append("Consider increasing system memory or optimizing model size.")
        
        elif current_usage > self.memory_thresholds['warning']:
            recommendations.append("WARNING: Memory usage high. Monitor for potential issues.")
            recommendations.append("Consider clearing cache more frequently.")
        
        # Analyze memory trends
        if len(self.memory_usage_history) > 10:
            recent_trend = self._analyze_memory_trend()
            if recent_trend > 0.1:  # 10% increase
                recommendations.append("Memory usage is increasing. Monitor for memory leaks.")
        
        return recommendations
    
    def _analyze_memory_trend(self):
        """Analyze memory usage trend."""
        if len(self.memory_usage_history) < 10:
            return 0
        
        recent_avg = sum(h['usage'] for h in self.memory_usage_history[-5:]) / 5
        older_avg = sum(h['usage'] for h in self.memory_usage_history[-10:-5]) / 5
        
        return recent_avg - older_avg
```

## 🎯 Quality Assurance

### Analysis Quality Metrics

```python
# backend/analysis/quality_assurance.py
import json
from django.utils import timezone

class QualityAssurance:
    """Ensure quality of AI analysis results."""
    
    def __init__(self):
        self.quality_metrics = {
            'consistency': self._check_consistency,
            'completeness': self._check_completeness,
            'accuracy': self._check_accuracy,
            'relevance': self._check_relevance
        }
    
    def assess_quality(self, analysis_result, original_text):
        """Assess quality of analysis result."""
        quality_report = {
            'timestamp': timezone.now().isoformat(),
            'overall_score': 0.0,
            'metrics': {},
            'issues': [],
            'recommendations': []
        }
        
        # Check each quality metric
        for metric_name, metric_func in self.quality_metrics.items():
            score, issues = metric_func(analysis_result, original_text)
            quality_report['metrics'][metric_name] = score
            quality_report['issues'].extend(issues)
        
        # Calculate overall score
        quality_report['overall_score'] = self._calculate_overall_score(quality_report['metrics'])
        
        # Generate recommendations
        quality_report['recommendations'] = self._generate_quality_recommendations(quality_report)
        
        return quality_report
    
    def _check_consistency(self, analysis_result, original_text):
        """Check consistency of analysis results."""
        issues = []
        
        # Check trait score consistency
        trait_scores = analysis_result.get('traits', {})
        if not self._validate_trait_scores(trait_scores):
            issues.append("Trait scores are inconsistent or invalid")
        
        # Check archetype consistency
        archetype = analysis_result.get('archetype', {})
        if not self._validate_archetype(archetype):
            issues.append("Archetype classification is invalid")
        
        # Check explanation consistency
        explanation = analysis_result.get('explanation', '')
        if not self._validate_explanation(explanation):
            issues.append("Explanation is too short or invalid")
        
        consistency_score = 1.0 - (len(issues) * 0.25)
        return max(consistency_score, 0.0), issues
    
    def _check_completeness(self, analysis_result, original_text):
        """Check completeness of analysis."""
        issues = []
        
        # Check required fields
        required_fields = ['traits', 'archetype', 'explanation']
        for field in required_fields:
            if field not in analysis_result:
                issues.append(f"Missing required field: {field}")
        
        # Check trait completeness
        trait_scores = analysis_result.get('traits', {})
        expected_traits = [
            'analytical', 'emotional', 'narrative', 'persuasive',
            'confrontational', 'empathetic', 'formal', 'abstract',
            'humorous', 'direct', 'intellectual', 'reflective'
        ]
        
        missing_traits = [t for t in expected_traits if t not in trait_scores]
        if missing_traits:
            issues.append(f"Missing traits: {missing_traits}")
        
        completeness_score = 1.0 - (len(issues) * 0.2)
        return max(completeness_score, 0.0), issues
    
    def _check_accuracy(self, analysis_result, original_text):
        """Check accuracy of analysis against text."""
        issues = []
        
        # Check if trait scores match text content
        trait_scores = analysis_result.get('traits', {})
        text_analysis = self._analyze_text_for_traits(original_text)
        
        for trait, score in trait_scores.items():
            expected_score = text_analysis.get(trait, 0)
            if abs(score - expected_score) > 3:  # Large discrepancy
                issues.append(f"Trait {trait} score ({score}) doesn't match text analysis ({expected_score})")
        
        accuracy_score = 1.0 - (len(issues) * 0.1)
        return max(accuracy_score, 0.0), issues
    
    def _check_relevance(self, analysis_result, original_text):
        """Check relevance of analysis to text."""
        issues = []
        
        # Check if explanation references actual text content
        explanation = analysis_result.get('explanation', '')
        text_preview = original_text[:200].lower()
        
        if text_preview not in explanation.lower():
            issues.append("Explanation doesn't reference text content")
        
        # Check if archetype matches trait profile
        archetype = analysis_result.get('archetype', {})
        trait_scores = analysis_result.get('traits', {})
        
        if not self._validate_archetype_trait_match(archetype, trait_scores):
            issues.append("Archetype doesn't match trait profile")
        
        relevance_score = 1.0 - (len(issues) * 0.25)
        return max(relevance_score, 0.0), issues
    
    def _validate_trait_scores(self, trait_scores):
        """Validate trait scores."""
        if not isinstance(trait_scores, dict):
            return False
        
        for score in trait_scores.values():
            if not isinstance(score, (int, float)) or not (1 <= score <= 9):
                return False
        
        return True
    
    def _validate_archetype(self, archetype):
        """Validate archetype classification."""
        if not isinstance(archetype, dict):
            return False
        
        required_fields = ['primary_archetype', 'confidence']
        for field in required_fields:
            if field not in archetype:
                return False
        
        confidence = archetype.get('confidence', 0)
        if not (0 <= confidence <= 1):
            return False
        
        return True
    
    def _validate_explanation(self, explanation):
        """Validate explanation."""
        if not isinstance(explanation, str):
            return False
        
        if len(explanation.strip()) < 50:  # Too short
            return False
        
        return True
    
    def _analyze_text_for_traits(self, text):
        """Analyze text for trait indicators."""
        # This would implement text analysis for trait detection
        # Placeholder implementation
        return {
            'analytical': 5,
            'emotional': 5,
            'narrative': 5,
            'persuasive': 5,
            'confrontational': 5,
            'empathetic': 5,
            'formal': 5,
            'abstract': 5,
            'humorous': 5,
            'direct': 5,
            'intellectual': 5,
            'reflective': 5
        }
    
    def _validate_archetype_trait_match(self, archetype, trait_scores):
        """Validate that archetype matches trait profile."""
        archetype_name = archetype.get('primary_archetype', '')
        
        # Define expected trait patterns for each archetype
        archetype_patterns = {
            'Analyst': ['analytical', 'intellectual', 'direct'],
            'Empath': ['emotional', 'empathetic', 'reflective'],
            'Storyteller': ['narrative', 'emotional', 'creative'],
            'Persuader': ['persuasive', 'confrontational', 'direct'],
            'Scholar': ['intellectual', 'analytical', 'formal'],
            'Creative': ['abstract', 'narrative', 'humorous'],
            'Philosopher': ['reflective', 'intellectual', 'abstract'],
            'Pragmatist': ['direct', 'analytical', 'practical']
        }
        
        expected_traits = archetype_patterns.get(archetype_name, [])
        
        # Check if expected traits have high scores
        high_scoring_traits = [trait for trait, score in trait_scores.items() if score >= 7]
        
        # At least 50% of expected traits should be high-scoring
        matching_traits = [t for t in expected_traits if t in high_scoring_traits]
        
        return len(matching_traits) / len(expected_traits) >= 0.5 if expected_traits else False
    
    def _calculate_overall_score(self, metrics):
        """Calculate overall quality score."""
        if not metrics:
            return 0.0
        
        return sum(metrics.values()) / len(metrics)
    
    def _generate_quality_recommendations(self, quality_report):
        """Generate quality improvement recommendations."""
        recommendations = []
        
        if quality_report['overall_score'] < 0.7:
            recommendations.append("Overall quality is low. Review analysis parameters.")
        
        for metric, score in quality_report['metrics'].items():
            if score < 0.8:
                recommendations.append(f"{metric.title()} quality is low. Review implementation.")
        
        if quality_report['issues']:
            recommendations.append("Address the following issues:")
            for issue in quality_report['issues']:
                recommendations.append(f"  - {issue}")
        
        return recommendations
```

### Continuous Improvement

```python
# backend/analysis/continuous_improvement.py
import json
from django.utils import timezone
from django.core.cache import cache

class ContinuousImprovement:
    """Implement continuous improvement for AI analysis."""
    
    def __init__(self):
        self.improvement_data = {}
        self.feedback_loop = True
    
    def collect_improvement_data(self, analysis_result, user_feedback=None):
        """Collect data for continuous improvement."""
        improvement_entry = {
            'timestamp': timezone.now().isoformat(),
            'analysis_result': analysis_result,
            'user_feedback': user_feedback,
            'performance_metrics': self._get_performance_metrics(),
            'quality_metrics': self._get_quality_metrics(analysis_result)
        }
        
        # Store in cache for batch processing
        cache_key = f"improvement_data_{timezone.now().strftime('%Y%m%d')}"
        existing_data = cache.get(cache_key, [])
        existing_data.append(improvement_entry)
        cache.set(cache_key, existing_data, 86400)  # 24 hours
    
    def analyze_improvement_opportunities(self):
        """Analyze data for improvement opportunities."""
        daily_data = cache.get(f"improvement_data_{timezone.now().strftime('%Y%m%d')}", [])
        
        if not daily_data:
            return {}
        
        # Analyze patterns
        patterns = self._analyze_patterns(daily_data)
        
        # Generate improvement recommendations
        recommendations = self._generate_improvement_recommendations(patterns)
        
        return {
            'patterns': patterns,
            'recommendations': recommendations,
            'timestamp': timezone.now().isoformat()
        }
    
    def _analyze_patterns(self, data):
        """Analyze patterns in improvement data."""
        patterns = {
            'common_issues': [],
            'performance_trends': {},
            'quality_trends': {},
            'user_feedback_patterns': []
        }
        
        # Analyze common issues
        all_issues = []
        for entry in data:
            if 'quality_metrics' in entry:
                all_issues.extend(entry['quality_metrics'].get('issues', []))
        
        if all_issues:
            from collections import Counter
            issue_counts = Counter(all_issues)
            patterns['common_issues'] = issue_counts.most_common(5)
        
        # Analyze performance trends
        response_times = [entry.get('performance_metrics', {}).get('response_time', 0) for entry in data]
        if response_times:
            patterns['performance_trends'] = {
                'avg_response_time': sum(response_times) / len(response_times),
                'max_response_time': max(response_times),
                'min_response_time': min(response_times)
            }
        
        # Analyze quality trends
        quality_scores = [entry.get('quality_metrics', {}).get('overall_score', 0) for entry in data]
        if quality_scores:
            patterns['quality_trends'] = {
                'avg_quality_score': sum(quality_scores) / len(quality_scores),
                'quality_improvement': self._calculate_quality_improvement(quality_scores)
            }
        
        # Analyze user feedback
        user_feedbacks = [entry.get('user_feedback') for entry in data if entry.get('user_feedback')]
        if user_feedbacks:
            patterns['user_feedback_patterns'] = self._analyze_feedback_patterns(user_feedbacks)
        
        return patterns
    
    def _generate_improvement_recommendations(self, patterns):
        """Generate improvement recommendations based on patterns."""
        recommendations = []
        
        # Based on common issues
        if patterns['common_issues']:
            top_issue = patterns['common_issues'][0][0]
            recommendations.append(f"Address most common issue: {top_issue}")
        
        # Based on performance trends
        if patterns['performance_trends'].get('avg_response_time', 0) > 10:
            recommendations.append("Optimize response time - current average is too high")
        
        # Based on quality trends
        if patterns['quality_trends'].get('avg_quality_score', 0) < 0.8:
            recommendations.append("Improve analysis quality - current score is below target")
        
        # Based on user feedback
        if patterns['user_feedback_patterns']:
            recommendations.append("Review user feedback patterns for improvement opportunities")
        
        return recommendations
    
    def _calculate_quality_improvement(self, quality_scores):
        """Calculate quality improvement trend."""
        if len(quality_scores) < 2:
            return 0
        
        recent_avg = sum(quality_scores[-5:]) / min(5, len(quality_scores))
        older_avg = sum(quality_scores[-10:-5]) / max(1, len(quality_scores[-10:-5]))
        
        return recent_avg - older_avg
    
    def _analyze_feedback_patterns(self, feedbacks):
        """Analyze patterns in user feedback."""
        # Implementation would analyze feedback for common themes
        # This is a placeholder for actual implementation
        return []
    
    def _get_performance_metrics(self):
        """Get current performance metrics."""
        # Implementation would collect current performance data
        # This is a placeholder for actual implementation
        return {}
    
    def _get_quality_metrics(self, analysis_result):
        """Get quality metrics for analysis result."""
        from .quality_assurance import QualityAssurance
        
        qa = QualityAssurance()
        return qa.assess_quality(analysis_result, "")
```

This comprehensive AI guidelines document provides detailed implementation examples and best practices for responsible AI development and deployment in the Writing Persona Analyzer project. It covers all major aspects of AI system management from model selection to continuous improvement.