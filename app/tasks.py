from celery import Celery
from app.config import config
import importlib
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Get current environment
env = 'development'  # Change to 'production' in production
celery_app = Celery('scheduler', 
                    broker=config[env].CELERY_BROKER_URL,
                    backend=config[env].CELERY_RESULT_BACKEND)

# Update Celery configuration
celery_app.conf.update(config[env].CELERY_CONFIG)

@celery_app.task(bind=True, name='execute_job')
def execute_job(self, function_path, parameters):
    """
    Execute a dynamic job by importing and running the function.
    
    Args:
        function_path: Dotted path to function (e.g., 'app.sample_tasks.sample_task')
        parameters: Dictionary of parameters to pass to the function
    
    Returns:
        Dictionary with status and result/error
    """
    logger.info(f"Executing job: {function_path} with parameters: {parameters}")
    
    try:
        # Split path into module and function name
        module_path, func_name = function_path.rsplit('.', 1)
        
        # Import the module
        module = importlib.import_module(module_path)
        
        # Get the function
        func = getattr(module, func_name)
        
        # Execute the function
        result = func(**parameters)
        
        logger.info(f"Job {function_path} completed successfully")
        return {
            "status": "success",
            "result": str(result),
            "executed_at": datetime.utcnow().isoformat()
        }
        
    except ModuleNotFoundError as e:
        error_msg = f"Module not found: {module_path}"
        logger.error(f"{error_msg}: {e}")
        return {"status": "error", "error": error_msg}
        
    except AttributeError as e:
        error_msg = f"Function '{func_name}' not found in module {module_path}"
        logger.error(f"{error_msg}: {e}")
        return {"status": "error", "error": error_msg}
        
    except Exception as e:
        error_msg = f"Execution failed: {str(e)}"
        logger.error(f"{error_msg}")
        return {"status": "error", "error": error_msg}