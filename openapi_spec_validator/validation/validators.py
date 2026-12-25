"""OpenAPI spec validator validation validators module."""

import logging
import warnings
from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import Mapping
from typing import Any
from typing import cast

from jsonschema.exceptions import ValidationError
from jsonschema.protocols import Validator
from jsonschema_path.handlers import default_handlers
from jsonschema_path.paths import SchemaPath

from openapi_spec_validator.schemas import openapi_v2_schema_validator
from openapi_spec_validator.schemas import openapi_v30_schema_validator
from openapi_spec_validator.schemas import openapi_v31_schema_validator
from openapi_spec_validator.schemas import openapi_v32_schema_validator
from openapi_spec_validator.schemas.types import AnySchema
from openapi_spec_validator.settings import OpenAPISpecValidatorSettings
from openapi_spec_validator.validation import keywords
from openapi_spec_validator.validation.caches import CachedIterable
from openapi_spec_validator.validation.decorators import unwraps_iter
from openapi_spec_validator.validation.decorators import wraps_cached_iter
from openapi_spec_validator.validation.decorators import wraps_errors
from openapi_spec_validator.validation.exceptions import OpenAPIValidationError
from openapi_spec_validator.validation.registries import (
    KeywordValidatorRegistry,
)

log = logging.getLogger(__name__)


def _normalize_int_keys(
    value: Any,
    collisions: list[str],
    _seen: set[int] | None = None,
) -> Any:
    """Convert integer mapping keys to strings.

    YAML loaders parse unquoted response codes such as ``200:`` as
    integer keys, while the JSON form of the same document has string
    keys. Normalizing restores the JSON form before validation, so
    pattern matching on keys does not raise ``TypeError``. The input
    is not mutated, and unchanged values keep their identity.
    """
    if _seen is None:
        _seen = set()
    if isinstance(value, Mapping):
        if id(value) in _seen:
            return value
        _seen.add(id(value))
        normalized: dict[Any, Any] = {}
        changed = False
        for key, item in value.items():
            new_key = str(key) if type(key) is int else key
            new_item = _normalize_int_keys(item, collisions, _seen)
            if new_key in normalized:
                # The source mapping cannot hold duplicate keys, so
                # this collision comes from integer key conversion.
                collisions.append(str(new_key))
                changed = True
                continue
            normalized[new_key] = new_item
            if new_key != key or new_item is not item:
                changed = True
        _seen.discard(id(value))
        return normalized if changed else value
    if isinstance(value, (list, tuple)):
        if id(value) in _seen:
            return value
        _seen.add(id(value))
        items = [
            _normalize_int_keys(item, collisions, _seen) for item in value
        ]
        _seen.discard(id(value))
        if all(new is old for new, old in zip(items, value)):
            return value
        return type(value)(items)
    return value


class SpecValidator:
    resolver_handlers = default_handlers
    keyword_validators: Mapping[str, type[keywords.KeywordValidator]] = {
        "__root__": keywords.RootValidator,
    }
    root_keywords: list[str] = []
    schema_validator: Validator = NotImplemented

    def __init__(
        self,
        schema: AnySchema,
        base_uri: str = "",
        spec_url: str | None = None,
    ) -> None:
        if spec_url is not None:
            warnings.warn(
                "spec_url parameter is deprecated. " "Use base_uri instead.",
                DeprecationWarning,
                stacklevel=2,
            )
            base_uri = spec_url
        self.base_uri = base_uri

        self._key_collisions: list[str] = []
        if isinstance(schema, SchemaPath):
            raw_schema = schema.read_value()
            normalized = _normalize_int_keys(raw_schema, self._key_collisions)
            if normalized is raw_schema:
                self.schema_path = schema
                self.schema = raw_schema
            else:
                settings = OpenAPISpecValidatorSettings()
                self.schema = normalized
                self.schema_path = SchemaPath.from_dict(
                    self.schema,
                    base_uri=self.base_uri or schema.base_uri,
                    handlers=self.resolver_handlers,
                    resolved_cache_maxsize=settings.resolved_cache_maxsize,
                )
        else:
            settings = OpenAPISpecValidatorSettings()
            self.schema = _normalize_int_keys(schema, self._key_collisions)
            self.schema_path = SchemaPath.from_dict(
                self.schema,
                base_uri=self.base_uri,
                handlers=self.resolver_handlers,
                resolved_cache_maxsize=settings.resolved_cache_maxsize,
            )

        self.keyword_validators_registry = KeywordValidatorRegistry(
            self.keyword_validators
        )
        self._cached_errors: CachedIterable[ValidationError] | None = None

    def validate(self) -> None:
        for err in self.iter_errors():
            raise err

    def is_valid(self) -> bool:
        error = next(self.iter_errors(), None)
        return error is None

    @property
    def root_validator(self) -> keywords.RootValidator:
        return cast(
            keywords.RootValidator,
            self.keyword_validators_registry["__root__"],
        )

    @wraps_cached_iter
    @wraps_errors
    def _iter_errors(self) -> Iterator[ValidationError]:
        for key in getattr(self, "_key_collisions", []):
            yield OpenAPIValidationError(
                f"Duplicate key {key!r} after converting integer "
                "keys to strings"
            )

        yield from self.schema_validator.iter_errors(self.schema)

        yield from self.root_validator(self.schema_path)

    @unwraps_iter
    def iter_errors(self) -> Iterable[ValidationError]:
        cached_errors = getattr(self, "_cached_errors", None)
        if cached_errors is None:
            cached_errors = self._iter_errors()
            self._cached_errors = cached_errors
        return cached_errors


class OpenAPIV2SpecValidator(SpecValidator):
    schema_validator = openapi_v2_schema_validator
    keyword_validators = {
        "__root__": keywords.RootValidator,
        "components": keywords.ComponentsValidator,
        "default": keywords.OpenAPIV30ValueValidator,
        "operation": keywords.OperationValidator,
        "parameter": keywords.OpenAPIV2ParameterValidator,
        "parameters": keywords.ParametersValidator,
        "paths": keywords.PathsValidator,
        "path": keywords.PathValidator,
        "response": keywords.OpenAPIV2ResponseValidator,
        "responses": keywords.ResponsesValidator,
        "schema": keywords.OpenAPIV30SchemaValidator,
        "schemas": keywords.SchemasValidator,
        "tags": keywords.TagsValidator,
    }
    root_keywords = ["paths", "components"]


class OpenAPIV30SpecValidator(SpecValidator):
    schema_validator = openapi_v30_schema_validator
    keyword_validators = {
        "__root__": keywords.RootValidator,
        "components": keywords.ComponentsValidator,
        "content": keywords.ContentValidator,
        "default": keywords.OpenAPIV30ValueValidator,
        "mediaType": keywords.MediaTypeValidator,
        "operation": keywords.OperationValidator,
        "parameter": keywords.ParameterValidator,
        "parameters": keywords.ParametersValidator,
        "paths": keywords.OpenAPIV3PathsValidator,
        "path": keywords.PathValidator,
        "response": keywords.OpenAPIV3ResponseValidator,
        "responses": keywords.ResponsesValidator,
        "schema": keywords.OpenAPIV30SchemaValidator,
        "schemas": keywords.SchemasValidator,
        "tags": keywords.TagsValidator,
    }
    root_keywords = ["paths", "components"]


class OpenAPIV31SpecValidator(SpecValidator):
    schema_validator = openapi_v31_schema_validator
    keyword_validators = {
        "__root__": keywords.RootValidator,
        "components": keywords.ComponentsValidator,
        "content": keywords.ContentValidator,
        "default": keywords.OpenAPIV31ValueValidator,
        "mediaType": keywords.MediaTypeValidator,
        "operation": keywords.OperationValidator,
        "parameter": keywords.ParameterValidator,
        "parameters": keywords.ParametersValidator,
        "paths": keywords.OpenAPIV3PathsValidator,
        "path": keywords.PathValidator,
        "response": keywords.OpenAPIV3ResponseValidator,
        "responses": keywords.ResponsesValidator,
        "schema": keywords.OpenAPIV31SchemaValidator,
        "schemas": keywords.SchemasValidator,
        "tags": keywords.TagsValidator,
    }
    root_keywords = ["paths", "components"]


class OpenAPIV32SpecValidator(SpecValidator):
    schema_validator = openapi_v32_schema_validator
    keyword_validators = {
        "__root__": keywords.RootValidator,
        "components": keywords.ComponentsValidator,
        "content": keywords.ContentValidator,
        "default": keywords.OpenAPIV32ValueValidator,
        "mediaType": keywords.MediaTypeValidator,
        "operation": keywords.OperationValidator,
        "parameter": keywords.ParameterValidator,
        "parameters": keywords.ParametersValidator,
        "paths": keywords.OpenAPIV3PathsValidator,
        "path": keywords.OpenAPIV32PathValidator,
        "response": keywords.OpenAPIV3ResponseValidator,
        "responses": keywords.ResponsesValidator,
        "schema": keywords.OpenAPIV32SchemaValidator,
        "schemas": keywords.SchemasValidator,
        "tags": keywords.OpenAPIV32TagsValidator,
    }
    root_keywords = ["paths", "components"]
