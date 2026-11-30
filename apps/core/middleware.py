import threading

_thread_locals = threading.local()


def set_current_request_meta(user=None, ip=None, user_agent=None):
    _thread_locals.user = user
    _thread_locals.ip = ip
    _thread_locals.user_agent = user_agent


def get_current_user():
    return getattr(_thread_locals, "user", None)


def get_current_ip():
    return getattr(_thread_locals, "ip", None)


def get_current_user_agent():
    return getattr(_thread_locals, "user_agent", "")


def clear_current_request_meta():
    for attr in ("user", "ip", "user_agent"):
        if hasattr(_thread_locals, attr):
            delattr(_thread_locals, attr)


class AuditContextMiddleware:
    """Stores authenticated user, IP, and user-agent for service-layer audit logging."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user if getattr(request, "user", None) and request.user.is_authenticated else None
        xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:500]
        set_current_request_meta(user=user, ip=ip, user_agent=ua)
        try:
            return self.get_response(request)
        finally:
            clear_current_request_meta()
