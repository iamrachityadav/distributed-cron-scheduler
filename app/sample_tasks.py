"""Sample task functions for testing the scheduler"""
import datetime
import time
import random

def sample_task(name=None):
    """Simple task that prints a greeting"""
    msg = f"Hello, {name if name else 'World'}! Time: {datetime.datetime.now()}"
    print(msg)
    return msg

def send_email(recipient, subject="Test Email", body=None):
    """Simulate sending an email"""
    if not body:
        body = f"This is a test email sent at {datetime.datetime.now()}"
    
    print(f"""
    ========================================
    EMAIL SENT
    To: {recipient}
    Subject: {subject}
    Body: {body}
    Time: {datetime.datetime.now()}
    ========================================
    """)
    
    return {
        'status': 'sent',
        'recipient': recipient,
        'timestamp': datetime.datetime.now().isoformat()
    }

def process_data(data_id, operation="analyze"):
    """Simulate data processing"""
    print(f"Processing data {data_id} with operation: {operation}")
    
    # Simulate some work
    time.sleep(2)
    
    result = {
        'data_id': data_id,
        'operation': operation,
        'result': random.randint(1, 100),
        'processed_at': datetime.datetime.now().isoformat()
    }
    
    print(f"Data processing complete: {result}")
    return result

def cleanup_old_records(days=30, table_name="logs"):
    """Simulate database cleanup"""
    print(f"Cleaning up {table_name} records older than {days} days")
    
    # Simulate deletion
    deleted_count = random.randint(10, 1000)
    
    result = {
        'table': table_name,
        'days_old': days,
        'deleted_count': deleted_count,
        'cleaned_at': datetime.datetime.now().isoformat()
    }
    
    print(f"Cleanup complete: {result}")
    return result

def health_check(service="database"):
    """Simulate health check"""
    status = random.choice(['healthy', 'degraded', 'unhealthy'])
    
    result = {
        'service': service,
        'status': status,
        'timestamp': datetime.datetime.now().isoformat()
    }
    
    print(f"Health check for {service}: {status}")
    return result