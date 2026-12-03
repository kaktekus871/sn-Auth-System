from typing import Annotated, AsyncIterator

from fastapi import Depends
from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.config import settings

pool = AsyncConnectionPool(
    settings.database_url,
    open=False,
    kwargs={"row_factory": dict_row},
)


async def get_conn() -> AsyncIterator[AsyncConnection]:
    """One connection and one transaction per request.

    Commits on success, rolls back if the endpoint raises.
    """
    async with pool.connection() as conn:
        yield conn


Conn = Annotated[AsyncConnection, Depends(get_conn)]
