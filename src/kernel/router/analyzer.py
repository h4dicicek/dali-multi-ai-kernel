"""Fast, deterministic task classifier and complexity estimator.

Inspects the user prompt for structural and lexical signals (code blocks,
mathematical notation, reasoning/architecture cues, short factual queries)
with zero network latency. Designed to be extensible with an optional
LLM-based classifier in future iterations.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from kernel.types import KernelRequest, TaskCategory

_CATEGORY_KEYWORDS: dict[TaskCategory, tuple[str, ...]] = {
    TaskCategory.CODING: (
        "```",
        "def ",
        "class ",
        "import ",
        "function",
        "python",
        "javascript",
        "typescript",
        "sql",
        "api",
        "bug",
        "debug",
        "refactor",
        "algorithm",
        "regex",
        "docker",
        "fastapi",
        "kod",
        "hata ayıkla",
        "asenkron",
        "veritabanı",
        "optimize",
        "örnek kod",
    ),
    TaskCategory.MATH: (
        "integral",
        "derivative",
        "equation",
        "matrix",
        "probability",
        "theorem",
        "proof",
        "calculate",
        "solve for",
        "denklem",
        "türev",
        "olasılık",
        "hesapla",
        "formül",
        "yasası",
        "little",
    ),
    TaskCategory.REASONING: (
        "why",
        "trade-off",
        "tradeoff",
        "architecture",
        "design",
        "strategy",
        "step by step",
        "pros and cons",
        "compare",
        "evaluate",
        "mimari",
        "karşılaştır",
        "avantaj",
        "mikroservis",
        "monolit",
        "artı ve eksi",
        "neden",
    ),
    TaskCategory.ANALYSIS: (
        "analyze",
        "analysis",
        "summarize",
        "summary",
        "extract",
        "report",
        "audit",
        "review",
        "analiz",
        "özetle",
        "rapor",
    ),
    TaskCategory.CREATIVE: (
        "write a story",
        "poem",
        "creative",
        "brainstorm",
        "slogan",
        "blog post",
        "marketing",
        "hikaye",
        "şiir",
        "yaratıcı",
    ),
}

_MATH_EXPR_RE = re.compile(r"\d+\s*[\+\-\*/\^=]\s*\d+")


class TaskAnalysis(BaseModel):
    """Structured output of the task analyzer."""

    category: TaskCategory
    complexity: float = Field(ge=0.0, le=1.0)
    signals: list[str] = Field(default_factory=list)


class TaskAnalyzer:
    """Classifies incoming kernel requests into task categories and complexity."""

    def analyze(self, request: KernelRequest) -> TaskAnalysis:
        """Analyze the latest user message and return category + complexity."""
        prompt = request.last_user_message.strip()
        lowered = prompt.lower()
        words = lowered.split()
        word_count = len(words)

        scores: dict[TaskCategory, int] = {cat: 0 for cat in _CATEGORY_KEYWORDS}
        matched_signals: list[str] = []

        for category, keywords in _CATEGORY_KEYWORDS.items():
            for kw in keywords:
                if kw.strip().isalnum():
                    matched = re.search(rf"\b{re.escape(kw.strip())}\b", lowered) is not None
                else:
                    matched = kw in lowered
                if matched:
                    scores[category] += 1
                    matched_signals.append(f"{category.value}:{kw.strip()}")

        if _MATH_EXPR_RE.search(prompt):
            scores[TaskCategory.MATH] += 2
            matched_signals.append("math:expression")

        best_category = max(scores, key=lambda c: scores[c])
        if scores[best_category] == 0:
            if word_count <= 12:
                best_category = TaskCategory.FAST_QA
                matched_signals.append("fast_qa:short_prompt")
            else:
                best_category = TaskCategory.GENERAL
                matched_signals.append("general:default")

        # Estimate complexity (0.0 - 1.0) based on length, multi-turn depth, and signals
        length_factor = min(word_count / 120.0, 0.5)
        signal_factor = min(len(matched_signals) * 0.1, 0.3)
        turn_factor = min((len(request.messages) - 1) * 0.05, 0.2)
        complexity = round(min(1.0, length_factor + signal_factor + turn_factor), 2)

        return TaskAnalysis(
            category=best_category,
            complexity=complexity,
            signals=matched_signals[:6],
        )
