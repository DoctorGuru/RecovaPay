# apps/recovery/intelligence/template_selector.py

from apps.analytics.selectors_performance import (
    get_template_success_rate,
)


class TemplateSelector:

    @classmethod
    def _context_bonus(
        cls,
        template,
        context,
    ):

        score = 0.0

        if (
            context.failure_reason
            == "insufficient_funds"
        ):

            if "insufficient" in template:
                score += 0.30

        if context.has_click:

            if "urgent" in template:
                score += 0.25

        if context.is_high_value:

            if "high_value" in template:
                score += 0.20

        return score

    @classmethod
    def select(
        cls,
        context,
        candidates,
    ):

        metrics = get_template_success_rate(
            context.merchant_id
        )

        best_template = None
        best_score = -999

        for template in candidates:

            metric = metrics.get(
                template,
                {
                    "rate": 0.05,
                    "successes": 0,
                    "total": 0,
                    "revenue": 0,
                },
            )

            historical = metric["rate"]

            contextual = cls._context_bonus(
                template,
                context,
            )

            score = (
                historical * 0.7
            ) + contextual

            if score > best_score:

                best_score = score
                best_template = template

        return best_template