"""Main AI Orchestration Kernel: routing, synthesis, critic-refiner, cache, and fallback."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator

from kernel.cache import TTLResponseCache
from kernel.orchestrator.synthesizer import ResponseSynthesizer
from kernel.providers import BaseProvider, ProviderError, ProviderResult
from kernel.registry import (
    CircuitBreaker,
    LatencyTracker,
    ModelRegistry,
    create_default_registry,
)
from kernel.router import SmartRouter
from kernel.types import CandidateDraft, KernelRequest, KernelResponse


class AIKernel:
    """Core orchestration engine uniting routing, synthesis, critic-refiner, cache, and fallback."""

    def __init__(
        self,
        providers: dict[str, BaseProvider],
        registry: ModelRegistry | None = None,
        circuit_breaker: CircuitBreaker | None = None,
        router: SmartRouter | None = None,
        synthesizer: ResponseSynthesizer | None = None,
        cache: TTLResponseCache | None = None,
        latency_tracker: LatencyTracker | None = None,
    ) -> None:
        self.providers = providers
        self.registry = registry or create_default_registry()
        self.circuit_breaker = circuit_breaker or CircuitBreaker()
        self.latency_tracker = latency_tracker or LatencyTracker()
        self.router = router or SmartRouter(
            registry=self.registry,
            circuit_breaker=self.circuit_breaker,
            latency_tracker=self.latency_tracker,
        )
        self.synthesizer = synthesizer or ResponseSynthesizer()
        self.cache = cache

    async def _call_model(self, model_id: str, request: KernelRequest) -> ProviderResult:
        """Invoke a single model by model_id and update circuit breaker state."""
        profile = self.registry.get(model_id)
        if profile is None:
            raise ValueError(f"Unknown model_id: {model_id}")

        provider = self.providers.get(profile.provider)
        if provider is None:
            raise ValueError(f"No provider registered for '{profile.provider}'")

        try:
            result = await provider.generate(request, model=profile.model_name)
        except ProviderError as exc:
            if exc.retryable:
                self.circuit_breaker.record_failure(profile.provider)
            raise

        self.circuit_breaker.record_success(profile.provider)
        self.latency_tracker.record(profile.model_id, result.usage.latency_ms)
        if result.usage.estimated_cost_usd == 0.0 and result.usage.total_tokens > 0:
            result.usage.estimated_cost_usd = profile.estimate_cost(
                result.usage.input_tokens,
                result.usage.output_tokens,
            )
        return result

    async def _execute_with_fallback(
        self,
        request: KernelRequest,
        ranked_model_ids: list[str],
    ) -> tuple[ProviderResult, bool]:
        last_error: Exception | None = None
        for idx, model_id in enumerate(ranked_model_ids):
            try:
                result = await self._call_model(model_id, request)
                return result, idx > 0
            except ProviderError as exc:
                last_error = exc
                continue

        if last_error is not None:
            raise last_error
        raise RuntimeError("No candidate models available.")

    async def _execute_critic_refiner(
        self,
        request: KernelRequest,
        ranked_model_ids: list[str],
        critic_id: str,
    ) -> tuple[ProviderResult, list[ProviderResult], bool]:
        """Run Producer -> Critic-Refiner pipeline with full fallback on failures."""
        draft, producer_fallback = await self._execute_with_fallback(request, ranked_model_ids)
        all_calls = [draft]

        # Pick a critic from a different provider than the producer that succeeded
        # Cap at 2 distinct critic attempts so a slow/failing provider never stalls the user
        critic_candidates = [critic_id] + [m for m in ranked_model_ids if m != critic_id]
        attempts = 0
        for candidate_id in critic_candidates:
            if attempts >= 2:
                break
            critic_profile = self.registry.get(candidate_id)
            if (
                critic_profile is None
                or critic_profile.provider == draft.provider
                or critic_profile.provider not in self.providers
            ):
                continue
            attempts += 1
            try:
                refined = await self.synthesizer.critique_and_refine(
                    request,
                    draft,
                    critic_provider=self.providers[critic_profile.provider],
                    critic_model=critic_profile.model_name,
                )
                self.circuit_breaker.record_success(critic_profile.provider)
                self.latency_tracker.record(critic_profile.model_id, refined.usage.latency_ms)
                if refined.usage.estimated_cost_usd == 0.0 and refined.usage.total_tokens > 0:
                    refined.usage.estimated_cost_usd = critic_profile.estimate_cost(
                        refined.usage.input_tokens,
                        refined.usage.output_tokens,
                    )
                all_calls.append(refined)
                used_fallback = producer_fallback or (candidate_id != critic_id)
                return refined, all_calls, used_fallback
            except ProviderError as exc:
                if exc.retryable:
                    self.circuit_breaker.record_failure(critic_profile.provider)
                continue

        return draft, all_calls, True

    async def execute(self, request: KernelRequest) -> KernelResponse:
        cache_key: str | None = None
        if self.cache is not None and request.temperature <= 0.7:
            cache_key = self.cache.make_key(request)
            cached = self.cache.get(cache_key)
            if cached is not None:
                cached.request_id = request.request_id
                cached.usage.latency_ms = 0.0
                cached.usage.estimated_cost_usd = 0.0
                if "[cache hit]" not in cached.decision.reason:
                    cached.decision.reason = f"{cached.decision.reason} [cache hit]"
                return cached

        start = time.perf_counter()
        decision = self.router.route(request, available_providers=set(self.providers.keys()))

        if decision.execution_mode == "synthesize" and len(decision.selected_models) > 1:
            raw_results = await asyncio.gather(
                *(self._call_model(mid, request) for mid in decision.selected_models),
                return_exceptions=True,
            )
            successes = [r for r in raw_results if isinstance(r, ProviderResult)]

            if not successes:
                remaining = [m for m in decision.scores if m not in decision.selected_models]
                if not remaining:
                    raise RuntimeError("All synthesis models failed.")
                fallback_res, _ = await self._execute_with_fallback(request, remaining)
                successes = [fallback_res]
                decision.fallback_used = True
                decision.selected_models = [f"{fallback_res.provider}/{fallback_res.model}"]
            all_calls = list(successes)

            if len(successes) > 1:
                judge_provider = self.providers[successes[0].provider]
                final_result = await self.synthesizer.synthesize(
                    request,
                    successes,
                    judge_provider=judge_provider,
                    judge_model=successes[0].model,
                )
                all_calls.append(final_result)
            else:
                final_result = successes[0]
                decision.fallback_used = True

            elapsed_ms = (time.perf_counter() - start) * 1000.0
            usage = self.synthesizer.aggregate_usage(all_calls, total_latency_ms=elapsed_ms)
            contributing = [f"{r.provider}/{r.model}" for r in successes]
            synth_candidates = [
                CandidateDraft(
                    model=f"{r.provider}/{r.model}",
                    role_label="candidate",
                    content=r.content,
                    latency_ms=r.usage.latency_ms,
                )
                for r in successes
            ]
            response = KernelResponse(
                request_id=request.request_id,
                content=final_result.content,
                decision=decision,
                usage=usage,
                contributing_models=contributing,
                candidates=synth_candidates if len(synth_candidates) > 1 else [],
            )
        elif decision.execution_mode == "critic" and len(decision.selected_models) >= 2:
            ranked_ids = list(decision.scores.keys())
            final_result, all_calls, critic_failed = await self._execute_critic_refiner(
                request,
                ranked_model_ids=ranked_ids,
                critic_id=decision.selected_models[1],
            )
            if critic_failed:
                decision.fallback_used = True
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            usage = self.synthesizer.aggregate_usage(all_calls, total_latency_ms=elapsed_ms)
            contributing = [f"{r.provider}/{r.model}" for r in all_calls]
            critic_candidates: list[CandidateDraft] = []
            if len(all_calls) >= 2:
                critic_candidates.append(
                    CandidateDraft(
                        model=f"{all_calls[0].provider}/{all_calls[0].model}",
                        role_label="producer_draft",
                        content=all_calls[0].content,
                        latency_ms=all_calls[0].usage.latency_ms,
                    )
                )
                critic_candidates.append(
                    CandidateDraft(
                        model=f"{all_calls[1].provider}/{all_calls[1].model}",
                        role_label="critic_refined",
                        content=all_calls[1].content,
                        latency_ms=all_calls[1].usage.latency_ms,
                    )
                )
            response = KernelResponse(
                request_id=request.request_id,
                content=final_result.content,
                decision=decision,
                usage=usage,
                contributing_models=contributing,
                candidates=critic_candidates,
            )
        else:
            ranked_ids = list(decision.scores.keys())
            result, fallback_used = await self._execute_with_fallback(request, ranked_ids)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if fallback_used:
                decision.fallback_used = True
                decision.selected_models = [f"{result.provider}/{result.model}"]
            usage = self.synthesizer.aggregate_usage([result], total_latency_ms=elapsed_ms)
            response = KernelResponse(
                request_id=request.request_id,
                content=result.content,
                decision=decision,
                usage=usage,
                contributing_models=[f"{result.provider}/{result.model}"],
            )

        if self.cache is not None and cache_key is not None:
            self.cache.set(cache_key, response)

        return response

    async def execute_stream(
        self,
        request: KernelRequest,
    ) -> AsyncIterator[str | KernelResponse]:
        """Stream real provider tokens when in single mode, yielding KernelResponse last."""
        cache_key: str | None = None
        if self.cache is not None and request.temperature <= 0.7:
            cache_key = self.cache.make_key(request)
            cached = self.cache.get(cache_key)
            if cached is not None:
                cached.request_id = request.request_id
                cached.usage.latency_ms = 0.0
                cached.usage.estimated_cost_usd = 0.0
                if "[cache hit]" not in cached.decision.reason:
                    cached.decision.reason = f"{cached.decision.reason} [cache hit]"
                if cached.content:
                    yield cached.content
                yield cached
                return

        start = time.perf_counter()
        decision = self.router.route(request, available_providers=set(self.providers.keys()))

        if decision.execution_mode != "single":
            response = await self.execute(request)
            if response.content:
                yield response.content
            yield response
            return

        ranked_ids = list(decision.scores.keys())
        last_error: Exception | None = None
        final_provider_result: ProviderResult | None = None
        fallback_used = False

        for idx, model_id in enumerate(ranked_ids):
            profile = self.registry.get(model_id)
            if profile is None or profile.provider not in self.providers:
                continue
            provider = self.providers[profile.provider]
            emitted_any = False
            try:
                async for item in provider.generate_stream(request, model=profile.model_name):
                    if isinstance(item, str):
                        emitted_any = True
                        yield item
                    else:
                        final_provider_result = item
                if final_provider_result is not None:
                    self.circuit_breaker.record_success(profile.provider)
                    self.latency_tracker.record(
                        profile.model_id, final_provider_result.usage.latency_ms
                    )
                    if (
                        final_provider_result.usage.estimated_cost_usd == 0.0
                        and final_provider_result.usage.total_tokens > 0
                    ):
                        final_provider_result.usage.estimated_cost_usd = profile.estimate_cost(
                            final_provider_result.usage.input_tokens,
                            final_provider_result.usage.output_tokens,
                        )
                    fallback_used = idx > 0
                    break
            except ProviderError as exc:
                if exc.retryable:
                    self.circuit_breaker.record_failure(profile.provider)
                last_error = exc
                if emitted_any:
                    raise
                continue

        if final_provider_result is None:
            if last_error is not None:
                raise last_error
            raise RuntimeError("No candidate models available.")

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        if fallback_used:
            decision.fallback_used = True
            decision.selected_models = [
                f"{final_provider_result.provider}/{final_provider_result.model}"
            ]
        usage = self.synthesizer.aggregate_usage(
            [final_provider_result], total_latency_ms=elapsed_ms
        )
        response = KernelResponse(
            request_id=request.request_id,
            content=final_provider_result.content,
            decision=decision,
            usage=usage,
            contributing_models=[f"{final_provider_result.provider}/{final_provider_result.model}"],
        )
        if self.cache is not None and cache_key is not None:
            self.cache.set(cache_key, response)
        yield response
