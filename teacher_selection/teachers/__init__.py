"""All teachers, archived and selected, by id."""

from .archived import ARCHIVED
from .base import Teacher
from .selected import SELECTED

TEACHERS = {t.id: t for t in (*ARCHIVED, *SELECTED)}

__all__ = ["ARCHIVED", "SELECTED", "TEACHERS", "Teacher"]