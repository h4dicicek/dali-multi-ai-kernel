"""Multi-criteria model scoring and routing engine."""

from __future__ import annotations

from kernel.registry import CircuitBreaker, LatencyTracker, ModelProfile, ModelRegistry
from kernel.router.analyzer import TaskAnalyzer
from kernel.types import KernelRequest, RoutingDecision, RoutingStrategy, TaskCategory

# Strategy weights: (capability_weight, speed_weight, cost_efficiency_weight)
STRATEGY_WEIGHTS: dict[RoutingStrategy, tuple[float, float, float]] = {
    RoutingStrategy.AUTO: (0.55, 0.20, 0.25),
    RoutingStrategy.QUALITY: (0.92, 0.04, 0.04),
    RoutingStrategy.FAST: (0.25, 0.65, 0.10),
    RoutingStrategy.ECONOMY: (0.30, 0.15, 0.55),
    RoutingStrategy.SYNTHESIZE: (0.85, 0.08, 0.07),
    RoutingStrategy.CRITIC: (0.88, 0.06, 0.06),
}


class SmartRouter:
    """Scores registered models and picks the optimal model(s) for each request."""

    def __init__(
        self,
        registry: ModelRegistry,
        circuit_breaker: CircuitBreaker | None = None,
        analyzer: TaskAnalyzer | None = None,
        latency_tracker: LatencyTracker | None = None,
    ) -> None:
        self.registry = registry
        self.circuit_breaker = circuit_breaker
        self.analyzer = analyzer or TaskAnalyzer()
        self.latency_tracker = latency_tracker

    def score_model(
        self, profile: ModelProfile, category: TaskCategory, strategy: RoutingStrategy
    ) -> float:
        if strategy == RoutingStrategy.AUTO and category in (
            TaskCategory.CODING,
            TaskCategory.MATH,
            TaskCategory.REASONING,
            TaskCategory.ANALYSIS,
        ):
            w_cap, w_speed, w_cost = (0.82, 0.10, 0.08)
        else:
            w_cap, w_speed, w_cost = STRATEGY_WEIGHTS[strategy]
        effective_speed = (
            self.latency_tracker.effective_speed_score(profile.model_id, profile.speed_score)
            if self.latency_tracker is not None
            else profile.speed_score
        )
        score = (
            (profile.capability_for(category) * w_cap)
            + (effective_speed * w_speed)
            + (profile.cost_efficiency * w_cost)
        )
        return round(score, 4)

    def route(
        self,
        request: KernelRequest,
        *,
        available_providers: set[str] | None = None,
        synthesis_count: int = 2,
    ) -> RoutingDecision:
        analysis = self.analyzer.analyze(request)
        candidates = self.registry.list_models()

        if available_providers is not None:
            candidates = [m for m in candidates if m.provider in available_providers]
        if self.circuit_breaker is not None:
            candidates = [m for m in candidates if self.circuit_breaker.is_available(m.provider)]
        if not candidates:
            raise RuntimeError("No available models to route request.")

        # Prefer multimodal-capable models when the request contains images or PDFs
        has_image = any(att.kind == "image" for msg in request.messages for att in msg.attachments)
        has_pdf = any(
            att.mime_type.lower() == "application/pdf"
            for msg in request.messages
            for att in msg.attachments
        )
        if has_image:
            vision_candidates = [m for m in candidates if m.supports_vision]
            if vision_candidates:
                candidates = vision_candidates
        if has_pdf:
            pdf_candidates = [m for m in candidates if m.supports_pdf]
            if pdf_candidates:
                candidates = pdf_candidates

        scored_pairs = [
            (m, self.score_model(m, analysis.category, request.strategy)) for m in candidates
        ]
        ranked = sorted(scored_pairs, key=lambda item: item[1], reverse=True)
        scores = {profile.model_id: score for profile, score in ranked}
        distinct_providers = {profile.provider for profile, _ in ranked}

        if request.preferred_model and request.preferred_model.strip():
            target = request.preferred_model.strip().lower()
            pinned = next(
                (
                    profile
                    for profile, _ in ranked
                    if profile.model_id.lower() == target or profile.model_name.lower() == target
                ),
                None,
            )
            if pinned is not None:
                ordered_scores = {
                    pinned.model_id: scores[pinned.model_id],
                    **{k: v for k, v in scores.items() if k != pinned.model_id},
                }
                return RoutingDecision(
                    task_category=analysis.category,
                    strategy=request.strategy,
                    execution_mode="single",
                    selected_models=[pinned.model_id],
                    reason=(
                        f"Explicit model '{pinned.model_id}' selected "
                        f"(task='{analysis.category.value}', automatic fallback enabled)."
                    ),
                    scores=ordered_scores,
                )

        # Determine execution mode: explicit strategy OR automatic complexity-based gear shifting
        if request.strategy == RoutingStrategy.SYNTHESIZE:
            execution_mode = "synthesize"
        elif request.strategy == RoutingStrategy.CRITIC:
            execution_mode = "critic"
        elif request.strategy == RoutingStrategy.AUTO and len(distinct_providers) >= 2:
            if analysis.category in (TaskCategory.CODING, TaskCategory.MATH) and (
                analysis.complexity >= 0.28 or len(analysis.signals) >= 2
            ):
                execution_mode = "critic"
            elif (
                analysis.category in (TaskCategory.REASONING, TaskCategory.ANALYSIS)
                and (analysis.complexity >= 0.25 or len(analysis.signals) >= 2)
            ) or analysis.complexity >= 0.55:
                execution_mode = "synthesize"
            else:
                execution_mode = "single"
        else:
            execution_mode = "single"

        if execution_mode in ("synthesize", "critic"):
            selected_models: list[str] = []
            seen_providers: set[str] = set()
            for profile, _ in ranked:
                if profile.provider not in seen_providers:
                    selected_models.append(profile.model_id)
                    seen_providers.add(profile.provider)
                    if len(selected_models) >= synthesis_count:
                        break
        else:
            selected_models = [ranked[0][0].model_id]

        reason = (
            f"Task classified as '{analysis.category.value}' "
            f"(complexity={analysis.complexity}); mode='{execution_mode}', "
            f"selected {', '.join(selected_models)} via '{request.strategy.value}' strategy."
        )
        return RoutingDecision(
            task_category=analysis.category,
            strategy=request.strategy,
            execution_mode=execution_mode,
            selected_models=selected_models,
            reason=reason,
            scores=scores,
        )
