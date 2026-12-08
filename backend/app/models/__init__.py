# Import every model so Base.metadata (and Alembic) know all tables.
from app.models.user import User, UserRole  # noqa: F401
from app.models.event import SecurityEvent  # noqa: F401
from app.models.alert import Alert, alert_events  # noqa: F401
from app.models.incident import Incident, IncidentNote  # noqa: F401
from app.models.watchlist import WatchlistEntry  # noqa: F401
from app.models.audit import AuditLog  # noqa: F401
from app.models.notification import NotificationSettings  # noqa: F401
