#
# Copyright 2021 aiohomekit team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
from __future__ import annotations

import json
import math
import re
from typing import Any

JSON_ENCODE_EXCEPTIONS = (TypeError, ValueError)
JSON_DECODE_EXCEPTIONS = (json.JSONDecodeError, ValueError)

_TRAILING_COMMA_RE = re.compile(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])')
_SURROGATE_ESCAPE_RE = re.compile(r"\\u[dD][89a-fA-F]")


def _strip_trailing_commas(text: str) -> str:
    """Remove trailing commas before } or ], ignoring commas inside strings."""
    return _TRAILING_COMMA_RE.sub(lambda match: match.group(1) or "", text)


def _reject_constant(name: str) -> Any:
    """Reject NaN, Infinity and -Infinity, which are not valid JSON."""
    raise ValueError(f"Invalid constant {name}")


def _parse_float(text: str) -> float:
    """Reject numbers too large for a float instead of returning infinity."""
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"Number out of range {text}")
    return value


def _decode(text: str) -> Any:
    """Decode strict JSON text."""
    result = json.loads(text, parse_constant=_reject_constant, parse_float=_parse_float)
    if _SURROGATE_ESCAPE_RE.search(text):
        # The decoder joins valid surrogate pairs; a lone one stays and cannot
        # be encoded as UTF-8.
        json.dumps(result, ensure_ascii=False).encode("utf-8")
    return result


def loads(s: str | bytes | bytearray | memoryview) -> Any:
    """Load json or fallback to stripping trailing commas.

    We try to load the json, and if it fails we strip any
    trailing commas and try again to accomodate devices that
    use trailing commas in their json since iOS allows it.

    This approach ensures only devices that produce
    the technically invalid json have to pay the
    price of the double decode attempt.
    """
    try:
        text = s if isinstance(s, str) else bytes(s).decode("utf-8")
        try:
            return _decode(text)
        except json.JSONDecodeError:
            return _decode(_strip_trailing_commas(text))
    except ValueError as ex:
        raise ValueError(f"Failed to parse JSON: {ex}") from ex


def dumps(data: Any) -> str:
    """JSON encoder for compact text."""
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def dump_bytes(data: Any) -> bytes:
    """JSON encoder that works with iOS.

    An iPhone sends JSON like this:

    {"characteristics":[{"iid":15,"aid":2,"ev":true}]}

    Some devices (Tado Internet Bridge) depend on this some of the time.
    """
    return dumps(data).encode("utf-8")


def dumps_indented(data: Any) -> str:
    """JSON encoder with indent."""
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
