"""``--reveal`` on the commands whose result is a credential the API shows once.

``dashboard embed secret rotate`` returns the new workspace signing secret and
``dashboard embed preview-token create`` a token for the embed simulator. Key
redaction masks both (``secret``, ``token``), which leaves a rotation with no
usable secret. They stay masked by default, so a log or a shared transcript
never holds them; ``--reveal`` prints them, the way ``client-app create`` shows
its token. A secure webhook's ``secret`` (``webhook create``/``get``/``update``) is the
same: masked, it read as a usable value and every post with it failed (mammothsdk#373).
``workflow run start`` with a ``callback_url`` returns the run's ``callback_secret`` once,
and is refused without ``--reveal``: masked, the only copy would be lost. ``workflow start``
is the same run with a different address. ``support notification tools-key create`` shows its
new key only once, so it is refused without ``--reveal`` too. A view's live-link ``key`` (and
the address carrying it) is a bare ``key``, which the name rule does not mask: it is masked
here by name for that command, and printed with ``--reveal``. Inside the Mammoth app the
live-link key may not be revealed: the agent's answer lands in the chat transcript, and the key
reads the exported data. A tools key, which is useless masked, is refused there altogether
(``embed_scope.EMBEDDED_UNAVAILABLE``).
"""

from __future__ import annotations

REVEAL_FLAG = "--reveal"

#: The commands that print their credential when given ``--reveal``.
REVEAL_COMMANDS = frozenset(
    {
        "dashboard.embed.secret.rotate",
        "dashboard.embed.preview-token.create",
        "webhook.create",
        "webhook.get",
        "webhook.update",
        # The run's callback_secret, shown only in the answer that started the run.
        "workflow.run.start",
        "workflow.start",
        "view.export.live-link.key",
        "support.notification.tools-key.create",
        # The embed key's secret, shown only in the answer that makes the key.
        "app.embed-keys.create",
        # A viewer's app session: a credential the name rule does not mask.
        "app.embed-session.create",
    }
)

#: Commands whose credential is shown once: refused without ``--reveal`` before anything is
#: sent, with the input field that makes the answer carry it (``None``: always).
ONCE_ONLY_SECRETS: dict[str, str | None] = {
    "workflow.run.start": "callback_url",
    "workflow.start": "callback_url",
    "support.notification.tools-key.create": None,
    "app.embed-keys.create": None,
    "app.embed-session.create": None,
}

#: Output fields the name rule leaves alone but that are this command's credential.
SECRET_OUTPUT_FIELDS: dict[str, tuple[str, ...]] = {
    "view.export.live-link.key": ("key", "url_with_key"),
    "support.notification.tools-key.create": ("key",),
    "app.embed-session.create": ("session",),
}

#: Commands whose credential the in-app agent may not reveal: ``--reveal`` is refused when
#: embedded, so the key never reaches the chat transcript.
NO_REVEAL_EMBEDDED = frozenset({"view.export.live-link.key"})
