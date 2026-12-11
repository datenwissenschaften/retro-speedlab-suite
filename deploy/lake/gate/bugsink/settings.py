from bugsink_conf import *  # noqa: F403
from bugsink_conf import MIDDLEWARE

# Bugsink 2.7 replaced Django's AuthenticationMiddleware with its own subclass; the gate goes right after either.
SIGNED_IN = next(i for i, name in enumerate(MIDDLEWARE) if name.endswith(".AuthenticationMiddleware")) + 1

MIDDLEWARE = [*MIDDLEWARE[:SIGNED_IN], "gate.middleware.GateUserMiddleware", *MIDDLEWARE[SIGNED_IN:]]
AUTHENTICATION_BACKENDS = ["gate.middleware.GateUserBackend", "django.contrib.auth.backends.ModelBackend"]
SESSION_COOKIE_SAMESITE = "None"
CSRF_COOKIE_SAMESITE = "None"
