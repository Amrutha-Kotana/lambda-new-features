"""
DEMO: Lambda with Tenant Isolation Mode (Python)

This function processes analytics queries for different tenants.
With Tenant Isolation Mode enabled, Lambda guarantees each tenant's
requests run in separate execution environments.

The code itself doesn't change — isolation is handled by the platform.
What changes is the deployment configuration:
    TenantIsolation:
      Mode: ENABLED
"""

import json
import time
import random


def handler(event, context):
    # The tenantId comes from the authorizer or event
    # Lambda uses this to route to an isolated execution environment
    tenant_id = event.get("requestContext", {}).get("authorizer", {}).get("tenantId") or event.get("tenantId")

    print(f"Processing request for tenant: {tenant_id}")
    print(f"Execution environment is DEDICATED to this tenant")
    print(f"No other tenant's data has ever been in this environment's memory")

    # Your normal business logic — nothing changes here
    result = process_analytics_query(tenant_id, event.get("body"))

    return {
        "statusCode": 200,
        "body": json.dumps({
            "tenantId": tenant_id,
            "result": result,
            "isolation": "This response was processed in an isolated environment",
        }),
    }


def process_analytics_query(tenant_id, query):
    """Simulate analytics processing"""
    return {
        "query_id": f"Q-{int(time.time())}",
        "tenant": tenant_id,
        "metrics": {
            "revenue": round(random.random() * 1000000, 2),
            "users": random.randint(1000, 10000),
            "conversion_rate": f"{round(random.random() * 5, 2)}%",
        },
        "processed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
