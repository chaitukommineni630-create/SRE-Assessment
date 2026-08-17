from .lifecycle import register_lifecycle_hooks
from .assessment_routes import register_assessment_routes
from .admin_routes import register_admin_routes

__all__ = ["register_lifecycle_hooks", "register_assessment_routes", "register_admin_routes"]
