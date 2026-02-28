import json
import os
import logging

from app.plugins import PluginBase, Menu, MountPoint
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils.translation import gettext as _

from .ksa_grf17 import (
    KSA_ZONES,
    detect_zone_from_images,
    get_zone_config,
    get_proj_string,
)

logger = logging.getLogger('app.logger')


class Plugin(PluginBase):

    def main_menu(self):
        return [Menu(_("KSA-GRF17"), self.public_url(""), "fa fa-globe fa-fw")]

    def include_js_files(self):
        return ['main.js']

    def build_jsx_components(self):
        return ['app.jsx']

    def app_mount_points(self):

        @login_required
        def index(request):
            return render(request, self.template_path("index.html"), {
                'title': 'KSA-GRF17 Auto Configuration',
                'zones': KSA_ZONES,
            })

        return [MountPoint('$', index)]

    def api_mount_points(self):

        def detect_zone(request, pk=None):
            """
            API endpoint: detect UTM zone from a task's uploaded images.
            GET /api/plugins/ksa-grf17-auto/detect/{task_id}/
            """
            from app.models import Task

            try:
                task = Task.objects.get(pk=pk)
            except Task.DoesNotExist:
                return JsonResponse({"error": "Task not found"}, status=404)

            # WebODM stores uploaded images directly in task root
            image_dir = task.task_path()
            if not os.path.isdir(image_dir):
                return JsonResponse({"error": "No task directory found"}, status=400)

            result = detect_zone_from_images(image_dir)
            if result is None:
                return JsonResponse({
                    "error": "Could not detect GPS from images",
                    "detected": False,
                }, status=200)

            return JsonResponse({
                "detected": True,
                "zone": result["zone"],
                "epsg": result["epsg"],
                "proj": result["proj"],
                "label": result["label"],
                "avg_lat": round(result["avg_lat"], 6),
                "avg_lon": round(result["avg_lon"], 6),
                "in_ksa": result["in_ksa"],
            })

        def get_zones(request):
            """
            API endpoint: return all available KSA-GRF17 zone configurations.
            GET /api/plugins/ksa-grf17-auto/zones/
            """
            zones_list = []
            for zone_num, config in sorted(KSA_ZONES.items()):
                zones_list.append({
                    "zone": zone_num,
                    "epsg": config["epsg"],
                    "proj": config["proj"],
                    "label": config["label"],
                })
            return JsonResponse({"zones": zones_list})

        def get_preset(request, zone=None):
            """
            API endpoint: return the processing options preset for a given zone.
            GET /api/plugins/ksa-grf17-auto/preset/{zone}/
            """
            zone = int(zone)
            config = get_zone_config(zone)
            if not config:
                return JsonResponse({"error": f"Zone {zone} not configured"}, status=400)

            preset = [
                {"name": "crs", "value": config["proj"]},
                {"name": "dsm", "value": True},
                {"name": "auto-boundary", "value": True},
            ]
            return JsonResponse({
                "zone": zone,
                "epsg": config["epsg"],
                "label": config["label"],
                "options": preset,
            })

        return [
            MountPoint('detect/(?P<pk>[^/.]+)/?$', detect_zone),
            MountPoint('zones/?$', get_zones),
            MountPoint('preset/(?P<zone>[0-9]+)/?$', get_preset),
        ]
