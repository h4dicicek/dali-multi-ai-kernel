"""Multi-model response synthesizer and telemetry aggregator.

Combines outputs produced in parallel by multiple AI providers into a single
refined answer and aggregates token usage and estimated costs across all
sub-calls (supporting future SaaS metering).
"""

from __future__ import annotations

from kernel.providers import BaseProvider, ProviderResult
from kernel.types import KernelRequest, Message, Role, UsageMetrics

_SYNTHESIS_SYSTEM_PROMPT = (
    "You are an expert AI response synthesizer. You will receive a user's original "
    "prompt along with candidate answers from multiple independent AI models. "
    "Resolve any contradictions, combine the strongest insights from each answer, "
    "and produce a single clear, accurate, and well-structured final response."
)


class ResponseSynthesizer:
    """Merges multiple provider results into one unified response."""

    def build_synthesis_request(
        self,
        original_request: KernelRequest,
        results: list[ProviderResult],
    ) -> KernelRequest:
        """Build a structured synthesis prompt containing all candidate responses."""
        sections = [
            f"Original user request:\n{original_request.last_user_message}\n",
            "Candidate responses from different AI models:",
        ]
        for idx, res in enumerate(results, start=1):
            sections.append(
                f"\n--- Candidate {idx} ({res.provider}/{res.model}) ---\n{res.content}"
            )
        sections.append("\nSynthesize the best possible final answer:")

        return KernelRequest(
            messages=[
                Message(role=Role.SYSTEM, content=_SYNTHESIS_SYSTEM_PROMPT),
                Message(role=Role.USER, content="\n".join(sections)),
            ],
            request_id=original_request.request_id,
            tenant_id=original_request.tenant_id,
            user_id=original_request.user_id,
            temperature=0.3,
            max_tokens=original_request.max_tokens,
        )

    async def synthesize(
        self,
        original_request: KernelRequest,
        results: list[ProviderResult],
        judge_provider: BaseProvider,
        judge_model: str,
    ) -> ProviderResult:
        """Synthesize multiple candidate results via a judge model.

        If only one result is provided, returns it directly without an extra call.
        """
        if not results:
            raise ValueError("Cannot synthesize an empty list of results.")
        if len(results) == 1:
            return results[0]

        synth_request = self.build_synthesis_request(original_request, results)
        return await judge_provider.generate(synth_request, model=judge_model)

    @staticmethod
    def aggregate_usage(
        results: list[ProviderResult],
        *,
        total_latency_ms: float,
    ) -> UsageMetrics:
        """Sum token counts and estimated costs across all provider calls."""
        return UsageMetrics(
            input_tokens=sum(r.usage.input_tokens for r in results),
            output_tokens=sum(r.usage.output_tokens for r in results),
            estimated_cost_usd=round(sum(r.usage.estimated_cost_usd for r in results), 6),
            latency_ms=round(total_latency_ms, 2),
        )
