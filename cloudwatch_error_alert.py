import boto3
import re
import os
from datetime import datetime, timedelta

# Configuration
LOG_GROUP = os.environ.get('LOG_GROUP', 'your-log-group-name')
ERROR_PATTERN = os.environ.get('ERROR_PATTERN', r'ERROR|Exception|Traceback')
SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN', 'arn:aws:sns:us-east-1:123456789012:your-topic')
LOOKBACK_MINUTES = int(os.environ.get('LOOKBACK_MINUTES', '60'))

# Initialize AWS clients
logs_client = boto3.client('logs')
sns_client = boto3.client('sns')

def get_error_logs():
    now = datetime.utcnow()
    start_time = int((now - timedelta(minutes=LOOKBACK_MINUTES)).timestamp() * 1000)
    end_time = int(now.timestamp() * 1000)
    
    response = logs_client.filter_log_events(
        logGroupName=LOG_GROUP,
        startTime=start_time,
        endTime=end_time,
        filterPattern=ERROR_PATTERN
    )
    return response.get('events', [])

def extract_error_details(message):
    # Example: extract error code and message from log line
    match = re.search(r'(ERROR|Exception)\s*[:\-]?\s*(\w+)?\s*(.*)', message)
    if match:
        error_type = match.group(1)
        error_code = match.group(2) or 'N/A'
        error_msg = match.group(3)
        return error_type, error_code, error_msg
    return 'ERROR', 'N/A', message

def send_sns_notification(error_type, error_code, error_msg):
    subject = f"CloudWatch Log Alert: {error_type} {error_code}"
    body = f"An error was detected in CloudWatch logs.\n\nError Type: {error_type}\nError Code: {error_code}\nError Message: {error_msg}"
    sns_client.publish(
        TopicArn=SNS_TOPIC_ARN,
        Subject=subject,
        Message=body
    )

def main():
    events = get_error_logs()
    if not events:
        print("No errors found.")
        return
    for event in events:
        error_type, error_code, error_msg = extract_error_details(event['message'])
        send_sns_notification(error_type, error_code, error_msg)
        print(f"Notification sent for: {error_type} {error_code}")

if __name__ == "__main__":
    main()
