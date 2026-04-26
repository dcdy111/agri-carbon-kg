"""
ML/DL模型算子基类
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any
import numpy as np
import pandas as pd


@dataclass
class MLModelResult:
    """ML模型计算结果"""
    value: float
    model_name: str
    r2_score: float
    mse: float
    feature_importance: Optional[Dict[str, float]] = None
    metadata: Optional[Dict[str, Any]] = None


class MLBaseOperator(ABC):
    """ML模型算子基类"""

    def __init__(self, model=None):
        self.model = model
        self.feature_cols = self._get_feature_columns()
        self.target_col = self._get_target_column()

    @abstractmethod
    def _get_feature_columns(self) -> list:
        """返回特征列名列表"""
        pass

    @abstractmethod
    def _get_target_column(self) -> str:
        """返回目标列名"""
        pass

    @abstractmethod
    def train(self, data_path: str, **kwargs) -> MLModelResult:
        """训练模型"""
        pass

    @abstractmethod
    def predict(self, features: Dict[str, float]) -> float:
        """预测单个样本"""
        pass

    def predict_batch(self, df: pd.DataFrame) -> np.ndarray:
        """批量预测"""
        if self.model is None:
            raise ValueError("模型未加载，请先调用train()或load()")
        X = df[self.feature_cols]
        return self.model.predict(X)

    def save(self, path: str):
        """保存模型"""
        import joblib
        joblib.dump(self.model, path)

    def load(self, path: str):
        """加载模型"""
        import joblib
        self.model = joblib.load(path)

    @property
    def model_info(self) -> dict:
        """返回模型信息"""
        return {
            "type": self.__class__.__name__,
            "feature_count": len(self.feature_cols),
            "features": self.feature_cols,
            "target": self.target_col
        }
