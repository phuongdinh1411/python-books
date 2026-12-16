# Chapter 14: Runtime checking with pydantic

## Core idea
A typechecker cannot check data that arrives at runtime from files, APIs, queues, or databases. pydantic validates and converts that data at runtime using the type annotations you already write, so internal code can rely on what it receives.

## The problem: external data is untrusted
- Any data from outside your program (HTTP requests, env vars, JSON files, databases) may be invalid
- Manual validation logic (`if/else` checks) is verbose, error-prone, and hard to maintain
- The more validation logic you have, the harder it is to read and reason about

## Dynamic configuration example
Without pydantic, validating a config file looks like:
```python
def load_config(raw: dict) -> Config:
    if "host" not in raw:
        raise ValueError("Missing host")
    if not isinstance(raw["host"], str):
        raise TypeError("host must be a string")
    if raw["port"] < 1 or raw["port"] > 65535:
        raise ValueError("Invalid port")
    ...
```
This grows unwieldy fast.

## Version note
The book-era examples use Pydantic v1. The examples below use v2: `field_validator`, `model_validate`, and `model_dump` replace common v1 APIs. For environment settings use the separate `pydantic-settings` package. Choose strict validation when coercion would hide invalid input; neither annotations nor a model prevent every later invalid mutation by default.

## pydantic models
```python
from pydantic import BaseModel

class ServerConfig(BaseModel):
    host: str
    port: int
    debug: bool = False
```
- Inherit from `BaseModel`; declare fields with type annotations
- pydantic validates and coerces data when the model is created:
  ```python
  config = ServerConfig.model_validate(raw_dict)  # raises ValidationError if invalid
  ```
  `ServerConfig(**raw_dict)` also validates, but `model_validate` accepts any mapping and reads better at a boundary
- Invalid data raises a clear `ValidationError` with field-level detail

## Validators
Custom validation logic via `@field_validator` (v2; v1 used `@validator`):
```python
from pydantic import BaseModel, field_validator

class ServerConfig(BaseModel):
    port: int

    @field_validator("port")
    @classmethod
    def port_must_be_valid(cls, v: int) -> int:
        if not (1 <= v <= 65535):
            raise ValueError("Port must be between 1 and 65535")
        return v
```
- Validators are methods on the model: co-located with the data they validate
- Much more readable than scattered `if` checks

## Validation vs. parsing
pydantic does both:
- Validation: reject bad data with a clear error
- Parsing / coercion: convert compatible types automatically  
  (`"42"` → `42` for an `int` field; `"true"` → `True` for a `bool` field)

This follows the "parse, don't validate" idea from Alexis King's 2019 essay of that name:
> Parse incoming data into a type with enforced boundary constraints. Internal code can then rely on those constraints as long as later mutation and construction paths preserve them; the static type system alone does not guarantee value validity.

## When to use pydantic
- Configuration loading from files, environment variables
- API request/response models (FastAPI uses pydantic natively)
- Any boundary where untrusted data enters your system
- When you want validation logic co-located with the data model, not scattered across the codebase

## Pydantic v2 features worth knowing

```python
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

class VendorPrice(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    ticker: Annotated[str, Field(min_length=1, max_length=12)]
    trade_date: date
    close: Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=6)]

prices = TypeAdapter(list[VendorPrice]).validate_json(raw_bytes)   # validate a whole JSON array
```

- `strict=True` turns off coercion: `"42"` is no longer accepted for an `int`. Use it where silent conversion would hide a bad feed. Note that strict mode also rejects a date given as a string in Python input, while JSON input still parses ISO dates.
- `extra="forbid"` rejects unknown fields, so a renamed vendor column fails loudly instead of being dropped.
- `TypeAdapter` validates types that are not models, such as `list[VendorPrice]` or `dict[str, int]`.
- v2's core is written in Rust (pydantic-core) and is several times faster than v1, but it still builds a Python object per record. For millions of rows, validate the DataFrame or Arrow table with a vectorized schema check (pandera, Polars or Arrow schemas, or SQL checks) and keep pydantic for configuration, API payloads, and messages.

## Interview questions

1. What is the difference between validation and parsing?
   <details><summary>Answer</summary>

   Validation answers yes or no: is this input acceptable? Parsing converts the input into a typed value that carries the result of the check, so later code does not need to check again. Pydantic does both, which is why its default coercion (`"42"` to `42`) matters: it is convenient for config files and dangerous for data where a wrong type means a broken feed.

   </details>

2. Where do you put runtime validation in a service or pipeline?
   <details><summary>Answer</summary>

   At the boundaries where untrusted data enters: HTTP requests, messages from a queue, vendor files, configuration, and environment variables. Validate once there, then pass typed values inward. Validating again deep inside the code is a sign that the boundary is in the wrong place or that internal code mutates data without preserving its invariants.

   </details>

3. How would you validate ten million rows from a vendor file?
   <details><summary>Answer</summary>

   Not with one pydantic model per row; object creation dominates the run time. Load the file into a DataFrame or Arrow table with an explicit schema, run vectorized checks (types, ranges, nulls, uniqueness), and split failing rows into a quarantine table with the reason. Use pydantic for the file's metadata, configuration, and any small reference payloads.

   </details>
