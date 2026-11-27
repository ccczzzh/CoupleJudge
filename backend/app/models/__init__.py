"""Import models when initializing metadata, including invitation records."""
from .base import Base
from .user import User
from .couple import Couple
from .decision import Decision
from .compromise_record import CompromiseRecord
from .notification import Notification
from .couple_invite import CoupleInvite

__all__ = ["Base", "User", "Couple", "Decision", "CompromiseRecord", "Notification", "CoupleInvite"]
from .outcome_review import OutcomeReview
__all__.append("OutcomeReview")

from .outcome_revision import OutcomeRevision
from .outcome_review_archive import OutcomeReviewArchive
__all__ += ["OutcomeRevision", "OutcomeReviewArchive"]

from .decision_constraints import DecisionConstraint
__all__.append("DecisionConstraint")

from .auth_session import AuthSession
__all__.append("AuthSession")

# G01 data models are additive; migration and endpoints are not yet enabled.
from .current_couple_membership import CurrentCoupleMembership
from .couple_unlink_request import CoupleUnlinkRequest
from .couple_lifecycle_event import CoupleLifecycleEvent
from .couple_operation_idempotency import CoupleOperationIdempotency
__all__ += [
    "CurrentCoupleMembership", "CoupleUnlinkRequest",
    "CoupleLifecycleEvent", "CoupleOperationIdempotency",
]
