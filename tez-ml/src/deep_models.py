"""Derin tablo modelleri için sklearn uyumlu sarmalayıcılar.

RealMLP ve TabM: pytabkit paketi (yazarların önerdiği hazır ayarlarla, "TD"/"D" sürümleri).
DANets: pytorch-tabular paketindeki DANet uygulaması.

Bu modeller küçük veride ayar araması yapılmadan, yazarların önerdiği varsayılan
ayarlarla kullanılır (88 hastada ayar araması aşırı öğrenmeye yol açar ve çok uzun sürer).
"""
import logging
import os
import warnings

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin

os.environ.setdefault("PYTORCH_TABULAR_LOG_LEVEL", "ERROR")


class DANetClassifier(ClassifierMixin, BaseEstimator):
    """pytorch-tabular DANet modelini sklearn arayüzüne uyarlar."""

    def __init__(self, n_layers=8, abstlay_dim_1=32, abstlay_dim_2=64, max_epochs=100,
                 batch_size=32, learning_rate=1e-3, random_state=0):
        self.n_layers = n_layers
        self.abstlay_dim_1 = abstlay_dim_1
        self.abstlay_dim_2 = abstlay_dim_2
        self.max_epochs = max_epochs
        self.batch_size = batch_size
        self.learning_rate = learning_rate
        self.random_state = random_state

    def _df(self, X):
        X = np.asarray(X, dtype=np.float32)
        return pd.DataFrame(X, columns=[f"x{i}" for i in range(X.shape[1])])

    def fit(self, X, y):
        from pytorch_tabular import TabularModel
        from pytorch_tabular.config import DataConfig, OptimizerConfig, TrainerConfig
        from pytorch_tabular.models import DANetConfig
        logging.disable(logging.WARNING)
        y = np.asarray(y).astype(int)
        self.classes_ = np.array([0, 1])
        df = self._df(X)
        cols = list(df.columns)
        df["hedef"] = y
        # Erken durdurma için eğitim verisinin %20'si doğrulama olarak ayrılır
        rng = np.random.default_rng(self.random_state)
        val_mask = np.zeros(len(df), bool)
        for c in (0, 1):
            idx = np.where(y == c)[0]
            val_mask[rng.choice(idx, max(1, int(round(0.2 * len(idx)))), replace=False)] = True
        model = TabularModel(
            data_config=DataConfig(target=["hedef"], continuous_cols=cols,
                                   normalize_continuous_features=False),
            model_config=DANetConfig(task="classification", n_layers=self.n_layers,
                                     abstlay_dim_1=self.abstlay_dim_1,
                                     abstlay_dim_2=self.abstlay_dim_2,
                                     learning_rate=self.learning_rate, seed=self.random_state),
            optimizer_config=OptimizerConfig(),
            trainer_config=TrainerConfig(
                batch_size=self.batch_size, max_epochs=self.max_epochs, accelerator="cpu",
                early_stopping="valid_loss", early_stopping_patience=10,
                checkpoints=None, progress_bar="none", load_best=False, seed=self.random_state,
                trainer_kwargs={"enable_model_summary": False}),
            verbose=False, suppress_lightning_logger=True)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model.fit(train=df[~val_mask], validation=df[val_mask], seed=self.random_state)
        self.model_ = model
        return self

    def predict_proba(self, X):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out = self.model_.predict(self._df(X))
        col = [c for c in out.columns if c.endswith("1_probability")][0]
        p = out[col].to_numpy(dtype=float)
        return np.column_stack([1 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)
