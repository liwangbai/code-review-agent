"""内置审查技能。"""

from code_review_agent.skills.builtin.bug_detection import BugDetectionSkill
from code_review_agent.skills.builtin.performance_review import PerformanceReviewSkill
from code_review_agent.skills.builtin.refactor_suggest import RefactorSuggestSkill
from code_review_agent.skills.builtin.security_review import SecurityReviewSkill
from code_review_agent.skills.builtin.style_review import StyleReviewSkill

__all__ = [
    "BugDetectionSkill",
    "PerformanceReviewSkill",
    "RefactorSuggestSkill",
    "SecurityReviewSkill",
    "StyleReviewSkill",
]
