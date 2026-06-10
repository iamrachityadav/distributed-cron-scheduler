import pytest
import json
from app.main import app
from app.models import Base, Task
from sqlalchemy import create_engine

@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'

def test_create_task(client):
    """Test task creation"""
    task_data = {
        'name': 'Test Task',
        'cron_expression': '*/5 * * * *',
        'function_path': 'app.sample_tasks.sample_task',
        'parameters': {'name': 'Test'},
        'enabled': True
    }
    
    response = client.post('/tasks', 
                          data=json.dumps(task_data),
                          content_type='application/json')
    
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['name'] == 'Test Task'

def test_list_tasks(client):
    """Test listing tasks"""
    response = client.get('/tasks')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert isinstance(data, list)