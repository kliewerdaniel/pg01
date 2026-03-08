import hashlib
from typing import Dict, Any, List, Optional
from .models import Analysis, TraitScore
from .nlp_metrics import extract_statistical_features, detect_rhetorical_patterns, calculate_readability
from .llm_interface import LLMInterface

class PersonaEngine:
    def __init__(self, model_name="qwen3.5:9b"):
        self.default_model = model_name
        self.llm = LLMInterface(model_name=model_name)
        
    def analyze(self, text: str, model_name: Optional[str] = None, save_to_db: bool = True) -> Dict[str, Any]:
        """Complete analysis pipeline for text"""
        # 1. Input validation and cleaning
        text = self._validate_and_clean_text(text)
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        
        # 2. Extract statistical and rhetorical features
        stats = extract_statistical_features(text)
        rhetoric = detect_rhetorical_patterns(text)
        readability = calculate_readability(text)
        
        # 3. AI interpretation via local models
        llm_result = self.llm.analyze_text(text)
        
        # 4. Combine results (Ensemble Scoring)
        # For now, we rely heavily on LLM for trait scoring but can weight it
        final_traits = llm_result.get("traits", {})
        archetype_name = llm_result.get("archetype", "Analyst")
        archetype_confidence = llm_result.get("confidence", 0.7)
        explanation = llm_result.get("explanation", "Analysis completed based on writing style.")
        system_prompt = llm_result.get("system_prompt", "Write in the style of the provided text.")
        detailed_psychology = llm_result.get("detailed_psychology", explanation)

        result = {
            "text_hash": text_hash,
            "traits": final_traits,
            "archetype": {
                "name": archetype_name,
                "confidence": archetype_confidence
            },
            "explanation": explanation,
            "system_prompt": system_prompt,
            "detailed_psychology": detailed_psychology,
            "stats": stats,
            "rhetoric": rhetoric,
            "readability": readability
        }
        
        # 5. Save to database
        if save_to_db:
            self._save_analysis(text, result)
            
        return result

    def _validate_and_clean_text(self, text: str) -> str:
        """Validate and clean input text"""
        if not text or not isinstance(text, str):
            return ""
        
        # Remove excessive whitespace and normalize
        text = ' '.join(text.split())
        
        # Limit text length (1500 tokens maximum)
        max_words = 1500
        words = text.split()
        if len(words) > max_words:
            text = ' '.join(words[:max_words])
        
        return text.strip()

    def _save_analysis(self, text: str, result: Dict[str, Any]):
        """Save analysis results to the database"""
        analysis = Analysis.objects.create(
            text_hash=result["text_hash"],
            text_preview=text[:500],
            archetype_name=result["archetype"]["name"],
            archetype_confidence=result["archetype"]["confidence"],
            explanation=result["explanation"],
            system_prompt=result.get("system_prompt"),
            detailed_psychology=result.get("detailed_psychology")
        )
        
        for trait, score in result["traits"].items():
            TraitScore.objects.create(
                analysis=analysis,
                trait=trait,
                score=score
            )
        
        return analysis
