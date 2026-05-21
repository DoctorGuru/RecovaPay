from django.template import Template, Context

from apps.messaging.template_engine.loader import load_template


def render_message(*, category, channel, reason, context):
    template_str, template_name = load_template(
        category=category,
        channel=channel,
        reason=reason,
    )

    rendered = Template(template_str).render(Context(context))

    return rendered, template_name