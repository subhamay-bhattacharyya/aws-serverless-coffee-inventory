"""
AWS Lambda handler: GET a single inventory item by coffeeId.

Entry point: index.handler
Runtime:     Python 3.12. Uses the shared Lambda layer for structured_logging and
             common.dynamodb.

The response returns every attribute stored on the item, so attributes can be
added to or removed from the DynamoDB table without changing this code.
"""

import json
from decimal import Decimal
from typing import Any

from structured_logging import get_env_var_or_raise, inject_lambda_context, logger
from common.dynamodb import get_item

# Partition key of the inventory table. Change this if the key name changes.
KEY_ATTRIBUTE = "coffeeId"

# Attributes to return from the item. Set a flag to False to leave that attribute out
# of the response; attributes missing from this map are never returned.
ATTRIBUTES_TO_FETCH = {
    "coffeeId": True,
    "allergens": True,
    "category": True,
    "lastRestocked": True,
    "leadTimeDays": True,
    "origin": True,
    "productName": True,
    "quantityOnHand": True,
    "reorderLevel": True,
    "roast": True,
    "size": True,
    "sku": True,
    "status": True,
    "storeLocation": True,
    "supplier": True,
    "unitCost": True,
    "unitPrice": True,
}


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
            "Access-Control-Allow-Methods": "OPTIONS,GET",
            "Access-Control-Allow-Headers": "Content-Type",
        },
        "body": json.dumps(body, default=_json_default),
    }


@inject_lambda_context
def handler(event, _context):
    """
    Lambda entry point.

    Args:
        event:   API Gateway HTTP API payload. Expects ?coffeeId=<id> in the query string.
        _context: Runtime context object (request id, remaining time, etc.).

    Returns:
        An API Gateway proxy response. The body is the full item as stored in DynamoDB.
    """
    logger.info("Received event", extra={"event": event})

    try:
        coffee_id = (event.get("queryStringParameters") or {}).get(KEY_ATTRIBUTE, "")

        if not coffee_id:
            raise ValueError(f"{KEY_ATTRIBUTE} is required in the event payload")

        item = get_item(DYNAMODB_TABLE_NAME, {KEY_ATTRIBUTE: coffee_id})
        if item is None:
            return _response(
                404, {"error": f"No item found for {KEY_ATTRIBUTE}: {coffee_id}"}
            )

        picked = {
            name: item[name]
            for name, wanted in ATTRIBUTES_TO_FETCH.items()
            if wanted and name in item
        }

        logger.info("Fetched item", extra={KEY_ATTRIBUTE: coffee_id})
        return _response(200, picked)

    except ValueError as exc:
        # Expected, client-side problem (bad input).
        logger.warning("Validation error: %s", exc)
        return _response(400, {"error": str(exc)})

    except Exception:  # pylint: disable=broad-exception-caught
        # Unexpected failure: log the full traceback and return a generic 500.
        logger.exception("Unhandled error")
        return _response(500, {"error": "Internal server error"})
