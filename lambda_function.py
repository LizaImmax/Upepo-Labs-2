"""
Upepo Labs — Lab 9: The Freelancer's Automated Invoice Reminder
Lambda Function: check-overdue-invoices

WHAT THIS FUNCTION DOES (plain English):
1. Wakes up when EventBridge triggers it (once a day, on a schedule)
2. Scans the 'asha-invoices' DynamoDB table for every invoice
3. For each invoice still marked "Unpaid", checks how many days overdue it is
4. If it matches one of three reminder tiers (7, 14, or 30 days overdue),
   sends a reminder email via SNS with wording appropriate to that tier
5. Logs everything it did to CloudWatch Logs automatically — no logging
   code required, Lambda does this for every invocation by default

This is Nina's entire "invoice reminder system." No server. No EC2 instance.
No cron job running 24/7 waiting for the right moment. Just code that runs
for a few seconds, once a day, and costs a fraction of a cent to execute.
"""

import boto3
import os
import time
from datetime import datetime, date

# boto3 is AWS's Python SDK — it's how Python code talks to AWS services.
# Lambda automatically has boto3 available, no installation needed.
dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')

# ── CONFIGURATION ────────────────────────────────────────────
# These read from Lambda Environment Variables (Configuration tab in the
# console) instead of being hardcoded here. This means you can point this
# same code at a different SNS topic or table just by changing a console
# setting — no code edit, no redeploy. Real Lambda functions almost never
# hardcode values that might change per environment (dev/staging/prod).
#
# If an environment variable isn't set, the second argument below is used
# as a fallback default — handy for local testing, but you should always
# set these properly in Configuration -> Environment variables for the
# actual deployed function.
SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN', 'arn:aws:sns:YOUR-REGION:YOUR-ACCOUNT-ID:asha-invoice-reminders')
TABLE_NAME = os.environ.get('TABLE_NAME', 'asha-invoices')

# The three reminder tiers — matches how a real freelancer would escalate tone
REMINDER_TIERS = {
    7: {
        "subject": "Friendly reminder — invoice {invoice_id}",
        "tone": "Hi {client_name}, just a gentle reminder that invoice {invoice_id} "
                "for KES {amount} was due on {due_date}. No rush — just flagging it "
                "in case it slipped through. Let me know if you have any questions!"
    },
    14: {
        "subject": "Following up — invoice {invoice_id} is now 2 weeks overdue",
        "tone": "Hi {client_name}, following up on invoice {invoice_id} for KES {amount}, "
                "which was due on {due_date} and is now two weeks overdue. Could you "
                "let me know an expected payment date? Happy to discuss if anything "
                "has come up."
    },
    30: {
        "subject": "Action needed — invoice {invoice_id} is 30+ days overdue",
        "tone": "Hi {client_name}, invoice {invoice_id} for KES {amount} is now over a "
                "month overdue. I need to resolve this soon — please reach out today "
                "so we can sort out a payment plan or timeline."
    }
}


def lambda_handler(event, context):
    """
    This is the entry point AWS calls every time the function runs.
    'event' contains details about what triggered it (from EventBridge).
    'context' contains runtime information (how much time is left, etc).
    """

    table = dynamodb.Table(TABLE_NAME)

    # Scan reads every item in the table — fine for Nina's small invoice
    # list. For a table with thousands of items, you'd use Query instead
    # (you learned the difference between Scan and Query in Lab 2).
    response = table.scan()
    invoices = response['Items']
    print(f"Scanned {len(invoices)} invoices from {TABLE_NAME}")

    # LAB-ONLY HOOK for Block 5's timeout drill: a test event such as
    # {"simulate_delay_seconds": 3} makes the function pause here, the way a
    # slow downstream call would. A real scheduled run never sends this key,
    # so the pause never happens in normal use.
    delay = event.get('simulate_delay_seconds') if isinstance(event, dict) else None
    if delay:
        print(f"Simulating a slow dependency: sleeping {delay} seconds...")
        time.sleep(float(delay))

    reminders_sent = 0
    today = date.today()

    for invoice in invoices:
        # Skip anything already paid — no reminder needed
        if invoice.get('status') != 'Unpaid':
            continue

        # days_overdue is stored in the table so the lab gives the same
        # result on any date. A production version would calculate it:
        #   (today - date.fromisoformat(invoice['due_date'])).days
        days_overdue = int(invoice.get('days_overdue', 0))

        # Check if this invoice matches one of our three reminder tiers exactly.
        # This means each invoice gets ONE reminder per tier, not a reminder
        # every single day it's overdue — which would annoy clients and
        # damage the relationship Nina has worked hard to build.
        if days_overdue in REMINDER_TIERS:
            tier = REMINDER_TIERS[days_overdue]

            message = tier["tone"].format(
                client_name=invoice['client_name'],
                invoice_id=invoice['invoice_id'],
                amount=invoice['amount_kes'],
                due_date=invoice['due_date']
            )

            subject = tier["subject"].format(invoice_id=invoice['invoice_id'])

            # Publish to SNS — this is what actually sends the email.
            # In this lab, SNS emails Nina herself (a reminder-to-send-a-reminder).
            # In a real production version, you'd route this to the client's
            # actual email address using SES instead of SNS — a natural
            # next step once this pattern is working.
            sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=subject,
                Message=f"[REMINDER FOR ASHA TO SEND TO {invoice['client_email']}]\n\n{message}"
            )

            reminders_sent += 1

            # This print statement automatically appears in CloudWatch Logs —
            # no extra configuration needed. Every Lambda invocation's output
            # is captured for you.
            print(f"Sent {days_overdue}-day reminder for {invoice['invoice_id']} "
                  f"({invoice['client_business']})")

    # Whatever this function returns gets logged too, and is visible
    # if you invoke the function manually with the Test button.
    return {
        'statusCode': 200,
        'invoices_checked': len(invoices),
        'reminders_sent': reminders_sent,
        'run_date': str(today)
    }
