"""
Flask API 路由
"""

from flask import Blueprint, jsonify

api_bp = Blueprint('api', __name__)


@api_bp.route('/status', methods=['GET'])
def status():
    """系统状态接口"""
    return jsonify({
        'success': True,
        'data': {
            'service': 'carbon-sink-agent',
            'status': 'running',
            'agents': {
                'main': '主Agent（意图分类 + 推理链整合）',
                'qa': '子Agent1 知识问答',
                'calc_2a': '子Agent2a 实体关系与参数抽取',
                'calc_2b': '子Agent2b 算子选择与执行'
            }
        }
    })


@api_bp.route('/operators', methods=['GET'])
def list_operators():
    """获取内置算子列表"""
    from operators.operator_registry import OperatorRegistry

    registry = OperatorRegistry()
    operators = registry.list_operators()

    return jsonify({
        'success': True,
        'data': {
            'total': len(operators),
            'operators': operators
        }
    })
