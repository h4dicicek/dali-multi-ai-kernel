"""Main AI Orchestration Kernel: routing, parallel synthesis, and fallback."""

from __future__ import annotations

import asyncio
import time

from kernel.orchestrator.synthesizer import ResponseSynthesizer
from kernel.providers import BaseProvider, ProviderError, ProviderResult
from kernel.registry import CircuitBreaker, ModelRegistry, create_default_registry
from kernel.router import SmartRouter
from kernel.types import KernelRequest, KernelResponse, RoutingStrategy


class AIKernel:
    """Core orchestration engine uniting routing, synthesis, and fault tolerance."""

    def __init__(
        self,
        providers: dict[str, BaseProvider],
        registry: ModelRegistry | None = None,
        circuit_breaker: CircuitBreaker | None = None,
        router: SmartRouter | None = None,
        synthesizer: ResponseSynthesizer | None = None,
    ) -> None:
        self.providers = providers
        self.registry = registry or create_default_registry()
        self.circuit_breaker = circuit_breaker or CircuitBreaker()
        self.router = router or SmartRouter(
            registry=self.registry,
            circuit_breaker=self.circuit_breaker,
        )
        self.synthesizer = synthesizer or ResponseSynthesizer()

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
        except ProviderError:
            self.circuit_breaker.record_failure(profile.provider)
            raise

        self.circuit_breaker.record_success(profile.provider)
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
                return (
                    result,
                    idx > 0,
                )  # Return the result and whether a fallback was used (idx > 0 means fallback)
            except ProviderError as exc:
                last_error = exc
                continue

        if last_error is not None:
            raise last_error
        else:
            raise RuntimeError("No candidate models available.")

            raise NotImplementedError

    async def execute(self, request: KernelRequest) -> KernelResponse:

        start = time.perf_counter()
        decision = self.router.route(request, available_providers=set(self.providers.keys()))

        if request.strategy == RoutingStrategy.SYNTHESIZE and len(decision.selected_models) > 1:
            raw_results = await asyncio.gather(
                *(self._call_model(mid, request) for mid in decision.selected_models),
                return_exceptions=True,
            )
            successes = [r for r in raw_results if isinstance(r, ProviderResult)]

            if not successes:
                raise RuntimeError("All synthesis models failed.")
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

            return KernelResponse(
                request_id=request.request_id,
                content=final_result.content,
                decision=decision,
                usage=usage,
                contributing_models=contributing,
            )

        ranked_ids = list(decision.scores.keys())
        result, fallback_used = await self._execute_with_fallback(request, ranked_ids)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        if fallback_used:
            decision.fallback_used = True
            decision.selected_models = [f"{result.provider}/{result.model}"]
        usage = self.synthesizer.aggregate_usage([result], total_latency_ms=elapsed_ms)
        return KernelResponse(
            request_id=request.request_id,
            content=result.content,
            decision=decision,
            usage=usage,
            contributing_models=[f"{result.provider}/{result.model}"],
        )
