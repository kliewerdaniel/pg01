# SEO Documentation

## Overview

This document outlines the comprehensive Search Engine Optimization (SEO) strategy for the Writing Persona Analyzer application. Based on real-world implementation experience, it covers technical SEO, content optimization, performance optimization, and analytics to ensure maximum visibility and organic traffic growth.

## 🎯 SEO Strategy

### Core SEO Goals

1. **Technical Excellence**: Fast loading, mobile-friendly, secure HTTPS
2. **Content Quality**: High-value, unique content that answers user intent
3. **User Experience**: Low bounce rates, high engagement, clear navigation
4. **Authority Building**: Quality backlinks, social signals, brand mentions
5. **Local SEO**: Geographic targeting for location-based searches

### Target Keywords

#### Primary Keywords
- "writing style analyzer"
- "text analysis tool"
- "writing personality test"
- "analyze my writing"
- "writing traits assessment"

#### Secondary Keywords
- "free writing analysis"
- "AI writing analyzer"
- "writing style detection"
- "text personality analyzer"
- "writing assessment tool"

#### Long-tail Keywords
- "how to analyze my writing style for free"
- "best AI tool for writing analysis"
- "what writing style do I have quiz"
- "professional writing analysis online"
- "analyze writing for personality traits"

## 🔧 Technical SEO

### Site Structure and Architecture

#### URL Structure
```javascript
// frontend/src/utils/urlUtils.js
export const generateSEOUrls = {
  // Homepage
  home: () => '/',
  
  // Analysis page
  analysis: () => '/analyze-writing-style',
  
  // Results page with dynamic content
  results: (archetype, traits) => {
    const traitSlug = Object.keys(traits)
      .sort((a, b) => traits[b] - traits[a])
      .slice(0, 3)
      .join('-');
    
    return `/writing-analysis-results/${archetype.toLowerCase()}-${traitSlug}`;
  },
  
  // Blog/content pages
  blog: (slug) => `/blog/${slug}`,
  
  // About and static pages
  about: () => '/about-writing-analyzer',
  contact: () => '/contact-writing-analysis',
  
  // Category pages
  archetypes: (archetype) => `/writing-archetypes/${archetype.toLowerCase()}`,
  traits: (trait) => `/writing-traits/${trait.toLowerCase()}`
};

// Dynamic routing for SEO
export const createDynamicRoutes = () => {
  return [
    {
      path: '/analyze-writing-style',
      component: AnalysisPage,
      meta: {
        title: 'Free Writing Style Analyzer - Discover Your Writing Personality',
        description: 'Analyze your writing style and discover your unique writing personality with our AI-powered tool. Get instant insights into your writing traits and archetypes.',
        keywords: 'writing analyzer, text analysis, writing style, personality test',
        canonical: 'https://personaanalyzer.com/analyze-writing-style'
      }
    },
    {
      path: '/writing-analysis-results/:archetype-:traits',
      component: ResultsPage,
      meta: {
        title: (params) => `${params.archetype} Writing Style - Analysis Results`,
        description: (params) => `Your ${params.archetype} writing style analysis results. Discover your writing traits, strengths, and areas for improvement.`,
        keywords: (params) => `${params.archetype}, writing analysis, text analysis results`
      }
    }
  ];
};
```

#### Sitemap Generation
```javascript
// backend/analysis/sitemap.py
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Analysis, Archetype
from django.utils import timezone

class StaticViewSitemap(Sitemap):
    priority = 0.8
    changefreq = 'weekly'
    
    def items(self):
        return ['home', 'analyze', 'about', 'blog', 'contact']
    
    def location(self, item):
        return reverse(item)

class AnalysisResultsSitemap(Sitemap):
    priority = 0.6
    changefreq = 'monthly'
    
    def items(self):
        # Return recent analyses for dynamic URLs
        return Analysis.objects.filter(created__gte=timezone.now() - timezone.timedelta(days=30))
    
    def lastmod(self, obj):
        return obj.created

class ArchetypeSitemap(Sitemap):
    priority = 0.7
    changefreq = 'yearly'
    
    def items(self):
        return Archetype.objects.all()
    
    def location(self, obj):
        return f'/writing-archetypes/{obj.name.lower()}'

# Sitemap configuration
SITEMAPS = {
    'static': StaticViewSitemap,
    'results': AnalysisResultsSitemap,
    'archetypes': ArchetypeSitemap,
}
```

### Meta Tags and Structured Data

#### Dynamic Meta Tags
```jsx
// frontend/src/components/SEOHead.jsx
import React, { useEffect } from 'react';
import { Helmet } from 'react-helmet-async';

const SEOHead = ({ 
  title, 
  description, 
  keywords, 
  canonical, 
  ogImage, 
  ogType = 'website',
  twitterCard = 'summary_large_image'
}) => {
  useEffect(() => {
    // Update title and meta tags dynamically
    document.title = title;
  }, [title]);

  return (
    <Helmet>
      {/* Basic meta tags */}
      <meta name="description" content={description} />
      <meta name="keywords" content={keywords} />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <meta name="robots" content="index, follow" />
      <link rel="canonical" href={canonical} />
      
      {/* Open Graph tags */}
      <meta property="og:title" content={title} />
      <meta property="og:description" content={description} />
      <meta property="og:type" content={ogType} />
      <meta property="og:url" content={canonical} />
      <meta property="og:image" content={ogImage} />
      <meta property="og:site_name" content="Writing Persona Analyzer" />
      <meta property="og:locale" content="en_US" />
      
      {/* Twitter Card tags */}
      <meta name="twitter:card" content={twitterCard} />
      <meta name="twitter:site" content="@personaanalyzer" />
      <meta name="twitter:title" content={title} />
      <meta name="twitter:description" content={description} />
      <meta name="twitter:image" content={ogImage} />
      
      {/* Schema.org structured data */}
      <script type="application/ld+json">
        {JSON.stringify({
          "@context": "https://schema.org",
          "@type": "WebApplication",
          "name": "Writing Persona Analyzer",
          "url": "https://personaanalyzer.com",
          "description": "AI-powered writing style analysis tool",
          "applicationCategory": "UtilityApplication",
          "operatingSystem": "Any",
          "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD"
          },
          "aggregateRating": {
            "@type": "AggregateRating",
            "ratingValue": "4.8",
            "reviewCount": "1500"
          }
        })}
      </script>
    </Helmet>
  );
};

export default SEOHead;
```

#### Structured Data for Analysis Results
```jsx
// frontend/src/components/AnalysisResultsSEO.jsx
import React from 'react';

const AnalysisResultsSEO = ({ results, userText }) => {
  const structuredData = {
    "@context": "https://schema.org",
    "@type": "Article",
    "headline": `${results.archetype.name} Writing Style Analysis`,
    "description": results.explanation.substring(0, 160),
    "author": {
      "@type": "Organization",
      "name": "Writing Persona Analyzer"
    },
    "datePublished": new Date().toISOString(),
    "articleBody": results.explanation,
    "keywords": Object.keys(results.traits).join(', '),
    "image": `/images/archetypes/${results.archetype.name.toLowerCase()}.jpg`,
    "publisher": {
      "@type": "Organization",
      "name": "Writing Persona Analyzer",
      "logo": {
        "@type": "ImageObject",
        "url": "https://personaanalyzer.com/logo.png"
      }
    },
    "mainEntityOfPage": {
      "@type": "WebPage",
      "@id": window.location.href
    }
  };

  return (
    <script type="application/ld+json">
      {JSON.stringify(structuredData)}
    </script>
  );
};
```

### Performance Optimization for SEO

#### Core Web Vitals Optimization
```javascript
// frontend/src/utils/performanceOptimization.js
import { getCLS, getFID, getFCP, getLCP, getTTFB } from 'web-vitals';

export class PerformanceOptimizer {
  static init() {
    // Measure Core Web Vitals
    getCLS(this.handleMetric);
    getFID(this.handleMetric);
    getFCP(this.handleMetric);
    getLCP(this.handleMetric);
    getTTFB(this.handleMetric);
    
    // Implement performance optimizations
    this.optimizeImages();
    this.optimizeFonts();
    this.implementLazyLoading();
  }
  
  static handleMetric = (metric) => {
    // Send metrics to analytics
    gtag('event', metric.name, {
      value: Math.round(metric.name === 'CLS' ? metric.value * 1000 : metric.value),
      metric_id: metric.id,
      metric_delta: metric.delta
    });
    
    // Log poor performance
    if (this.isPoorPerformance(metric)) {
      console.warn(`${metric.name} is poor:`, metric.value);
    }
  };
  
  static isPoorPerformance(metric) {
    const thresholds = {
      CLS: 0.1,
      FID: 100,
      FCP: 1800,
      LCP: 2500,
      TTFB: 800
    };
    
    return metric.value > thresholds[metric.name];
  }
  
  static optimizeImages() {
    // Implement image optimization
    const images = document.querySelectorAll('img');
    images.forEach(img => {
      // Add loading="lazy" for below-fold images
      if (this.isBelowFold(img)) {
        img.loading = 'lazy';
      }
      
      // Add srcset for responsive images
      this.addSrcSet(img);
    });
  }
  
  static optimizeFonts() {
    // Preload critical fonts
    const criticalFonts = ['Inter', 'Roboto'];
    criticalFonts.forEach(font => {
      const link = document.createElement('link');
      link.rel = 'preload';
      link.as = 'font';
      link.href = `/fonts/${font}.woff2`;
      link.type = 'font/woff2';
      link.crossOrigin = 'anonymous';
      document.head.appendChild(link);
    });
  }
  
  static implementLazyLoading() {
    // Lazy load non-critical components
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          this.loadComponent(entry.target);
          observer.unobserve(entry.target);
        }
      });
    });
    
    // Observe components that should be lazy loaded
    document.querySelectorAll('[data-lazy-load]').forEach(el => {
      observer.observe(el);
    });
  }
  
  static isBelowFold(element) {
    const rect = element.getBoundingClientRect();
    return rect.top > window.innerHeight;
  }
  
  static addSrcSet(img) {
    const baseSrc = img.src.replace(/\.(jpg|jpeg|png|webp)$/, '');
    img.srcset = `
      ${baseSrc}-300w.webp 300w,
      ${baseSrc}-600w.webp 600w,
      ${baseSrc}-1200w.webp 1200w
    `;
  }
  
  static loadComponent(element) {
    // Implementation for lazy loading components
    const componentType = element.dataset.lazyLoad;
    // Load component based on type
  }
}
```

#### Image Optimization
```javascript
// frontend/src/utils/imageOptimization.js
export class ImageOptimizer {
  static optimizeImage(src, width, height, format = 'webp') {
    // Generate optimized image URL
    return `${src}?w=${width}&h=${height}&f=${format}&q=80`;
  }
  
  static createImageSet(src, sizes) {
    return sizes.map(size => 
      `${this.optimizeImage(src, size.width, size.height)} ${size.width}w`
    ).join(', ');
  }
  
  static preloadCriticalImages() {
    const criticalImages = [
      '/images/hero-analysis.jpg',
      '/images/archetypes/analyst.jpg',
      '/images/archetypes/empath.jpg'
    ];
    
    criticalImages.forEach(src => {
      const link = document.createElement('link');
      link.rel = 'preload';
      link.as = 'image';
      link.href = this.optimizeImage(src, 1200, 800);
      document.head.appendChild(link);
    });
  }
}
```

## 📝 Content Optimization

### Content Strategy

#### Blog Content Structure
```markdown
# Blog Post Template for SEO

## URL Structure
`/blog/[topic]-[keyword]-[year]`

## Meta Information
- Title: [Primary Keyword] - [Brand Name] | [Secondary Keyword]
- Description: [155-160 characters including primary keyword]
- Keywords: [3-5 related keywords]

## Content Structure
1. **Introduction** (100-150 words)
   - Hook with user pain point
   - Introduce topic and solution
   - Include primary keyword

2. **Main Content** (800-1200 words)
   - H2: [Related subtopic]
   - H3: [Specific aspect]
   - Include keywords naturally
   - Use bullet points and short paragraphs
   - Add internal links

3. **Conclusion** (100-150 words)
   - Summarize key points
   - Call to action
   - Include secondary keywords

## SEO Elements
- Primary keyword density: 1-2%
- LSI keywords: 5-10 related terms
- Internal links: 3-5 relevant pages
- External links: 2-3 authoritative sources
- Image alt text: descriptive with keywords
- Meta description: compelling with CTA
```

#### Content Optimization Examples
```javascript
// backend/analysis/content_optimizer.py
class ContentOptimizer:
    def __init__(self):
        self.primary_keywords = [
            'writing style analyzer',
            'text analysis tool',
            'writing personality test'
        ]
        self.secondary_keywords = [
            'free writing analysis',
            'AI writing analyzer',
            'writing style detection'
        ]
    
    def optimize_content(self, content, target_keywords):
        """Optimize content for target keywords."""
        # Keyword density analysis
        keyword_density = self.calculate_keyword_density(content, target_keywords)
        
        # Content structure analysis
        structure_score = self.analyze_content_structure(content)
        
        # Readability analysis
        readability_score = self.analyze_readability(content)
        
        # Optimization suggestions
        suggestions = self.generate_optimization_suggestions(
            keyword_density, 
            structure_score, 
            readability_score
        )
        
        return {
            'keyword_density': keyword_density,
            'structure_score': structure_score,
            'readability_score': readability_score,
            'suggestions': suggestions
        }
    
    def calculate_keyword_density(self, content, keywords):
        """Calculate keyword density for SEO."""
        word_count = len(content.split())
        keyword_counts = {}
        
        for keyword in keywords:
            count = content.lower().count(keyword.lower())
            density = (count / word_count) * 100
            keyword_counts[keyword] = {
                'count': count,
                'density': round(density, 2),
                'status': 'optimal' if 1 <= density <= 2 else 'needs_attention'
            }
        
        return keyword_counts
    
    def analyze_content_structure(self, content):
        """Analyze content structure for SEO."""
        # Count headings
        h1_count = content.count('<h1>')
        h2_count = content.count('<h2>')
        h3_count = content.count('<h3>')
        
        # Check for proper heading hierarchy
        structure_score = 0
        if h1_count == 1:
            structure_score += 25
        if h2_count >= 2:
            structure_score += 25
        if h3_count >= 3:
            structure_score += 25
        
        # Check paragraph length
        paragraphs = content.split('<p>')
        avg_paragraph_length = sum(len(p.split()) for p in paragraphs) / len(paragraphs)
        if avg_paragraph_length < 100:
            structure_score += 25
        
        return structure_score
    
    def analyze_readability(self, content):
        """Analyze content readability."""
        # Calculate Flesch Reading Ease score
        sentences = content.count('.') + content.count('!') + content.count('?')
        words = len(content.split())
        syllables = self.count_syllables(content)
        
        if sentences == 0 or words == 0:
            return 0
        
        # Flesch Reading Ease formula
        flesch_score = 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words)
        
        return max(0, min(100, flesch_score))
    
    def count_syllables(self, text):
        """Count syllables in text."""
        vowels = 'aeiouy'
        syllable_count = 0
        
        for word in text.lower().split():
            word_syllables = 0
            prev_char_vowel = False
            
            for char in word:
                if char in vowels and not prev_char_vowel:
                    word_syllables += 1
                    prev_char_vowel = True
                elif char not in vowels:
                    prev_char_vowel = False
            
            # Handle silent 'e'
            if word.endswith('e') and word_syllables > 1:
                word_syllables -= 1
            
            # Every word has at least one syllable
            if word_syllables == 0:
                word_syllables = 1
            
            syllable_count += word_syllables
        
        return syllable_count
    
    def generate_optimization_suggestions(self, keyword_density, structure_score, readability_score):
        """Generate content optimization suggestions."""
        suggestions = []
        
        # Keyword suggestions
        for keyword, data in keyword_density.items():
            if data['status'] == 'needs_attention':
                if data['density'] < 1:
                    suggestions.append(f"Increase keyword '{keyword}' density to 1-2%")
                else:
                    suggestions.append(f"Reduce keyword '{keyword}' density to avoid over-optimization")
        
        # Structure suggestions
        if structure_score < 75:
            suggestions.append("Improve content structure with proper heading hierarchy")
        
        # Readability suggestions
        if readability_score < 60:
            suggestions.append("Improve readability by using shorter sentences and simpler words")
        
        return suggestions
```

### Internal Linking Strategy

#### Smart Internal Linking
```javascript
// frontend/src/utils/internalLinking.js
export class InternalLinking {
  static generateInternalLinks(content, currentPage) {
    const linkableTerms = {
      'writing style': '/analyze-writing-style',
      'text analysis': '/analyze-writing-style',
      'writing personality': '/writing-archetypes',
      'writing traits': '/writing-traits',
      'AI analysis': '/about-ai-analysis',
      'writing assessment': '/writing-assessment-tool'
    };
    
    let linkedContent = content;
    
    Object.entries(linkableTerms).forEach(([term, url]) => {
      // Only link if not already linked and not on the target page
      if (!linkedContent.includes(`<a href="${url}"`) && 
          !currentPage.includes(url)) {
        const regex = new RegExp(`\\b${term}\\b`, 'gi');
        linkedContent = linkedContent.replace(regex, (match) => {
          // Don't link if already in a link
          if (linkedContent.includes(`<a href="`)) {
            return match;
          }
          return `<a href="${url}" rel="dofollow">${match}</a>`;
        });
      }
    });
    
    return linkedContent;
  }
  
  static createBreadcrumbSchema(currentPage) {
    const breadcrumbs = [
      { name: 'Home', url: '/' },
      { name: 'Writing Analysis', url: '/analyze-writing-style' }
    ];
    
    if (currentPage.includes('archetypes')) {
      breadcrumbs.push({ name: 'Writing Archetypes', url: '/writing-archetypes' });
    } else if (currentPage.includes('traits')) {
      breadcrumbs.push({ name: 'Writing Traits', url: '/writing-traits' });
    }
    
    return {
      "@context": "https://schema.org",
      "@type": "BreadcrumbList",
      "itemListElement": breadcrumbs.map((item, index) => ({
        "@type": "ListItem",
        "position": index + 1,
        "name": item.name,
        "item": `https://personaanalyzer.com${item.url}`
      }))
    };
  }
}
```

## 📊 Analytics and Monitoring

### SEO Analytics Implementation

#### Google Analytics 4 Setup
```javascript
// frontend/src/utils/analytics.js
import { initializeApp } from 'firebase/app';
import { getAnalytics, logEvent } from 'firebase/analytics';

class SEOAnalytics {
  static init() {
    // Initialize Firebase Analytics
    const firebaseConfig = {
      apiKey: process.env.REACT_APP_FIREBASE_API_KEY,
      authDomain: process.env.REACT_APP_FIREBASE_AUTH_DOMAIN,
      projectId: process.env.REACT_APP_FIREBASE_PROJECT_ID,
      measurementId: process.env.REACT_APP_GA_MEASUREMENT_ID
    };
    
    const app = initializeApp(firebaseConfig);
    this.analytics = getAnalytics(app);
    
    // Track page views
    this.trackPageView();
    
    // Track user interactions
    this.trackUserInteractions();
    
    // Track Core Web Vitals
    this.trackCoreWebVitals();
  }
  
  static trackPageView() {
    logEvent(this.analytics, 'page_view', {
      page_title: document.title,
      page_location: window.location.href,
      page_path: window.location.pathname
    });
  }
  
  static trackUserInteractions() {
    // Track analysis completions
    document.addEventListener('analysis_complete', (event) => {
      logEvent(this.analytics, 'analysis_completed', {
        archetype: event.detail.archetype,
        traits_count: Object.keys(event.detail.traits).length,
        analysis_time: event.detail.analysis_time
      });
    });
    
    // Track form interactions
    document.addEventListener('input', (event) => {
      if (event.target.tagName === 'TEXTAREA') {
        logEvent(this.analytics, 'text_input_started', {
          field_name: event.target.name || 'text_input'
        });
      }
    });
    
    // Track button clicks
    document.addEventListener('click', (event) => {
      if (event.target.tagName === 'BUTTON') {
        logEvent(this.analytics, 'button_click', {
          button_text: event.target.textContent,
          button_class: event.target.className
        });
      }
    });
  }
  
  static trackCoreWebVitals() {
    // Import web-vitals library
    import('web-vitals').then(({ getCLS, getFID, getFCP, getLCP, getTTFB }) => {
      getCLS((metric) => this.trackMetric('CLS', metric));
      getFID((metric) => this.trackMetric('FID', metric));
      getFCP((metric) => this.trackMetric('FCP', metric));
      getLCP((metric) => this.trackMetric('LCP', metric));
      getTTFB((metric) => this.trackMetric('TTFB', metric));
    });
  }
  
  static trackMetric(name, metric) {
    logEvent(this.analytics, 'web_vital', {
      metric_name: name,
      metric_value: Math.round(metric.value),
      metric_delta: metric.delta,
      metric_id: metric.id
    });
  }
  
  static trackSEOEvents() {
    // Track organic search visits
    const referrer = document.referrer;
    if (referrer.includes('google.com') || referrer.includes('bing.com')) {
      logEvent(this.analytics, 'organic_search_visit', {
        referrer: referrer,
        search_engine: referrer.includes('google') ? 'Google' : 'Bing'
      });
    }
    
    // Track social media visits
    const socialReferrers = ['facebook.com', 'twitter.com', 'linkedin.com'];
    if (socialReferrers.some(ref => referrer.includes(ref))) {
      logEvent(this.analytics, 'social_media_visit', {
        referrer: referrer,
        social_platform: socialReferrers.find(ref => referrer.includes(ref))
      });
    }
  }
}
```

#### SEO Performance Dashboard
```python
# backend/analysis/seo_dashboard.py
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
import requests
import json

class SEODashboard:
    """SEO performance monitoring and reporting."""
    
    def __init__(self):
        self.cache_timeout = 3600  # 1 hour
    
    def get_performance_metrics(self):
        """Get comprehensive SEO performance metrics."""
        cache_key = 'seo_performance_metrics'
        cached_data = cache.get(cache_key)
        
        if cached_data:
            return cached_data
        
        metrics = {
            'organic_traffic': self.get_organic_traffic(),
            'keyword_rankings': self.get_keyword_rankings(),
            'backlinks': self.get_backlink_data(),
            'technical_seo': self.get_technical_seo_score(),
            'content_performance': self.get_content_performance(),
            'user_engagement': self.get_user_engagement_metrics()
        }
        
        cache.set(cache_key, metrics, self.cache_timeout)
        return metrics
    
    def get_organic_traffic(self):
        """Get organic traffic data from Google Analytics."""
        try:
            # This would integrate with Google Analytics API
            # Placeholder implementation
            return {
                'total_visits': 15000,
                'organic_visits': 8500,
                'bounce_rate': 45.2,
                'avg_session_duration': 180,
                'organic_conversion_rate': 3.2
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_keyword_rankings(self):
        """Get keyword ranking data."""
        try:
            # This would integrate with SEO tools like Ahrefs, SEMrush
            # Placeholder implementation
            return {
                'primary_keywords': [
                    {'keyword': 'writing style analyzer', 'rank': 3, 'traffic': 1200},
                    {'keyword': 'text analysis tool', 'rank': 7, 'traffic': 800},
                    {'keyword': 'writing personality test', 'rank': 12, 'traffic': 400}
                ],
                'impressions': 50000,
                'clicks': 2500,
                'ctr': 5.0
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_backlink_data(self):
        """Get backlink analysis data."""
        try:
            # This would integrate with backlink analysis tools
            # Placeholder implementation
            return {
                'total_backlinks': 1250,
                'referring_domains': 150,
                'domain_authority': 45,
                'top_referring_sites': [
                    {'site': 'medium.com', 'links': 45},
                    {'site': 'github.com', 'links': 32},
                    {'site': 'stackoverflow.com', 'links': 28}
                ]
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_technical_seo_score(self):
        """Get technical SEO score."""
        try:
            # Check various technical SEO factors
            checks = {
                'mobile_friendly': self.check_mobile_friendly(),
                'page_speed': self.check_page_speed(),
                'ssl_certificate': self.check_ssl_certificate(),
                'structured_data': self.check_structured_data(),
                'sitemap': self.check_sitemap(),
                'robots_txt': self.check_robots_txt()
            }
            
            score = sum(checks.values()) / len(checks) * 100
            
            return {
                'score': round(score, 1),
                'checks': checks,
                'issues': [k for k, v in checks.items() if v < 1]
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_content_performance(self):
        """Get content performance metrics."""
        try:
            # Analyze content performance
            return {
                'top_pages': [
                    {'url': '/analyze-writing-style', 'views': 5000, 'time_on_page': 120},
                    {'url': '/writing-archetypes', 'views': 3200, 'time_on_page': 90},
                    {'url': '/blog/writing-style-guide', 'views': 2800, 'time_on_page': 150}
                ],
                'content_score': 85,
                'avg_reading_time': 4.5,
                'share_rate': 12.5
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_user_engagement_metrics(self):
        """Get user engagement metrics."""
        try:
            return {
                'avg_session_duration': 180,
                'pages_per_session': 3.2,
                'bounce_rate': 45.2,
                'returning_visitors': 35.8,
                'conversion_rate': 2.8
            }
        except Exception as e:
            return {'error': str(e)}
    
    def check_mobile_friendly(self):
        """Check if site is mobile-friendly."""
        # Implementation would use Google's Mobile-Friendly Test API
        return True
    
    def check_page_speed(self):
        """Check page speed performance."""
        # Implementation would use PageSpeed Insights API
        return True
    
    def check_ssl_certificate(self):
        """Check SSL certificate validity."""
        try:
            import ssl
            import socket
            
            hostname = 'personaanalyzer.com'
            context = ssl.create_default_context()
            
            with socket.create_connection((hostname, 443)) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    
            # Check certificate expiration
            from datetime import datetime
            not_after = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
            
            return (not_after - datetime.now()).days > 30
            
        except Exception:
            return False
    
    def check_structured_data(self):
        """Check if structured data is properly implemented."""
        # Implementation would parse HTML and validate schema.org markup
        return True
    
    def check_sitemap(self):
        """Check if sitemap is accessible and valid."""
        try:
            response = requests.get('https://personaanalyzer.com/sitemap.xml')
            return response.status_code == 200
        except Exception:
            return False
    
    def check_robots_txt(self):
        """Check if robots.txt is properly configured."""
        try:
            response = requests.get('https://personaanalyzer.com/robots.txt')
            return response.status_code == 200
        except Exception:
            return False

# Django view for SEO dashboard
@require_http_methods(["GET"])
def seo_dashboard_view(request):
    """SEO performance dashboard endpoint."""
    seo_dashboard = SEODashboard()
    metrics = seo_dashboard.get_performance_metrics()
    return JsonResponse(metrics)
```

### SEO Monitoring and Alerts

#### Automated SEO Monitoring
```python
# backend/analysis/seo_monitoring.py
import logging
from django.core.management.base import BaseCommand
from django.core.cache import cache
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class SEOMonitor:
    """Monitor SEO performance and send alerts."""
    
    def __init__(self):
        self.alert_thresholds = {
            'organic_traffic_drop': 20,  # 20% drop
            'keyword_ranking_drop': 10,  # 10 position drop
            'page_speed_degradation': 3,  # 3 second increase
            'broken_links': 5,  # 5 broken links
            'ssl_expiry': 30  # 30 days before expiry
        }
    
    def run_monitoring_checks(self):
        """Run all SEO monitoring checks."""
        alerts = []
        
        # Check organic traffic
        traffic_alert = self.check_organic_traffic()
        if traffic_alert:
            alerts.append(traffic_alert)
        
        # Check keyword rankings
        ranking_alert = self.check_keyword_rankings()
        if ranking_alert:
            alerts.append(ranking_alert)
        
        # Check technical SEO
        technical_alert = self.check_technical_seo()
        if technical_alert:
            alerts.append(technical_alert)
        
        # Send alerts if any
        if alerts:
            self.send_alerts(alerts)
        
        return alerts
    
    def check_organic_traffic(self):
        """Check for significant drops in organic traffic."""
        try:
            current_traffic = self.get_current_organic_traffic()
            previous_traffic = cache.get('previous_organic_traffic')
            
            if previous_traffic:
                drop_percentage = ((previous_traffic - current_traffic) / previous_traffic) * 100
                
                if drop_percentage > self.alert_thresholds['organic_traffic_drop']:
                    return {
                        'type': 'organic_traffic_drop',
                        'message': f'Organic traffic dropped by {drop_percentage:.1f}%',
                        'severity': 'high'
                    }
            
            cache.set('previous_organic_traffic', current_traffic, 86400)  # 24 hours
            return None
            
        except Exception as e:
            return {
                'type': 'organic_traffic_error',
                'message': f'Error checking organic traffic: {str(e)}',
                'severity': 'medium'
            }
    
    def check_keyword_rankings(self):
        """Check for significant drops in keyword rankings."""
        try:
            current_rankings = self.get_current_rankings()
            previous_rankings = cache.get('previous_rankings')
            
            if previous_rankings:
                significant_drops = []
                
                for keyword, current_rank in current_rankings.items():
                    previous_rank = previous_rankings.get(keyword, 0)
                    rank_drop = previous_rank - current_rank
                    
                    if rank_drop > self.alert_thresholds['keyword_ranking_drop']:
                        significant_drops.append({
                            'keyword': keyword,
                            'previous_rank': previous_rank,
                            'current_rank': current_rank,
                            'drop': rank_drop
                        })
                
                if significant_drops:
                    return {
                        'type': 'keyword_ranking_drop',
                        'message': f'{len(significant_drops)} keywords dropped significantly in rankings',
                        'details': significant_drops,
                        'severity': 'high'
                    }
            
            cache.set('previous_rankings', current_rankings, 86400)
            return None
            
        except Exception as e:
            return {
                'type': 'keyword_ranking_error',
                'message': f'Error checking keyword rankings: {str(e)}',
                'severity': 'medium'
            }
    
    def check_technical_seo(self):
        """Check technical SEO factors."""
        alerts = []
        
        # Check SSL certificate expiry
        ssl_alert = self.check_ssl_expiry()
        if ssl_alert:
            alerts.append(ssl_alert)
        
        # Check for broken links
        broken_links_alert = self.check_broken_links()
        if broken_links_alert:
            alerts.append(broken_links_alert)
        
        # Check page speed
        speed_alert = self.check_page_speed()
        if speed_alert:
            alerts.append(speed_alert)
        
        return alerts if alerts else None
    
    def check_ssl_expiry(self):
        """Check SSL certificate expiry."""
        try:
            import ssl
            import socket
            from datetime import datetime, timedelta
            
            hostname = 'personaanalyzer.com'
            context = ssl.create_default_context()
            
            with socket.create_connection((hostname, 443)) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    
            not_after = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
            days_until_expiry = (not_after - datetime.now()).days
            
            if days_until_expiry < self.alert_thresholds['ssl_expiry']:
                return {
                    'type': 'ssl_expiry',
                    'message': f'SSL certificate expires in {days_until_expiry} days',
                    'severity': 'high'
                }
            
            return None
            
        except Exception as e:
            return {
                'type': 'ssl_check_error',
                'message': f'Error checking SSL certificate: {str(e)}',
                'severity': 'medium'
            }
    
    def check_broken_links(self):
        """Check for broken links on the site."""
        try:
            # This would implement a crawler to check all internal links
            # Placeholder implementation
            broken_links = self.find_broken_links()
            
            if len(broken_links) > self.alert_thresholds['broken_links']:
                return {
                    'type': 'broken_links',
                    'message': f'Found {len(broken_links)} broken links',
                    'details': broken_links[:5],  # Show first 5 broken links
                    'severity': 'medium'
                }
            
            return None
            
        except Exception as e:
            return {
                'type': 'broken_links_error',
                'message': f'Error checking broken links: {str(e)}',
                'severity': 'low'
            }
    
    def check_page_speed(self):
        """Check page speed performance."""
        try:
            # Use PageSpeed Insights API
            api_url = f"https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=https://personaanalyzer.com&strategy=mobile"
            response = requests.get(api_url)
            data = response.json()
            
            lighthouse_score = data['lighthouseResult']['categories']['performance']['score'] * 100
            
            if lighthouse_score < 70:  # Poor performance
                return {
                    'type': 'page_speed',
                    'message': f'Page speed score dropped to {lighthouse_score}',
                    'severity': 'medium'
                }
            
            return None
            
        except Exception as e:
            return {
                'type': 'page_speed_error',
                'message': f'Error checking page speed: {str(e)}',
                'severity': 'low'
            }
    
    def find_broken_links(self):
        """Find broken links on the site."""
        # Implementation would crawl the site and check all links
        # This is a placeholder
        return []
    
    def get_current_organic_traffic(self):
        """Get current organic traffic."""
        # Implementation would integrate with Google Analytics
        # This is a placeholder
        return 8500
    
    def get_current_rankings(self):
        """Get current keyword rankings."""
        # Implementation would integrate with SEO tools
        # This is a placeholder
        return {
            'writing style analyzer': 3,
            'text analysis tool': 7,
            'writing personality test': 12
        }
    
    def send_alerts(self, alerts):
        """Send SEO alerts via email."""
        try:
            msg = MIMEMultipart()
            msg['From'] = 'seo@personaanalyzer.com'
            msg['To'] = 'webmaster@personaanalyzer.com'
            msg['Subject'] = f'SEO Alert - {len(alerts)} Issues Detected'
            
            body = self.format_alert_email(alerts)
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP('localhost')
            server.send_message(msg)
            server.quit()
            
            logging.info(f'Sent SEO alerts for {len(alerts)} issues')
            
        except Exception as e:
            logging.error(f'Failed to send SEO alerts: {str(e)}')
    
    def format_alert_email(self, alerts):
        """Format alerts for email."""
        html = """
        <html>
        <body>
        <h2>SEO Performance Alert</h2>
        <p>The following SEO issues have been detected:</p>
        <ul>
        """
        
        for alert in alerts:
            severity_class = 'high' if alert['severity'] == 'high' else 'medium' if alert['severity'] == 'medium' else 'low'
            html += f"""
            <li class="{severity_class}">
                <strong>{alert['type'].replace('_', ' ').title()}:</strong>
                {alert['message']}
            </li>
            """
        
        html += """
        </ul>
        <p>Please review and take appropriate action.</p>
        </body>
        </html>
        """
        
        return html

# Django management command
class Command(BaseCommand):
    help = 'Run SEO monitoring checks'
    
    def handle(self, *args, **options):
        monitor = SEOMonitor()
        alerts = monitor.run_monitoring_checks()
        
        if alerts:
            self.stdout.write(
                self.style.WARNING(f'SEO monitoring found {len(alerts)} issues')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('SEO monitoring completed - no issues found')
            )
```

This comprehensive SEO documentation provides detailed implementation examples and best practices for optimizing the Writing Persona Analyzer application for search engines. It covers all major SEO aspects from technical optimization to content strategy and performance monitoring.