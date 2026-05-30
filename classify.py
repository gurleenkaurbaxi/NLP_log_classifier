import re
from processor_regex import classify_with_regex
from processor_bert import classify_with_bert
from processor_llm import classify_with_llm

def classify(logs):
    labels = []
    for source, log_msg in logs:
        label = classify_log(source, log_msg)
        labels.append(label)
    return labels


LLM_SOURCES = {"LegacyCRM", "Oracle-Siebel", "PeopleSoft-ERP"}

# Maps BERT training labels → app display labels.
# "HTTP Status" is split into HTTP Success/Error based on the status code in the message.
_BERT_LABEL_MAP = {
    "Error":          "Workflow Error",
    "Critical Error": "Workflow Error",
    "Resource Usage": "System Notification",
    "Security Alert": "Security Alert",
}

_HTTP_ERROR_RE = re.compile(
    r'(?:RCODE|status[:\s]+|HTTP/\d\.\d\s+|Return\s+code:\s*|status\s+code\s*[-–]\s*)\s*[45]\d{2}',
    re.IGNORECASE,
)

def _normalize_bert_label(label: str, log_msg: str) -> str:
    if label == "HTTP Status":
        return "HTTP Error" if _HTTP_ERROR_RE.search(log_msg) else "HTTP Success"
    return _BERT_LABEL_MAP.get(label, label)

def classify_log(source, log_msg):
    # Regex runs first for every source — catches most patterns without any API call
    label = classify_with_regex(log_msg)
    if label:
        return label

    if source in LLM_SOURCES:
        # Only call LLM when regex found nothing (genuinely ambiguous log)
        return classify_with_llm(log_msg)

    raw = classify_with_bert(log_msg)
    return _normalize_bert_label(raw, log_msg) if raw != "Unclassified" else "Unclassified"

def classify_csv(input_file):
    import pandas as pd
    df = pd.read_csv(input_file)

    # Perform classification
    df["target_label"] = classify(list(zip(df["source"], df["log_message"])))

    # Save the modified file
    output_file = "output.csv"
    df.to_csv(output_file, index=False)

    return output_file

if __name__ == '__main__':
    classify_csv("test.csv")
    # logs = [
    #     ("ModernCRM", "IP 192.168.133.114 blocked due to potential attack"),
    #     ("BillingSystem", "User 12345 logged in."),
    #     ("AnalyticsEngine", "File data_6957.csv uploaded successfully by user User265."),
    #     ("AnalyticsEngine", "Backup completed successfully."),
    #     ("ModernHR", "GET /v2/54fadb412c4e40cdbaed9335e4c35a9e/servers/detail HTTP/1.1 RCODE  200 len: 1583 time: 0.1878400"),
    #     ("ModernHR", "Admin access escalation detected for user 9429"),
    #     ("LegacyCRM", "Case escalation for ticket ID 7324 failed because the assigned support agent is no longer active."),
    #     ("LegacyCRM", "Invoice generation process aborted for order ID 8910 due to invalid tax calculation module."),
    #     ("LegacyCRM", "The 'BulkEmailSender' feature is no longer supported. Use 'EmailCampaignManager' for improved functionality."),
    #     ("LegacyCRM", " The 'ReportGenerator' module will be retired in version 4.0. Please migrate to the 'AdvancedAnalyticsSuite' by Dec 2025")
    # ]
    # labels = classify(logs)
    #
    # for log, label in zip(logs, labels):
    #     print(log[0], "->", label)


