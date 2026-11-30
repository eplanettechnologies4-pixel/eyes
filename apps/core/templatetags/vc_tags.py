from django import template

register = template.Library()


@register.filter
def has_perm(user, module_action: str) -> bool:
    """Usage: {% if request.user|has_perm:'patients:view' %}"""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    if ":" in module_action:
        module, action = module_action.split(":", 1)
    else:
        module, action = module_action, "view"
    return user.has_module_perm(module, action)


@register.filter
def pkr(value) -> str:
    try:
        num = float(value or 0)
        return f"PKR {num:,.2f}"
    except (TypeError, ValueError):
        return "PKR 0.00"


@register.simple_tag(takes_context=True)
def nav_active(context, *url_names) -> str:
    request = context.get("request")
    if not request or not getattr(request, "resolver_match", None):
        return ""
    current = request.resolver_match.url_name
    view_name = request.resolver_match.view_name
    if current in url_names or view_name in url_names:
        return "is-active"
    return ""


@register.simple_tag(takes_context=True)
def group_open(context, *prefixes) -> str:
    request = context.get("request")
    if not request:
        return ""
    path = request.path or ""
    for prefix in prefixes:
        if path.startswith(prefix):
            return "is-open"
    return ""
