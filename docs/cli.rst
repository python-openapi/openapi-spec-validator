CLI (Command Line Interface)
============================

.. md-tab-set::

   .. md-tab-item:: Executable

      Straight forward way:

      .. code-block:: bash

         openapi-spec-validator openapi.yaml

      pipes way:

      .. code-block:: bash

         cat openapi.yaml | openapi-spec-validator -

   .. md-tab-item:: Docker

      .. code-block:: bash

         docker run -v path/to/openapi.yaml:/openapi.yaml --rm pythonopenapi/openapi-spec-validator /openapi.yaml

      Show all validation errors:

      .. code-block:: bash

         docker run -v path/to/openapi.yaml:/openapi.yaml --rm pythonopenapi/openapi-spec-validator --validation-errors all /openapi.yaml

      Show all validation errors and all subschema details:

      .. code-block:: bash

         docker run -v path/to/openapi.yaml:/openapi.yaml --rm pythonopenapi/openapi-spec-validator --validation-errors all --subschema-errors all /openapi.yaml

   .. md-tab-item:: Python interpreter

      .. code-block:: bash

         python -m openapi_spec_validator openapi.yaml

.. code-block:: text

   usage: openapi-spec-validator [-h] [--subschema-errors {best-match,all}]
                                 [--validation-errors {first,all}]
                                 [--output-format {text,json}]
                                 [--errors {best-match,all}]
                                 [--schema {detect,2.0,3.0,3.1,3.2}] [--version]
                                 file [file ...]
   
   positional arguments:
     file                  Validate specified file(s).
   
   options:
     -h, --help            show this help message and exit
     --subschema-errors {best-match,all}
                           Control subschema error details. Defaults to "best-match",
                           use "all" to get all subschema errors.
     --validation-errors {first,all}
                           Control validation errors count. Defaults to "first",
                           use "all" to get all validation errors.
     --output-format {text,json}
                           Output format (default: text). JSON emits one object
                           per line.
     --errors {best-match,all}, --error {best-match,all}
                           Deprecated alias for --subschema-errors.
     --schema {detect,2.0,3.0,3.1,3.2}
                           OpenAPI schema version (default: detect).
     --version             show program's version number and exit

Legacy note:
   ``--errors`` / ``--error`` are deprecated and emit warnings by default.
   Set ``OPENAPI_SPEC_VALIDATOR_WARN_DEPRECATED=0`` to silence warnings.

JSON output
-----------

Use ``--output-format json`` to read validation results in CI.

.. code-block:: bash

   openapi-spec-validator --output-format json --validation-errors all openapi.yaml

Stdout contains one JSON object per line, in input order. Each object has a
``filename`` (or ``stdin`` for standard input) and a ``status``.
For example, a document with an empty ``info`` object might produce:

.. code-block:: json

   {"filename":"openapi.yaml","status":"invalid","errors":[{"path":["info"],"message":"'title' is a required property"},{"path":["info"],"message":"'version' is a required property"}]}

* ``valid`` has an empty ``errors`` array.
* ``invalid`` has one or more validation errors in ``errors``. Each error
  contains a ``message`` from the validator and a ``path`` to the reported
  location. Path components are strings or integers. An empty path means
  the error is at the root or the validator supplied no location.
* ``read_error`` and ``error`` report read or parse failures and unexpected
  validation failures, respectively. The top-level ``message`` contains
  the exception text.

``--validation-errors`` selects the first error or all errors per input.
When the backend provides subschema details, the selected details appear
in the error's ``subschema_errors`` array. Each detail has a ``path`` and a
``message``. Use ``--subschema-errors all`` to get all immediate subschema
details, or use the default ``best-match`` to get one. Error messages and
available details can vary by validation backend.

The command stops at the first failing input. Exit codes are 0 for success,
1 for read or validation failures, and 2 for unexpected validation failures
or argument errors. Warnings and argument errors go to stderr.
``--help`` and ``--version`` still print text.

Performance note:
   You can tune resolved-path caching with
   ``OPENAPI_SPEC_VALIDATOR_RESOLVED_CACHE_MAXSIZE``.
   Default is ``128``; set ``0`` to disable.

   You can also select schema validator backend with
   ``OPENAPI_SPEC_VALIDATOR_SCHEMA_VALIDATOR_BACKEND``
   (``auto``/``jsonschema``/``jsonschema-rs``).
