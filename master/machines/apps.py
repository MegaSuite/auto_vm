from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)

class MachinesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'machines'
    verbose_name = '售货机管理'
    
    def ready(self):
        """应用启动时启动MQTT客户端"""
        # 避免在自动重载时重复启动
        import os
        if os.environ.get('RUN_MAIN', None) != 'true':
            try:
                # 导入和启动MQTT客户端
                from . import mqtt
                mqtt_client = mqtt.start_mqtt_client()
                if mqtt_client:
                    logger.info("MQTT客户端已在应用启动时成功初始化")
                else:
                    logger.error("MQTT客户端在应用启动时初始化失败")
            except Exception as e:
                logger.error(f"启动MQTT客户端时出错: {str(e)}")
