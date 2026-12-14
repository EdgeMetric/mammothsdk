"""The short-lived records this server keeps: upload tickets, the client each connection named,
and what each connection has done so far.

Each is one Redis key that expires by itself, so no worker keeps anything in
memory and any worker can serve any request. A record that holds a credential
holds it sealed (`seal`), so a reader of Redis learns nothing.
"""

import inspect
import json
import typing
from collections.abc import AsyncIterator, Awaitable

import redis.asyncio as aioredis
from cryptography.fernet import Fernet

from .config import ENCRYPTION_KEY, REDIS_URL, STORE_PREFIX

type Record = dict[str, typing.Any]

_redis: aioredis.Redis | None = None


def connect() -> aioredis.Redis:
    """The Redis client, made on first use and kept for the process."""
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis


def use(client: aioredis.Redis | None) -> None:
    """Keep records in `client` instead — a test's own store, say."""
    global _redis
    _redis = client


def cipher() -> Fernet:
    """The cipher credentials are sealed with.

    Raises:
        RuntimeError: If the deployment set no key. Credentials are never
            stored in the clear, so there is nothing to fall back to.
    """
    if not ENCRYPTION_KEY:
        raise RuntimeError("MCP_ENCRYPTION_KEY is not set")
    return Fernet(ENCRYPTION_KEY.encode())


def redis_key(kind: str, key: str) -> str:
    """Namespace one record, per deployment and per kind."""
    return f"{STORE_PREFIX}:{kind}:{key}"


def seal(credentials: Record) -> str:
    """Encrypt the caller's credentials for storage."""
    return cipher().encrypt(json.dumps(credentials).encode()).decode()


def unseal(sealed: str) -> Record:
    """Read back what `seal` stored."""
    return typing.cast(Record, json.loads(cipher().decrypt(sealed.encode())))


async def remember(kind: str, key: str, record: Record, seconds: int) -> None:
    """Store one record until it expires."""
    await connect().set(redis_key(kind, key), json.dumps(record), ex=seconds)


async def recall(kind: str, key: str) -> Record | None:
    """Read one record back, or None once it is gone."""
    stored = await connect().get(redis_key(kind, key))
    return typing.cast(Record, json.loads(stored)) if stored else None


async def take_record(kind: str, key: str) -> Record | None:
    """Read one record back and drop it. Of two workers taking it at once, only one gets it."""
    stored = await connect().getdel(redis_key(kind, key))
    return typing.cast(Record, json.loads(stored)) if stored else None


async def forget(kind: str, key: str) -> None:
    """Drop one record."""
    await connect().delete(redis_key(kind, key))


async def _done[T](result: Awaitable[T] | T) -> T:
    """The asyncio client's hash commands are typed as either; they always return awaitables."""
    return await result if inspect.isawaitable(result) else result


async def tally(
    kind: str,
    key: str,
    *,
    add: dict[str, int],
    latest: dict[str, str],
    first: dict[str, str],
    seconds: int,
) -> None:
    """Add to one record's counts, set its latest values and its first ones, and keep it `seconds`.

    Each part is one Redis command on one field, so two workers counting the same
    record at once both count.
    """
    redis = connect()
    name = redis_key(kind, key)
    for field_name, amount in add.items():
        if amount:
            await _done(redis.hincrby(name, field_name, amount))
    if latest:
        await _done(redis.hset(name, mapping=latest))
    for field_name, value in first.items():
        await _done(redis.hsetnx(name, field_name, value))
    await redis.expire(name, seconds)


async def first_time(kind: str, key: str, field_name: str) -> bool:
    """Mark one field of a record, and say whether this was the first mark."""
    return bool(await _done(connect().hsetnx(redis_key(kind, key), field_name, "1")))


async def field(kind: str, key: str, field_name: str) -> str | None:
    """One field of a record, or None."""
    return typing.cast(str | None, await _done(connect().hget(redis_key(kind, key), field_name)))


async def take(kind: str, key: str) -> dict[str, str] | None:
    """Read one record and drop it. Of two workers taking it at once, only one gets it."""
    redis = connect()
    name = redis_key(kind, key)
    held = typing.cast(dict[str, str], await _done(redis.hgetall(name)))
    if not held:
        return None
    return held if await redis.delete(name) else None


async def keys(kind: str) -> AsyncIterator[str]:
    """The key of every record of one kind."""
    prefix = redis_key(kind, "")
    async for name in connect().scan_iter(match=f"{prefix}*"):
        yield name[len(prefix) :]
