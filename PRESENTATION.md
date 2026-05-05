# Presentation Script: New Lambda Features for B2B SaaS

## Duration: ~10 minutes

---

## Slide 1: The Customer Scenario (1 min)

"The customer is a B2B SaaS analytics platform. They serve enterprise customers in finance, healthcare, and retail. They process sensitive data — PII, PHI, financial records.

Their three challenges:
1. **Isolation** — regulators require provable separation between tenants
2. **Performance** — analytics workloads need more compute than standard Lambda offers
3. **Reliability** — multi-step data pipelines need to survive failures

Three new Lambda features, all announced at re:Invent 2025, solve all three."

---

## Slide 2: Tenant Isolation Mode (3 min)

"First: Tenant Isolation Mode.

**The old problem:** In a multi-tenant SaaS app, you had two bad choices. Either share one Lambda function across all tenants — which means execution environments are shared, memory is shared, `/tmp` is shared. That's a compliance nightmare for HIPAA and PCI-DSS. Or deploy one function per tenant — which means managing thousands of functions. Operational nightmare.

**The new solution:** Enable `TenantIsolation: ENABLED` on your function. Lambda now guarantees that each tenant's requests run in separate Firecracker microVMs. Same isolation boundary as separate AWS accounts. One function to manage, per-tenant isolation for free.

**What you tell the auditor:** 'Each tenant's compute runs in a dedicated microVM. No shared memory, no shared filesystem, no shared network namespace between tenants.'

**Configuration is one line:**
```yaml
TenantIsolation:
  Mode: ENABLED
```

That's it. Your code doesn't change. Lambda handles the routing."

---

## Slide 3: Lambda Managed Instances (3 min)

"Second: Lambda Managed Instances.

**The old problem:** Standard Lambda maxes out at 10GB memory and 6 vCPUs. For analytics — large dataset aggregation, ML model inference, report generation — you hit the ceiling. The old answer was 'move to ECS or EC2.' But then you're managing infrastructure.

**The new solution:** Lambda Managed Instances lets you run your Lambda function on EC2 instances — up to 32GB memory, 16 vCPUs, Graviton4 processors — while AWS manages everything. Instance lifecycle, OS patching, routing, load balancing, auto-scaling. You just deploy a function.

**The bonus: multi-concurrency.** Standard Lambda processes one request per environment. Managed Instances handle multiple concurrent requests per environment. For I/O-bound analytics queries that spend most of their time waiting on databases, this means:
- Fewer cold starts
- Better resource utilization
- Lower cost

**For this customer:** Real-time dashboard queries stay on standard Lambda (fast, cheap). Heavy analytics — aggregations, ML inference, report generation — run on Managed Instances with 32GB and compute-optimized instances."

---

## Slide 4: Durable Functions (3 min)

"Third: Lambda Durable Functions.

**The old problem:** Analytics platforms have multi-step data pipelines:
1. Ingest data
2. Validate and transform
3. Run analytics model
4. Wait for human approval (compliance review)
5. Generate report
6. Deliver to customer

Before, you needed Step Functions (separate service, ASL language) or custom state management (DynamoDB + SQS + retry logic). If Lambda crashed at step 3, you'd restart from step 1.

**The new solution:** Durable Functions add three primitives to your Lambda code:
- **Steps** — automatic checkpoints. If it crashes at step 3, it resumes from step 3.
- **Waits** — pause execution for up to 1 year. No compute charges while waiting. Perfect for human approvals.
- **Auto-recovery** — failures are retried from the last checkpoint automatically.

**Show the code:**"

```python
@durable
def handler(ctx):
    # Step 1: Ingest (checkpointed)
    @ctx.step("ingest")
    def ingest():
        return fetch_data()
    data = ingest()

    # Step 2: Transform (if crash here, resumes from step 2, not step 1)
    @ctx.step("transform")
    def transform():
        return transform_data(data)
    result = transform()

    # Step 3: Wait for approval (pauses, no cost)
    approval = ctx.wait("compliance-review", timeout="7d")

    # Step 4: Deliver
    @ctx.step("deliver")
    def deliver():
        return generate_report(result)
    deliver()
```

"Compare that to a Step Functions state machine with 50 lines of ASL JSON. This is just Python. Your developers already know how to write this."

---

## Slide 5: All Three Together (1 min)

"The power is combining all three:

- **Real-time API:** Standard Lambda + Tenant Isolation → fast queries, isolated per customer
- **Heavy analytics:** Managed Instances + Tenant Isolation → 32GB compute, still isolated
- **Data pipelines:** Durable Functions + Tenant Isolation → reliable multi-step processing, still isolated

Before: 1000+ functions + ECS cluster + Step Functions + DynamoDB state tracking
After: 3 functions. Zero infrastructure. Full compliance.

The customer gets serverless simplicity AND enterprise-grade isolation AND heavy compute. They don't have to choose anymore."

---

## Anticipated Questions

**Q: What's the cost impact of Tenant Isolation?**
A: Slightly higher than pooled (more execution environments since they're not shared). But significantly cheaper than one-function-per-tenant. And you can use Provisioned Concurrency for premium-tier tenants to eliminate cold starts.

**Q: Can I combine Managed Instances with Tenant Isolation?**
A: Yes. You can enable both on the same function. Each tenant gets isolated environments running on high-memory instances.

**Q: How does Durable Functions compare to Step Functions?**
A: Step Functions is still great for visual workflows, parallel execution, and complex branching. Durable Functions is better when you want to keep everything in code, need simpler linear pipelines, or want to avoid learning ASL. They're complementary — use Step Functions for complex orchestration, Durable Functions for straightforward multi-step processing.

**Q: What about cold starts with Tenant Isolation?**
A: Higher cold start rate since environments aren't shared between tenants. Mitigate with Provisioned Concurrency for your top-tier customers. For Managed Instances, multi-concurrency reduces the number of environments needed overall.

**Q: Is Tenant Isolation just for Lambda, or does it extend to data?**
A: It's compute isolation only. You still need per-tenant data isolation (DynamoDB partition keys, S3 prefixes with KMS, Aurora row-level security). Tenant Isolation ensures the compute layer can't leak data between tenants.
