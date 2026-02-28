"""
Signal handlers for auto-injecting KSA-GRF17 CRS into task processing options.

Uses two hooks:
1. post_save on Task: catches task creation with images already uploaded
2. task_resizing_images: catches tasks that go through the resize pipeline
"""

import os
import logging

from django.dispatch import receiver
from django.db.models.signals import post_save
from app.plugins.signals import task_resizing_images
from app.plugins.functions import get_current_plugin
from app.models import Task

from .ksa_grf17 import detect_zone_from_images

logger = logging.getLogger('app.logger')

# Track tasks we've already processed to avoid duplicate injection
_processed_tasks = set()


def _try_inject_crs(task):
    """Attempt to detect KSA zone from task images and inject CRS if appropriate."""
    task_id = str(task.id)

    if task_id in _processed_tasks:
        return
    _processed_tasks.add(task_id)

    # Keep set bounded
    if len(_processed_tasks) > 1000:
        _processed_tasks.clear()

    # Check if CRS is already set in task options
    options = task.options if isinstance(task.options, list) else []
    crs_already_set = any(
        isinstance(opt, dict) and opt.get('name') == 'crs'
        for opt in options
    )

    if crs_already_set:
        logger.info(f"KSA-GRF17: Task {task_id} already has CRS set, skipping")
        return

    # WebODM stores uploaded images directly in task root
    image_dir = task.task_path()
    if not os.path.isdir(image_dir):
        return

    # Check if there are any images
    has_images = any(
        f.lower().endswith(('.jpg', '.jpeg'))
        for f in os.listdir(image_dir)
    )
    if not has_images:
        return

    result = detect_zone_from_images(image_dir)

    if result is None or result.get("proj") is None:
        logger.info(f"KSA-GRF17: Could not detect zone for task {task_id}, skipping")
        return

    if not result.get("in_ksa"):
        logger.info(f"KSA-GRF17: Task {task_id} outside KSA bounds, skipping")
        return

    # Inject the CRS option
    new_options = list(options)
    new_options.append({"name": "crs", "value": result["proj"]})

    # Also ensure DSM is enabled
    dsm_set = any(
        isinstance(opt, dict) and opt.get('name') == 'dsm'
        for opt in new_options
    )
    if not dsm_set:
        new_options.append({"name": "dsm", "value": True})

    Task.objects.filter(pk=task.pk).update(options=new_options)

    logger.info(
        f"KSA-GRF17: Auto-injected CRS for task {task_id} - "
        f"Zone {result['zone']}N (EPSG:{result['epsg']}), "
        f"center: {result['avg_lat']:.4f}, {result['avg_lon']:.4f}"
    )


@receiver(post_save, sender=Task)
def handle_task_save(sender, instance, **kwargs):
    """Inject CRS when a task is saved (e.g. after image upload completes)."""
    if get_current_plugin(only_active=True) is None:
        return

    # Only process tasks that have no UUID yet (not yet sent to processing node)
    # and have a status of None (newly created, not yet processing)
    if instance.uuid or instance.status is not None:
        return

    _try_inject_crs(instance)


@receiver(task_resizing_images)
def handle_task_resizing(sender, task_id, **kwargs):
    """Fallback: inject CRS during image resize phase."""
    if get_current_plugin(only_active=True) is None:
        return

    try:
        task = Task.objects.get(id=task_id)
    except Task.DoesNotExist:
        return

    _try_inject_crs(task)
