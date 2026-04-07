from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class DecisionTreeNode:
    probabilities: np.ndarray
    feature_index: int | None = None
    threshold: float | None = None
    left: "DecisionTreeNode | None" = None
    right: "DecisionTreeNode | None" = None


class DecisionTreeClassifier:
    def __init__(
        self,
        max_depth: int = 6,
        min_samples_split: int = 4,
        min_samples_leaf: int = 2,
        max_features: str | int | None = "sqrt",
        random_state: int = 42,
    ) -> None:
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.random_state = random_state
        self.n_classes_: int = 0
        self.root: DecisionTreeNode | None = None

    def fit(self, features: np.ndarray, labels: np.ndarray, n_classes: int | None = None) -> "DecisionTreeClassifier":
        x = np.asarray(features, dtype=np.float32)
        y = np.asarray(labels, dtype=np.int32)
        self.n_classes_ = int(n_classes or (np.max(y) + 1))
        rng = np.random.default_rng(self.random_state)
        self.root = self._build_tree(x, y, depth=0, rng=rng)
        return self

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        if self.root is None:
            raise RuntimeError("DecisionTreeClassifier has not been fitted yet.")
        x = np.asarray(features, dtype=np.float32)
        return np.vstack([self._predict_row(row, self.root) for row in x])

    def predict(self, features: np.ndarray) -> np.ndarray:
        return self.predict_proba(features).argmax(axis=1)

    def _predict_row(self, row: np.ndarray, node: DecisionTreeNode) -> np.ndarray:
        current = node
        while current.feature_index is not None and current.left is not None and current.right is not None:
            if row[current.feature_index] <= current.threshold:
                current = current.left
            else:
                current = current.right
        return current.probabilities

    def _build_tree(
        self,
        features: np.ndarray,
        labels: np.ndarray,
        depth: int,
        rng: np.random.Generator,
    ) -> DecisionTreeNode:
        probabilities = self._class_probabilities(labels)
        node = DecisionTreeNode(probabilities=probabilities)

        if (
            depth >= self.max_depth
            or features.shape[0] < self.min_samples_split
            or len(np.unique(labels)) == 1
        ):
            return node

        feature_indices = self._sample_feature_indices(features.shape[1], rng)
        best_feature, best_threshold, best_score = self._find_best_split(features, labels, feature_indices)
        if best_feature is None or best_threshold is None:
            return node

        left_mask = features[:, best_feature] <= best_threshold
        right_mask = ~left_mask
        if left_mask.sum() < self.min_samples_leaf or right_mask.sum() < self.min_samples_leaf:
            return node

        node.feature_index = int(best_feature)
        node.threshold = float(best_threshold)
        node.left = self._build_tree(features[left_mask], labels[left_mask], depth + 1, rng)
        node.right = self._build_tree(features[right_mask], labels[right_mask], depth + 1, rng)
        return node

    def _find_best_split(
        self,
        features: np.ndarray,
        labels: np.ndarray,
        feature_indices: np.ndarray,
    ) -> tuple[int | None, float | None, float]:
        best_feature: int | None = None
        best_threshold: float | None = None
        best_score = float("inf")

        for feature_index in feature_indices:
            column = features[:, feature_index]
            thresholds = self._candidate_thresholds(column)
            for threshold in thresholds:
                left_mask = column <= threshold
                right_mask = ~left_mask
                if left_mask.sum() < self.min_samples_leaf or right_mask.sum() < self.min_samples_leaf:
                    continue

                score = self._weighted_gini(labels[left_mask], labels[right_mask])
                if score < best_score:
                    best_feature = int(feature_index)
                    best_threshold = float(threshold)
                    best_score = score

        return best_feature, best_threshold, best_score

    def _candidate_thresholds(self, column: np.ndarray) -> np.ndarray:
        unique_values = np.unique(np.asarray(column, dtype=np.float32))
        if unique_values.size <= 1:
            return np.array([], dtype=np.float32)
        if unique_values.size <= 12:
            return ((unique_values[:-1] + unique_values[1:]) / 2.0).astype(np.float32)

        quantiles = np.linspace(0.1, 0.9, 9)
        return np.unique(np.quantile(unique_values, quantiles).astype(np.float32))

    def _sample_feature_indices(self, total_features: int, rng: np.random.Generator) -> np.ndarray:
        if self.max_features is None:
            sample_size = total_features
        elif isinstance(self.max_features, int):
            sample_size = min(total_features, self.max_features)
        elif self.max_features == "sqrt":
            sample_size = max(1, int(np.sqrt(total_features)))
        elif self.max_features == "log2":
            sample_size = max(1, int(np.log2(total_features)))
        else:
            sample_size = total_features
        return rng.choice(total_features, size=sample_size, replace=False)

    def _weighted_gini(self, left_labels: np.ndarray, right_labels: np.ndarray) -> float:
        total = left_labels.size + right_labels.size
        left_weight = left_labels.size / total
        right_weight = right_labels.size / total
        return left_weight * self._gini(left_labels) + right_weight * self._gini(right_labels)

    def _gini(self, labels: np.ndarray) -> float:
        probabilities = self._class_probabilities(labels)
        return float(1.0 - np.sum(probabilities**2))

    def _class_probabilities(self, labels: np.ndarray) -> np.ndarray:
        counts = np.bincount(labels.astype(np.int32), minlength=self.n_classes_).astype(np.float32)
        total = counts.sum()
        if total == 0:
            return np.ones(self.n_classes_, dtype=np.float32) / self.n_classes_
        return counts / total


class RandomForestRiskModel:
    """Custom Random Forest classifier to avoid external ML dependencies."""

    def __init__(
        self,
        n_estimators: int = 25,
        max_depth: int = 6,
        min_samples_split: int = 4,
        min_samples_leaf: int = 2,
        max_features: str | int | None = "sqrt",
        bootstrap_fraction: float = 1.0,
        seed: int = 42,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.bootstrap_fraction = bootstrap_fraction
        self.seed = seed
        self.class_names: tuple[str, ...] = tuple()
        self.n_classes_: int = 0
        self.trees: list[DecisionTreeClassifier] = []

    def fit(self, features: np.ndarray, labels: np.ndarray, class_names: tuple[str, ...] | list[str]) -> "RandomForestRiskModel":
        x = np.asarray(features, dtype=np.float32)
        y = np.asarray(labels, dtype=np.int32)
        self.class_names = tuple(class_names)
        self.n_classes_ = len(self.class_names)
        self.trees = []

        rng = np.random.default_rng(self.seed)
        n_samples = x.shape[0]
        bootstrap_size = max(2, int(round(self.bootstrap_fraction * n_samples)))

        for _ in range(self.n_estimators):
            bootstrap_indices = rng.integers(0, n_samples, size=bootstrap_size)
            tree = DecisionTreeClassifier(
                max_depth=self.max_depth,
                min_samples_split=self.min_samples_split,
                min_samples_leaf=self.min_samples_leaf,
                max_features=self.max_features,
                random_state=int(rng.integers(0, 1_000_000)),
            )
            tree.fit(x[bootstrap_indices], y[bootstrap_indices], n_classes=self.n_classes_)
            self.trees.append(tree)

        return self

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        if not self.trees:
            raise RuntimeError("RandomForestRiskModel has not been fitted yet.")
        tree_probabilities = [tree.predict_proba(features) for tree in self.trees]
        return np.mean(tree_probabilities, axis=0)

    def predict(self, features: np.ndarray) -> np.ndarray:
        return self.predict_proba(features).argmax(axis=1)

    def predict_labels(self, features: np.ndarray) -> list[str]:
        indices = self.predict(features)
        return [self.class_names[int(index)] for index in indices]
