"""
Audit logging service — writes every chat interaction to PostgreSQL.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


async def log_interaction(
    db: AsyncSession,
    query: str,
    answer: str,
    served_from: str,
    latency_ms: int,
) -> None:
    """
    Persist a single chat interaction to the audit_logs table.
    This is called synchronously before returning the response so that
    every interaction is guaranteed to be recorded.
    """
    entry = AuditLog(
        query=query,
        answer=answer,
        served_from=served_from,
        latency_ms=latency_ms,
    )
    db.add(entry)
    await db.commit()
