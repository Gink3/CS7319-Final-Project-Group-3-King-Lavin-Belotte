from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class Role(Enum):
    WAREHOUSE_MANAGER = "warehouse_manager"
    WAREHOUSE_EMPLOYEE = "warehouse_employee"
    RETAILER = "retailer"
    VENDOR = "vendor"
    FINANCE = "finance"
    ADMIN = "admin"


@dataclass(slots=True)
class UserAccount:
    user_id: str
    name: str
    email: str
    role: Role
    permissions: List[str] = field(default_factory=list)
    is_active: bool = True

