from django.apps import AppConfig


class MachinesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'machines'
    verbose_name = '售货机管理'
    
    def ready(self):
        """应用启动时启动MQTT客户端"""
        # 避免在自动重载时重复启动
        import os
        if os.environ.get('RUN_MAIN', None) != 'true':
            # 导入和启动MQTT客户端
            from . import mqtt
            mqtt.start_mqtt_client()
