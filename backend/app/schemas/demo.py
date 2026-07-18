"""Schemas for demo auth/session switching support.

This file is called by demo routes and the frontend session switcher.
It calls Pydantic to expose stable seed identities in a typed way.
A junior engineer often hardcodes session identities only in the frontend and forgets to keep them in sync with seed data.
"""

from pydantic import BaseModel


class DemoSessionOption(BaseModel):
    label: str
    user_id: str
    tenant_id: str
    description: str
