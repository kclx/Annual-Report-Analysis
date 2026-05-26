from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer


def cluster_reports(
    processed_df: pd.DataFrame,
    *,
    max_features: int = 1_000,
    n_clusters: int | None = None,
    max_k: int = 8,
    random_state: int = 42,
    top_terms_per_cluster: int = 15,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """构建 TF-IDF 特征，先用肘部法选 k，再完成 KMeans 聚类和 PCA 降维。"""
    documents = processed_df["tokenized_text"].fillna("").tolist()
    vectorizer = TfidfVectorizer(max_features=max_features, token_pattern=r"(?u)\b\w+\b")
    matrix = vectorizer.fit_transform(documents)

    evaluation_df = evaluate_cluster_k(
        matrix,
        max_k=max_k,
        random_state=random_state,
    )
    selected_k = int(n_clusters) if n_clusters is not None else _select_elbow_k(evaluation_df)
    effective_clusters = min(selected_k, len(processed_df))

    kmeans = KMeans(n_clusters=effective_clusters, random_state=random_state, n_init=10)
    clusters = kmeans.fit_predict(matrix)

    pca = PCA(n_components=2, random_state=random_state)
    coordinates = pca.fit_transform(matrix.toarray())

    cluster_df = processed_df[["code", "company", "year"]].copy()
    cluster_df["cluster"] = clusters
    cluster_df["selected_k"] = effective_clusters
    cluster_df["pca_x"] = coordinates[:, 0]
    cluster_df["pca_y"] = coordinates[:, 1]

    terms_df = _cluster_top_terms(
        kmeans=kmeans,
        feature_names=vectorizer.get_feature_names_out(),
        top_terms_per_cluster=top_terms_per_cluster,
    )
    return cluster_df, terms_df, evaluation_df


def evaluate_cluster_k(matrix, *, max_k: int = 8, random_state: int = 42) -> pd.DataFrame:
    """计算不同 k 值下的 KMeans inertia，并标记肘部法选择的最佳 k。"""
    sample_count = matrix.shape[0]
    max_effective_k = min(max_k, sample_count)
    rows = []

    for k in range(1, max_effective_k + 1):
        model = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        model.fit(matrix)
        rows.append({"k": k, "inertia": model.inertia_})

    evaluation_df = pd.DataFrame(rows)
    evaluation_df["elbow_distance"] = _calculate_elbow_distances(evaluation_df)
    best_k = _select_elbow_k(evaluation_df)
    evaluation_df["is_best_k"] = evaluation_df["k"] == best_k
    return evaluation_df


def _calculate_elbow_distances(evaluation_df: pd.DataFrame) -> list[float]:
    """计算每个点到首尾连线的距离，距离最大的位置视作肘部候选。"""
    points = evaluation_df[["k", "inertia"]].to_numpy(dtype=float)
    if len(points) <= 2:
        return [0.0 for _ in points]

    start = points[0]
    end = points[-1]
    line = end - start
    line_length = np.linalg.norm(line)
    if line_length == 0:
        return [0.0 for _ in points]

    distances = []
    for point in points:
        point_vector = start - point
        distance = abs(line[0] * point_vector[1] - line[1] * point_vector[0]) / line_length
        distances.append(float(distance))
    return distances


def _select_elbow_k(evaluation_df: pd.DataFrame) -> int:
    """根据肘部法选择最佳 k；k=1 不能用于有效聚类，因此最低返回 2。"""
    candidates = evaluation_df[evaluation_df["k"] >= 2]
    if candidates.empty:
        return 1
    best_row = candidates.sort_values(["elbow_distance", "k"], ascending=[False, True]).iloc[0]
    return int(best_row["k"])


def _cluster_top_terms(
    *,
    kmeans: KMeans,
    feature_names,
    top_terms_per_cluster: int,
) -> pd.DataFrame:
    rows = []
    for cluster_id, center in enumerate(kmeans.cluster_centers_):
        top_indices = center.argsort()[::-1][:top_terms_per_cluster]
        for rank, index in enumerate(top_indices, start=1):
            rows.append(
                {
                    "cluster": cluster_id,
                    "rank": rank,
                    "word": feature_names[index],
                    "weight": center[index],
                }
            )
    return pd.DataFrame(rows, columns=["cluster", "rank", "word", "weight"])
