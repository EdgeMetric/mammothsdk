"""Apps API client: web apps a builder pushes to a project and publishes to viewers.

An app is a folder of files (``index.html`` is the entry) and a manifest that says which
views, workflows and uploads it uses. Every push makes a new numbered version; one version
is published at a time. The routes are the builder routes of the Apps API (``/apps``,
``/app-templates``); an app's viewers use the published link, not this client.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import json
import mimetypes
import os
import re
import time
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.api._args import given, path_id, positive_id
from mammoth.exceptions import (
    MammothJobFailedError,
    MammothJobTimeoutError,
    MammothValidationError,
)

if TYPE_CHECKING:
    from mammoth.client import MammothClient

_list = list  # Alias: AppsAPI.list shadows the builtin in later annotations.

#: The file every app must have: what a viewer's frame loads first.
ENTRY_FILE = "index.html"
#: The file in an app folder that holds the manifest; it is read, never uploaded as an app file.
MANIFEST_FILE = "mammoth-app.json"
#: The most an app's files may weigh together, as the server counts it (decoded bytes).
MAX_APP_BYTES = 10 * 1024 * 1024
ENCODING_TEXT = "utf-8"
ENCODING_BINARY = "base64"
_ENCODINGS = (ENCODING_TEXT, ENCODING_BINARY)
_DEFAULT_CONTENT_TYPE = "application/octet-stream"
_NAME_MAX = 120
_WEB_ROOT = re.compile(r"/api(/v\d+)?$")

ERR_NAME = "`name` must be 1 to 120 characters."
ERR_TEXT = "`{0}` must be a non-empty string."
ERR_NOT_A_DIR = "`directory` must be an existing folder, got {0!r}."
ERR_NO_ENTRY = "The app folder must contain an `index.html` at its top level, got {0!r}."
ERR_FILES_EMPTY = "`files` must be a non-empty list of {path, content, encoding, content_type}."
ERR_FILE_FIELD = "Each file needs a string `{0}`, got {1!r}."
ERR_FILE_ENCODING = "A file's `encoding` must be one of {0}, got {1!r}."
ERR_FILE_PATH = (
    "A file `path` must be a relative path of 1 to 512 characters without `..`, got {0!r}."
)
ERR_FILE_BASE64 = "File {0!r} is not valid base64."
ERR_TOO_BIG = "The app's files weigh {0} bytes; at most {1} are allowed."
ERR_NO_ENTRY_FILE = "`files` must include `index.html`."
ERR_MANIFEST = "`manifest` must be an object."
ERR_MANIFEST_EMPTY = (
    "The manifest declares nothing, which the server refuses. Say in mammoth-app.json (the "
    "`manifest`) what the app uses: its `version` (1 or 2) and at least one of reads, writes, "
    "sources, workflows, pipelines, uploads, llm or ai."
)
ERR_LINK_OUTSIDE = "{0!r} links outside the app folder; copy the file into the folder instead."
ERR_PULL_PATH = (
    "Refusing to write {0!r}: a part of it starts with '.' or contains ':'. Nothing was written."
)
ERR_MANIFEST_FILE = "`mammoth-app.json` is not a JSON object: {0}"
ERR_NO_VERSION = "App {0} has no version {1}."
ERR_RULES = "`rules` must be a list of row rules (objects)."
ERR_MAPPING = (
    "`mapping` must be an object of source label to a view id, or to "
    '{"view_id": id, "columns": {column label: column name}}.'
)
ERR_NO_TEMPLATE = "No template {0} is on the shelf, so its labels are unknown."
ERR_BUILD_ID = "The server did not return a build id: {0!r}."
#: A build's ``status`` once it is over: its version is stored, or it failed.
BUILD_DONE = frozenset({"passed", "failed_check", "unchecked", "failed"})


def check_app_path(path: object) -> str:
    """Check that an app file path is relative, tidy and at most 512 characters.

    Args:
        path: The path as the app names it, ``/``-separated.

    Returns:
        The path.

    Raises:
        MammothValidationError: If it is empty, absolute, too long or has a ``.``/``..`` part.
    """
    if (
        not isinstance(path, str)
        or not 1 <= len(path) <= 512
        or path.startswith("/")
        or "\\" in path
        or any(part in ("", ".", "..") for part in path.split("/"))
    ):
        raise MammothValidationError(ERR_FILE_PATH.format(path))
    return path


def encode_app_file(path: str, data: bytes) -> dict[str, str]:
    """Describe one file for a push: text as utf-8, anything else as base64.

    Args:
        path: The file's ``/``-separated path inside the app.
        data: The file's bytes.

    Returns:
        ``{"path", "content", "encoding", "content_type"}``.
    """
    content_type = mimetypes.guess_type(path)[0] or _DEFAULT_CONTENT_TYPE
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = None
    if text is not None and "\x00" not in text:
        return {
            "path": check_app_path(path),
            "content": text,
            "encoding": ENCODING_TEXT,
            "content_type": content_type,
        }
    return {
        "path": check_app_path(path),
        "content": base64.b64encode(data).decode("ascii"),
        "encoding": ENCODING_BINARY,
        "content_type": content_type,
    }


def decode_app_file(file: Mapping[str, Any]) -> bytes:
    """The bytes a pushed or read file describes.

    Args:
        file: A file as :func:`encode_app_file` makes it (``content`` and ``encoding``).

    Returns:
        The file's bytes.

    Raises:
        MammothValidationError: If the encoding is unknown or base64 content is not base64.
    """
    encoding = file.get("encoding")
    content = file.get("content")
    if encoding not in _ENCODINGS:
        raise MammothValidationError(ERR_FILE_ENCODING.format(_ENCODINGS, encoding))
    if not isinstance(content, str):
        raise MammothValidationError(ERR_FILE_FIELD.format("content", content))
    if encoding == ENCODING_TEXT:
        return content.encode("utf-8")
    try:
        return base64.b64decode(content, validate=True)
    except binascii.Error as exc:
        raise MammothValidationError(ERR_FILE_BASE64.format(file.get("path"))) from exc


def _with_defaults(file: object) -> dict[str, Any]:
    """A pushed file with ``encoding`` (utf-8) and ``content_type`` (from its path) filled in."""
    if not isinstance(file, dict):
        raise MammothValidationError(ERR_FILES_EMPTY)
    path = check_app_path(file.get("path"))
    return {
        **file,
        "path": path,
        "encoding": file.get("encoding", ENCODING_TEXT),
        "content_type": file.get("content_type")
        or mimetypes.guess_type(path)[0]
        or _DEFAULT_CONTENT_TYPE,
    }


def check_app_files(files: object) -> _list[dict[str, Any]]:
    """Check the files of a push before anything is sent, and fill in what they leave out.

    Args:
        files: The files, each ``{path, content}`` and optionally ``encoding`` (default
            ``"utf-8"``) and ``content_type`` (default: guessed from the path).

    Returns:
        The files, each with ``path``, ``content``, ``encoding`` and ``content_type``.

    Raises:
        MammothValidationError: If a file is malformed, ``index.html`` is missing, or the
            files weigh more than :data:`MAX_APP_BYTES`.
    """
    if not isinstance(files, list) or not files:
        raise MammothValidationError(ERR_FILES_EMPTY)
    completed = [_with_defaults(file) for file in files]
    total = sum(len(decode_app_file(file)) for file in completed)
    if ENTRY_FILE not in {file["path"] for file in completed}:
        raise MammothValidationError(ERR_NO_ENTRY_FILE)
    if total > MAX_APP_BYTES:
        raise MammothValidationError(ERR_TOO_BIG.format(total, MAX_APP_BYTES))
    return completed


def read_app_dir(directory: str | Path) -> tuple[_list[dict[str, str]], dict[str, Any]]:
    """Read an app folder: its files and its manifest.

    Every file under the folder is an app file, except hidden files and folders (names that
    start with ``.``) and ``mammoth-app.json``, which holds the manifest.

    Args:
        directory: The app folder; it must contain ``index.html`` at its top level.

    Returns:
        ``(files, manifest)``: the files as :func:`encode_app_file` describes them, in path
        order, and the manifest (empty when the folder has no ``mammoth-app.json``).

    Raises:
        MammothValidationError: If the folder is missing, has no ``index.html``, or its
            ``mammoth-app.json`` is not a JSON object.
    """
    root = Path(directory)
    if not root.is_dir():
        raise MammothValidationError(ERR_NOT_A_DIR.format(str(directory)))
    if not (root / ENTRY_FILE).is_file():
        raise MammothValidationError(ERR_NO_ENTRY.format(str(directory)))
    _refuse_links_outside(root)
    files = [
        encode_app_file(relative.as_posix(), path.read_bytes())
        for path, relative in sorted(
            (path, PurePosixPath(path.relative_to(root).as_posix()))
            for path in root.rglob("*")
            if path.is_file()
        )
        if not any(part.startswith(".") for part in relative.parts)
        and relative.as_posix() != MANIFEST_FILE
    ]
    return files, _read_manifest_file(root / MANIFEST_FILE)


def _refuse_links_outside(root: Path) -> None:
    """Refuse a folder whose files or folders link to somewhere outside it."""
    home = Path(os.path.realpath(root))
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if not Path(os.path.realpath(path)).is_relative_to(home):
            raise MammothValidationError(ERR_LINK_OUTSIDE.format(relative.as_posix()))


def _read_manifest_file(path: Path) -> dict[str, Any]:
    """The manifest an app folder holds, or an empty one when it has none."""
    if not path.is_file():
        return {}
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise MammothValidationError(ERR_MANIFEST_FILE.format(exc)) from exc
    if not isinstance(manifest, dict):
        raise MammothValidationError(ERR_MANIFEST_FILE.format("not an object"))
    return manifest


def write_app_files(
    directory: str | Path, files: Iterable[tuple[str, bytes]], manifest: Mapping[str, Any]
) -> _list[str]:
    """Write an app's files and manifest into a folder, as :func:`read_app_dir` reads them.

    Args:
        directory: The folder to write into; made when missing.
        files: ``(path, bytes)`` pairs, ``/``-separated paths inside the app.
        manifest: The app's manifest, written to ``mammoth-app.json``.

    Returns:
        The paths written, files first.

    Raises:
        MammothValidationError: If a path is not a tidy relative path, or has a part that
            starts with ``.`` or contains ``:``; nothing is written then.
    """
    root = Path(directory)
    written: _list[str] = []
    files = _list(files)
    for path, _ in files:
        if any(part.startswith(".") or ":" in part for part in check_app_path(path).split("/")):
            raise MammothValidationError(ERR_PULL_PATH.format(path))
    for path, data in files:
        target = root.joinpath(*path.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        written.append(path)
    (root / MANIFEST_FILE).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return [*written, MANIFEST_FILE]


def app_link(base_url: str, url: str) -> str:
    """The address a viewer opens an app at, from the API base url and the app's ``url``.

    Args:
        base_url: The API base url, e.g. ``https://app.mammoth.io/api/v2``.
        url: The app's ``url`` token.

    Returns:
        The web app address (the web app routes by hash).
    """
    return f"{_WEB_ROOT.sub('', base_url.rstrip('/'))}/#/app/{quote(url, safe='')}"


def _text(name: str, value: object) -> str:
    """Check that a value is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise MammothValidationError(ERR_TEXT.format(name))
    return value


def _app_name(name: object) -> str:
    """Check an app name: 1 to 120 characters."""
    if not isinstance(name, str) or not 1 <= len(name) <= _NAME_MAX:
        raise MammothValidationError(ERR_NAME)
    return name


class AppsAPI:
    """Client for apps: create, push versions, publish, share, build and template them.

    Access via ``client.apps``::

        app = await client.apps.create("Sales board", project_id=7)
        version = await client.apps.push_dir(app["id"], "./sales-board")
        await client.apps.publish(app["id"], version["number"])
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    def _proj(self, project_id: int | None = None) -> int:
        if project_id is not None:
            return positive_id("project_id", project_id)
        proj = getattr(self._client, "project_id", None)
        if proj is not None:
            return int(proj)
        raise ValueError("project_id must be set on the client using client.set_project_id()")

    # ------------------------------------------------------------------
    # Apps
    # ------------------------------------------------------------------

    async def list(
        self, project_id: int | None = None, before_id: int | None = None, limit: int | None = None
    ) -> dict[str, Any]:
        """List a project's apps, newest first.

        Args:
            project_id: The project; defaults to the client's project.
            before_id: Send a page's ``next_before_id`` to get the next page.
            limit: Page size, 1 to 100 (the server's default is 50).

        Returns:
            ``{"apps": [...], "next_before_id": int | None}``; each app has ``id``,
            ``project_id``, ``name``, ``url``, ``owner_id``, ``created_at``, ``updated_at``.
        """
        params = {"project_id": self._proj(project_id), **given(before_id=before_id, limit=limit)}
        return await self._client._request_json("GET", "/apps", params=params)

    async def create(self, name: str, project_id: int | None = None) -> dict[str, Any]:
        """Create an empty app in a project.

        Args:
            name: Name, 1 to 120 characters.
            project_id: The project; defaults to the client's project.

        Returns:
            The new app, as ``get`` returns it.
        """
        body = {"project_id": self._proj(project_id), "name": _app_name(name)}
        return await self._client._request_json("POST", "/apps", json=body)

    async def get(self, app_id: int) -> dict[str, Any]:
        """Get one app.

        Args:
            app_id: ID of the app.

        Returns:
            The app: ``id``, ``project_id``, ``name``, ``url``, ``owner_id`` and its dates.
        """
        return await self._client._request_json("GET", f"/apps/{positive_id('app_id', app_id)}")

    async def rename(self, app_id: int, name: str) -> dict[str, Any]:
        """Rename an app.

        Args:
            app_id: ID of the app.
            name: New name, 1 to 120 characters.

        Returns:
            The app, as ``get`` returns it.
        """
        return await self._client._request_json(
            "PATCH", f"/apps/{positive_id('app_id', app_id)}", json={"name": _app_name(name)}
        )

    async def delete(self, app_id: int) -> dict[str, Any]:
        """Delete an app to the trash.

        Args:
            app_id: ID of the app.

        Returns:
            ``{"app_id": ..., "deleted": True}``.
        """
        await self._client._request_json("DELETE", f"/apps/{positive_id('app_id', app_id)}")
        return {"app_id": app_id, "deleted": True}

    async def link(self, app_id: int) -> dict[str, Any]:
        """Get the address a viewer opens an app at.

        Args:
            app_id: ID of the app.

        Returns:
            ``{"app_id": ..., "url": <web address>}``. It opens for a viewer only once a
            version is published and the viewer is allowed in.
        """
        app = await self.get(app_id)
        return {"app_id": app_id, "url": app_link(self._client.base_url, app["url"])}

    # ------------------------------------------------------------------
    # Versions and files
    # ------------------------------------------------------------------

    async def push_version(
        self, app_id: int, files: _list[dict[str, str]], manifest: dict[str, Any]
    ) -> dict[str, Any]:
        """Push the files and manifest as the app's next version.

        Args:
            app_id: ID of the app.
            files: Each ``{path, content}``, and optionally ``encoding`` (``"utf-8"``, the
                default, or ``"base64"``) and ``content_type`` (guessed from the path when
                left out). ``index.html`` is required; at most 10 MiB.
            manifest: What the app reads, writes and runs (a manifest object). It must
                declare something: the server refuses an empty one.

        Returns:
            The new version: ``app_id``, ``number``, ``manifest``, ``created_by``, ``created_at``.

        Raises:
            MammothValidationError: If the files are malformed, have no ``index.html`` or
                weigh over 10 MiB.
        """
        if not isinstance(manifest, dict):
            raise MammothValidationError(ERR_MANIFEST)
        if not any(value for name, value in manifest.items() if name != "version"):
            raise MammothValidationError(ERR_MANIFEST_EMPTY)
        return await self._client._request_json(
            "POST",
            f"/apps/{positive_id('app_id', app_id)}/versions",
            json={"files": check_app_files(files), "manifest": manifest},
        )

    async def push_dir(self, app_id: int, directory: str) -> dict[str, Any]:
        """Push an app folder as the app's next version.

        The folder's files go up (see :func:`read_app_dir`) and ``mammoth-app.json`` is its
        manifest.

        Args:
            app_id: ID of the app.
            directory: The app folder, with ``index.html`` at its top level.

        Returns:
            The new version, as ``push_version`` returns it.
        """
        files, manifest = read_app_dir(directory)
        return await self.push_version(app_id, files, manifest)

    async def get_version(self, app_id: int, number: int | None = None) -> dict[str, Any]:
        """Get one version of an app, or the latest.

        Args:
            app_id: ID of the app.
            number: The version number; the latest when left out.

        Returns:
            The version, as ``push_version`` returns it.
        """
        which = "latest" if number is None else positive_id("number", number)
        return await self._client._request_json(
            "GET", f"/apps/{positive_id('app_id', app_id)}/versions/{which}"
        )

    async def list_files(self, app_id: int, number: int) -> _list[dict[str, Any]]:
        """List the files of one version.

        Args:
            app_id: ID of the app.
            number: The version number.

        Returns:
            The files, each ``{"path", "content_type"}``.
        """
        return await self._client._request_list(
            "GET",
            f"/apps/{positive_id('app_id', app_id)}/versions/{positive_id('number', number)}/files",
        )

    async def _version_number(self, app_id: int, number: int | None) -> int:
        """The version number asked for, or the latest one's when none is."""
        if number is None:
            number = (await self.get_version(app_id))["number"]
        return positive_id("number", number)

    async def read_file(self, app_id: int, number: int, path: str) -> dict[str, Any]:
        """Read one file of a version.

        Args:
            app_id: ID of the app.
            number: The version number.
            path: The file's path inside the app.

        Returns:
            ``{"path", "content_type", "size_bytes", "sha256"}`` plus ``text`` for a text
            file or ``content_base64`` for any other.
        """
        route = (
            f"/apps/{positive_id('app_id', app_id)}/versions/{positive_id('number', number)}"
            f"/files/{quote(check_app_path(path), safe='/')}"
        )
        return {"path": path, **await self._client._request_binary("GET", route)}

    async def pull(self, app_id: int, directory: str, number: int | None = None) -> dict[str, Any]:
        """Write a version's files and manifest into a folder (the latest unless told).

        Args:
            app_id: ID of the app.
            directory: The folder to write into; made when missing.
            number: The version number; the latest when left out.

        Returns:
            ``{"app_id", "number", "directory", "files": [paths written]}``.
        """
        version = await self.get_version(app_id, number)
        listed = await self.list_files(app_id, version["number"])
        contents = [
            (entry["path"], await self._file_bytes(app_id, version["number"], entry["path"]))
            for entry in listed
        ]
        written = write_app_files(directory, contents, version["manifest"])
        return {
            "app_id": app_id,
            "number": version["number"],
            "directory": str(directory),
            "files": written,
        }

    async def _file_bytes(self, app_id: int, number: int, path: str) -> bytes:
        """The bytes of one stored file."""
        read = await self.read_file(app_id, number, path)
        if "content_base64" in read:
            return base64.b64decode(read["content_base64"])
        return str(read["text"]).encode("utf-8")

    # ------------------------------------------------------------------
    # Publishing, sharing, stopping
    # ------------------------------------------------------------------

    async def publish(self, app_id: int, number: int | None = None) -> dict[str, Any]:
        """Publish a version: what viewers open from now on.

        Args:
            app_id: ID of the app.
            number: The version to publish; the latest when left out.

        Returns:
            The publication: ``app_id``, ``version``/``number``, who published and when.
        """
        return await self._client._request_json(
            "POST",
            f"/apps/{positive_id('app_id', app_id)}/publication",
            json={"number": await self._version_number(app_id, number)},
        )

    async def unpublish(self, app_id: int) -> dict[str, Any]:
        """Take an app's published version down; viewers lose it until it is published again.

        Args:
            app_id: ID of the app.

        Returns:
            ``{"app_id": ..., "unpublished": True}``.
        """
        await self._client._request_json(
            "DELETE", f"/apps/{positive_id('app_id', app_id)}/publication"
        )
        return {"app_id": app_id, "unpublished": True}

    async def stop(self, app_id: int, reason: str | None = None) -> dict[str, Any]:
        """Stop an app: every viewer's calls are refused until it is resumed.

        Args:
            app_id: ID of the app.
            reason: Why, kept with the stop.

        Returns:
            ``{"app_id": ..., "stopped": True}`` and the ``reason`` when one was given.
        """
        query = given(reason=reason)
        await self._client._request_json(
            "POST", f"/apps/{positive_id('app_id', app_id)}/stop", params=query
        )
        return {"app_id": app_id, "stopped": True, **query}

    async def resume(self, app_id: int) -> dict[str, Any]:
        """Lift a stop.

        Args:
            app_id: ID of the app.

        Returns:
            ``{"app_id": ..., "stopped": False}``.
        """
        await self._client._request_json("DELETE", f"/apps/{positive_id('app_id', app_id)}/stop")
        return {"app_id": app_id, "stopped": False}

    async def list_members(self, app_id: int) -> dict[str, Any]:
        """List the people an app is shared with.

        Args:
            app_id: ID of the app.

        Returns:
            The members: each with ``id``, ``email``, ``role``.
        """
        return await self._client._request_json(
            "GET", f"/apps/{positive_id('app_id', app_id)}/members"
        )

    async def add_member(self, app_id: int, email: str, role: str = "viewer") -> dict[str, Any]:
        """Share an app with a person by email.

        Args:
            app_id: ID of the app.
            email: The person's email.
            role: Their role; ``"viewer"``.

        Returns:
            The member.
        """
        return await self._client._request_json(
            "POST",
            f"/apps/{positive_id('app_id', app_id)}/members",
            json={"email": _text("email", email), "role": _text("role", role)},
        )

    async def remove_member(self, app_id: int, member_id: int) -> dict[str, Any]:
        """Stop sharing an app with a member.

        Args:
            app_id: ID of the app.
            member_id: The member's ``id`` as ``list_members`` shows it.

        Returns:
            ``{"app_id": ..., "member_id": ..., "removed": True}``.
        """
        await self._client._request_json(
            "DELETE",
            f"/apps/{positive_id('app_id', app_id)}/members/{positive_id('member_id', member_id)}",
        )
        return {"app_id": app_id, "member_id": member_id, "removed": True}

    async def set_row_rules(self, app_id: int, rules: _list[dict[str, Any]]) -> dict[str, Any]:
        """Set which rows each viewer sees, per source. Replaces the app's rules.

        Args:
            app_id: ID of the app.
            rules: Each ``{source, column, values_by, mapping}``: the manifest label of the
                source, the column to limit, ``"viewer_email"`` or ``"member_value"``, and
                the values per viewer.

        Returns:
            The rules as saved.
        """
        if not isinstance(rules, list) or not all(isinstance(rule, dict) for rule in rules):
            raise MammothValidationError(ERR_RULES)
        return await self._client._request_json(
            "PUT", f"/apps/{positive_id('app_id', app_id)}/row-rules", json={"rules": rules}
        )

    async def get_row_rules(self, app_id: int) -> dict[str, Any]:
        """Read which rows each viewer sees, per source.

        Args:
            app_id: ID of the app.

        Returns:
            ``{"rules": [{source, column, values_by, mapping}]}``, as ``set_row_rules`` takes them.
        """
        return await self._client._request_json(
            "GET", f"/apps/{positive_id('app_id', app_id)}/row-rules"
        )

    async def list_embed_keys(self, app_id: int) -> dict[str, Any]:
        """List the keys a host signs embed tokens with, to show the app inside its own page.

        Args:
            app_id: ID of the app.

        Returns:
            ``{"keys": [{"key_id", "created_at"}]}``; a key's secret is never listed.
        """
        return await self._client._request_json(
            "GET", f"/apps/{positive_id('app_id', app_id)}/embed-keys"
        )

    async def create_embed_key(self, app_id: int) -> dict[str, Any]:
        """Make an embed key.

        Args:
            app_id: ID of the app.

        Returns:
            ``{"key_id", "created_at", "secret"}``. The secret is in this answer only.
        """
        return await self._client._request_json(
            "POST", f"/apps/{positive_id('app_id', app_id)}/embed-keys"
        )

    async def revoke_embed_key(self, app_id: int, key_id: str) -> dict[str, Any]:
        """Revoke an embed key: tokens signed with it stop opening the app.

        Args:
            app_id: ID of the app.
            key_id: The key's ``key_id`` as ``list_embed_keys`` shows it.

        Returns:
            ``{"app_id": ..., "key_id": ..., "revoked": True}``.
        """
        key = path_id("key_id", key_id)
        await self._client._request_json(
            "DELETE", f"/apps/{positive_id('app_id', app_id)}/embed-keys/{key}"
        )
        return {"app_id": app_id, "key_id": key_id, "revoked": True}

    async def create_embed_session(self, token: str) -> dict[str, Any]:
        """Swap a host-signed embed token for an app session, as a host page does.

        Args:
            token: ``{board, viewer, exp}`` signed HS256 with one of the app's embed keys;
                ``board`` is the app's link token and ``viewer`` is ``{email, name?}``.

        Returns:
            ``{"session", "expires_at", "viewer", "app"}``. The session is a credential.
        """
        return await self._client._request_json(
            "POST", "/app-runtime/embed-session", json={"token": _text("token", token)}
        )

    # ------------------------------------------------------------------
    # Builds
    # ------------------------------------------------------------------

    async def start_build(
        self,
        app_id: int,
        prompt: str,
        sources: _list[dict[str, Any]] | None = None,
        from_version: int | None = None,
    ) -> dict[str, Any]:
        """Start an AI build of the app from a prompt.

        Args:
            app_id: ID of the app.
            prompt: What to build or change, in plain words.
            sources: Views the app may read, each ``{label, view_id}``.
            from_version: Version to change; a new app when left out.

        Returns:
            ``{"build_id": ..., "job_id": ...}``: follow it with :meth:`follow_build`.
            ``job_id`` is ``None`` when the build has no job to follow; :meth:`get_build`
            then tells how it stands.
        """
        body = {
            "prompt": _text("prompt", prompt),
            **given(sources=sources, from_version=from_version),
        }
        return await self._client._request_json(
            "POST", f"/apps/{positive_id('app_id', app_id)}/builds", json=body
        )

    async def get_build(self, app_id: int, build_id: int) -> dict[str, Any]:
        """Get one build: its status and the version it made.

        Args:
            app_id: ID of the app.
            build_id: The build's id.

        Returns:
            The build, with its ``status`` and ``result_version``.
        """
        return await self._client._request_json(
            "GET",
            f"/apps/{positive_id('app_id', app_id)}/builds/{positive_id('build_id', build_id)}",
        )

    async def follow_build(
        self, app_id: int, started: Mapping[str, Any], timeout: float | None = None
    ) -> dict[str, Any]:
        """Wait for a started build to finish, then read it.

        Waits on the build's job when it has one; otherwise reads the build until its
        ``status`` is over (``passed``, ``failed_check``, ``unchecked`` or ``failed``).

        Args:
            app_id: ID of the app.
            started: What :meth:`start_build` returned: its ``build_id``, and its ``job_id``
                when there is a job.
            timeout: Seconds to wait; the client's job timeout when left out.

        Returns:
            The finished build, as ``get_build`` returns it.

        Raises:
            MammothJobFailedError: If the build fails.
            MammothJobTimeoutError: If it does not finish in time (carries the build id when
                there is no job).
        """
        build_id = started.get("build_id")
        if not isinstance(build_id, int):
            raise MammothValidationError(ERR_BUILD_ID.format(dict(started)))
        job_id = started.get("job_id")
        if not isinstance(job_id, int):
            return await self._poll_build(app_id, build_id, timeout)
        await self._client.jobs.wait_for_job(job_id, timeout=timeout)
        return await self.get_build(app_id, build_id)

    async def _poll_build(
        self, app_id: int, build_id: int, timeout: float | None
    ) -> dict[str, Any]:
        """Read a build until it is over; fail if it failed or the time runs out."""
        wait = self._client.job_timeout if timeout is None else timeout
        deadline = time.monotonic() + wait
        while True:
            build = await self.get_build(app_id, build_id)
            if build["status"] == "failed":
                raise MammothJobFailedError(build_id, build.get("error") or "The build failed.")
            if build["status"] in BUILD_DONE:
                return build
            if time.monotonic() >= deadline:
                raise MammothJobTimeoutError(build_id, int(wait), observed_job=build)
            await asyncio.sleep(self._client.job_poll_seconds)

    async def build(
        self,
        app_id: int,
        prompt: str,
        sources: _list[dict[str, Any]] | None = None,
        from_version: int | None = None,
    ) -> dict[str, Any]:
        """Build the app from a prompt and wait for the result.

        Args:
            app_id: ID of the app.
            prompt: What to build or change, in plain words.
            sources: Views the app may read, each ``{label, view_id}``.
            from_version: Version to change.

        Returns:
            The finished build, as ``get_build`` returns it.
        """
        started = await self.start_build(app_id, prompt, sources, from_version)
        return await self.follow_build(app_id, started)

    # ------------------------------------------------------------------
    # Templates and environment variables
    # ------------------------------------------------------------------

    async def list_templates(self) -> dict[str, Any]:
        """List the app templates the caller may use: the built-in shelf and the workspace's.

        Returns:
            The templates: each with ``id``, ``name``, ``description`` and its ``labels``
            (the sources and columns the app expects).
        """
        return await self._client._request_json("GET", "/app-templates")

    async def save_template(
        self,
        app_id: int,
        name: str,
        description: str | None = None,
        number: int | None = None,
    ) -> dict[str, Any]:
        """Save an app's version as a workspace template.

        Args:
            app_id: ID of the app.
            name: The template's name.
            description: What it is for.
            number: The version to save; the latest when left out.

        Returns:
            The template.
        """
        body = {
            "name": _app_name(name),
            "number": await self._version_number(app_id, number),
            **given(description=description),
        }
        return await self._client._request_json(
            "POST", f"/apps/{positive_id('app_id', app_id)}/templates", json=body
        )

    async def use_template(
        self,
        template_id: str,
        name: str,
        mapping: dict[str, Any],
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Make a new app from a template, pointing its sources at your views.

        Args:
            template_id: ID of the template, as ``list_templates`` shows it: a number for a
                workspace template, ``builtin:<name>`` for a built-in one.
            name: Name of the new app.
            mapping: For each source label of the template, either a view id (the view's
                columns are named as the template names them) or
                ``{"view_id": id, "columns": {column label: the view's column}}``.
            project_id: The project to make it in; defaults to the client's project.

        Returns:
            The new app and its first version: ``{"app": {...}, "version": number}``.
        """
        if not isinstance(mapping, dict):
            raise MammothValidationError(ERR_MAPPING)
        template = _text("template_id", str(template_id))
        body = {
            "project_id": self._proj(project_id),
            "name": _app_name(name),
            "mapping": await self._full_mapping(template, mapping),
        }
        return await self._client._request_json(
            "POST", f"/app-templates/{quote(template, safe=':')}/use", json=body
        )

    async def _full_mapping(
        self, template_id: str, mapping: dict[str, Any]
    ) -> dict[str, dict[str, Any]]:
        """The mapping with each short ``label: view_id`` made ``{view_id, columns}``."""
        if not any(isinstance(choice, int) for choice in mapping.values()):
            return mapping
        shelf = (await self.list_templates())["templates"]
        labels = next(
            (t["labels"] for t in shelf if str(t["id"]) == template_id),
            None,
        )
        if labels is None:
            raise MammothValidationError(ERR_NO_TEMPLATE.format(template_id))
        return {
            label: (
                {
                    "view_id": positive_id("view_id", choice),
                    "columns": {c: c for c in labels.get(label, [])},
                }
                if isinstance(choice, int)
                else choice
            )
            for label, choice in mapping.items()
        }

    async def env_list(self, app_id: int) -> _list[dict[str, Any]]:
        """List an app's environment variables.

        Args:
            app_id: ID of the app.

        Returns:
            The variables, each ``name`` and ``is_secret`` (and ``value`` when it is not a
            secret); a secret's value is never returned.
        """
        return await self._client._request_list("GET", f"/apps/{positive_id('app_id', app_id)}/env")

    async def env_set(
        self, app_id: int, name: str, value: str, is_secret: bool = True
    ) -> dict[str, Any]:
        """Set an environment variable of the app, for its server-side calls.

        Args:
            app_id: ID of the app.
            name: The variable's name, as the manifest names it.
            value: The value.
            is_secret: A secret is never shown again; a plain variable can be read back.

        Returns:
            ``{"app_id": ..., "name": ..., "is_secret": ..., "saved": True}``.
        """
        await self._client._request_json(
            "PUT",
            self._env_route(app_id, name),
            json={"value": _text("value", value), "is_secret": bool(is_secret)},
        )
        return {"app_id": app_id, "name": name, "is_secret": bool(is_secret), "saved": True}

    async def env_unset(self, app_id: int, name: str) -> dict[str, Any]:
        """Remove an environment variable of the app.

        Args:
            app_id: ID of the app.
            name: The variable's name.

        Returns:
            ``{"app_id": ..., "name": ..., "deleted": True}``.
        """
        await self._client._request_json("DELETE", self._env_route(app_id, name))
        return {"app_id": app_id, "name": name, "deleted": True}

    @staticmethod
    def _env_route(app_id: int, name: str) -> str:
        return f"/apps/{positive_id('app_id', app_id)}/env/{path_id('name', name)}"
