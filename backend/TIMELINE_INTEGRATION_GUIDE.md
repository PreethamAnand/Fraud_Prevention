# Timeline Builder - Integration Guide

## Quick Start

### 1. Import and Initialize

```python
from app.services.timeline_builder import TimelineBuilder, RuleMatch, AIIndicator

# Initialize builder with default settings
builder = TimelineBuilder(
    enable_grouping=True,      # Group similar indicators
    enable_sanitization=True   # Redact sensitive data
)
```

### 2. Prepare Input Data

Convert from rules engine output to `RuleMatch` objects:

```python
# From rules engine
rule_matches_from_engine = [
    {
        "rule_id": "rule_rbi_impersonation",
        "rule_name": "RBI/Government Impersonation",
        "category": "impersonation_authority",
        "weight": 25,  # severity_weight
        "evidence": "I am from RBI. Your account is suspended.",
        "pattern_type": "impersonation_authority"
    },
    ...
]

# Convert to RuleMatch objects
rule_matches = [
    RuleMatch(
        rule_id=m["rule_id"],
        rule_name=m["rule_name"],
        category=m["category"],
        severity_weight=m["weight"],
        evidence=m["evidence"],
        pattern_type=m.get("pattern_type", m["category"])
    )
    for m in rule_matches_from_engine
]
```

### 3. Build Timeline

```python
# Optional: Include AI indicators
ai_indicators = [
    AIIndicator(
        name="Urgency Escalation",
        category="urgency",
        reasoning="Multiple time pressure tactics detected",
        confidence=0.87
    )
]

# Build timeline
timeline = builder.build(rule_matches, ai_indicators)
```

### 4. Use Results

```python
# Get timeline events
for event in timeline:
    print(f"Step {event.step_number}: {event.indicator}")
    print(f"  Severity: {event.severity.value}")
    print(f"  Confidence: {event.confidence}")
    print(f"  Explanation: {event.explanation}\n")

# Get summary
summary = builder.get_summary()
print(f"Total events: {summary['total_events']}")
print(f"High severity: {summary['high_severity_count']}")

# Convert to JSON
timeline_json = builder.to_dict()
```

---

## Integration Points

### 1. In Scoring Service

**File:** `backend/app/services/scoring_service.py`

```python
from app.services.timeline_builder import build_timeline

class ScoringService:
    def assess(self, raw_rule_score, rule_matches, llm_result):
        # ... existing code ...
        
        # Generate timeline
        timeline = build_timeline(
            rule_matches=rule_matches,
            ai_indicators=llm_result.get("ai_indicators"),
            enable_grouping=True,
            enable_sanitization=True
        )
        
        return RiskAssessment(
            # ... existing fields ...
            timeline=timeline,
            timeline_summary=self._get_timeline_summary(timeline)
        )
    
    def _get_timeline_summary(self, timeline):
        return {
            "total_events": len(timeline),
            "high_severity": sum(1 for e in timeline if e.severity.value == "high"),
            "medium_severity": sum(1 for e in timeline if e.severity.value == "medium"),
            "low_severity": sum(1 for e in timeline if e.severity.value == "low")
        }
```

### 2. In API Endpoint

**File:** `backend/app/main.py`

```python
# In /v1/analyze endpoint
from app.services.timeline_builder import build_timeline

@app.post("/v1/analyze")
async def analyze_text(body: AnalyzeRequest):
    # ... existing analysis code ...
    
    # Generate timeline
    timeline = build_timeline(
        rule_matches=rule_matches_dict,
        ai_indicators=llm_result.get("key_indicators"),
        enable_grouping=True
    )
    
    # Build response
    response = AnalyzeResponse(
        # ... existing fields ...
        timeline=[event.to_dict() for event in timeline],
        timeline_summary=builder.get_summary()
    )
    
    return response
```

### 3. Update Response Model

**File:** `backend/app/main.py`

```python
from typing import List, Dict

class TimelineEventResponse(BaseModel):
    step_number: int
    indicator: str
    severity: str
    evidence: str
    explanation: str
    source: str
    confidence: float
    additional_context: Optional[str] = None

class AnalyzeResponse(BaseModel):
    # ... existing fields ...
    timeline: List[Dict] = Field(..., description="Ordered timeline of red flags")
```

---

## Converting Existing Rule Matches

### From Current Format

```python
# Current RuleMatch from rules_engine
@dataclass
class RuleMatch:
    rule_id: str
    rule_name: str
    weight: int
    category: str
    evidence: str
```

### To Timeline Builder Format

```python
from app.services.timeline_builder import RuleMatch as TimelineRuleMatch

# Conversion
timeline_matches = [
    TimelineRuleMatch(
        rule_id=m.rule_id,
        rule_name=m.rule_name,
        category=m.category,
        severity_weight=m.weight,      # Map weight → severity_weight
        evidence=m.evidence,
        pattern_type=m.category,       # Use category as pattern_type
        confidence=0.95                # Default or from match object
    )
    for m in rule_matches
]
```

---

## Configuration Options

### Grouping Strategy

```python
# Enable grouping (recommended)
builder = TimelineBuilder(enable_grouping=True)
# Output: 3-4 timeline events (grouped)

# Disable grouping (detailed view)
builder = TimelineBuilder(enable_grouping=False)
# Output: 7-8 timeline events (one per rule)
```

**When to use:**
- **Grouping=True:** User-facing display, mobile, summary views
- **Grouping=False:** Detailed analysis, audit logs, debugging

### Sanitization Strategy

```python
# Enable sanitization (required for production)
builder = TimelineBuilder(enable_sanitization=True)
# Output: No sensitive data in evidence

# Disable sanitization (testing only)
builder = TimelineBuilder(enable_sanitization=False)
# Output: Raw evidence with potential sensitive data
```

**When to use:**
- **Sanitization=True:** All user-facing outputs
- **Sanitization=False:** Internal testing/debugging only

---

## Error Handling

### Empty Input

```python
# Handle empty rule matches
timeline = build_timeline([])
# Returns: [] (empty list, not error)

# Check before rendering
if timeline:
    # Display timeline
else:
    # Show "No red flags detected" message
```

### Missing Fields

```python
try:
    timeline = build_timeline(matches)
except AttributeError as e:
    logger.error(f"Invalid rule match format: {e}")
    # Fallback to empty timeline
    timeline = []
```

### Confidence Handling

```python
# AI indicators with low confidence
ai_indicator = AIIndicator(
    name="Pattern",
    category="suspicious",
    reasoning="...",
    confidence=0.3  # Low confidence
)

# Still included in timeline but with low confidence
timeline = build_timeline([], [ai_indicator])
# User sees: "Step 1: Pattern (30% confident)"
```

---

## Testing Integration

### Unit Tests

```bash
# Run timeline builder tests
pytest tests/test_timeline_builder.py -v

# Run with coverage
pytest tests/test_timeline_builder.py --cov --cov-report=html
```

### Integration Tests

```python
# tests/test_integration_timeline.py
def test_timeline_in_scoring_service():
    """Test timeline integration in scoring service"""
    matches = [...]
    
    service = ScoringService()
    assessment = service.assess(100, matches, {})
    
    assert hasattr(assessment, 'timeline')
    assert len(assessment.timeline) > 0
    assert assessment.timeline[0].step_number == 1

def test_timeline_in_api():
    """Test timeline in API response"""
    response = client.post("/v1/analyze", json={
        "text": "I am from RBI...",
        "options": {"consent": True, "enable_llm": True}
    })
    
    data = response.json()
    assert "timeline" in data
    assert isinstance(data["timeline"], list)
    assert all("step_number" in item for item in data["timeline"])
```

---

## Frontend Integration

### React/Vue Component

```jsx
// TimelineComponent.jsx
import { useState } from 'react';

export function Timeline({ events }) {
  if (!events || events.length === 0) {
    return <p className="text-success">✓ No red flags detected</p>;
  }

  const severityColor = {
    high: 'danger',
    medium: 'warning',
    low: 'info'
  };

  return (
    <div className="timeline">
      <h3>🚩 Timeline of Red Flags</h3>
      {events.map((event) => (
        <div key={event.step_number} className="timeline-event">
          <div className={`badge bg-${severityColor[event.severity]}`}>
            Step {event.step_number}
          </div>
          
          <h4>{event.indicator}</h4>
          
          <p className="text-muted">
            <strong>Evidence:</strong> "{event.evidence}"
          </p>
          
          <p>{event.explanation}</p>
          
          <small>
            Source: {event.source === 'ai' ? '🤖 AI' : '📏 Rule'} 
            | Confidence: {(event.confidence * 100).toFixed(0)}%
          </small>
          
          {event.additional_context && (
            <p className="text-secondary">{event.additional_context}</p>
          )}
        </div>
      ))}
    </div>
  );
}
```

### HTML Template

```html
<div class="timeline-container">
  <h3>🚩 Timeline of Red Flags</h3>
  
  {{#each timeline}}
  <div class="timeline-event severity-{{severity}}">
    <div class="step-badge">Step {{step_number}}</div>
    
    <h4>{{indicator}}</h4>
    
    <div class="evidence">
      <strong>Evidence:</strong><br>
      "{{evidence}}"
    </div>
    
    <div class="explanation">
      {{explanation}}
    </div>
    
    <div class="metadata">
      <span class="source">
        {{#if source == 'ai'}}
          🤖 AI-assisted
        {{else}}
          📏 Rule-based
        {{/if}}
      </span>
      <span class="confidence">{{confidence}}% confident</span>
    </div>
    
    {{#if additional_context}}
    <div class="additional-context">
      {{additional_context}}
    </div>
    {{/if}}
  </div>
  {{/each}}
</div>
```

---

## API Response Structure

### With Timeline

```json
{
  "overall_risk_score": 88,
  "risk_level": "HIGH",
  "mode": "RULES_PLUS_AI",
  "timeline": [
    {
      "step_number": 1,
      "indicator": "Authority Impersonation",
      "severity": "high",
      "evidence": "I am from RBI. Your account is ••••••••",
      "explanation": "The message claims to be from official authorities...",
      "source": "rules",
      "confidence": 0.99,
      "additional_context": "Detected from 2 related patterns"
    },
    {
      "step_number": 2,
      "indicator": "Unsolicited Payment Request",
      "severity": "high",
      "evidence": "Pay Rs 999 via UPI",
      "explanation": "The message requests payment without proper justification...",
      "source": "rules",
      "confidence": 0.95
    }
  ],
  "detected_indicators": [...],
  "degraded": false
}
```

---

## Performance Optimization

### For Large Rule Sets

```python
# If processing 100+ rules, consider caching:
from functools import lru_cache

class CachedTimelineBuilder(TimelineBuilder):
    @lru_cache(maxsize=128)
    def _create_event(self, rule_id, rule_name, category, weight):
        # Cached explanation generation
        return super()._create_event(...)
```

### For Real-time Analysis

```python
# Use basic configuration for speed
timeline = build_timeline(
    rule_matches,
    enable_grouping=False,     # Skip grouping logic
    enable_sanitization=True   # Keep sanitization
)

# Process grouping later if needed
grouped_timeline = group_timeline(timeline)
```

---

## Monitoring & Logging

### Add Logging

```python
import logging

logger = logging.getLogger(__name__)

class TimelineBuilder:
    def build(self, rule_matches, ai_indicators=None):
        logger.info(f"Building timeline with {len(rule_matches)} rules")
        
        timeline = self._build_rule_timeline(rule_matches)
        logger.debug(f"Generated {len(timeline)} timeline events")
        
        if ai_indicators:
            logger.debug(f"Adding {len(ai_indicators)} AI indicators")
        
        return timeline
```

### Metrics to Track

```python
# In analytics/monitoring
metrics = {
    "total_timeline_events": len(timeline),
    "high_severity_count": summary["high_severity_count"],
    "grouping_efficiency": original_count / len(timeline),
    "sanitization_redactions": count_redacted(timeline),
    "processing_time_ms": elapsed_ms
}
```

---

## Troubleshooting

### Issue: Timeline Empty for High Risk

**Cause:** Rule matches not converted properly
**Fix:** Check rule match conversion
```python
# Verify rule_matches has data
assert len(rule_matches) > 0
# Verify pattern_type field exists
assert all(hasattr(m, 'pattern_type') for m in rule_matches)
```

### Issue: Evidence Shows Sensitive Data

**Cause:** Sanitization disabled
**Fix:** Enable sanitization
```python
builder = TimelineBuilder(enable_sanitization=True)
```

### Issue: Too Many Timeline Events

**Cause:** Grouping disabled
**Fix:** Enable grouping
```python
builder = TimelineBuilder(enable_grouping=True)
```

### Issue: AI Indicators Not Appearing

**Cause:** AI indicators have different structure
**Fix:** Verify AIIndicator structure
```python
assert isinstance(ai_indicator, AIIndicator)
assert hasattr(ai_indicator, 'name')
assert hasattr(ai_indicator, 'reasoning')
```

---

## Best Practices

1. **Always Sanitize**
   - Enable sanitization in production
   - Even for internal use, it's a good practice

2. **Enable Grouping**
   - For user-facing displays
   - Reduces cognitive load
   - Cleaner UI presentation

3. **Monitor Timeline**
   - Log timeline generation time
   - Track number of events
   - Monitor sanitization effectiveness

4. **Test with Real Data**
   - Use actual fraud examples
   - Verify explanations make sense
   - Check for unintended groupings

5. **Handle Edge Cases**
   - Empty timelines
   - Single weak indicators
   - Mixed confidence levels

6. **Update Explanations**
   - Gather user feedback
   - Refine language based on comprehension
   - A/B test different explanations

---

## Related Files

- [timeline_builder.py](./timeline_builder.py) - Main module
- [test_timeline_builder.py](../tests/test_timeline_builder.py) - Unit tests
- [TIMELINE_BUILDER_DESIGN.md](./TIMELINE_BUILDER_DESIGN.md) - Design documentation
- [API_RESPONSE_SCHEMA.md](./API_RESPONSE_SCHEMA.md) - API integration

---

**Version:** 1.0.0
**Last Updated:** January 6, 2026
**Status:** Ready for Integration
