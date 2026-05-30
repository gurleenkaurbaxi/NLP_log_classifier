import re

# Patterns are checked in order; first match wins.
_PATTERNS = [
    # ── HTTP ─────────────────────────────────────────────────────────────────
    (re.compile(
        r'(?:RCODE|status[:\s]+|HTTP/\d\.\d\s+|Return\s+code:\s*|status\s+code\s*[-–]\s*)\s*[45]\d{2}',
        re.IGNORECASE), "HTTP Error"),
    (re.compile(
        r'\b(?:404|403|401|500|502|503|504)\b.*(?:error|not found|forbidden|unauthorized|unavailable)',
        re.IGNORECASE), "HTTP Error"),
    (re.compile(
        r'(?:RCODE|status[:\s]+|HTTP/\d\.\d\s+|Return\s+code:\s*|status\s+code\s*[-–]\s*)\s*[23]\d{2}',
        re.IGNORECASE), "HTTP Success"),

    # ── Security ─────────────────────────────────────────────────────────────
    (re.compile(
        r'(?:IP|user|account)\s+\S+\s+blocked',
        re.IGNORECASE), "Security Alert"),
    (re.compile(
        r'blocked\s+due\s+to',
        re.IGNORECASE), "Security Alert"),
    (re.compile(
        r'(?:multiple\s+)?(?:failed|failure)\s+(?:login|authentication|auth)\s+attempt',
        re.IGNORECASE), "Security Alert"),
    (re.compile(
        r'(?:login|authentication)\s+fail(?:ed|ure)',
        re.IGNORECASE), "Security Alert"),
    (re.compile(
        r'(?:unauthorized|privilege|admin\s+access)\s+(?:access|escalation|detected)',
        re.IGNORECASE), "Security Alert"),
    (re.compile(
        r'(?:suspicious|malicious|intrusion|brute.?force)',
        re.IGNORECASE), "Security Alert"),
    (re.compile(
        r'(?:Admin access escalation|access escalation)\s+detected',
        re.IGNORECASE), "Security Alert"),

    # ── User Action ───────────────────────────────────────────────────────────
    (re.compile(
        r'[Uu]ser\s+\S+\s+logged\s+(?:in|out)',
        re.IGNORECASE), "User Action"),
    (re.compile(
        r'[Uu]ser\s+\d+\s+logged\s+(?:in|out)',
        re.IGNORECASE), "User Action"),
    (re.compile(
        r'password\s+(?:changed|reset|updated)\s+(?:for|by)\s+user',
        re.IGNORECASE), "User Action"),
    (re.compile(
        r'[Uu]ser\s+\S+\s+(?:created|deleted|updated|deactivated|reactivated)',
        re.IGNORECASE), "User Action"),
    (re.compile(
        r'[Aa]ccount\s+(?:with\s+ID\s+\S+\s+)?(?:created|deleted)\s+by',
        re.IGNORECASE), "User Action"),
    (re.compile(
        r'[Ff]ile\s+.+\s+uploaded\s+successfully\s+by\s+user',
        re.IGNORECASE), "User Action"),

    # ── Deprecation Warning ───────────────────────────────────────────────────
    (re.compile(
        r'\bdeprecated\b',
        re.IGNORECASE), "Deprecation Warning"),
    (re.compile(
        r'will\s+be\s+(?:retired|decommissioned|removed|sunset)',
        re.IGNORECASE), "Deprecation Warning"),
    (re.compile(
        r'(?:is\s+)?(?:being|end[\s-]of[\s-]life|end-of-support|eol)\b',
        re.IGNORECASE), "Deprecation Warning"),
    (re.compile(
        r'(?:no\s+longer\s+supported|being\s+phased\s+out|phase[\s-]out)',
        re.IGNORECASE), "Deprecation Warning"),
    (re.compile(
        r'(?:migrate|transition|upgrade)\s+to\b',
        re.IGNORECASE), "Deprecation Warning"),
    (re.compile(
        r'will\s+be\s+(?:discontinued|phased\s+out|shut\s+down)',
        re.IGNORECASE), "Deprecation Warning"),

    # ── Workflow Error ────────────────────────────────────────────────────────
    (re.compile(
        r'(?:workflow|process|job|task|batch|operation)\s+.{0,40}(?:failed|aborted|error)',
        re.IGNORECASE), "Workflow Error"),
    (re.compile(
        r'failed\s+due\s+to',
        re.IGNORECASE), "Workflow Error"),
    (re.compile(
        r'failed\s+because',
        re.IGNORECASE), "Workflow Error"),
    (re.compile(
        r'(?:escalation|approval|reconciliation|sync|assignment|matching|generation|processing)\s+failed',
        re.IGNORECASE), "Workflow Error"),
    (re.compile(
        r'(?:could\s+not|unable\s+to)\s+(?:complete|process|execute|perform)',
        re.IGNORECASE), "Workflow Error"),
    (re.compile(
        r'(?:aborted|terminated)\s+(?:for|due\s+to|because)',
        re.IGNORECASE), "Workflow Error"),

    # ── Infrastructure Event ──────────────────────────────────────────────────
    (re.compile(
        r'(?:cluster|node|instance|pod)\s+auto.?scal',
        re.IGNORECASE), "Infrastructure Event"),
    (re.compile(
        r'auto.?scal(?:ing|ed)\s+triggered',
        re.IGNORECASE), "Infrastructure Event"),
    (re.compile(
        r'(?:query\s+)?cache\s+warm(?:ed|ing)',
        re.IGNORECASE), "Infrastructure Event"),
    (re.compile(
        r'hit\s+rate\s*:',
        re.IGNORECASE), "Infrastructure Event"),
    (re.compile(
        r'(?:nodes?|instances?|workers?)\s+\d+\s*[→\-–>]+\s*\d+',
        re.IGNORECASE), "Infrastructure Event"),
    (re.compile(
        r'(?:load\s+balanc|failover|replica(?:tion)?\s+lag|index\s+rebuild|vacuu|shard\s+rebalanc)',
        re.IGNORECASE), "Infrastructure Event"),
    (re.compile(
        r'(?:storage\s+compact|compaction\s+job|partition\s+prun)',
        re.IGNORECASE), "Infrastructure Event"),
    (re.compile(
        r'(?:resource\s+view|memory\s+limit|disk\s+limit|vcpu)',
        re.IGNORECASE), "Infrastructure Event"),

    # ── Business Transaction ──────────────────────────────────────────────────
    (re.compile(
        r'(?:invoice|payment|transaction|order)\s+.{0,30}(?:processed|completed|generated|approved)',
        re.IGNORECASE), "Business Transaction"),
    (re.compile(
        r'(?:subscription|account|plan|tier)\s+.{0,30}(?:upgraded|downgraded|renewed|cancelled|activated)',
        re.IGNORECASE), "Business Transaction"),
    (re.compile(
        r'(?:tax|refund|billing|charge|fee)\s+(?:recalculation|triggered|applied|processed|issued)',
        re.IGNORECASE), "Business Transaction"),
    (re.compile(
        r'(?:purchase\s+order|vendor\s+invoice|expense\s+report|payroll\s+batch)',
        re.IGNORECASE), "Business Transaction"),

    # ── System Notification ───────────────────────────────────────────────────
    (re.compile(
        r'[Bb]ackup\s+(?:started|ended|completed\s+successfully|failed)',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'[Ss]ystem\s+(?:updated\s+to\s+version|reboot(?:ed)?|restart(?:ed)?|shutdown)',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'[Ss]ystem\s+reboot\s+initiated',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'[Dd]isk\s+(?:cleanup|check|scan)\s+completed',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'[Ss]cheduled\s+(?:maintenance|task|job)\s+(?:started|completed|finished)',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'[Ss]ervice\s+\S+\s+(?:started|stopped|restarted\s+successfully)',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'(?:memory|disk|cpu)\s+(?:usage|utilization|limit|cleanup)',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'(?:total|free|used)\s+(?:memory|ram|disk)',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'[Cc]onfiguration\s+(?:updated|reloaded|applied)',
        re.IGNORECASE), "System Notification"),
    (re.compile(
        r'[Dd]eployment\s+(?:of\s+\S+\s+)?(?:completed|succeeded|finished)',
        re.IGNORECASE), "System Notification"),
]

def classify_with_regex(log_message):
    for pattern, label in _PATTERNS:
        if pattern.search(log_message):
            return label
    return None

if __name__ == "__main__":
    print(classify_with_regex("Backup completed successfully."))
    print(classify_with_regex("Account with ID 1234 created by User1."))
    print(classify_with_regex("Hey Bro, chill ya!"))


