"""
农业GHG（温室气体）排放量XGBoost预测算子

基于农业活动数据预测温室气体（CO2eq）排放量
数据来源：FAOSTAT 全球农业GHG排放数据
"""

from pathlib import Path
from typing import Dict, Optional, List

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

from ..carbon_operators import CalculationResult
from .ml_base_operator import MLBaseOperator, MLModelResult


class AgriGHGXGBoostOperator(MLBaseOperator):
    """
    农业GHG排放量XGBoost预测算子

    基于农业活动历史数据和国家特征预测温室气体排放量

    特征：
    - 年份 (year)
    - 区域标识 (area_code)
    - 区域类型 (region_type)

    目标：GHG总排放量（千吨CO2eq）
    """

    name = "agri_ghg_xgboost"
    description = "基于XGBoost的农业GHG排放量预测算子（支持多国家）"
    parameters = [
        {"name": "country", "type": "string", "required": True, "description": "国家名称"},
        {"name": "year", "type": "integer", "required": True, "description": "预测年份"},
    ]

    FEATURE_COLS = [
        'Year',
        'area_code',
        'region_type'
    ]

    TARGET_COL = 'ghg_emission_co2eq'
    MODEL_FILENAME = "xgboost_model.joblib"
    DATA_FILENAME = "ghg_agri_data.csv"

    AREA_MAPPING = {
        'China': 1, 'India': 2, 'Brazil': 3, 'United States of America': 4,
        'Indonesia': 5, 'Pakistan': 6, 'Nigeria': 7, 'Bangladesh': 8,
        'Russian Federation': 9, 'Mexico': 10, 'Japan': 11, 'Ethiopia': 12,
        'Philippines': 13, 'Egypt': 14, 'Viet Nam': 15, 'Germany': 16,
        'Turkey': 17, 'Iran': 18, 'Thailand': 19, 'France': 20,
        'United Kingdom': 21, 'South Africa': 22, 'Myanmar': 23, 'Kenya': 24,
        'Colombia': 25, 'Spain': 26, 'Uganda': 27, 'Argentina': 28,
        'Algeria': 29, 'Sudan': 30, 'Ukraine': 31, 'Canada': 32,
        'Iraq': 33, 'Afghanistan': 34, 'Morocco': 35, 'Saudi Arabia': 36,
        'Uzbekistan': 37, 'Peru': 38, 'Malaysia': 39, 'Angola': 40,
        'Ghana': 41, 'Mozambique': 42, 'Nepal': 43, 'Australia': 44,
        'Ivory Coast': 45, 'Cameroon': 46, 'Madagascar': 47, 'Chad': 48,
        'Kazakhstan': 49, 'Mali': 50, 'Burkina Faso': 51, 'Malawi': 52,
        'Zambia': 53, 'Niger': 54, 'Sri Lanka': 55, 'Australia': 56,
        'Tanzania': 57, 'Romania': 58, 'Korea': 59, 'Chile': 60,
        'Netherlands': 61, 'Cambodia': 62, 'Guatemala': 63, 'Ecuador': 64,
        'Zimbabwe': 65, 'Senegal': 66, 'Rwanda': 67, 'Benin': 68,
        'Burundi': 69, 'Tunisia': 70, 'Cuba': 71, 'Belgium': 72,
        'Guinea': 73, 'Greece': 74, 'Bolivia': 75, 'Hungary': 76,
        'Portugal': 77, 'Czech Republic': 78, 'Sweden': 79, 'Austria': 80,
        'Switzerland': 81, 'Israel': 82, 'El Salvador': 83, 'Paraguay': 84,
        'Hong Kong': 85, 'Jordan': 86, 'Serbia': 87, 'United Arab Emirates': 88,
        'Honduras': 89, 'Papua New Guinea': 90, 'Tajikistan': 91,
        'Nicaragua': 92, 'Eritrea': 93, 'Slovakia': 94, 'Finland': 95,
        'Denmark': 96, 'Norway': 97, 'Ireland': 98, 'New Zealand': 99,
        'Costa Rica': 100, 'Central African Republic': 101, 'Congo': 102,
        'Lesotho': 103, 'Mongolia': 104, 'Jamaica': 105, 'Liberia': 106,
        'Panama': 107, 'Mauritania': 108, 'Kyrgyzstan': 109, 'North Korea': 110,
        'Togo': 111, 'Bulgaria': 112, 'Laos': 113, 'Sierra Leone': 114,
        'Georgia': 115, 'Niger': 116, 'Bosnia and Herzegovina': 117,
        'Dominican Republic': 118, 'Moldova': 119, 'Tajikistan': 120,
        'Croatia': 121, 'Armenia': 122, 'Congo': 123, 'Gambia': 124,
        'Namibia': 125, 'Botswana': 126, 'Gabon': 127, 'Kosovo': 128,
        'Macedonia': 129, 'Albania': 130, 'Slovenia': 131, 'Latvia': 132,
        'Estonia': 133, 'Lithuania': 134, 'Belarus': 135, 'Ukraine': 136,
        'Turkmenistan': 137, 'Azerbaijan': 138, 'Bahrain': 139, 'Kuwait': 140,
        'Qatar': 141, 'Oman': 142, 'Yemen': 143, 'Lebanon': 144, 'Cyprus': 145,
        'Malta': 146, 'Luxembourg': 147, 'Iceland': 148, 'Montenegro': 149,
        'Mauritius': 150
    }

    REGION_MAPPING = {
        'East Asia': 1, 'South Asia': 2, 'Southeast Asia': 3,
        'Western Europe': 4, 'Eastern Europe': 5, 'North America': 6,
        'South America': 7, 'Central America': 8, 'Middle East': 9,
        'North Africa': 10, 'Sub-Saharan Africa': 11, 'Oceania': 12
    }

    def __init__(self, model=None):
        super().__init__(model)

    def _get_feature_columns(self) -> list:
        return self.FEATURE_COLS

    def _get_target_column(self) -> str:
        return self.TARGET_COL

    def _encode_area(self, area: str) -> int:
        """编码区域"""
        return self.AREA_MAPPING.get(area, len(self.AREA_MAPPING) + hash(area) % 100)

    def _encode_region(self, area: str) -> int:
        """编码区域类型"""
        asia_keywords = ['China', 'India', 'Japan', 'Korea', 'Indonesia', 'Thailand',
                        'Viet Nam', 'Philippines', 'Malaysia', 'Myanmar', 'Cambodia',
                        'Pakistan', 'Bangladesh', 'Afghanistan', 'Sri Lanka', 'Nepal']
        europe_keywords = ['Germany', 'France', 'United Kingdom', 'Spain', 'Italy',
                          'Poland', 'Netherlands', 'Belgium', 'Portugal', 'Greece',
                          'Austria', 'Switzerland', 'Sweden', 'Norway', 'Denmark',
                          'Finland', 'Ireland', 'Romania', 'Hungary', 'Czech']
        americas_keywords = ['United States', 'Canada', 'Brazil', 'Argentina', 'Mexico',
                           'Colombia', 'Peru', 'Chile', 'Venezuela', 'Ecuador']
        africa_keywords = ['Nigeria', 'Ethiopia', 'Kenya', 'South Africa', 'Egypt',
                          'Morocco', 'Algeria', 'Sudan', 'Tanzania', 'Ghana']
        middle_east_keywords = ['Iran', 'Turkey', 'Iraq', 'Saudi Arabia', 'Syria',
                               'Jordan', 'Lebanon', 'Yemen', 'Oman', 'UAE']

        if any(kw in area for kw in asia_keywords):
            if area in ['China', 'Japan', 'Korea'] or 'East' in area:
                return 1
            elif area in ['India', 'Pakistan', 'Bangladesh', 'Afghanistan', 'Sri Lanka', 'Nepal']:
                return 2
            else:
                return 3
        elif any(kw in area for kw in europe_keywords):
            return 4 if area in ['France', 'Germany', 'United Kingdom', 'Spain', 'Italy',
                                 'Netherlands', 'Belgium', 'Portugal', 'Greece',
                                 'Austria', 'Switzerland', 'Sweden', 'Norway', 'Denmark',
                                 'Finland', 'Ireland'] else 5
        elif any(kw in area for kw in americas_keywords):
            return 6 if 'United States' in area or 'Canada' in area else 7
        elif any(kw in area for kw in middle_east_keywords):
            return 9
        elif any(kw in area for kw in africa_keywords):
            return 11
        return 5

    def _prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """准备数据，添加编码特征"""
        df = df.copy()
        df['area_code'] = df['Area'].apply(self._encode_area)
        df['region_type'] = df['Area'].apply(self._encode_region)
        return df

    def train(
        self,
        data_path: str,
        test_size: float = 0.2,
        n_estimators: int = 150,
        max_depth: int = 8,
        learning_rate: float = 0.1,
        random_state: int = 42
    ) -> MLModelResult:
        """
        训练XGBoost模型

        Args:
            data_path: 训练数据CSV路径
            test_size: 测试集比例
            n_estimators: 树的数量
            max_depth: 最大深度
            learning_rate: 学习率
            random_state: 随机种子

        Returns:
            MLModelResult: 训练结果
        """
        df = pd.read_csv(data_path)
        df = self._prepare_data(df)

        X = df[self.feature_cols].fillna(0)
        y = df[self.target_col]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )

        if XGBOOST_AVAILABLE:
            self.model = xgb.XGBRegressor(
                n_estimators=n_estimators,
                max_depth=max_depth,
                learning_rate=learning_rate,
                objective='reg:squarederror',
                random_state=random_state
            )
            model_name = "XGBoost"
        else:
            self.model = GradientBoostingRegressor(
                n_estimators=n_estimators,
                max_depth=max_depth,
                learning_rate=learning_rate,
                random_state=random_state
            )
            model_name = "GradientBoostingFallback"

        self.model.fit(X_train, y_train)

        y_pred = self.model.predict(X_test)
        r2 = r2_score(y_test, y_pred)
        mse = mean_squared_error(y_test, y_pred)

        importance = dict(zip(self.feature_cols, self.model.feature_importances_.tolist()))

        return MLModelResult(
            value=float(self.model.predict(X_test[:1])[0]) if len(X_test) > 0 else 0.0,
            model_name=model_name,
            r2_score=r2,
            mse=mse,
            feature_importance=importance,
            metadata={
                "n_estimators": n_estimators,
                "max_depth": max_depth,
                "learning_rate": learning_rate,
                "train_samples": len(X_train),
                "test_samples": len(X_test)
            }
        )

    def predict(self, features: Dict[str, float]) -> float:
        """
        预测单个样本的GHG排放量

        Args:
            features: 特征字典

        Returns:
            float: 预测的GHG总排放量（千吨CO2eq）
        """
        if self.model is None:
            raise ValueError("模型未加载，请先调用train()或load()")

        X = np.array([[features.get(col, 0) for col in self.feature_cols]])
        return float(self.model.predict(X)[0])

    def predict_by_country_year(
        self,
        country: str,
        year: int
    ) -> float:
        """
        便捷预测方法 - 按国家和年份预测

        Args:
            country: 国家名称
            year: 年份

        Returns:
            float: 预测的GHG总排放量（千吨CO2eq）
        """
        features = {
            'Year': year,
            'area_code': self._encode_area(country),
            'region_type': self._encode_region(country)
        }
        return self.predict(features)

    def _default_model_path(self) -> Path:
        return Path(__file__).resolve().parent / "models" / self.MODEL_FILENAME

    def _default_data_path(self) -> Path:
        return Path(__file__).resolve().parent / "data" / self.DATA_FILENAME

    def _ensure_model_loaded(self):
        if self.model is not None:
            return

        model_path = self._default_model_path()
        if model_path.exists() and XGBOOST_AVAILABLE:
            try:
                self.load(str(model_path))
                feature_count = getattr(self.model, "n_features_in_", None)
                if feature_count == len(self.feature_cols):
                    return
                self.model = None
            except Exception:
                self.model = None

        data_path = self._default_data_path()
        if not data_path.exists():
            raise ValueError(f"未找到模型文件或训练数据: {model_path.name} / {data_path.name}")
        self.train(str(data_path))

    def calculate(self, **kwargs) -> CalculationResult:
        self._ensure_model_loaded()

        country = str(kwargs.get("country", kwargs.get("国家", ""))).strip()
        year = kwargs.get("year", kwargs.get("年份"))
        if not country:
            raise ValueError("agri_ghg_xgboost 缺少必要参数 country（国家名称）")
        if year is None:
            raise ValueError("agri_ghg_xgboost 缺少必要参数 year（预测年份）")

        prediction = self.predict_by_country_year(country=country, year=int(year))
        return CalculationResult(
            value=prediction,
            unit="千吨 CO2当量",
            formula=f"XGBoost(Year={int(year)}, country={country}) -> 农业GHG排放量预测值",
            description=f"预测 {country} 在 {int(year)} 年的农业GHG排放量约为 {prediction:.3f} 千吨 CO2当量",
            reasoning=(
                "已通过统一算子接口调用农业 GHG 预测算子；优先加载本地 XGBoost joblib 模型，"
                "若运行环境缺少 xgboost 或模型不可用，则自动回退为基于 bundled FAOSTAT 数据训练的 "
                "Gradient Boosting 预测模型。"
            ),
        )


class AgriGHGSARIMAOperator(MLBaseOperator):
    """
    农业GHG排放量SARIMA时序预测算子

    基于历史时间序列数据预测未来GHG排放趋势
    """

    name = "agri_ghg_sarima"
    description = "基于SARIMA的农业GHG排放量时序预测算子"
    parameters = [
        {"name": "country", "type": "string", "required": False, "description": "国家名称（可选）"},
        {"name": "steps", "type": "integer", "required": True, "description": "预测步数（年）"},
    ]

    FEATURE_COLS = ['year', 'lag_1', 'lag_2', 'lag_3', 'lag_4', 'lag_5']

    TARGET_COL = 'ghg_emission_co2eq'
    DATA_FILENAME = "ghg_agri_data.csv"

    def __init__(self, model=None):
        super().__init__(model)
        self._model = None
        self._ts_data = None
        self._ts_years = None
        self._loaded_country = None

    def _get_feature_columns(self) -> list:
        return self.FEATURE_COLS

    def _get_target_column(self) -> str:
        return self.TARGET_COL

    def train(
        self,
        data_path: str,
        country: str = None,
        order: tuple = (1, 1, 1),
        seasonal_order: tuple = (1, 1, 1, 12),
        random_state: int = 42
    ) -> MLModelResult:
        """
        训练SARIMA模型

        Args:
            data_path: 训练数据CSV路径
            country: 筛选特定国家数据（可选）
            order: ARIMA阶数 (p, d, q)
            seasonal_order: 季节性阶数 (P, D, Q, s)
            random_state: 随机种子

        Returns:
            MLModelResult: 训练结果
        """
        try:
            from statsmodels.tsa.statespace.sarimax import SARIMAX
            statsmodels_available = True
        except ImportError:
            statsmodels_available = False

        df = pd.read_csv(data_path)
        if country:
            df = df[df['Area'] == country]
        df = df.sort_values('Year')

        ts = df[self.target_col].values
        years = df['Year'].values
        self._ts_data = ts
        self._ts_years = years

        if not statsmodels_available:
            self.model = {
                "mode": "trend_fallback",
                "country": country,
            }
            fallback_value = self._predict_trend_fallback(steps=1)
            return MLModelResult(
                value=fallback_value,
                model_name="TrendFallback",
                r2_score=0.0,
                mse=0.0,
                feature_importance=None,
                metadata={
                    "train_samples": len(ts),
                    "country": country,
                    "fallback": True
                }
            )

        self._model = SARIMAX(
            ts,
            order=order,
            seasonal_order=seasonal_order,
            enforce_stationarity=False,
            enforce_invertibility=False
        )

        results = self._model.fit(disp=False)
        self.model = results

        y_pred = results.fittedvalues
        mse = mean_squared_error(ts[len(y_pred):], y_pred) if len(y_pred) < len(ts) else mean_squared_error(ts, y_pred)
        r2 = r2_score(ts[len(y_pred):], y_pred) if len(y_pred) < len(ts) else r2_score(ts, y_pred)

        return MLModelResult(
            value=float(ts[-1]) if len(ts) > 0 else 0.0,
            model_name="SARIMA",
            r2_score=max(r2, 0),
            mse=mse,
            feature_importance=None,
            metadata={
                "order": order,
                "seasonal_order": seasonal_order,
                "train_samples": len(ts),
                "country": country
            }
        )

    def predict(self, features: Dict[str, float]) -> float:
        """
        预测单个样本的GHG排放量

        Args:
            features: 特征字典

        Returns:
            float: 预测的GHG总排放量（千吨CO2eq）
        """
        if self.model is None:
            raise ValueError("模型未加载，请先调用train()")

        steps = int(features.get('steps', 1))
        if isinstance(self.model, dict) and self.model.get("mode") == "trend_fallback":
            return self._predict_trend_fallback(steps=steps)

        forecast = self.model.forecast(steps=steps)
        return float(forecast[-1] if len(forecast) > 0 else 0.0)

    def predict_by_year(self, steps: int = 1) -> float:
        """
        预测未来GHG排放量

        Args:
            steps: 预测步数（年）

        Returns:
            float: 预测的GHG总排放量（千吨CO2eq）
        """
        if self.model is None:
            raise ValueError("模型未加载，请先调用train()")

        if isinstance(self.model, dict) and self.model.get("mode") == "trend_fallback":
            return self._predict_trend_fallback(steps=steps)

        forecast = self.model.forecast(steps=steps)
        return float(forecast[-1] if len(forecast) > 0 else 0.0)

    def _default_data_path(self) -> Path:
        return Path(__file__).resolve().parent / "data" / self.DATA_FILENAME

    def _ensure_model_loaded(self, country: Optional[str]):
        normalized_country = (country or "").strip() or None
        if self.model is not None and self._loaded_country == normalized_country:
            return

        data_path = self._default_data_path()
        if not data_path.exists():
            raise ValueError(f"未找到 SARIMA 训练数据: {data_path.name}")
        self.train(str(data_path), country=normalized_country)
        self._loaded_country = normalized_country

    def _predict_trend_fallback(self, steps: int) -> float:
        if self._ts_data is None or len(self._ts_data) == 0:
            return 0.0
        if self._ts_years is None or len(self._ts_years) != len(self._ts_data):
            return float(self._ts_data[-1])
        if len(self._ts_data) < 2:
            return float(self._ts_data[-1])

        x = np.asarray(self._ts_years[-10:], dtype=float)
        y = np.asarray(self._ts_data[-10:], dtype=float)
        slope, intercept = np.polyfit(x, y, 1)
        target_year = float(self._ts_years[-1] + max(steps, 1))
        prediction = slope * target_year + intercept
        return float(max(prediction, 0.0))

    def calculate(self, **kwargs) -> CalculationResult:
        country = kwargs.get("country", kwargs.get("国家"))
        steps = int(kwargs.get("steps", kwargs.get("预测步数", 1)))
        if steps <= 0:
            raise ValueError("agri_ghg_sarima 的 steps 必须大于 0")

        self._ensure_model_loaded(country)
        prediction = self.predict_by_year(steps=steps)
        scope = f"{country} 的" if country else ""
        return CalculationResult(
            value=prediction,
            unit="千吨 CO2当量",
            formula=f"SARIMA(steps={steps}, country={country or 'global'}) -> 未来农业GHG排放量预测值",
            description=f"预测未来第 {steps} 年 {scope}农业GHG排放量约为 {prediction:.3f} 千吨 CO2当量",
            reasoning=(
                "SARIMA 算子优先使用 statsmodels 进行时序建模；若运行环境缺少 statsmodels，"
                "则自动退回为基于最近历史年份序列的线性趋势预测。"
            ),
        )
