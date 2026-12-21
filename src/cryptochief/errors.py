"""Error model for the SDK.

Everything the SDK raises derives from :class:`CryptoChiefError`, so a single
``except CryptoChiefError`` covers the library. API-level failures arrive as
:class:`APIError` with a stable :attr:`APIError.code` string - branch on
:class:`ErrorCode` (or ``error.code``) rather than parsing messages.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional


class CryptoChiefError(Exception):
    """Base class for every error raised by the SDK."""


class APIError(CryptoChiefError):
    """A typed Crypto Chief error response.

    :attr:`code` is the machine-readable identifier to branch on, whichever
    envelope shape the refusal arrived in: the gateway's own refusals carry the
    code in ``error`` and an English sentence in ``msg``
    (``{"error": "LABEL_TOO_LONG", "msg": "label is longer than 255 characters"}``),
    a relayed upstream refusal carries the generic ``SERVICE_ERROR`` marker in
    ``error`` and the code in ``msg``
    (``{"error": "SERVICE_ERROR", "msg": "wallet_not_found"}``), and a
    white-label installation carries it in ``error.details.code``, else ``error.name``
    (``{"error": {"message": "...", "details": {"code": "INVALID_SIGNATURE"}}}``),
    and an order reported on a non-2xx answer carries it in ``error_code`` (with
    ``error`` holding the human sentence there). All resolve to :attr:`code`::

        try:
            await client.payouts.execute(req)
        except APIError as e:
            if e.code == ErrorCode.INSUFFICIENT_FUNDS:
                ...  # top up and retry

    :attr:`message` is the human-readable half - the sentence when the gateway
    sent one - and :attr:`raw` is the untouched response body.
    :attr:`server_time` is the server's Unix time in seconds when the response
    carries one (``SIGNATURE_TIMESTAMP_OUT_OF_RANGE``), else ``None``.
    :attr:`original_status` is the real HTTP status of a failure the gateway
    answered with another status (``X-CC-Original-Status``), else ``None``.
    """

    code: str
    message: str
    http_status: int
    raw: Optional[str]
    server_time: Optional[int]
    original_status: Optional[int]

    def __init__(
        self,
        code: str,
        *,
        http_status: int = 0,
        message: Optional[str] = None,
        raw: Optional[str] = None,
        server_time: Optional[int] = None,
        original_status: Optional[int] = None,
    ) -> None:
        # Normalize an ErrorCode member to its wire string ("NETWORK_ERROR"),
        # not its enum repr ("ErrorCode.NETWORK_ERROR").
        self.code = code.value if isinstance(code, Enum) else str(code)
        self.message = message or ""
        self.http_status = http_status
        self.raw = raw
        self.server_time = server_time
        self.original_status = original_status
        super().__init__(self._format(http_status, self.code, message))

    @staticmethod
    def _format(status: int, code: str, message: Optional[str]) -> str:
        if status == 0:
            return f"cryptochief: {code}"
        if message and message != code:
            return f"cryptochief: {status} {code}: {message}"
        return f"cryptochief: {status} {code}"


class ErrorCode(str, Enum):
    """Stable error codes.

    Not exhaustive - the API defines more per endpoint and may add new ones, so
    treat an unknown :attr:`APIError.code` as opaque.
    """

    INSUFFICIENT_FUNDS = "INSUFFICIENT_FUNDS"
    INSUFFICIENT_CREDITS = "INSUFFICIENT_CREDITS"
    DEBT_LIMIT_EXCEEDED = "DEBT_LIMIT_EXCEEDED"
    ASSET_NOT_ENABLED = "ASSET_NOT_ENABLED"
    ORDER_ALREADY_EXIST = "ORDER_ALREADY_EXIST"
    ORDER_CANNOT_CANCEL = "ORDER_CANNOT_CANCEL"
    ORDER_NOT_LIVE = "ORDER_NOT_LIVE"
    ASSET_ALREADY_SELECTED = "ASSET_ALREADY_SELECTED"
    INVALID_PARAMS = "INVALID_PARAMS"
    #: A wallet label over 255 characters.
    LABEL_TOO_LONG = "LABEL_TOO_LONG"
    #: The object does not exist OR is not this project's - deliberately
    #: indistinguishable.
    NOT_FOUND = "NOT_FOUND"
    #: Webhook resend: a newer event exists for the same object; only the latest
    #: may be resent. Permanent.
    DELIVERY_SUPERSEDED = "DELIVERY_SUPERSEDED"
    #: Webhook resend: a worker holds the delivery, or it is already scheduled
    #: for an automatic retry.
    DELIVERY_IN_FLIGHT = "DELIVERY_IN_FLIGHT"
    #: Webhook resend: resent under a minute ago (HTTP 429, ``Retry-After``).
    RESEND_TOO_SOON = "RESEND_TOO_SOON"
    #: Static-deposit resend: no webhook was ever queued - the wallet had no
    #: ``callback_url``.
    NO_DELIVERIES = "NO_DELIVERIES"
    #: The gateway's marker for a refusal relayed from an upstream service; the
    #: machine code then travels in ``msg`` and is what :attr:`APIError.code`
    #: reports, so this member is rarely what you compare against.
    SERVICE_ERROR = "SERVICE_ERROR"
    UNAUTHORIZED = "UNAUTHORIZED"
    #: A signature header is missing, repeated or malformed (HTTP 400).
    BAD_AUTH_HEADERS = "BAD_AUTH_HEADERS"
    #: The signature does not match (HTTP 401).
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    #: ``X-CC-Timestamp`` is more than 300 s from server time (HTTP 401). The
    #: client corrects its clock offset from ``server_time`` and retries once.
    SIGNATURE_TIMESTAMP_OUT_OF_RANGE = "SIGNATURE_TIMESTAMP_OUT_OF_RANGE"
    #: ``X-CC-Nonce`` was already used (HTTP 401).
    SIGNATURE_REPLAYED = "SIGNATURE_REPLAYED"
    #: The request body exceeds the gateway limit (HTTP 413).
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    URL_CALLBACK_REQUIRED = "URL_CALLBACK_REQUIRED"
    #: ``url_callback`` of a PayIn, payout, batch payout item or signed
    #: transaction: the host is a non-public IP address, a single-label or local
    #: name, or resolves to a non-public address (HTTP 400).
    URL_CALLBACK_HOST_NOT_ALLOWED = "url_callback_HOST_NOT_ALLOWED"
    #: ``url_callback``: the scheme is not https or http (HTTP 400).
    URL_CALLBACK_SCHEME_INVALID = "url_callback_SCHEME_INVALID"
    #: ``url_callback``: not an absolute URL (HTTP 400).
    URL_CALLBACK_INVALID = "url_callback_INVALID"
    #: Static wallet ``callback_url`` (generate, set callback URL) breaks the same
    #: rule; the reason is in the message (HTTP 400).
    CALLBACK_URL_INVALID = "CALLBACK_URL_INVALID"
    BATCH_EMPTY = "BATCH_EMPTY"
    BATCH_TOO_LARGE = "BATCH_TOO_LARGE"
    BATCH_DUPLICATE_ORDER_ID = "BATCH_DUPLICATE_ORDER_ID"
    FROM_WALLET_NOT_OWNED = "FROM_WALLET_NOT_OWNED"
    SIGNATURE_EXPIRED = "SIGNATURE_EXPIRED"
    ALREADY_EXECUTED = "ALREADY_EXECUTED"
    PREFLIGHT_FAILED = "PREFLIGHT_FAILED"
    BROADCAST_FAILED = "BROADCAST_FAILED"
    #: EVM execute: a lower nonce of the address is held by another signature
    #: that was not executed. Nothing was sent; the transaction's
    #: ``error_reason`` names that signature when it is known. Execute it
    #: first, then retry the same uuid.
    NONCE_GAP = "NONCE_GAP"
    #: EVM execute: the chain already used this transaction's nonce. Nothing was
    #: sent by this call.
    NONCE_ALREADY_USED = "NONCE_ALREADY_USED"
    #: EVM sign: an earlier signature from the same address has an execute whose
    #: outcome is not known yet. The code may carry that signature's uuid
    #: (``PREVIOUS_EXECUTE_UNRESOLVED: uuid=<uuid>``); compare with
    #: ``code.startswith(...)``. Retry execute of that uuid instead of signing
    #: again.
    PREVIOUS_EXECUTE_UNRESOLVED = "PREVIOUS_EXECUTE_UNRESOLVED"
    SIGNED_TX_MISMATCH = "SIGNED_TX_MISMATCH"
    CONTRACT_REQUIRED_FOR_TOKEN = "CONTRACT_REQUIRED_FOR_TOKEN"
    TRANSFER_FIELDS_NOT_ALLOWED_FOR_CONTRACT = "TRANSFER_FIELDS_NOT_ALLOWED_FOR_CONTRACT"
    CALLS_REQUIRED = "CALLS_REQUIRED"
    CALLS_NOT_ALLOWED_FOR_TRANSFER = "CALLS_NOT_ALLOWED_FOR_TRANSFER"
    CONTRACT_CALLS_UNSUPPORTED_ON_NETWORK = "CONTRACT_CALLS_UNSUPPORTED_ON_NETWORK"
    #: Fee estimation does not support ``type="contract"`` (HTTP 400).
    CONTRACT_ESTIMATE_UNSUPPORTED = "CONTRACT_ESTIMATE_UNSUPPORTED"
    #: Fee estimation with ``full=True`` on a network other than Bitcoin,
    #: Litecoin, Bitcoin Cash or Dogecoin, or a type other than ``native``
    #: (HTTP 400).
    FULL_ESTIMATE_UNSUPPORTED = "FULL_ESTIMATE_UNSUPPORTED"
    #: Fee estimation with both ``full=True`` and ``value`` - with ``full`` the
    #: estimate returns the value (HTTP 400).
    VALUE_NOT_ALLOWED_WITH_FULL = "VALUE_NOT_ALLOWED_WITH_FULL"
    #: Transaction estimate or sign of a token transfer: ``from_address`` holds
    #: less of the token than ``value`` (HTTP 400). Execute reports it as
    #: ``PREFLIGHT_FAILED: insufficient_balance``. On Bitcoin, Litecoin,
    #: Bitcoin Cash and Dogecoin the code carries amounts in base units; compare
    #: with ``code.startswith(...)``: ``INSUFFICIENT_BALANCE: spendable <n>,
    #: required <n> including fee <n>`` (``value`` plus fee exceeds the
    #: spendable balance) or, with ``full``, ``INSUFFICIENT_BALANCE: spendable
    #: <n>, fee <n>`` (the spendable balance does not cover the fee and the
    #: minimum output). An estimate with ``full=True`` (``value`` in its
    #: response) gives the exact maximum the wallet can send.
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"
    #: Transaction estimate or sign on Bitcoin, Litecoin, Bitcoin Cash and
    #: Dogecoin (testnets included): ``value`` is below the network's minimum
    #: output - 546 base units on Bitcoin, Litecoin and Bitcoin Cash, 100000 on
    #: Dogecoin (HTTP 400); nothing is signed. Arrives as
    #: ``VALUE_BELOW_DUST_LIMIT: value <n>, minimum <n>``; compare with
    #: ``code.startswith(...)``. Also reported bare in ``error_reason`` of a
    #: ``system_fail`` payout (and its webhook) or a ``failed`` withdrawal on
    #: those networks; nothing was sent and the reserved funds are available
    #: again. Create a new payout with a new ``order_id`` (or a new withdrawal)
    #: with an amount at or above the minimum.
    VALUE_BELOW_DUST_LIMIT = "VALUE_BELOW_DUST_LIMIT"
    #: EVM sign: the transaction reverted in simulation (HTTP 400). The
    #: contract's reason may follow (``SIMULATION_REVERTED: <reason>``); compare
    #: with ``code.startswith(...)``.
    SIMULATION_REVERTED = "SIMULATION_REVERTED"
    NETWORK_ERROR = "NETWORK_ERROR"
    #: Another request is using the funds of the wallet (HTTP 429). A temporary
    #: failure: retried automatically.
    PAYOUT_FUNDS_BUSY = "PAYOUT_FUNDS_BUSY"
    #: The funds held by active payouts could not be checked (HTTP 429). A
    #: temporary failure: retried automatically, like every code starting with
    #: ``FAILED_TO_``.
    FAILED_TO_FETCH_LOCKED_FUNDS = "FAILED_TO_FETCH_LOCKED_FUNDS"


def is_api_error(err: object, code: Optional[str] = None) -> bool:
    """``True`` when ``err`` is an :class:`APIError` (optionally with ``code``)."""
    return isinstance(err, APIError) and (code is None or err.code == code)


#: HTTP statuses the client retries automatically.
_RETRYABLE_STATUSES = frozenset({502, 503, 504})


def is_retryable(err: object) -> bool:
    """Report whether the client retries an error automatically.

    ``True`` for HTTP 502, 503 and 504, for ``NETWORK_ERROR`` (no response
    received), and for HTTP 429 whose ``original_status`` is 502, 503 or 504 or
    whose code is ``PAYOUT_FUNDS_BUSY`` or starts with ``FAILED_TO_``; ``False``
    for every other status, any other 429 and 500 included.
    """
    if isinstance(err, APIError):
        if err.http_status == 0:
            return err.code == ErrorCode.NETWORK_ERROR
        if err.http_status == 429:
            return (
                err.original_status in _RETRYABLE_STATUSES
                or err.code == ErrorCode.PAYOUT_FUNDS_BUSY
                or err.code.startswith("FAILED_TO_")
            )
        return err.http_status in _RETRYABLE_STATUSES
    return False
