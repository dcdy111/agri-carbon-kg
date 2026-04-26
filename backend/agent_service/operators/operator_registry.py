"""
碳汇算子注册表
管理所有内置算子的注册和调用

权威数据来源：
- IPCC 2006 Vol.4 Ch.5, Ch.10
- 杨皓然2015研究 / ecoagri.ac.cn
- 生态环境部2024区域电网排放因子

算子列表（共20个）：
- 公式算子：15个（基础碳排放/固碳 + 碳效系数 + 畜牧土壤 + 综合 + 扩展）
- ML预测算子：2个（GHG XGBoost预测 + GHG SARIMA预测）
- 预留：2个（可根据需要添加更多ML/DL模型）
"""

from typing import Dict, List, Optional, Any
from .carbon_operators import (
    BaseOperator,
    CalculationResult,
    # TOP 1-3：基础碳排放/固碳算子
    CropPhotosynthesisCarbonSinkOperator,
    FertilizerCarbonEmissionOperator,
    PesticideCarbonEmissionOperator,
    # TOP 4-6：碳效系数算子
    GrowthCarbonEfficiencyCoefficient,
    FertilizerCarbonEfficiencyCoefficient,
    PesticideCarbonEfficiencyCoefficient,
    # TOP 7-11：畜牧与土壤算子
    LivestockCarbonEmissionOperator,
    RicePaddyMethaneEmissionOperator,
    IrrigationCarbonEmissionOperator,
    SoilTillageCarbonEmissionOperator,
    ManureMethaneEmissionOperator,
    # 综合计算算子
    NetCarbonSinkOperator,
    CarbonSinkEquivalentOperator,
    # 扩展公式算子（第二阶段）
    StrawBurningCarbonEmissionOperator,
    NoTillCarbonSequestrationOperator,
)
from .ml_operators import (
    AgriGHGXGBoostOperator,
    AgriGHGSARIMAOperator,
)


class OperatorRegistry:
    """算子注册表"""

    def __init__(self):
        self._operators: Dict[str, BaseOperator] = {}
        self._register_default_operators()

    def _register_default_operators(self):
        """注册默认算子（13个权威算子 + 2个综合算子 + 2个扩展算子 + 2个ML预测算子）"""
        # TOP 1-3：基础碳排放/固碳算子
        default_operators = [
            CropPhotosynthesisCarbonSinkOperator(),      # 农作物光合作用固碳
            FertilizerCarbonEmissionOperator(),          # 化肥碳排放计算
            PesticideCarbonEmissionOperator(),            # 农药碳排放计算

            # TOP 4-6：碳效系数算子
            GrowthCarbonEfficiencyCoefficient(),          # 生长相关碳效系数
            FertilizerCarbonEfficiencyCoefficient(),     # 化肥相关碳效系数
            PesticideCarbonEfficiencyCoefficient(),       # 农药相关碳效系数

            # TOP 7-11：畜牧与土壤算子
            LivestockCarbonEmissionOperator(),            # 畜牧碳排放计算
            RicePaddyMethaneEmissionOperator(),           # 稻田甲烷排放
            IrrigationCarbonEmissionOperator(),           # 灌溉用电碳排放
            SoilTillageCarbonEmissionOperator(),          # 土壤翻耕碳排放
            ManureMethaneEmissionOperator(),              # 粪便管理甲烷排放

            # 综合计算算子
            NetCarbonSinkOperator(),                     # 净碳汇计算
            CarbonSinkEquivalentOperator(),              # 碳汇当量换算

            # 扩展公式算子（第二阶段）
            StrawBurningCarbonEmissionOperator(),         # 秸秆焚烧碳排放
            NoTillCarbonSequestrationOperator(),          # 免耕固碳计算

            # ML/DL 预测算子（第三阶段）
            AgriGHGXGBoostOperator(),                     # 农业GHG排放量XGBoost预测
            AgriGHGSARIMAOperator(),                     # 农业GHG排放量SARIMA时序预测
        ]

        for op in default_operators:
            self.register(op)

        self._warmup_ml_operators()

    def register(self, operator: BaseOperator) -> None:
        """注册算子"""
        self._operators[operator.name] = operator

    def get(self, name: str) -> Optional[BaseOperator]:
        """获取算子"""
        return self._operators.get(name)

    def list_operators(self) -> List[Dict[str, Any]]:
        """列出所有算子"""
        return [
            {
                "name": op.name,
                "description": op.description,
                "parameters": op.parameters
            }
            for op in self._operators.values()
        ]

    def execute(self, operator_name: str, **kwargs) -> Any:
        """执行算子"""
        operator = self.get(operator_name)
        if not operator:
            raise ValueError(f"未找到算子: {operator_name}")

        return operator.calculate(**kwargs)

    def _warmup_ml_operators(self) -> None:
        """尽量预加载已有模型文件，避免首次调用时才暴露环境问题。"""
        for name in ("agri_ghg_xgboost",):
            operator = self._operators.get(name)
            if not operator:
                continue
            try:
                ensure_loaded = getattr(operator, "_ensure_model_loaded", None)
                if callable(ensure_loaded):
                    ensure_loaded()
            except Exception:
                # 允许懒加载兜底，避免注册阶段阻塞整个系统
                continue


# 全局注册表实例
_registry = OperatorRegistry()


def get_registry() -> OperatorRegistry:
    """获取全局算子注册表"""
    return _registry
