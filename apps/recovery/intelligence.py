from apps.analytics.selectors_performance import (
    get_channel_success_rate,
    get_template_success_rate,
)


def choose_best_channel(merchant_id, fallback="whatsapp"):
    rates = get_channel_success_rate(merchant_id)

    if not rates:
        return fallback

    return max(rates, key=rates.get)


def choose_best_template(merchant_id, candidates):
    rates = get_template_success_rate(merchant_id)

    scored = []

    for template in candidates:
        score = rates.get(template, 0)
        scored.append((template, score))

    scored.sort(key=lambda x: x[1], reverse=True)

    return scored[0][0] if scored else candidates[0]