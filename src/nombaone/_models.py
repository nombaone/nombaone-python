"""Core model machinery shared by every resource.

- :class:`NombaModel` — the pydantic base every response object extends. It maps
  the API's camelCase wire fields to idiomatic snake_case attributes, and
  tolerates unknown future fields so a new API release never breaks parsing.
- :class:`NotGiven` / :data:`NOT_GIVEN` — the "field was not passed" sentinel,
  distinct from an explicit ``None`` (which some fields use to *clear* a value).
- :class:`ResponseInfo` — the request id and raw HTTP response, attached to every
  returned object as ``obj.last_response``.
- :class:`RequestOptions` — per-call overrides (idempotency key, headers,
  timeout, retries).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from pydantic import BaseModel, ConfigDict, PrivateAttr
from pydantic.alias_generators import to_camel

if TYPE_CHECKING:
    import httpx

# --------------------------------------------------------------------------- #
# Shared wire primitives
# --------------------------------------------------------------------------- #

#: The environment a key (and everything created with it) lives in, encoded in
#: the key prefix: ``nbo_sandbox_…`` or ``nbo_live_…``. Sandbox and live are
#: fully isolated.
Mode = str  # Literal["sandbox", "live"] on the wire; kept open as str.

#: An amount of money in **kobo**, the integer minor unit of the naira
#: (``₦1.00 == 100``). Every money field is an integer number of kobo — never a
#: float, never a decimal string.
Kobo = int

#: Free-form annotations you can attach to most resources. Values are arbitrary
#: JSON, not string-only.
Metadata = dict[str, Any]


# --------------------------------------------------------------------------- #
# The "not given" sentinel
# --------------------------------------------------------------------------- #


class NotGiven:
    """Sentinel for an optional argument that was not passed at all.

    Distinct from ``None``: for a handful of fields (for example a customer's
    ``phone``) passing ``None`` explicitly *clears* the value on the server,
    while omitting it leaves it untouched. Methods default such parameters to
    :data:`NOT_GIVEN` so the two intents never collapse.
    """

    _instance: Optional[NotGiven] = None

    def __new__(cls) -> NotGiven:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        return "NOT_GIVEN"


#: The singleton :class:`NotGiven` value.
NOT_GIVEN = NotGiven()


def is_given(value: Any) -> bool:
    """``True`` unless ``value`` is the :data:`NOT_GIVEN` sentinel."""
    return not isinstance(value, NotGiven)


# --------------------------------------------------------------------------- #
# Response metadata
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class ResponseInfo:
    """The transport-level facts about the call that produced an object.

    Reachable on every returned resource as ``obj.last_response`` and on every
    :class:`~nombaone.pagination.Page` as ``page.last_response``.
    """

    #: The ``meta.requestId`` — quote it when contacting support.
    request_id: Optional[str]
    #: HTTP status code of the response (creates return 201; any 2xx is success).
    status_code: int
    #: The raw response headers.
    headers: httpx.Headers
    #: The raw httpx response object.
    http_response: httpx.Response


# --------------------------------------------------------------------------- #
# The pydantic base
# --------------------------------------------------------------------------- #


class NombaModel(BaseModel):
    """Base class for every response object.

    Wire fields arrive camelCase (``createdAt``, ``unitAmountInKobo``) and are
    exposed as snake_case attributes (``created_at``, ``unit_amount_in_kobo``).
    Unknown fields are preserved (``extra="allow"``) rather than dropped, so a
    field added by the API tomorrow is still readable today via
    ``model_extra``.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="allow",
    )

    _response_info: Optional[ResponseInfo] = PrivateAttr(default=None)

    @property
    def last_response(self) -> Optional[ResponseInfo]:
        """The request id and raw HTTP response for the call that returned this.

        ``None`` for objects you constructed yourself (rather than received from
        the API)::

            customer = nombaone.customers.retrieve(cid)
            print(customer.last_response.request_id)  # "req_…"
        """
        return self._response_info


def attach_response(obj: Any, info: ResponseInfo) -> None:
    """Attach transport metadata to a freshly parsed model (best-effort)."""
    if isinstance(obj, NombaModel):
        obj._response_info = info


# --------------------------------------------------------------------------- #
# Per-call options
# --------------------------------------------------------------------------- #


@dataclass
class RequestOptions:
    """Per-call overrides, accepted as the ``options`` argument of any method.

    Example — pin a payout's idempotency key to your own durable reference so a
    retry from a fresh process can never create a second payout::

        nombaone.settlements.create_payout(
            amount_in_kobo=5_000_000, bank_code="058", account_number="0123456789",
            options=RequestOptions(idempotency_key=f"payout-{my_payout.id}"),
        )
    """

    #: Overrides the auto-generated ``Idempotency-Key`` (POST requests only).
    idempotency_key: Optional[str] = None
    #: Extra headers for this request; a value of ``None`` deletes a default header.
    headers: Optional[Mapping[str, Optional[str]]] = None
    #: Per-attempt timeout in **seconds** for this call.
    timeout: Optional[float] = None
    #: Retry budget for this call (overrides the client default; ``0`` disables).
    max_retries: Optional[int] = None
    #: Extra query parameters merged into the request.
    query: Optional[Mapping[str, Any]] = field(default=None)
