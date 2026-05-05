"""
DEMO: Lambda Durable Function — Analytics Data Pipeline (Python)

Shows a multi-step analytics pipeline using Lambda Durable Functions.
Each step is automatically checkpointed. If the function crashes,
it resumes from the last successful step.

NOTE: Requires the Lambda Durable Execution SDK for Python.
"""

from aws_lambda_durable import durable, step, wait
import json
from datetime import datetime


@durable
def handler(ctx):
    tenant_id = ctx.event.get("tenantId")
    dataset_id = ctx.event.get("datasetId")

    print(f"[{tenant_id}] Starting analytics pipeline for dataset: {dataset_id}")

    # ─── Step 1: Ingest Data ─────────────────────────────────────
    # If function crashes after this, it won't re-run step 1
    @ctx.step("ingest-data")
    def ingest():
        print(f"[{tenant_id}] Ingesting dataset {dataset_id}...")
        return {
            "records": 50000,
            "size_bytes": 1024 * 1024 * 200,  # 200MB
            "source": f"s3://analytics-{tenant_id}/datasets/{dataset_id}",
        }

    raw_data = ingest()

    # ─── Step 2: Validate & Transform ────────────────────────────
    @ctx.step("transform")
    def transform():
        print(f"[{tenant_id}] Transforming {raw_data['records']} records...")
        return {
            "valid_records": 49500,
            "invalid_records": 500,
            "transformed_at": datetime.utcnow().isoformat(),
        }

    transformed = transform()

    # ─── Step 3: Run Analytics Model ─────────────────────────────
    @ctx.step("analyze")
    def analyze():
        print(f"[{tenant_id}] Running analytics on {transformed['valid_records']} records...")
        return {
            "insights": 12,
            "anomalies": 3,
            "confidence": 0.94,
            "model_version": "v2.3.1",
        }

    results = analyze()

    # ─── Step 4: Wait for Compliance Review ──────────────────────
    # Function PAUSES here. No compute charges while waiting.
    # Resumes when approval callback is received (up to 7 days).
    print(f"[{tenant_id}] Waiting for compliance review...")
    approval = ctx.wait(
        "compliance-review",
        timeout="7d",
        metadata={
            "tenant_id": tenant_id,
            "anomalies_found": results["anomalies"],
            "requires_review": results["anomalies"] > 0,
        },
    )

    if not approval.get("approved"):
        return {"status": "rejected", "reason": approval.get("reason")}

    # ─── Step 5: Generate Report ─────────────────────────────────
    @ctx.step("generate-report")
    def generate_report():
        print(f"[{tenant_id}] Generating report...")
        return {
            "report_id": f"RPT-{int(datetime.utcnow().timestamp())}",
            "format": "PDF",
            "pages": 24,
            "delivered_to": f"s3://reports-{tenant_id}/",
        }

    report = generate_report()

    # ─── Step 6: Notify Customer ─────────────────────────────────
    @ctx.step("notify")
    def notify():
        print(f"[{tenant_id}] Notifying customer...")
        # Send SNS/SES notification

    notify()

    return {
        "status": "complete",
        "tenant_id": tenant_id,
        "report_id": report["report_id"],
        "pipeline": {
            "records_processed": transformed["valid_records"],
            "insights_generated": results["insights"],
            "anomalies_detected": results["anomalies"],
        },
    }
