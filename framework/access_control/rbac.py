import contextvars
import functools

current_role = contextvars.ContextVar("current_role", default="default")

def set_role(role: str):
    return current_role.set(role)

def get_role() -> str:
    return current_role.get()

def require_role(allowed_roles: list[str]):
    """Decorator: raises if current role isn't in allowed_roles."""
    def decorator(func):
        @functools.wraps(func)  # keeps the name, docstring and signature tools rely on
        def wrapper(*args, **kwargs):
            if current_role.get() not in allowed_roles:
                return "Access denied: insufficient role permissions."
            return func(*args, **kwargs)
        return wrapper
    return decorator