from __future__ import annotations

from supabase import Client, create_client

from shared.config import settings

_client: Client | None = None


def get_supabase() -> Client:
    global _client
    if _client is None:
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise RuntimeError("Supabase not configured")
        _client = create_client(settings.supabase_url, settings.supabase_service_role_key)
    return _client
