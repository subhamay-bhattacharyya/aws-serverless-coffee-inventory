"""
AWS Lambda handler: PUT /inventory/{coffeeId}. Updates attributes of an existing item.

Entry point: index.handler
Runtime:     Python 3.12. Uses the shared Lambda layer for structured_logging and
             common.dynamodb.

The request body is a JSON object with the attributes to set. Attributes not in the
body are left unchanged. coffeeId is taken from the path and cannot be changed.
"""

import base64
import json
from decimal import Decimal
from typing import Any

from structured_logging import get_env_var_or_raise, inject_lambda_context, logger
from common.dynamodb import get_item, update_item

# Partition key of the inventory table. Change this if the key name changes.
KEY_ATTRIBUTE = "coffeeId"


def _get_table_name() -> str:
    """Read DYNAMODB_TABLE_NAME from the JSON stored in the CUSTOM environment variable."""
    custom = json.loads(get_env_var_or_raise("CUSTOM"))
    table_name = custom.get("DYNAMODB_TABLE_NAME")
    if not table_name:
        raise ValueError("DYNAMODB_TABLE_NAME is missing from CUSTOM")
    return table_name


# Read at module load so a misconfigured environment fails on cold start.
DYNAMODB_TABLE_NAME = _get_table_name()


def _json_default(value: Any) -> Any:
    """Convert DynamoDB numbers (Decimal) to int or float so json.dumps can encode them."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _response(status_code: int, body: dict) -> dict:
    """Build an API Gateway-compatible proxy response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "OPTIONS,GET,POST,PUT,DELETE",
            "Access-Control-Allow-Headers": "Content-Type",
        },
        "body": json.dumps(body, default=_json_default),
    }


def _parse_body(event: dict) -> dict:
    """Return the request body as a dict. Numbers are parsed as Decimal for DynamoDB."""
    body = event.get("body")
    if not body:
        raise ValueError("request body is required")
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    try:
        data = json.loads(body, parse_float=Decimal)
    except json.JSONDecodeError as exc:
        raise ValueError(f"request body is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("request body must be a JSON object")
    return data


@inject_lambda_context
def handler(event, _context):
    """
    Lambda entry point.

    Args:
        event:   API Gateway HTTP API payload. coffeeId comes from the path,
                 the attributes to update come from a JSON object body.
        _context: Runtime context object (request id, remaining time, etc.).

    Returns:
        An API Gateway proxy response. 200 with the updated item, 404 if it does not exist.
    """
    logger.info("Received event", extra={"event": event})

    try:
        coffee_id = (event.get("pathParameters") or {}).get(KEY_ATTRIBUTE, "")
        if not coffee_id:
            raise ValueError(f"{KEY_ATTRIBUTE} is required in the path")

        updates = _parse_body(event)
        updates.pop(KEY_ATTRIBUTE, None)  # the key cannot be changed
        if not updates:
            raise ValueError(
                "request body must include at least one attribute to update"
            )

        if get_item(DYNAMODB_TABLE_NAME, {KEY_ATTRIBUTE: coffee_id}) is None:
            return _response(
                404, {"error": f"No item found for {KEY_ATTRIBUTE}: {coffee_id}"}
            )

        updated = update_item(DYNAMODB_TABLE_NAME, {KEY_ATTRIBUTE: coffee_id}, updates)

        logger.info(
            "Updated item",
            extra={KEY_ATTRIBUTE: coffee_id, "attributes": list(updates)},
        )
        return _response(200, updated)

    except ValueError as exc:
        # Expected, client-side problem (bad input).
        logger.warning("Validation error: %s", exc)
        return _response(400, {"error": str(exc)})

    except Exception:  # pylint: disable=broad-exception-caught
        # Unexpected failure: log the full traceback and return a generic 500.
        logger.exception("Unhandled error")
        return _response(500, {"error": "Internal server error"})
