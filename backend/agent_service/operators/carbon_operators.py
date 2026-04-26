"""
碳汇算子库 - 农业碳汇与碳排放相关计算函数
包含 11 个基于官方权威数据的内置算子

权威数据来源：
- IPCC 2006 Vol.4 Ch.5, Ch.10
- 杨皓然2015研究 / ecoagri.ac.cn
- 生态环境部2024区域电网排放因子
- 水利部灌溉定额标准

生成时间：2026-04-24
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class CalculationResult:
    """计算结果"""
    value: float
    unit: str
    formula: str
    description: str
    reasoning: str


class BaseOperator(ABC):
    """算子基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """算子名称"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """算子描述"""
        pass

    @property
    @abstractmethod
    def parameters(self) -> list:
        """所需参数列表"""
        pass

    @abstractmethod
    def calculate(self, **kwargs) -> CalculationResult:
        """执行计算"""
        pass


# =============================================================================
# TOP 1-3：基础碳排放/固碳算子（公式最简单，数据已有）
# =============================================================================

class CropPhotosynthesisCarbonSinkOperator(BaseOperator):
    """农作物光合作用固碳计算算子

    基于杨皓然2015研究计算农作物光合作用碳吸收量
    数据来源：杨皓然. 潍坊市农田生态系统碳源和碳汇变化及其影响因素分析[D].东北农业大学,2015.
    碳吸收率：ecoagri.ac.cn 中国生态农业学报
    """

    # 权威碳吸收率（来源：杨皓然2015研究）
    CARBON_RATES: Dict[str, float] = {
        '水稻': 0.414,  # kg C/kg yield
        '小麦': 0.423,
        '玉米': 0.471,
        '大豆': 0.384,
        '油菜': 0.352,
        '棉花': 0.330,
    }

    @property
    def name(self) -> str:
        return "农作物光合作用固碳计算"

    @property
    def description(self) -> str:
        return "根据作物产量和碳吸收率计算光合作用固碳量"

    @property
    def parameters(self) -> list:
        return [
            {"name": "crop_type", "type": "string", "required": True,
             "description": "作物类型：水稻/小麦/玉米/大豆/油菜/棉花"},
            {"name": "yield_kg", "type": "number", "required": True,
             "description": "作物产量（kg）"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        crop_type = kwargs.get('crop_type', '')
        yield_kg = float(kwargs.get('yield_kg', 0))

        cf = self.CARBON_RATES.get(crop_type, 0.42)

        # 碳吸收量 = 产量 × 碳吸收率
        carbon_kg = yield_kg * cf
        # CO2当量 = 碳吸收量 × 44/12
        co2_kg = carbon_kg * 44 / 12

        return CalculationResult(
            value=co2_kg,
            unit="kg CO2当量",
            formula=f"碳吸收 = 产量 × 碳吸收率\n"
                    f"= {yield_kg} × {cf}\n"
                    f"= {carbon_kg:.2f} kg C\n"
                    f"CO2当量 = {carbon_kg:.2f} × 44/12 = {co2_kg:.2f} kg",
            description=f"{crop_type} 产量{yield_kg}kg，光合作用固碳{co2_kg:.2f}kg CO2当量",
            reasoning="碳吸收率来源于杨皓然2015研究（潍坊市农田生态系统碳源和碳汇变化及其影响因素分析），ecoagri.ac.cn"
        )


class FertilizerCarbonEmissionOperator(BaseOperator):
    """化肥碳排放计算算子

    基于杨皓然2015研究计算化肥使用产生的碳排放
    数据来源：杨皓然2015研究 / IPCC EFDB
    排放系数：ecoagri.ac.cn 中国生态农业学报
    """

    # 各作物化肥使用量默认值（kg/亩）（来源：杨皓然2015研究）
    DEFAULT_FERTILIZER: Dict[str, Dict[str, float]] = {
        '水稻': {'氮肥': 6.62, '磷肥': 0.34, '钾肥': 1.06, '复混肥': 14.94},
        '小麦': {'氮肥': 5.82, '磷肥': 0.45, '钾肥': 0.89, '复混肥': 12.35},
        '玉米': {'氮肥': 7.15, '磷肥': 0.52, '钾肥': 1.23, '复混肥': 15.67},
        '大豆': {'氮肥': 3.25, '磷肥': 0.42, '钾肥': 0.78, '复混肥': 8.45},
        '油菜': {'氮肥': 4.85, '磷肥': 0.38, '钾肥': 0.65, '复混肥': 10.25},
        '棉花': {'氮肥': 8.25, '磷肥': 0.95, '钾肥': 1.85, '复混肥': 18.50},
    }

    # 权威排放系数（来源：杨皓然2015研究）
    EMISSION_FACTORS: Dict[str, float] = {
        '氮肥': 1.7400,    # kg C/kg
        '磷肥': 0.1651,
        '钾肥': 0.1203,
        '复混肥': 0.3810,
        '综合': 0.8956,
    }

    @property
    def name(self) -> str:
        return "化肥碳排放计算"

    @property
    def description(self) -> str:
        return "根据化肥使用量计算碳排放量"

    @property
    def parameters(self) -> list:
        return [
            {"name": "crop_type", "type": "string", "required": True,
             "description": "作物类型"},
            {"name": "fertilizer_type", "type": "string", "required": False,
             "description": "化肥类型：氮肥/磷肥/钾肥/复混肥/综合"},
            {"name": "amount_kg", "type": "number", "required": False,
             "description": "化肥使用量（kg）"},
            {"name": "area_mu", "type": "number", "required": False,
             "description": "面积（亩），如提供则按面积自动计算"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        crop_type = kwargs.get('crop_type', '')
        fert_type = kwargs.get('fertilizer_type', '综合')
        amount = float(kwargs.get('amount_kg', 0))
        area = float(kwargs.get('area_mu', 0))

        # 根据面积自动计算化肥量
        defaults = self.DEFAULT_FERTILIZER.get(crop_type, self.DEFAULT_FERTILIZER['水稻'])
        if area > 0 and amount <= 0:
            if fert_type == '综合':
                amount = sum(defaults.values()) * area
            else:
                amount = defaults.get(fert_type, 0) * area

        ef = self.EMISSION_FACTORS.get(fert_type, 0.8956)

        # 碳排放 = 化肥量 × 排放系数
        carbon_kg = amount * ef / 1000
        co2_kg = carbon_kg * 44 / 12

        return CalculationResult(
            value=co2_kg,
            unit="kg CO2当量",
            formula=f"碳排放 = 化肥量 × 排放系数\n"
                    f"= {amount:.2f}kg × {ef}kg C/kg\n"
                    f"= {carbon_kg:.3f}kg C\n"
                    f"CO2当量 = {co2_kg:.2f}kg",
            description=f"{crop_type}使用{fert_type}{amount:.2f}kg，碳排放{co2_kg:.2f}kg CO2当量",
            reasoning="排放系数来源于杨皓然2015研究（ecoagri.ac.cn）"
        )


class PesticideCarbonEmissionOperator(BaseOperator):
    """农药碳排放计算算子

    基于杨皓然2015研究计算农药使用产生的碳排放
    数据来源：杨皓然2015研究
    农药平均价格：132.75 元/kg（用于费用→用量换算）
    """

    # 权威排放系数（来源：杨皓然2015研究）
    EMISSION_FACTOR: float = 4.9341  # kg C/kg

    # 农药平均价格（来源：杨皓然2015研究）
    AVG_PRICE: float = 132.75  # 元/kg

    @property
    def name(self) -> str:
        return "农药碳排放计算"

    @property
    def description(self) -> str:
        return "根据农药使用费或使用量计算碳排放量"

    @property
    def parameters(self) -> list:
        return [
            {"name": "crop_type", "type": "string", "required": True,
             "description": "作物类型"},
            {"name": "pesticide_cost", "type": "number", "required": False,
             "description": "农药费用（元）"},
            {"name": "pesticide_amount", "type": "number", "required": False,
             "description": "农药使用量（kg）"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        crop_type = kwargs.get('crop_type', '')
        cost = float(kwargs.get('pesticide_cost', 0))
        amount = float(kwargs.get('pesticide_amount', 0))

        # 通过费用计算用量
        if cost > 0 and amount <= 0:
            amount = cost / self.AVG_PRICE

        # 碳排放 = 使用量 × 排放系数
        carbon_kg = amount * self.EMISSION_FACTOR / 1000
        co2_kg = carbon_kg * 44 / 12

        return CalculationResult(
            value=co2_kg,
            unit="kg CO2当量",
            formula=f"农药使用量 = 农药费 / 单价\n"
                    f"= {cost}元 / {self.AVG_PRICE}元/kg = {amount:.3f}kg\n"
                    f"碳排放 = {amount:.3f}kg × {self.EMISSION_FACTOR}kg C/kg\n"
                    f"= {carbon_kg:.3f}kg C\n"
                    f"CO2当量 = {co2_kg:.2f}kg",
            description=f"{crop_type}使用农药{amount:.3f}kg，碳排放{co2_kg:.2f}kg CO2当量",
            reasoning=f"排放系数{self.EMISSION_FACTOR}和平均价格{self.AVG_PRICE}元/kg来源于杨皓然2015研究"
        )


# =============================================================================
# TOP 4-6：碳效系数算子（每亩碳效系数）
# =============================================================================

class GrowthCarbonEfficiencyCoefficient(BaseOperator):
    """生长相关碳效系数算子

    计算单位面积碳效系数（正数为碳汇）
    数据来源：杨皓然2015研究
    """

    CARBON_RATES: Dict[str, float] = CropPhotosynthesisCarbonSinkOperator.CARBON_RATES

    @property
    def name(self) -> str:
        return "生长相关碳效系数"

    @property
    def description(self) -> str:
        return "计算单位面积产量对应的碳效系数（正数为碳汇）"

    @property
    def parameters(self) -> list:
        return [
            {"name": "crop_type", "type": "string", "required": True,
             "description": "作物类型"},
            {"name": "yield_per_mu", "type": "number", "required": True,
             "description": "单位面积产量（kg/亩）"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        crop_type = kwargs.get('crop_type', '')
        yield_per_mu = float(kwargs.get('yield_per_mu', 0))

        cf = self.CARBON_RATES.get(crop_type, 0.42)
        # 碳效系数 = 产量/亩 × 碳吸收率
        coefficient = yield_per_mu * cf

        return CalculationResult(
            value=coefficient,
            unit="kg C/亩",
            formula=f"碳效系数 = 产量/亩 × 碳吸收率\n"
                    f"= {yield_per_mu} × {cf}\n"
                    f"= {coefficient:.2f}",
            description=f"{crop_type}每亩碳效系数：{coefficient:.2f}（正数为碳汇）",
            reasoning="碳吸收率来源于杨皓然2015研究"
        )


class FertilizerCarbonEfficiencyCoefficient(BaseOperator):
    """化肥相关碳效系数算子

    计算单位面积化肥使用对应的碳效系数（负数为碳源）
    数据来源：杨皓然2015研究
    """

    EMISSION_FACTOR: float = 0.8956  # kg C/kg（综合）

    @property
    def name(self) -> str:
        return "化肥相关碳效系数"

    @property
    def description(self) -> str:
        return "计算单位面积化肥使用对应的碳效系数（负数为碳源）"

    @property
    def parameters(self) -> list:
        return [
            {"name": "crop_type", "type": "string", "required": True,
             "description": "作物类型"},
            {"name": "fertilizer_amount", "type": "number", "required": True,
             "description": "化肥使用量（kg/亩）"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        crop_type = kwargs.get('crop_type', '')
        fert_amount = float(kwargs.get('fertilizer_amount', 0))

        # 碳效系数 = -化肥量 × 排放系数（负数表示碳源）
        coefficient = -fert_amount * self.EMISSION_FACTOR

        return CalculationResult(
            value=coefficient,
            unit="kg C/亩",
            formula=f"碳效系数 = -化肥量 × 排放系数\n"
                    f"= -{fert_amount} × {self.EMISSION_FACTOR}\n"
                    f"= {coefficient:.2f}",
            description=f"{crop_type}每亩化肥碳效系数：{coefficient:.2f}（负数为碳源）",
            reasoning="排放系数0.8956来源于杨皓然2015研究"
        )


class PesticideCarbonEfficiencyCoefficient(BaseOperator):
    """农药相关碳效系数算子

    计算单位面积农药使用对应的碳效系数（负数为碳源）
    数据来源：杨皓然2015研究
    """

    AVG_PRICE: float = 132.75  # 元/kg
    EMISSION_FACTOR: float = 4.9341  # kg C/kg

    @property
    def name(self) -> str:
        return "农药相关碳效系数"

    @property
    def description(self) -> str:
        return "计算单位面积农药使用对应的碳效系数（负数为碳源）"

    @property
    def parameters(self) -> list:
        return [
            {"name": "crop_type", "type": "string", "required": True,
             "description": "作物类型"},
            {"name": "pesticide_cost", "type": "number", "required": True,
             "description": "农药费用（元/亩）"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        crop_type = kwargs.get('crop_type', '')
        cost = float(kwargs.get('pesticide_cost', 0))

        # 农药使用量 = 费用 / 单价
        amount = cost / self.AVG_PRICE
        # 碳效系数 = -使用量 × 排放系数
        coefficient = -amount * self.EMISSION_FACTOR

        return CalculationResult(
            value=coefficient,
            unit="kg C/亩",
            formula=f"农药使用量 = {cost} / {self.AVG_PRICE} = {amount:.3f}kg\n"
                    f"碳效系数 = -{amount:.3f} × {self.EMISSION_FACTOR}\n"
                    f"= {coefficient:.2f}",
            description=f"{crop_type}每亩农药碳效系数：{coefficient:.2f}（负数为碳源）",
            reasoning="排放系数4.9341和平均价格132.75元/kg来源于杨皓然2015研究"
        )


# =============================================================================
# TOP 7-11：畜牧与土壤算子
# =============================================================================

class LivestockCarbonEmissionOperator(BaseOperator):
    """畜牧碳排放计算算子

    基于IPCC 2006 Vol.4 Ch.10计算畜牧养殖碳排放
    数据来源：IPCC 2006 Vol.4 Ch.10
    URL: ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_10_Ch10_Livestock.pdf
    """

    # 肠发酵CH4排放因子（来源：IPCC 2006 Vol.4 Ch.10 Tier1）
    ENTERIC_FACTORS: Dict[str, float] = {
        '肉牛': 47.0,     # kg CH4/头/年
        '奶牛': 68.0,
        '生猪': 1.5,
        '山羊': 5.0,
        '绵羊': 8.0,
        '马': 18.0,
        '家禽': 0.0,
    }

    # 粪便管理CH4排放因子（来源：IPCC 2006 Vol.4 Ch.10 Tier1）
    MANURE_FACTORS: Dict[str, float] = {
        '肉牛': 6.0,      # kg CH4/头/年
        '奶牛': 18.0,
        '生猪': 4.0,
        '山羊': 0.28,
        '绵羊': 0.28,
        '马': 1.6,
        '家禽': 0.08,
    }

    # CH4 GWP值（100年）
    GWP_CH4: float = 28

    @property
    def name(self) -> str:
        return "畜牧碳排放计算"

    @property
    def description(self) -> str:
        return "根据牲畜存栏量计算碳排放量（含肠发酵+粪便管理）"

    @property
    def parameters(self) -> list:
        return [
            {"name": "livestock_type", "type": "string", "required": True,
             "description": "牲畜类型：肉牛/奶牛/生猪/山羊/绵羊/马/家禽"},
            {"name": "count", "type": "number", "required": True,
             "description": "存栏数量"},
            {"name": "include_enteric", "type": "boolean", "required": False,
             "description": "是否计入肠发酵，默认True"},
            {"name": "include_manure", "type": "boolean", "required": False,
             "description": "是否计入粪便管理，默认True"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        livestock = kwargs.get('livestock_type', '')
        count = int(kwargs.get('count', 0))
        include_ent = kwargs.get('include_enteric', True)
        include_man = kwargs.get('include_manure', True)

        ef_ent = self.ENTERIC_FACTORS.get(livestock, 0)
        ef_man = self.MANURE_FACTORS.get(livestock, 0)

        ch4_ent = count * ef_ent if include_ent else 0
        ch4_man = count * ef_man if include_man else 0
        total_ch4 = ch4_ent + ch4_man

        # CH4 to CO2当量：CH4 × GWP / 1000
        co2_t = total_ch4 * self.GWP_CH4 / 1000

        detail = []
        if include_ent and ef_ent > 0:
            detail.append(f"肠发酵：{ch4_ent:.1f}kg CH4")
        if include_man and ef_man > 0:
            detail.append(f"粪便管理：{ch4_man:.1f}kg CH4")

        return CalculationResult(
            value=co2_t,
            unit="吨 CO2当量/年",
            formula=f"肠发酵 CH4 = {count} × {ef_ent} = {ch4_ent:.1f}kg\n"
                    f"粪便管理 CH4 = {count} × {ef_man} = {ch4_man:.1f}kg\n"
                    f"总 CH4 = {total_ch4:.1f}kg\n"
                    f"CO2e = {total_ch4:.1f} × {self.GWP_CH4}/1000 = {co2_t:.3f}t",
            description=f"{livestock}{count}头/年，总排放{co2_t:.3f}吨 CO2当量"
                        + (f"（{' + '.join(detail)}）" if detail else ""),
            reasoning="IPCC 2006 Vol.4 Ch.10 Tier1方法，排放因子来源：ipcc-nggip.iges.or.jp"
        )


class RicePaddyMethaneEmissionOperator(BaseOperator):
    """稻田甲烷排放计算算子

    基于IPCC 2006 Vol.4 Ch.5计算稻田甲烷排放
    数据来源：IPCC 2006 Vol.4 Ch.5
    URL: ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_05_Ch5_Cropland.pdf
    """

    # 基准排放因子（来源：IPCC 2006 Vol.4 Ch.5）
    BASE_EF: float = 1.30  # kg CH4/ha/day（持续淹水）

    # 水分管理调整因子
    WATER_ADJUST: Dict[str, float] = {
        '持续淹水': 1.0,
        '间歇灌溉': 0.6,
        '雨养': 0.28,
    }

    # 默认淹水天数
    DEFAULT_DAYS: int = 90

    # CH4 GWP值
    GWP_CH4: float = 28

    @property
    def name(self) -> str:
        return "稻田甲烷排放计算"

    @property
    def description(self) -> str:
        return "计算稻田甲烷(CH4)排放的CO2当量"

    @property
    def parameters(self) -> list:
        return [
            {"name": "area_ha", "type": "number", "required": True,
             "description": "水稻种植面积（公顷）"},
            {"name": "days", "type": "number", "required": False,
             "description": "淹水天数，默认90天"},
            {"name": "water_type", "type": "string", "required": False,
             "description": "水分管理：持续淹水/间歇灌溉/雨养"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        area = float(kwargs.get('area_ha', 0))
        days = float(kwargs.get('days', self.DEFAULT_DAYS))
        water = kwargs.get('water_type', '持续淹水')

        adj = self.WATER_ADJUST.get(water, 1.0)
        # CH4 = 面积 × 基准因子 × 天数 × 调整因子
        ch4_kg = area * self.BASE_EF * days * adj
        co2_t = ch4_kg * self.GWP_CH4 / 1000

        return CalculationResult(
            value=co2_t,
            unit="吨 CO2当量/年",
            formula=f"CH4 = 面积 × 基准因子 × 天数 × 调整\n"
                    f"= {area} × {self.BASE_EF} × {days} × {adj}\n"
                    f"= {ch4_kg:.1f}kg CH4\n"
                    f"CO2e = {ch4_kg:.1f} × {self.GWP_CH4}/1000 = {co2_t:.3f}t",
            description=f"稻田{area}公顷，{days}天{water}，甲烷排放{co2_t:.3f}吨 CO2当量",
            reasoning="IPCC 2006 Vol.4 Ch.5 Tier1方法，基准排放因子1.30kg CH4/ha/day"
        )


class IrrigationCarbonEmissionOperator(BaseOperator):
    """农业灌溉用电碳排放计算算子

    基于生态环境部2024区域电网排放因子计算灌溉用电碳排放
    数据来源：生态环境部2024区域电网排放因子 + 水利部灌溉定额
    URL: ncsc.org.cn
    """

    # 灌溉电耗（来源：水利部灌溉定额标准）
    POWER_CONSUMPTION: Dict[str, float] = {
        '水田': 225,   # kWh/亩/年（200-250取均值）
        '旱地': 75,    # kWh/亩/年（50-100取均值）
    }

    # 权威电网排放因子（来源：生态环境部2024）
    GRID_FACTORS: Dict[str, float] = {
        '华北': 0.8843,    # kg CO2/kWh
        '东北': 0.7769,
        '华东': 0.7035,
        '华中': 0.5800,
        '西北': 0.6671,
        '西南': 0.5280,
        '南方': 0.5280,
    }

    @property
    def name(self) -> str:
        return "灌溉用电碳排放计算"

    @property
    def description(self) -> str:
        return "根据灌溉面积、耕地类型和区域计算灌溉用电碳排放"

    @property
    def parameters(self) -> list:
        return [
            {"name": "area_mu", "type": "number", "required": True,
             "description": "灌溉面积（亩）"},
            {"name": "land_type", "type": "string", "required": False,
             "description": "耕地类型：水田/旱地"},
            {"name": "region", "type": "string", "required": False,
             "description": "区域：华北/东北/华东/华中/西北/西南/南方"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        area = float(kwargs.get('area_mu', 0))
        land_type = kwargs.get('land_type', '水田')
        region = kwargs.get('region', '西南')

        power = self.POWER_CONSUMPTION.get(land_type, 225)  # kWh/亩
        ef = self.GRID_FACTORS.get(region, 0.7035)  # kg CO2/kWh

        # 总电耗 = 面积 × 电耗
        kwh = area * power
        # 碳排放 = 电耗 × 排放因子
        co2_kg = kwh * ef

        return CalculationResult(
            value=co2_kg,
            unit="kg CO2",
            formula=f"电耗 = {area}亩 × {power}kWh/亩 = {kwh:.0f}kWh\n"
                    f"碳排放 = {kwh:.0f}kWh × {ef}kg/kWh\n"
                    f"= {co2_kg:.1f}kg",
            description=f"灌溉{area}亩（{land_type}，{region}），碳排放{co2_kg:.1f}kg CO2",
            reasoning=f"灌溉电耗参考水利部定额标准；{region}电网排放因子{ef}来源：生态环境部2024（ncsc.org.cn）"
        )


class SoilTillageCarbonEmissionOperator(BaseOperator):
    """土壤翻耕碳排放计算算子

    计算土壤翻耕导致的有机碳损失
    数据来源：IPCC土壤碳排放方法学
    """

    # SOC变化率（来源：文档提供值）
    SOC_LOSS_RATE: float = 0.04  # t C/ha/年

    @property
    def name(self) -> str:
        return "土壤翻耕碳排放计算"

    @property
    def description(self) -> str:
        return "计算土壤翻耕导致的有机碳损失碳排放"

    @property
    def parameters(self) -> list:
        return [
            {"name": "area_ha", "type": "number", "required": True,
             "description": "耕地面积（公顷）"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        area = float(kwargs.get('area_ha', 0))

        # SOC损失 = 面积 × 损失率
        soc_loss = area * self.SOC_LOSS_RATE  # t C
        # CO2当量 = SOC损失 × 44/12
        co2_t = soc_loss * 44 / 12

        return CalculationResult(
            value=co2_t,
            unit="吨 CO2当量/年",
            formula=f"SOC损失 = 面积 × {self.SOC_LOSS_RATE}\n"
                    f"= {area} × {self.SOC_LOSS_RATE}\n"
                    f"= {soc_loss:.3f}t C\n"
                    f"CO2e = {soc_loss:.3f} × 44/12 = {co2_t:.3f}t",
            description=f"翻耕{area}公顷，碳排放{co2_t:.3f}吨 CO2当量/年",
            reasoning="翻耕有机碳损失参考IPCC土壤碳排放方法学"
        )


class ManureMethaneEmissionOperator(BaseOperator):
    """粪便管理甲烷排放计算算子

    基于IPCC 2006 Vol.4 Ch.10计算粪便管理甲烷排放
    数据来源：IPCC 2006 Vol.4 Ch.10
    """

    # 粪便管理CH4排放因子（来源：IPCC 2006 Vol.4 Ch.10）
    MANURE_FACTORS: Dict[str, float] = {
        '肉牛': 6.0,      # kg CH4/头/年
        '奶牛': 18.0,
        '生猪': 4.0,
        '山羊': 0.28,
        '绵羊': 0.28,
        '马': 1.6,
        '家禽': 0.08,
    }

    GWP_CH4: float = 28

    @property
    def name(self) -> str:
        return "粪便管理甲烷排放计算"

    @property
    def description(self) -> str:
        return "计算粪便管理过程产生的甲烷排放"

    @property
    def parameters(self) -> list:
        return [
            {"name": "livestock_type", "type": "string", "required": True,
             "description": "牲畜类型：肉牛/奶牛/生猪/山羊/绵羊/马/家禽"},
            {"name": "count", "type": "number", "required": True,
             "description": "存栏数量"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        livestock = kwargs.get('livestock_type', '')
        count = int(kwargs.get('count', 0))

        ef = self.MANURE_FACTORS.get(livestock, 1.0)
        ch4_kg = count * ef
        co2_t = ch4_kg * self.GWP_CH4 / 1000

        return CalculationResult(
            value=co2_t,
            unit="吨 CO2当量/年",
            formula=f"CH4 = 数量 × 粪便排放因子\n"
                    f"= {count} × {ef}\n"
                    f"= {ch4_kg:.1f}kg CH4\n"
                    f"CO2e = {ch4_kg:.1f} × {self.GWP_CH4}/1000 = {co2_t:.3f}t",
            description=f"{livestock}{count}头粪便管理甲烷排放{co2_t:.3f}吨 CO2当量/年",
            reasoning="IPCC 2006 Vol.4 Ch.10粪便管理排放因子"
        )


# =============================================================================
# 算子注册表
# =============================================================================

# 注意：RECOMMENDED_OPERATORS 和辅助函数已移至文件末尾


# =============================================================================
# 综合计算算子
# =============================================================================

class NetCarbonSinkOperator(BaseOperator):
    """净碳汇计算算子

    综合计算区域净碳汇量（碳汇 - 碳排放）
    """

    @property
    def name(self) -> str:
        return "净碳汇计算"

    @property
    def description(self) -> str:
        return "综合计算区域净碳汇量（碳汇减去排放）"

    @property
    def parameters(self) -> list:
        return [
            {"name": "carbon_sink", "type": "number", "required": True,
             "description": "碳汇量（吨 CO2当量或kg CO2当量）"},
            {"name": "carbon_emission", "type": "number", "required": True,
             "description": "碳排放量（吨 CO2当量或kg CO2当量，与碳汇同单位）"},
            {"name": "unit", "type": "string", "required": False,
             "description": "单位：吨或kg，默认吨"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        carbon_sink = float(kwargs.get('carbon_sink', 0))
        carbon_emission = float(kwargs.get('carbon_emission', 0))
        unit = kwargs.get('unit', '吨')

        net_sink = carbon_sink - carbon_emission

        if net_sink > 0:
            status = "碳汇"
            description = f"净碳汇：{net_sink:.3f} {unit} CO2当量（吸收大于排放）"
        else:
            status = "碳源"
            description = f"净排放：{abs(net_sink):.3f} {unit} CO2当量（排放大于吸收）"

        return CalculationResult(
            value=net_sink,
            unit=f"{unit} CO2当量",
            formula=f"净碳汇 = 碳汇 - 碳排放\n"
                    f"= {carbon_sink} - {carbon_emission}\n"
                    f"= {net_sink:.3f} {unit}",
            description=description,
            reasoning=f"碳汇 {carbon_sink:.3f}，碳排放 {carbon_emission:.3f}，结果为{status}"
        )


class CarbonSinkEquivalentOperator(BaseOperator):
    """碳汇当量换算算子

    将不同碳汇来源转换为标准碳汇当量
    """

    # 树木年吸碳量（kg CO2/棵/年）
    TREE_ABSORPTION: float = 22.0

    @property
    def name(self) -> str:
        return "碳汇当量换算"

    @property
    def description(self) -> str:
        return "将不同单位/来源的碳汇量换算为标准CO2当量"

    @property
    def parameters(self) -> list:
        return [
            {"name": "carbon_amount", "type": "number", "required": True,
             "description": "碳量（数值）"},
            {"name": "source_unit", "type": "string", "required": True,
             "description": "原始单位：kg C、吨 C、kg CO2、吨 CO2、kg CO2当量、吨 CO2当量"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        amount = float(kwargs.get('carbon_amount', 0))
        source_unit = kwargs.get('source_unit', 'kg C')

        # 转换为 kg CO2当量
        conversion = {
            'kg C': amount * 44 / 12,
            '吨 C': amount * 44 / 12 * 1000,
            'kg CO2': amount,
            '吨 CO2': amount * 1000,
            'kg CO2当量': amount,
            '吨 CO2当量': amount * 1000,
        }

        co2_kg = conversion.get(source_unit, amount)
        tree_count = co2_kg / self.TREE_ABSORPTION

        return CalculationResult(
            value=co2_kg,
            unit="kg CO2当量",
            formula=f"CO2当量 = {amount} {source_unit} × 换算系数\n"
                    f"= {co2_kg:.2f} kg CO2当量\n"
                    f"等效树木 = {co2_kg:.2f} / {self.TREE_ABSORPTION} = {tree_count:.0f}棵",
            description=f"{amount} {source_unit} = {co2_kg:.2f} kg CO2当量 ≈ {tree_count:.0f} 棵树/年吸收量",
            reasoning=f"碳转换为CO2系数 44/12，等效树木数量基于每树年吸碳{self.TREE_ABSORPTION}kg"
        )


# =============================================================================
# 扩展公式类算子（第二阶段）
# =============================================================================

class StrawBurningCarbonEmissionOperator(BaseOperator):
    """秸秆焚烧碳排放计算算子

    基于ecoagri.ac.cn和中国实验室测定数据计算秸秆田间焚烧温室气体排放
    数据来源：
    - ecoagri.ac.cn 农作物秸秆燃烧排放因子
    - Nature Scientific Data 2025: Table 3 Greenhouse gas emission factors from straw combustion
    """

    # 谷草比（干物质比率）
    STRAW_RATIO: Dict[str, float] = {
        '水稻': 0.9,
        '小麦': 1.2,
        '玉米': 1.3,
    }

    # CH4排放因子（来源：ecoagri.ac.cn + Nature 2025）(g CH4/kg干物质)
    CH4_FACTORS: Dict[str, float] = {
        '水稻': 5.8,
        '小麦': 3.4,
        '玉米': 4.4,
    }

    # CO2排放因子（来源：ecoagri.ac.cn实验室测定）(g CO2/kg干物质)
    CO2_FACTORS: Dict[str, float] = {
        '水稻': 791.3,
        '小麦': 1557.9,
        '玉米': 1261.5,
    }

    # GWP值
    GWP_CH4: float = 28
    GWP_CO2: float = 1

    @property
    def name(self) -> str:
        return "秸秆焚烧碳排放计算"

    @property
    def description(self) -> str:
        return "计算秸秆田间焚烧产生的温室气体排放（CH4、CO2）"

    @property
    def parameters(self) -> list:
        return [
            {"name": "crop_type", "type": "string", "required": True,
             "description": "作物类型：水稻/小麦/玉米"},
            {"name": "grain_yield", "type": "number", "required": True,
             "description": "籽粒产量（kg）"},
            {"name": "burning_ratio", "type": "number", "required": False,
             "description": "焚烧比例，默认0.3（30%）"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        crop_type = kwargs.get('crop_type', '')
        grain_yield = float(kwargs.get('grain_yield', 0))
        burn_ratio = float(kwargs.get('burning_ratio', 0.3))

        # 获取参数
        straw_ratio = self.STRAW_RATIO.get(crop_type, 1.0)
        ef_ch4 = self.CH4_FACTORS.get(crop_type, 4.4)  # g CH4/kg
        ef_co2 = self.CO2_FACTORS.get(crop_type, 1200)  # g CO2/kg

        # 计算秸秆产量（kg干物质）
        straw_yield = grain_yield * straw_ratio

        # 计算焚烧量（kg）
        burned_amount = straw_yield * burn_ratio

        # CH4排放 (g → kg)
        ch4_g = burned_amount * ef_ch4
        ch4_kg = ch4_g / 1000

        # CO2排放 (g → kg)
        co2_g = burned_amount * ef_co2
        co2_kg = co2_g / 1000

        # 总CO2当量 = CH4×28 + CO2×1
        total_co2e_kg = ch4_kg * self.GWP_CH4 + co2_kg * self.GWP_CO2

        return CalculationResult(
            value=total_co2e_kg,
            unit="kg CO2当量",
            formula=f"秸秆产量 = 籽粒产量 × 谷草比 = {grain_yield} × {straw_ratio} = {straw_yield:.1f}kg\n"
                    f"焚烧量 = {straw_yield:.1f} × {burn_ratio} = {burned_amount:.1f}kg\n"
                    f"CH4 = {burned_amount:.1f} × {ef_ch4}/1000 = {ch4_kg:.3f}kg\n"
                    f"CO2 = {burned_amount:.1f} × {ef_co2}/1000 = {co2_kg:.1f}kg\n"
                    f"总CO2当量 = {ch4_kg:.3f}×{self.GWP_CH4} + {co2_kg:.1f}×1\n"
                    f"           = {total_co2e_kg:.1f}kg CO2当量",
            description=f"{crop_type}秸秆焚烧{burned_amount:.1f}kg（{burn_ratio*100:.0f}%），"
                        f"CH4排放{ch4_kg:.3f}kg，CO2排放{co2_kg:.1f}kg，"
                        f"总排放{total_co2e_kg:.1f}kg CO2当量",
            reasoning=f"CH4排放因子{ef_ch4}g/kg、CO2排放因子{ef_co2}g/kg来源于ecoagri.ac.cn实验室测定数据"
        )


class NoTillCarbonSequestrationOperator(BaseOperator):
    """免耕固碳计算算子

    基于Agronomy 2024 Meta分析计算免耕措施的土壤有机碳增量
    数据来源：Agronomy 2024: "Straw Return or No Tillage? Comprehensive Meta-Analysis Based on Soil Organic Carbon Contents"
    覆盖1,014个数据集的中国农田研究
    """

    # 免耕相对于传统耕作SOC增加百分比（来源：Agronomy 2024 Meta分析）
    NT_SOC_INCREASE_RATE: float = 0.029  # 2.9%

    # 土壤容重默认值（西南地区典型值）(g/cm³)
    DEFAULT_BULK_DENSITY: Dict[str, float] = {
        '水稻土': 1.15,
        '紫色土': 1.35,
        '黄壤': 1.20,
        '红壤': 1.30,
    }

    # 默认SOC含量（来源：最容易实现的10个算子.md）(%)
    DEFAULT_SOC_CONTENT: Dict[str, float] = {
        '水稻土': 2.10,
        '紫色土': 1.25,
        '黄壤': 1.80,
        '红壤': 1.50,
    }

    @property
    def name(self) -> str:
        return "免耕固碳计算"

    @property
    def description(self) -> str:
        return "计算免耕措施相对于传统耕作增加的土壤有机碳储量"

    @property
    def parameters(self) -> list:
        return [
            {"name": "area_ha", "type": "number", "required": True,
             "description": "耕地面积（公顷）"},
            {"name": "soil_type", "type": "string", "required": False,
             "description": "土壤类型：水稻土/紫色土/黄壤/红壤"},
            {"name": "soc_content", "type": "number", "required": False,
             "description": "实测SOC含量(%)，如不提供则使用默认值"},
            {"name": "bulk_density", "type": "number", "required": False,
             "description": "实测土壤容重(g/cm³)，如不提供则使用默认值"},
            {"name": "soil_depth", "type": "number", "required": False,
             "description": "土层深度(cm)，默认30cm"},
            {"name": "years", "type": "number", "required": False,
             "description": "免耕年数，默认1年"},
        ]

    def calculate(self, **kwargs) -> CalculationResult:
        area = float(kwargs.get('area_ha', 0))
        soil_type = kwargs.get('soil_type', '水稻土')
        soc_content = kwargs.get('soc_content')
        bulk_density = kwargs.get('bulk_density')
        depth = float(kwargs.get('soil_depth', 30))  # cm
        years = int(kwargs.get('years', 1))

        # 获取默认值
        bd = float(bulk_density) if bulk_density else self.DEFAULT_BULK_DENSITY.get(soil_type, 1.25)
        soc = float(soc_content) if soc_content else self.DEFAULT_SOC_CONTENT.get(soil_type, 1.80)

        # 计算初始SOC储量 (t C)
        # 公式: SOC(t) = BD(g/cm³) × Depth(cm) × Area(hm²) × SOC(%) × 10
        # 1 hm² = 10000 m², 1 ha = 100 hm²
        initial_soc_t = bd * depth * area * (soc / 100) * 10

        # 免耕增加的SOC (t C/年)
        # 免耕增加2.9%（相对于传统耕作）
        soc_increase_t = initial_soc_t * self.NT_SOC_INCREASE_RATE * years

        # CO2当量 (t C × 44/12 = t CO2e)
        co2_t = soc_increase_t * 44 / 12

        return CalculationResult(
            value=co2_t,
            unit="吨 CO2当量/年",
            formula=f"初始SOC = BD × Depth × Area × SOC%\n"
                    f"       = {bd} × {depth} × {area} × {soc/100}\n"
                    f"       = {initial_soc_t:.2f} t C\n"
                    f"SOC增量 = {initial_soc_t:.2f} × {self.NT_SOC_INCREASE_RATE*100:.1f}% × {years}\n"
                    f"       = {soc_increase_t:.3f} t C/年\n"
                    f"CO2当量 = {soc_increase_t:.3f} × 44/12 = {co2_t:.3f} t CO2e/年",
            description=f"免耕{area}公顷（{soil_type}，深度{depth}cm），"
                        f"持续{years}年，相对于传统耕作年固碳{co2_t:.3f}吨 CO2当量",
            reasoning=f"免耕SOC增加率{self.NT_SOC_INCREASE_RATE*100:.1f}%来源于Agronomy 2024 Meta分析（1,014个数据集）"
        )


# =============================================================================
# 算子注册表
# =============================================================================

# 推荐的15个权威算子列表（按优先级排序）
RECOMMENDED_OPERATORS: list = [
    # TOP 1-3：基础碳排放/固碳算子
    CropPhotosynthesisCarbonSinkOperator(),      # 农作物光合作用固碳
    FertilizerCarbonEmissionOperator(),          # 化肥碳排放计算
    PesticideCarbonEmissionOperator(),           # 农药碳排放计算

    # TOP 4-6：碳效系数算子
    GrowthCarbonEfficiencyCoefficient(),         # 生长相关碳效系数
    FertilizerCarbonEfficiencyCoefficient(),     # 化肥相关碳效系数
    PesticideCarbonEfficiencyCoefficient(),      # 农药相关碳效系数

    # TOP 7-11：畜牧与土壤算子
    LivestockCarbonEmissionOperator(),           # 畜牧碳排放计算
    RicePaddyMethaneEmissionOperator(),          # 稻田甲烷排放
    IrrigationCarbonEmissionOperator(),          # 灌溉用电碳排放
    SoilTillageCarbonEmissionOperator(),         # 土壤翻耕碳排放
    ManureMethaneEmissionOperator(),             # 粪便管理甲烷排放

    # 综合计算算子
    NetCarbonSinkOperator(),                    # 净碳汇计算
    CarbonSinkEquivalentOperator(),             # 碳汇当量换算

    # 扩展公式算子（第二阶段）
    StrawBurningCarbonEmissionOperator(),        # 秸秆焚烧碳排放
    NoTillCarbonSequestrationOperator(),         # 免耕固碳计算
]


def get_operator_by_name(name: str) -> Optional[BaseOperator]:
    """根据名称获取算子实例"""
    for op in RECOMMENDED_OPERATORS:
        if op.name == name:
            return op
    return None


def list_all_operators() -> list:
    """列出所有可用算子"""
    return [(op.name, op.description) for op in RECOMMENDED_OPERATORS]
