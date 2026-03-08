from django.db import models
from django.utils import timezone

class Analysis(models.Model):
    """Text analysis record with optimized storage"""
    text_hash = models.CharField(max_length=64, editable=False, db_index=True)
    text_preview = models.TextField(max_length=500, blank=True, null=True)
    archetype_name = models.CharField(max_length=100, blank=True, null=True)
    archetype_confidence = models.FloatField(default=0.0)
    explanation = models.TextField(blank=True, null=True)
    system_prompt = models.TextField(blank=True, null=True)
    detailed_psychology = models.TextField(blank=True, null=True)
    created = models.DateTimeField(default=timezone.now, db_index=True)
    
    class Meta:
        ordering = ['-created']
        verbose_name_plural = "Analyses"

    def __str__(self):
        return f"Analysis {self.id} - {self.archetype_name} ({self.created})"

class TraitScore(models.Model):
    """Trait scores for each analysis"""
    TRAIT_CHOICES = [
        ('tone_formal', 'Tone Formal'),
        ('tone_informal', 'Tone Informal'),
        ('tone_sarcastic', 'Tone Sarcastic'),
        ('humor_dry', 'Humor Dry'),
        ('humor_absurd', 'Humor Absurd'),
        ('verbosity', 'Verbosity'),
        ('sentence_complexity', 'Sentence Complexity'),
        ('political_left', 'Political Left'),
        ('political_right', 'Political Right'),
        ('populist', 'Populist'),
        ('institutionalist', 'Institutionalist'),
        ('openness', 'Openness'),
        ('agreeableness', 'Agreeableness'),
        ('conscientiousness', 'Conscientiousness'),
        ('assertiveness', 'Assertiveness'),
        ('sentimentality', 'Sentimentality'),
        ('vocabulary_complexity', 'Vocabulary Complexity'),
        ('vocabulary_slang', 'Vocabulary Slang'),
        ('sentence_rhythm', 'Sentence Rhythm'),
        ('trust_mainstream', 'Trust Mainstream'),
        ('trust_alternative', 'Trust Alternative'),
        ('bias_disclosure_level', 'Bias Disclosure Level'),
        ('conspiracy_tolerance', 'Conspiracy Tolerance'),
        ('emotional_range', 'Emotional Range'),
        ('anger_threshold', 'Anger Threshold'),
        ('compassion_depth', 'Compassion Depth'),
        ('reflective_mood', 'Reflective Mood'),
        ('storytelling_drive', 'Storytelling Drive'),
        ('memory_weight', 'Memory Weight'),
        ('character_consistency', 'Character Consistency'),
        ('self_awareness', 'Self-Awareness'),
        ('evolution_preference', 'Evolution Preference'),
        ('performance_flair', 'Performance Flair'),
    ]
    
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name='trait_scores')
    trait = models.CharField(max_length=50, choices=TRAIT_CHOICES)
    score = models.FloatField()  # 0.0-1.0
    
    class Meta:
        unique_together = ['analysis', 'trait']

    def __str__(self):
        return f"{self.trait}: {self.score}"
