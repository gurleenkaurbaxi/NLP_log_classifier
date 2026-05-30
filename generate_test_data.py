import random, csv
from datetime import datetime, timedelta

random.seed(42)

def rand_ts():
    base = datetime(2025, 11, 1)
    return base + timedelta(seconds=random.randint(0, 60 * 24 * 3600))

def iso_ts(dt):    return dt.strftime("%Y-%m-%d %H:%M:%S") + f".{random.randint(0,999):03d}"
def iso_z(dt):     return dt.strftime("%Y-%m-%dT%H:%M:%S") + f".{random.randint(0,999):03d}Z"
def slash_ts(dt):  return dt.strftime("%Y/%m/%d %H:%M:%S")
def syslog_ts(dt): return dt.strftime("%b %d %Y %H:%M:%S")

def rand_ip():     return f"{random.randint(10,203)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"
def rand_session(): return "sess_" + "".join(random.choices("abcdef0123456789", k=10))
def rand_req():     return "req-"  + "".join(random.choices("abcdef0123456789", k=12))
def rand_trace():   return "trace-"+ "".join(random.choices("abcdef0123456789", k=8))

# ─────────────────────────────────────────────────────────────────────────────
#  BATCH 1 SOURCES
# ─────────────────────────────────────────────────────────────────────────────

# 1. Salesforce-CRM  →  syslog / C-daemon style  →  BERT (security alerts)
def gen_salesforce(n=167):
    modules  = ["ThreatDetectionService", "FirewallManager", "AccessControlLayer",
                "AuditLogger", "SessionGuard", "RateLimiter"]
    rules    = ["BRUTE_FORCE_DETECTED", "GEO_BLOCK_TRIGGERED", "RATE_LIMIT_EXCEEDED",
                "IDS_SIGNATURE_MATCH", "ANOMALY_SCORE_HIGH", "SQL_INJECTION_ATTEMPT"]
    messages = [
        lambda: f"IP {rand_ip()} blocked due to potential attack",
        lambda: f"Multiple failed login attempts detected for user {random.randint(1000,9999)}",
        lambda: f"Unauthorized access attempt to admin panel from IP {rand_ip()}",
        lambda: f"Admin access escalation detected for user {random.randint(1000,9999)}",
        lambda: f"Brute force attack detected on SSH port 22 from IP {rand_ip()}",
        lambda: f"IP {rand_ip()} flagged for repeated port scanning activity",
        lambda: f"Suspicious login from unrecognized device for user {random.randint(1000,9999)}",
        lambda: f"DDoS mitigation triggered: {random.randint(5000,50000)} req/s from {rand_ip()}/24",
        lambda: f"SSL certificate for sfdc-org-{random.randint(1,9)}.internal expires in {random.randint(1,30)} days",
        lambda: f"Privilege escalation blocked for service account svc_{random.randint(100,999)}",
    ]
    rows = []
    for _ in range(n):
        dt  = rand_ts(); mod = random.choice(modules); pid = random.randint(1000,9999)
        lvl = random.choice(["ERROR", "WARN", "CRITICAL"])
        msg = random.choice(messages)()
        rule= random.choice(rules); thr = random.randint(10,5000)
        host= f"sfdc-prod-{random.randint(1,6):02d}"
        raw = f"{syslog_ts(dt)} {host} {mod}[{pid}]: [{lvl}] {msg} -- rule={rule} threshold={thr}/min"
        rows.append(("Salesforce-CRM", raw))
    return rows

# 2. SAP-BillingEngine  →  Java Spring Boot style  →  Regex (user actions / system notifications)
def gen_sap_billing(n=167):
    modules  = ["PaymentProcessorService", "InvoiceGenerationBean", "UserAccountManager",
                "SubscriptionLifecycleService", "TaxCalculationModule", "RefundOrchestrator"]
    messages = [
        lambda: f"User User{random.randint(1000,9999)} logged in.",
        lambda: f"User User{random.randint(1000,9999)} logged out.",
        lambda: f"Account with ID {random.randint(1000,9999)} created by Admin.",
        lambda: f"System updated to version {random.randint(4,7)}.{random.randint(0,9)}.{random.randint(0,9)}",
        lambda: "System reboot initiated by user SystemScheduler.",
        lambda: f"Payment invoice #{random.randint(10000,99999)} processed for customer {random.randint(1000,9999)}.",
        lambda: f"User User{random.randint(1000,9999)} password reset completed.",
        lambda: f"Account with ID {random.randint(1000,9999)} created by SuperAdmin.",
        lambda: f"Subscription tier upgraded for account {random.randint(1000,9999)} to Enterprise.",
        lambda: f"Tax recalculation triggered for fiscal period Q{random.randint(1,4)}-2025.",
    ]
    rows = []
    for _ in range(n):
        dt  = rand_ts(); mod = random.choice(modules)
        thr = f"http-nio-8443-exec-{random.randint(1,32)}"
        uid = random.randint(1000,9999); lat = random.randint(4,600)
        msg = random.choice(messages)()
        ip  = rand_ip(); sid = rand_session()
        raw = (f"{iso_ts(dt)} [INFO ] [{thr}] com.sap.billing.service.{mod} - "
               f"{msg} [ip={ip}, session={sid}, latency={lat}ms]")
        rows.append(("SAP-BillingEngine", raw))
    return rows

# 3. Oracle-Siebel  →  Enterprise Java EE style  →  LLM (workflow errors + deprecations)
def gen_oracle_siebel(n=166):
    modules = ["WorkflowEngine.OpportunityProcessor", "QuoteEngine.PricingModule",
               "CRMCore.EscalationManager", "ContractLifecycle.RenewalService",
               "CampaignEngine.LeadDispatcher", "SupportModule.TicketOrchestrator"]
    wf_errors = [
        "Opportunity close workflow for deal ID {id} failed due to missing approval signatures.",
        "Quote generation aborted for RFQ ID {id} because pricing rules returned no valid configuration.",
        "Case escalation for ticket ID {id} failed because the assigned support agent is no longer active.",
        "Contract renewal for account ID {id} failed due to expired digital signature certificate.",
        "Lead assignment workflow failed for campaign ID {id} as territory rules returned ambiguous match.",
        "Invoice generation process aborted for order ID {id} due to invalid tax calculation module.",
        "SLA breach notification failed for case ID {id} because the escalation matrix is misconfigured.",
        "Customer merge operation for account IDs {id} and {id2} failed due to duplicate key violation.",
        "Data sync job for Siebel-SAP integration failed for batch ID {id} after 3 retries.",
        "Auto-assignment of service request {id} failed as no eligible agents matched the skill criteria.",
    ]
    deprecations = [
        "The 'SiebelCTI' adapter is deprecated. Migrate to 'OmniChannel-CTI v3' by Q1 2026.",
        "The 'QuoteTemplateEngine v1' will be retired in Siebel 22.x. Use 'CPQ-Cloud' going forward.",
        "The 'LegacyLeadRouter' module is no longer supported. Transition to 'AI-LeadScoring v2'.",
        "Warning: 'SiebelMobileOffline' sync protocol is deprecated. Use 'CX-Mobile SDK' instead.",
        "The 'CRMAnalyticsConnector v1' will be decommissioned on Mar 31 2026. Upgrade to v3.",
        "The 'OracleEBS-CRMBridge' integration is being phased out. Use 'Fusion-CRM API' instead.",
        "The 'SiebelWorkflowDesigner' module will be retired in version 23.0. Migrate to 'Process Cloud'.",
        "The 'BatchLeadImporter v2' API is deprecated. Use 'BulkAPI 2.0' for lead ingestion.",
    ]
    rows = []
    for _ in range(n):
        dt  = rand_ts(); ms = random.randint(0,999)
        mod = random.choice(modules); thr = f"Thread-{random.randint(1,64)}"
        lvl = random.choice(["ERROR", "CRITICAL", "WARN"])
        if random.random() < 0.5:
            tmpl = random.choice(wf_errors)
            core = tmpl.replace("{id}", str(random.randint(1000,9999))).replace("{id2}", str(random.randint(1000,9999)))
            cls  = mod.split(".")[-1]
            trace= f"at {cls}.execute({cls}.java:{random.randint(100,999)})"
            raw  = f"[{iso_ts(dt)},{ms}] [{lvl}] [OracleSiebel.{mod}] [{thr}] {core} -- {trace}"
        else:
            core = random.choice(deprecations)
            raw  = f"[{iso_ts(dt)},{ms}] [{lvl}] [OracleSiebel.{mod}] [{thr}] {core}"
        rows.append(("Oracle-Siebel", raw))
    return rows

# ─────────────────────────────────────────────────────────────────────────────
#  BATCH 2 SOURCES
# ─────────────────────────────────────────────────────────────────────────────

# 4. Workday-HRM  →  API Gateway access-log style  →  BERT (HTTP logs)
def gen_workday(n=167):
    methods   = ["GET","POST","PUT","DELETE","PATCH"]
    endpoints = ["/api/v2/workers","/api/v2/payroll/runs","/api/v2/time-off/requests",
                 "/api/v2/compensation/plans","/api/v2/org-chart","/api/v2/talent/reviews",
                 "/api/v2/benefits/enrollments","/api/v2/positions","/api/v2/contracts"]
    codes     = [200,200,200,201,204,301,400,401,403,404,422,500,502,503]
    ua_list   = ["WorkdayMobileApp/5.12","Mozilla/5.0","PostmanRuntime/7.36",
                 "python-requests/2.31","okhttp/4.12.0","curl/8.4.0"]
    rows = []
    for _ in range(n):
        dt   = rand_ts(); m = random.choice(methods); ep = random.choice(endpoints)
        code = random.choice(codes); ln = random.randint(0,16384); t = random.uniform(0.005,4.2)
        gw   = f"wday-api-gw-prod-{random.randint(1,4):02d}"
        ua   = random.choice(ua_list); rid = rand_req(); tid = rand_trace()
        raw  = (f"{slash_ts(dt)} | INFO | {gw} | {m} {ep} HTTP/1.1 RCODE  {code} "
                f"len: {ln} time: {t:.7f} | client={rand_ip()} | ua={ua} | req_id={rid} | trace={tid}")
        rows.append(("Workday-HRM", raw))
    return rows

# 5. Snowflake-DataWarehouse  →  Python/Airflow worker style  →  Regex (system notifications)
def gen_snowflake(n=167):
    modules = ["SnapshotService","DataIngestionPipeline","QueryOptimizer",
               "StorageCompactionJob","ClusterAutoScaler","ReplicationManager"]
    datasets = ["sales_fact","customer_dim","inventory_staging","finance_ledger",
                "clickstream_raw","ml_feature_store","audit_log_archive","hr_transactions"]
    messages = [
        lambda: f"File {random.choice(datasets)}_{random.randint(1000,9999)}.parquet uploaded successfully by user User{random.randint(100,999)}.",
        lambda: "Backup completed successfully.",
        lambda: f"Backup started at {rand_ts().strftime('%Y-%m-%d %H:%M:%S')}",
        lambda: "Disk cleanup completed successfully.",
        lambda: f"Backup ended at {rand_ts().strftime('%Y-%m-%d %H:%M:%S')}",
        lambda: f"File {random.choice(datasets)}_export_{random.randint(1000,9999)}.csv uploaded successfully by user User{random.randint(100,999)}.",
        lambda: f"Cluster auto-scaling triggered: nodes {random.randint(2,8)} → {random.randint(8,32)} for warehouse WH_{random.randint(1,9)}.",
        lambda: f"Query cache warmed for schema '{random.choice(datasets).split('_')[0]}'. Hit rate: {random.randint(60,99)}%.",
        lambda: "System reboot initiated by user SystemScheduler.",
        lambda: f"System updated to version {random.randint(7,9)}.{random.randint(0,9)}.{random.randint(0,9)}",
    ]
    rows = []
    for _ in range(n):
        dt  = rand_ts(); mod = random.choice(modules)
        wkr = f"sf-compute-worker-{random.randint(1,16):02d}"
        msg = random.choice(messages)()
        jid = f"dag_{random.randint(1000,9999)}"; ela = random.randint(1,1800)
        raw = (f"[{iso_z(dt)}] [INFO] {wkr} - snowflake.{mod.lower()}.{mod} - "
               f"{msg} job_id={jid} elapsed={ela}s status=SUCCESS")
        rows.append(("Snowflake-DataWarehouse", raw))
    return rows

# 6. PeopleSoft-ERP  →  Enterprise legacy style  →  LLM (workflow errors + deprecations)
def gen_peoplesoft(n=166):
    modules = ["ERPCore.PurchaseOrderProcessor","FinanceModule.GLReconciliationService",
               "HCMCore.PayrollBatchEngine","SupplyChain.VendorInvoiceProcessor",
               "AssetManagement.DepreciationScheduler","BudgetModule.ForecastingEngine"]
    wf_errors = [
        "Purchase order approval workflow for PO ID {id} failed due to missing budget owner authorization.",
        "General ledger reconciliation failed for period {id} due to unmatched journal entries.",
        "Payroll batch processing aborted for pay group {id} because tax tables are not updated for Q4.",
        "Vendor invoice matching failed for invoice ID {id} due to 3-way match discrepancy.",
        "Asset depreciation schedule for asset group {id} failed due to invalid cost basis configuration.",
        "Budget forecast rollup failed for cost center {id} due to missing intercompany eliminations.",
        "Employee onboarding workflow for worker ID {id} failed as position ID is already occupied.",
        "Year-end close process failed for ledger ID {id} due to open items in suspense account.",
        "Expense report approval for report ID {id} failed because approver hierarchy is broken.",
        "Inventory valuation batch for warehouse {id} failed due to negative on-hand quantities.",
    ]
    deprecations = [
        "The 'PSQuery-BatchExporter' tool is deprecated. Migrate to 'Analytics-CloudExport v2'.",
        "The 'PeopleSoft Portal v8' integration will be retired in PeopleTools 8.60. Use 'Fluid UI'.",
        "Warning: 'COBOL-PayrollEngine' is being phased out. Transition to 'HCM-PayrollCloud' by 2026.",
        "The 'EDI-TransactionSet 810' adapter is deprecated. Switch to 'API-FinancialGateway v3'.",
        "The 'PS-nVision Report Writer' will be decommissioned in Q2 2026. Use 'Oracle-Analytics Cloud'.",
        "The 'PeopleSoft-XMLPublisher' module is end-of-life. Migrate to 'BI-Publisher Online'.",
        "The 'Integration Broker v1' messaging system is deprecated. Move to 'REST-IntegrationHub'.",
        "Warning: 'App Engine batch framework AE_PAYROLL' will be retired. Use 'Process Scheduler 2.0'.",
    ]
    rows = []
    for _ in range(n):
        dt  = rand_ts(); ms = random.randint(0,999)
        mod = random.choice(modules); thr = f"PIA-Thread-{random.randint(1,128)}"
        lvl = random.choice(["ERROR","CRITICAL","WARN","WARNING"])
        if random.random() < 0.5:
            tmpl = random.choice(wf_errors)
            core = tmpl.replace("{id}", str(random.randint(1000,9999)))
            cls  = mod.split(".")[-1]
            trace= f"at {cls}.run({cls}.java:{random.randint(100,999)})"
            raw  = f"[{iso_ts(dt)},{ms}] [{lvl}] [PeopleSoft.{mod}] [{thr}] {core} -- {trace}"
        else:
            core = random.choice(deprecations)
            raw  = f"[{iso_ts(dt)},{ms}] [{lvl}] [PeopleSoft.{mod}] [{thr}] {core}"
        rows.append(("PeopleSoft-ERP", raw))
    return rows

# ─────────────────────────────────────────────────────────────────────────────
#  GENERATE & SAVE
# ─────────────────────────────────────────────────────────────────────────────
batch1 = gen_salesforce(167) + gen_sap_billing(167) + gen_oracle_siebel(166)
batch2 = gen_workday(167)    + gen_snowflake(167)   + gen_peoplesoft(166)

random.shuffle(batch1)
random.shuffle(batch2)

base = r"F:\Chitkara University\THIRD YEAR\pbl\Sem VI\project-nlp-log-classification\resources"

for fname, rows in [("test_batch1.csv", batch1), ("test_batch2.csv", batch2)]:
    with open(f"{base}\\{fname}", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "log_message"])
        w.writerows(rows)
    src_counts = {}
    for s, _ in rows:
        src_counts[s] = src_counts.get(s, 0) + 1
    print(f"{fname}: {len(rows)} rows — {src_counts}")
