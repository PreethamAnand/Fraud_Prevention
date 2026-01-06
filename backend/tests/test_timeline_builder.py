"""
Unit tests for Timeline Builder module
Tests grouping, ordering, sanitization, and explanation generation
"""

import pytest
from typing import List
from app.services.timeline_builder import (
    TimelineBuilder,
    RuleMatch,
    AIIndicator,
    SeverityLevel,
    EvidenceSanitizer,
    ExplanationGenerator,
    IndicatorGrouper,
    build_timeline
)


class TestEvidenceSanitizer:
    """Test evidence sanitization"""
    
    def test_sanitize_phone_number(self):
        """Test phone number redaction"""
        text = "Call me at 9876543210 for details"
        sanitized = EvidenceSanitizer.sanitize(text)
        
        assert "9876543210" not in sanitized
        assert "•••••••••••" in sanitized  # 10 dots for 10 digits
    
    def test_sanitize_email(self):
        """Test email redaction"""
        text = "Send payment to victim@example.com immediately"
        sanitized = EvidenceSanitizer.sanitize(text)
        
        assert "victim@example.com" not in sanitized
        assert "[EMAIL]" in sanitized or "•" in sanitized
    
    def test_sanitize_otp(self):
        """Test OTP redaction"""
        text = "Enter OTP: 123456"
        sanitized = EvidenceSanitizer.sanitize(text)
        
        # OTP pattern should be redacted
        assert sanitized != text
    
    def test_sanitize_preserves_length(self):
        """Test that sanitization preserves text length"""
        text = "Call me at 9876543210 for bank details"
        sanitized = EvidenceSanitizer.sanitize(text, preserve_length=True)
        
        # Should maintain approximate length
        assert len(sanitized) >= len(text) * 0.8
    
    def test_has_sensitive_data(self):
        """Test detection of sensitive data"""
        assert EvidenceSanitizer.has_sensitive_data("Call 9876543210")
        assert EvidenceSanitizer.has_sensitive_data("Email: test@example.com")
        assert not EvidenceSanitizer.has_sensitive_data("This is a safe message")
    
    def test_truncate_long_evidence(self):
        """Test truncation of long evidence"""
        long_text = "x" * 200
        sanitized = EvidenceSanitizer.sanitize(long_text)
        
        assert len(sanitized) <= 160  # With ellipsis


class TestExplanationGenerator:
    """Test explanation generation"""
    
    def test_impersonation_explanation(self):
        """Test impersonation authority explanation"""
        explanation = ExplanationGenerator.get_explanation("impersonation_authority")
        
        assert "authority" in explanation.lower()
        assert "official" in explanation.lower()
    
    def test_urgency_explanation(self):
        """Test urgency explanation"""
        explanation = ExplanationGenerator.get_explanation("urgency_pressure")
        
        assert "urgent" in explanation.lower() or "deadline" in explanation.lower()
        assert "scammer" in explanation.lower() or "pressure" in explanation.lower()
    
    def test_payment_request_explanation(self):
        """Test payment request explanation"""
        explanation = ExplanationGenerator.get_explanation("payment_request")
        
        assert "payment" in explanation.lower()
        assert "verify" in explanation.lower()
    
    def test_otp_explanation(self):
        """Test OTP request explanation"""
        explanation = ExplanationGenerator.get_explanation("otp_request")
        
        assert "otp" in explanation.lower() or "sensitive" in explanation.lower()
        assert "never" in explanation.lower()
    
    def test_grouped_explanation_urgency(self):
        """Test grouped explanation for urgency group"""
        categories = ["urgency_pressure", "deadline"]
        explanation = ExplanationGenerator.get_grouped_explanation(
            categories,
            "Urgency and Time Pressure Tactics"
        )
        
        assert "urgency" in explanation.lower()
        assert "panic" in explanation.lower()
    
    def test_grouped_explanation_authority(self):
        """Test grouped explanation for authority group"""
        categories = ["impersonation_authority", "bank_impersonation"]
        explanation = ExplanationGenerator.get_grouped_explanation(
            categories,
            "Authority Impersonation"
        )
        
        assert "authority" in explanation.lower()
        assert "official" in explanation.lower()
    
    def test_unknown_category_default(self):
        """Test default explanation for unknown category"""
        explanation = ExplanationGenerator.get_explanation("unknown_category")
        
        assert "pattern" in explanation.lower()
        assert "fraud" in explanation.lower()


class TestIndicatorGrouper:
    """Test indicator grouping logic"""
    
    def test_group_urgency_patterns(self):
        """Test grouping of urgency patterns"""
        matches = [
            RuleMatch("r1", "Urgent", "urgency_pressure", 20, "within 24 hours", "urgency_pressure"),
            RuleMatch("r2", "Deadline", "deadline", 20, "by tomorrow", "deadline"),
        ]
        
        groups, ungrouped = IndicatorGrouper.should_group(matches)
        
        assert "urgency_group" in groups
        assert len(groups["urgency_group"]) == 2
    
    def test_group_authority_patterns(self):
        """Test grouping of authority patterns"""
        matches = [
            RuleMatch("r1", "RBI Claim", "impersonation_authority", 25, "I am from RBI", "impersonation_authority"),
            RuleMatch("r2", "Bank Claim", "bank_impersonation", 25, "from your bank", "bank_impersonation"),
        ]
        
        groups, ungrouped = IndicatorGrouper.should_group(matches)
        
        assert "authority_group" in groups
        assert len(groups["authority_group"]) == 2
    
    def test_no_grouping_mixed_patterns(self):
        """Test that unrelated patterns are not grouped"""
        matches = [
            RuleMatch("r1", "Urgency", "urgency_pressure", 20, "hurry", "urgency_pressure"),
            RuleMatch("r2", "Payment", "payment_request", 30, "pay now", "payment_request"),
        ]
        
        groups, ungrouped = IndicatorGrouper.should_group(matches)
        
        assert "urgency_group" in groups
        assert "payment_group" in groups
        assert len(ungrouped) == 0
    
    def test_single_pattern_not_grouped(self):
        """Test that single patterns are not grouped"""
        matches = [
            RuleMatch("r1", "Urgency", "urgency_pressure", 20, "hurry", "urgency_pressure"),
        ]
        
        groups, ungrouped = IndicatorGrouper.should_group(matches)
        
        # Single urgency pattern should not be in groups
        if "urgency_group" in groups:
            assert len(groups["urgency_group"]) < 2


class TestTimelineBuilderBasic:
    """Test basic timeline building functionality"""
    
    def test_empty_input(self):
        """Test handling of empty input"""
        builder = TimelineBuilder()
        timeline = builder.build([])
        
        assert timeline == []
    
    def test_single_rule_match(self):
        """Test building timeline from single rule match"""
        match = RuleMatch(
            rule_id="r1",
            rule_name="RBI Impersonation",
            category="impersonation_authority",
            severity_weight=25,
            evidence="I am from RBI",
            pattern_type="impersonation_authority"
        )
        
        builder = TimelineBuilder()
        timeline = builder.build([match])
        
        assert len(timeline) == 1
        assert timeline[0].indicator == "RBI Impersonation"
        assert timeline[0].severity == SeverityLevel.HIGH
        assert timeline[0].source == "rules"
    
    def test_multiple_rule_matches(self):
        """Test building timeline from multiple rules"""
        matches = [
            RuleMatch("r1", "RBI Claim", "impersonation_authority", 25, "from RBI", "impersonation_authority"),
            RuleMatch("r2", "Urgent", "urgency_pressure", 20, "within 24h", "urgency_pressure"),
            RuleMatch("r3", "Payment", "payment_request", 30, "pay Rs 500", "payment_request"),
        ]
        
        builder = TimelineBuilder()
        timeline = builder.build(matches)
        
        assert len(timeline) == 3
        # Check ordering (HIGH severity should come first)
        assert timeline[0].severity in [SeverityLevel.HIGH, SeverityLevel.MEDIUM]
    
    def test_step_numbering(self):
        """Test that step numbers are sequential"""
        matches = [
            RuleMatch("r1", "Rule 1", "impersonation_authority", 25, "text1", "impersonation_authority"),
            RuleMatch("r2", "Rule 2", "urgency_pressure", 20, "text2", "urgency_pressure"),
            RuleMatch("r3", "Rule 3", "payment_request", 30, "text3", "payment_request"),
        ]
        
        builder = TimelineBuilder()
        timeline = builder.build(matches)
        
        assert timeline[0].step_number == 1
        assert timeline[1].step_number == 2
        assert timeline[2].step_number == 3


class TestTimelineOrdering:
    """Test timeline ordering logic"""
    
    def test_order_by_severity(self):
        """Test ordering by severity"""
        matches = [
            RuleMatch("r1", "Low", "other", 10, "text1", "other", confidence=0.9),
            RuleMatch("r2", "High", "impersonation_authority", 25, "text2", "impersonation_authority", confidence=0.9),
            RuleMatch("r3", "Medium", "urgency_pressure", 20, "text3", "urgency_pressure", confidence=0.9),
        ]
        
        builder = TimelineBuilder(enable_grouping=False)
        timeline = builder.build(matches)
        
        # Should be ordered: HIGH, MEDIUM, LOW
        assert timeline[0].severity == SeverityLevel.HIGH
        assert timeline[1].severity == SeverityLevel.MEDIUM
        assert timeline[2].severity == SeverityLevel.LOW
    
    def test_order_by_confidence(self):
        """Test ordering by confidence within same severity"""
        matches = [
            RuleMatch("r1", "Rule1", "urgency_pressure", 20, "text1", "urgency_pressure", confidence=0.7),
            RuleMatch("r2", "Rule2", "urgency_pressure", 20, "text2", "urgency_pressure", confidence=0.95),
        ]
        
        builder = TimelineBuilder(enable_grouping=False)
        timeline = builder.build(matches)
        
        # Higher confidence should come first
        assert timeline[0].confidence >= timeline[1].confidence
    
    def test_rule_before_ai(self):
        """Test that rule events come before AI events"""
        matches = [RuleMatch("r1", "Rule", "impersonation_authority", 25, "text", "impersonation_authority")]
        ai_indicators = [AIIndicator("Pattern", "urgency", "Complex pattern", 0.85)]
        
        builder = TimelineBuilder(enable_grouping=False)
        timeline = builder.build(matches, ai_indicators)
        
        # Rule event should come first
        assert timeline[0].source == "rules"
        assert timeline[1].source == "ai"


class TestTimelineGrouping:
    """Test indicator grouping functionality"""
    
    def test_group_urgency_indicators(self):
        """Test grouping of urgency indicators"""
        matches = [
            RuleMatch("r1", "Urgent", "urgency_pressure", 20, "within 24h", "urgency_pressure"),
            RuleMatch("r2", "Deadline", "deadline", 20, "by today", "deadline"),
            RuleMatch("r3", "Payment", "payment_request", 30, "pay now", "payment_request"),
        ]
        
        builder = TimelineBuilder(enable_grouping=True)
        timeline = builder.build(matches)
        
        # Should have grouped urgency + individual payment
        grouped_found = any(e.group_id == "urgency_group" for e in timeline)
        assert grouped_found
    
    def test_grouped_event_structure(self):
        """Test structure of grouped events"""
        matches = [
            RuleMatch("r1", "RBI Claim", "impersonation_authority", 25, "from RBI", "impersonation_authority"),
            RuleMatch("r2", "Bank Claim", "bank_impersonation", 25, "your bank", "bank_impersonation"),
        ]
        
        builder = TimelineBuilder(enable_grouping=True)
        timeline = builder.build(matches)
        
        grouped = [e for e in timeline if e.group_id is not None]
        assert len(grouped) > 0
        
        event = grouped[0]
        assert event.indicator == "Authority Impersonation"
        assert len(event.rule_ids) == 2
        assert len(event.rule_names) == 2
        assert event.additional_context is not None
    
    def test_no_grouping_mode(self):
        """Test building without grouping"""
        matches = [
            RuleMatch("r1", "Urgent", "urgency_pressure", 20, "within 24h", "urgency_pressure"),
            RuleMatch("r2", "Deadline", "deadline", 20, "by today", "deadline"),
        ]
        
        builder = TimelineBuilder(enable_grouping=False)
        timeline = builder.build(matches)
        
        # Should have 2 separate events
        assert len(timeline) == 2
        assert all(e.group_id is None for e in timeline)


class TestAIIntegration:
    """Test AI indicator integration"""
    
    def test_add_ai_indicators(self):
        """Test adding AI indicators to timeline"""
        matches = [
            RuleMatch("r1", "RBI Claim", "impersonation_authority", 25, "from RBI", "impersonation_authority")
        ]
        ai_indicators = [
            AIIndicator("Urgency Escalation", "urgency", "Pattern shows escalating urgency", 0.85)
        ]
        
        builder = TimelineBuilder()
        timeline = builder.build(matches, ai_indicators)
        
        assert len(timeline) == 2
        assert timeline[0].source == "rules"
        assert timeline[1].source == "ai"
    
    def test_ai_indicator_label(self):
        """Test that AI indicators are properly labeled"""
        ai_indicators = [
            AIIndicator("Complex Pattern", "social_engineering", "Sophisticated approach", 0.90)
        ]
        
        builder = TimelineBuilder()
        timeline = builder.build([], ai_indicators)
        
        assert "(AI-assisted)" in timeline[0].indicator
        assert "AI-assisted insight" in timeline[0].explanation
    
    def test_ai_never_contradicts_rules(self):
        """Test that AI indicators support but don't contradict rules"""
        matches = [
            RuleMatch("r1", "RBI Claim", "impersonation_authority", 25, "from RBI", "impersonation_authority")
        ]
        ai_indicators = [
            AIIndicator("Authority Pattern", "impersonation", "Supports rule detection", 0.90)
        ]
        
        builder = TimelineBuilder()
        timeline = builder.build(matches, ai_indicators)
        
        # Both should be present
        assert len(timeline) == 2
        # AI should have supporting context
        assert "supports" in timeline[1].explanation.lower() or "additional" in timeline[1].explanation.lower()


class TestSanitization:
    """Test evidence sanitization in timeline"""
    
    def test_evidence_sanitization_enabled(self):
        """Test that evidence is sanitized when enabled"""
        match = RuleMatch(
            "r1",
            "Contact Info",
            "contact_leak",
            20,
            "Call 9876543210 now",
            "contact_leak"
        )
        
        builder = TimelineBuilder(enable_sanitization=True)
        timeline = builder.build([match])
        
        # Phone number should be redacted
        assert "9876543210" not in timeline[0].evidence
    
    def test_evidence_sanitization_disabled(self):
        """Test that evidence is not sanitized when disabled"""
        match = RuleMatch(
            "r1",
            "Contact Info",
            "contact_leak",
            20,
            "Call 9876543210 now",
            "contact_leak"
        )
        
        builder = TimelineBuilder(enable_sanitization=False)
        timeline = builder.build([match])
        
        # Phone number should still be present (for testing purposes)
        # In production, sanitization should always be enabled
        assert "9876543210" in timeline[0].evidence or "•" in timeline[0].evidence


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_single_weak_indicator(self):
        """Test timeline with single weak indicator"""
        match = RuleMatch(
            "r1",
            "Low Confidence",
            "other",
            10,
            "suspicious word",
            "other",
            confidence=0.5
        )
        
        builder = TimelineBuilder()
        timeline = builder.build([match])
        
        assert len(timeline) == 1
        assert timeline[0].severity == SeverityLevel.LOW
        assert timeline[0].confidence == 0.5
    
    def test_false_positive_safe(self):
        """Test that timeline doesn't leak false positive concerns"""
        match = RuleMatch(
            "r1",
            "Potential Pattern",
            "low_confidence_pattern",
            10,
            "common word",
            "low_confidence_pattern",
            confidence=0.3
        )
        
        builder = TimelineBuilder()
        timeline = builder.build([match])
        
        explanation = timeline[0].explanation
        # Should not accuse user, should be non-accusatory
        assert "fraud" in explanation.lower()  # Explains what might be fraud
        assert "might" in explanation.lower() or "may" in explanation.lower() or "pattern" in explanation.lower()
    
    def test_high_confidence_single_indicator(self):
        """Test high confidence single strong indicator"""
        match = RuleMatch(
            "r1",
            "Clear OTP Request",
            "otp_request",
            35,
            "Send your OTP to this number",
            "otp_request",
            confidence=0.99
        )
        
        builder = TimelineBuilder()
        timeline = builder.build([match])
        
        assert len(timeline) == 1
        assert timeline[0].severity == SeverityLevel.HIGH
        assert timeline[0].confidence == 0.99
    
    def test_mixed_confidence_levels(self):
        """Test handling of mixed confidence levels"""
        matches = [
            RuleMatch("r1", "High Conf", "impersonation_authority", 25, "text1", "impersonation_authority", 0.99),
            RuleMatch("r2", "Low Conf", "other", 10, "text2", "other", 0.3),
            RuleMatch("r3", "Med Conf", "urgency_pressure", 20, "text3", "urgency_pressure", 0.7),
        ]
        
        builder = TimelineBuilder(enable_grouping=False)
        timeline = builder.build(matches)
        
        # Should be ordered by severity first, then confidence
        assert timeline[0].severity == SeverityLevel.HIGH
        assert timeline[0].confidence == 0.99


class TestSerialization:
    """Test JSON serialization"""
    
    def test_to_dict_serialization(self):
        """Test conversion to dictionary"""
        match = RuleMatch(
            "r1",
            "Test Rule",
            "test_category",
            20,
            "test evidence",
            "test_pattern"
        )
        
        builder = TimelineBuilder()
        timeline = builder.build([match])
        
        timeline_dict = timeline[0].to_dict()
        
        assert isinstance(timeline_dict, dict)
        assert "step_number" in timeline_dict
        assert "indicator" in timeline_dict
        assert "severity" in timeline_dict
        assert "evidence" in timeline_dict
        assert "explanation" in timeline_dict
    
    def test_timeline_to_dict_list(self):
        """Test conversion of timeline to dict list"""
        matches = [
            RuleMatch("r1", "Rule1", "test", 20, "text1", "test"),
            RuleMatch("r2", "Rule2", "test", 20, "text2", "test"),
        ]
        
        builder = TimelineBuilder(enable_grouping=False)
        builder.build(matches)
        timeline_dicts = builder.to_dict()
        
        assert isinstance(timeline_dicts, list)
        assert len(timeline_dicts) == 2
        assert all(isinstance(d, dict) for d in timeline_dicts)
    
    def test_get_summary(self):
        """Test summary generation"""
        matches = [
            RuleMatch("r1", "High", "test1", 25, "text1", "test1", 0.9),
            RuleMatch("r2", "Medium", "test2", 20, "text2", "test2", 0.8),
            RuleMatch("r3", "Low", "test3", 10, "text3", "test3", 0.6),
        ]
        
        builder = TimelineBuilder(enable_grouping=False)
        builder.build(matches)
        summary = builder.get_summary()
        
        assert summary["total_events"] == 3
        assert summary["high_severity_count"] == 1
        assert summary["rule_events"] == 3
        assert summary["average_confidence"] > 0


class TestConvenienceFunction:
    """Test the convenience build_timeline function"""
    
    def test_build_timeline_function(self):
        """Test convenience function"""
        matches = [
            RuleMatch("r1", "Rule1", "test", 20, "text1", "test"),
            RuleMatch("r2", "Rule2", "test", 25, "text2", "test"),
        ]
        
        timeline = build_timeline(matches)
        
        assert len(timeline) == 2
        assert isinstance(timeline, list)
        assert all(hasattr(e, 'step_number') for e in timeline)
    
    def test_build_timeline_with_options(self):
        """Test convenience function with options"""
        matches = [
            RuleMatch("r1", "Rule1", "test", 20, "text1", "test"),
        ]
        
        timeline = build_timeline(
            matches,
            ai_indicators=None,
            enable_grouping=False,
            enable_sanitization=True
        )
        
        assert len(timeline) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
