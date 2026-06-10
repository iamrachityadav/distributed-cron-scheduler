from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.executors.pool import ThreadPoolExecutor
from sqlalchemy.orm import sessionmaker
from app.models import Task, TaskExecution
from app.tasks import execute_job
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class TaskScheduler:
    """Manages APScheduler and synchronizes with database"""
    
    def __init__(self, engine):
        self.engine = engine
        self.Session = sessionmaker(bind=self.engine)
        
        # Configure APScheduler
        executors = {
            'default': ThreadPoolExecutor(20)
        }
        
        job_defaults = {
            'coalesce': False,  # Don't combine missed jobs
            'max_instances': 3,  # Max concurrent instances of same job
            'misfire_grace_time': 60  # Allow 60 seconds for late execution
        }
        
        self.scheduler = BackgroundScheduler(
            executors=executors,
            job_defaults=job_defaults,
            timezone='UTC'
        )
        
        # Start the scheduler
        self.scheduler.start()
        logger.info("Scheduler started")
        
        # Add sync job (runs every minute)
        self.scheduler.add_job(
            self.sync_jobs,
            'interval',
            minutes=1,
            id='sync_jobs',
            replace_existing=True,
            name='Database Sync Job'
        )
        
        # Initial sync
        self.sync_jobs()
    
    def sync_jobs(self):
        """Sync APScheduler jobs with enabled tasks from database"""
        logger.info("Syncing jobs with database...")
        session = self.Session()
        
        try:
            # Get all tasks from database
            all_tasks = session.query(Task).all()
            enabled_task_ids = {task.id for task in all_tasks if task.enabled}
            
            # Get current APScheduler job IDs (excluding sync job)
            current_job_ids = {job.id for job in self.scheduler.get_jobs()}
            current_job_ids.discard('sync_jobs')
            
            # Remove jobs that are no longer enabled or don't exist
            for job_id in list(current_job_ids):
                if job_id.startswith('task_'):
                    task_id = int(job_id.split('_')[1])
                    if task_id not in enabled_task_ids:
                        self.scheduler.remove_job(job_id)
                        logger.info(f"Removed job {job_id}")
            
            # Add or update jobs for enabled tasks
            for task in all_tasks:
                if not task.enabled:
                    continue
                
                job_id = f"task_{task.id}"
                trigger = CronTrigger.from_crontab(task.cron_expression)
                
                if job_id not in current_job_ids:
                    # Add new job
                    self.scheduler.add_job(
                        func=self._run_celery_task,
                        trigger=trigger,
                        args=[task.function_path, task.parameters, task.id],
                        id=job_id,
                        name=task.name,
                        replace_existing=True
                    )
                    logger.info(f"Added job {job_id}: {task.name} ({task.cron_expression})")
                else:
                    # Check if job needs to be updated
                    job = self.scheduler.get_job(job_id)
                    if str(job.trigger) != str(trigger):
                        self.scheduler.reschedule_job(job_id, trigger=trigger)
                        logger.info(f"Rescheduled job {job_id}: {task.name}")
            
            logger.info(f"Job sync complete. Active jobs: {len(self.scheduler.get_jobs()) - 1}")
            
        except Exception as e:
            logger.exception(f"Error during job sync: {e}")
        finally:
            session.close()
    
    def _run_celery_task(self, function_path, parameters, task_id):
        """Called by APScheduler, enqueues a Celery task"""
        logger.info(f"Triggering scheduled task {task_id}: {function_path}")
        
        # Optional: Record execution start
        session = self.Session()
        try:
            execution = TaskExecution(
                task_id=task_id,
                status='pending',
                started_at=datetime.utcnow()
            )
            session.add(execution)
            session.commit()
            
            # Enqueue Celery task
            result = execute_job.delay(function_path, parameters)
            
            # Optional: Store Celery task ID for tracking
            logger.info(f"Celery task {result.id} enqueued for job {task_id}")
            
        except Exception as e:
            logger.error(f"Failed to enqueue task {task_id}: {e}")
        finally:
            session.close()
    
    def shutdown(self):
        """Shutdown the scheduler gracefully"""
        self.scheduler.shutdown()
        logger.info("Scheduler shut down")

# Global scheduler instance
_scheduler_instance = None

def get_scheduler(engine=None):
    """Get or create the global scheduler instance"""
    global _scheduler_instance
    if _scheduler_instance is None and engine is not None:
        _scheduler_instance = TaskScheduler(engine)
    return _scheduler_instance