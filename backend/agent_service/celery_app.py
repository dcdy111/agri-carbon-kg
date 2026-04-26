"""
Celery 应用配置
用于异步执行 Agent 任务
"""

from celery import Celery
from flask import Flask
import os

# Celery 配置
celery_config = {
    'broker_url': os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    'result_backend': os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
    'task_serializer': 'json',
    'result_serializer': 'json',
    'accept_content': ['json'],
    'timezone': 'Asia/Shanghai',
    'enable_utc': True,
    'task_track_started': True,
    'task_time_limit': 300,  # 5分钟超时
    'task_soft_time_limit': 240,  # 4分钟软超时
}

# 创建 Celery 实例
celery_app = Celery('carbon_sink_agent')
celery_app.config_from_object(celery_config)


def celery_init(app: Flask):
    """初始化 Celery（Flask 集成用）"""
    app.config['CELERY_BROKER_URL'] = celery_config['broker_url']
    app.config['CELERY_RESULT_BACKEND'] = celery_config['result_backend']

    class ContextTask(celery_app.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app.Task = ContextTask


@celery_app.task(bind=True)
def run_agent_task(self, user_input: str, session_id: str):
    """
    异步执行 Agent 任务的 Celery Task

    Args:
        user_input: 用户输入
        session_id: 会话 ID

    Returns:
        Agent 执行结果
    """
    from langchain_openai import ChatOpenAI
    import os

    try:
        # 初始化 LLM
        llm = ChatOpenAI(
            model=os.getenv('LLM_MODEL', 'gpt-4o-mini'),
            api_key=os.getenv('OPENAI_API_KEY'),
            temperature=0.7
        )

        # 导入 Agent 配置
        from agents.agent_config import classify_intent

        # 意图分类
        intent_result = classify_intent(user_input, llm)

        return {
            'success': True,
            'intent': intent_result.get('intent', '知识问答'),
            'entities': intent_result.get('entities', []),
            'parameters': intent_result.get('parameters', {}),
            'reasoning': intent_result.get('reasoning', '')
        }

    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


@celery_app.task
def process_calculation_task(operator_name: str, parameters: dict):
    """
    异步执行碳汇计算任务

    Args:
        operator_name: 算子名称
        parameters: 计算参数

    Returns:
        计算结果
    """
    from operators.operator_registry import get_registry

    try:
        registry = get_registry()
        result = registry.execute(operator_name, **parameters)

        return {
            'success': True,
            'value': result.value,
            'unit': result.unit,
            'formula': result.formula,
            'description': result.description,
            'reasoning': result.reasoning
        }

    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }
