from django.template import Context, Template


def render_template(template_str: str, context: dict) -> str:
    return Template(template_str).render(Context(context))