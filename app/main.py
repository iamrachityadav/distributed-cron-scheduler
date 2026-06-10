from flask import Flask, request, jsonify
from flask_cors import CORS
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import config
from app.models import Base, Task
from app.scheduler import get_scheduler
import logging
import os

# Setup logging
logging.basicConfig(
    level=getattr(logging, config['default'].LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Database setup
env = os.getenv('FLASK_ENV', 'development')
db_url = config[env].DATABASE_URL
engine = create_engine(db_url, echo=config[env].FLASK_DEBUG)
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

# Initialize scheduler
scheduler = get_scheduler(engine)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'scheduler_running': scheduler.scheduler.running,
        'database': 'connected'
    }), 200

@app.route('/tasks', methods=['GET'])
def list_tasks():
    """List all tasks"""
    session = Session()
    try:
        tasks = session.query(Task).all()
        return jsonify([task.to_dict() for task in tasks]), 200
    except Exception as e:
        logger.error(f"Error listing tasks: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    """Get a specific task"""
    session = Session()
    try:
        task = session.query(Task).get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
        return jsonify(task.to_dict()), 200
    except Exception as e:
        logger.error(f"Error getting task {task_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/tasks', methods=['POST'])
def create_task():
    """Create a new task"""
    data = request.json
    
    # Validate required fields
    required_fields = ['name', 'cron_expression', 'function_path']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    session = Session()
    try:
        task = Task(
            name=data['name'],
            cron_expression=data['cron_expression'],
            function_path=data['function_path'],
            parameters=data.get('parameters', {}),
            enabled=data.get('enabled', True)
        )
        session.add(task)
        session.commit()
        
        # Sync scheduler to add new job
        scheduler.sync_jobs()
        
        logger.info(f"Created task {task.id}: {task.name}")
        return jsonify(task.to_dict()), 201
        
    except Exception as e:
        session.rollback()
        logger.error(f"Error creating task: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    """Update an existing task"""
    data = request.json
    session = Session()
    
    try:
        task = session.query(Task).get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
        
        # Update fields
        updatable_fields = ['name', 'cron_expression', 'function_path', 'parameters', 'enabled']
        for field in updatable_fields:
            if field in data:
                setattr(task, field, data[field])
        
        session.commit()
        
        # Sync scheduler to update job
        scheduler.sync_jobs()
        
        logger.info(f"Updated task {task_id}")
        return jsonify(task.to_dict()), 200
        
    except Exception as e:
        session.rollback()
        logger.error(f"Error updating task {task_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    """Delete a task"""
    session = Session()
    
    try:
        task = session.query(Task).get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
        
        session.delete(task)
        session.commit()
        
        # Sync scheduler to remove job
        scheduler.sync_jobs()
        
        logger.info(f"Deleted task {task_id}")
        return jsonify({'message': 'Task deleted successfully'}), 200
        
    except Exception as e:
        session.rollback()
        logger.error(f"Error deleting task {task_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/tasks/<int:task_id>/run', methods=['POST'])
def run_task_now(task_id):
    """Manually trigger a task execution"""
    session = Session()
    
    try:
        task = session.query(Task).get(task_id)
        if not task:
            return jsonify({'error': 'Task not found'}), 404
        
        # Directly execute without waiting for schedule
        from app.tasks import execute_job
        result = execute_job.delay(task.function_path, task.parameters)
        
        logger.info(f"Manually triggered task {task_id}, Celery task ID: {result.id}")
        return jsonify({
            'message': 'Task triggered successfully',
            'celery_task_id': result.id
        }), 200
        
    except Exception as e:
        logger.error(f"Error running task {task_id}: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get system statistics"""
    session = Session()
    try:
        total_tasks = session.query(Task).count()
        enabled_tasks = session.query(Task).filter(Task.enabled == True).count()
        
        return jsonify({
            'total_tasks': total_tasks,
            'enabled_tasks': enabled_tasks,
            'scheduler_jobs': len(scheduler.scheduler.get_jobs()) - 1,  # Exclude sync job
            'scheduler_running': scheduler.scheduler.running
        }), 200
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()

if __name__ == '__main__':
    app.run(
        host=config[env].FLASK_HOST,
        port=config[env].FLASK_PORT,
        debug=config[env].FLASK_DEBUG
    )