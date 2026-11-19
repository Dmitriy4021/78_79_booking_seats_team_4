from tasks.celery_app import celery_app


@celery_app.task
def test_task() -> str:
    """Test task."""
    return 'Celery is working!'
