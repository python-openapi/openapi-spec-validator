import pytest

from openapi_spec_validator import validate
from openapi_spec_validator.validation.exceptions import OpenAPIValidationError


def make_spec(version, path):
    return {
        "openapi": version,
        "info": {"title": "Test API", "version": "1.0.0"},
        "paths": {
            path: {
                "get": {
                    "responses": {
                        "200": {"description": "OK"},
                    },
                },
            },
        },
    }


@pytest.mark.parametrize("version", ["3.0.0", "3.1.0"])
def test_query_string_in_path_is_rejected(version):
    with pytest.raises(OpenAPIValidationError, match="query string"):
        validate(make_spec(version, "/rest?method=x"))


@pytest.mark.parametrize("version", ["3.0.0", "3.1.0"])
def test_plain_path_is_valid(version):
    validate(make_spec(version, "/rest"))
