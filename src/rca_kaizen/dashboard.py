"""
RCA-Kaizen Loop: インタラクティブダッシュボード

Streamlitベースのリアルタイムダッシュボード
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

try:
    import pandas as pd
    import plotly.express as px
    import plotly.graph_objects as go
    import streamlit as st

    STREAMLIT_AVAILABLE = True
except ImportError:
    STREAMLIT_AVAILABLE = False
    st = None
    pd = None
    px = None
    go = None

from . import (
    KNOWLEDGE_GRAPH_AVAILABLE,
    ML_AVAILABLE,
    PROACTIVE_AVAILABLE,
)

if ML_AVAILABLE:
    from .ml_analyzer import create_ml_analyzer
if PROACTIVE_AVAILABLE:
    pass
if KNOWLEDGE_GRAPH_AVAILABLE:
    from .knowledge_graph import create_knowledge_graph


logger = logging.getLogger(__name__)


def check_dependencies() -> None:
    """必要な依存関係をチェック"""
    if not STREAMLIT_AVAILABLE:
        raise ImportError(
            "Streamlit, pandas, plotly are required for dashboard. "
            "Install with: pip install -e '.[rca-ml]'"
        )


def load_detection_log(project_root: Path, hours: int = 24) -> pd.DataFrame:
    """検出ログをDataFrameに読み込み"""

    detection_log = project_root / ".rca_kaizen" / "detection_log.jsonl"

    if not detection_log.exists():
        return pd.DataFrame()

    cutoff = datetime.now() - timedelta(hours=hours)

    records = []
    with open(detection_log) as f:
        for line in f:
            try:
                record = json.loads(line)
                timestamp = datetime.fromisoformat(record["timestamp"])

                if timestamp >= cutoff:
                    records.append(
                        {
                            "timestamp": timestamp,
                            "title": record.get("title", "N/A"),
                            "category": record.get("category", "unknown"),
                            "severity": record.get("severity", "P3_LOW"),
                            "description": record.get("description", ""),
                        }
                    )
            except Exception as e:
                logger.warning(f"Failed to parse log entry: {e}")

    return pd.DataFrame(records)


def render_overview(df: pd.DataFrame) -> None:
    """概要セクション"""

    st.header("📊 RCA-Kaizen Loop ダッシュボード")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("総失敗数", len(df))

    with col2:
        p0_count = len(df[df["severity"] == "P0_CRITICAL"])
        st.metric("P0 (Critical)", p0_count, delta=None if p0_count == 0 else f"⚠️ {p0_count}")

    with col3:
        p1_count = len(df[df["severity"] == "P1_HIGH"])
        st.metric("P1 (High)", p1_count)

    with col4:
        categories = df["category"].nunique()
        st.metric("影響カテゴリー", categories)


def render_severity_chart(df: pd.DataFrame) -> None:
    """深刻度分布チャート"""

    st.subheader("🎯 深刻度分布")

    if df.empty:
        st.info("データがありません")
        return

    severity_counts = df["severity"].value_counts().reset_index()
    severity_counts.columns = ["severity", "count"]

    # 色マッピング
    color_map = {
        "P0_CRITICAL": "#FF0000",
        "P1_HIGH": "#FF8C00",
        "P2_MEDIUM": "#FFD700",
        "P3_LOW": "#90EE90",
    }

    fig = px.bar(
        severity_counts,
        x="severity",
        y="count",
        color="severity",
        color_discrete_map=color_map,
        title="失敗の深刻度分布",
    )

    st.plotly_chart(fig, use_container_width=True)


def render_category_chart(df: pd.DataFrame) -> None:
    """カテゴリー分布チャート"""

    st.subheader("📂 カテゴリー分布")

    if df.empty:
        st.info("データがありません")
        return

    category_counts = df["category"].value_counts().reset_index()
    category_counts.columns = ["category", "count"]

    fig = px.pie(category_counts, names="category", values="count", title="失敗のカテゴリー分布")

    st.plotly_chart(fig, use_container_width=True)


def render_timeline(df: pd.DataFrame) -> None:
    """時系列チャート"""

    st.subheader("📈 時系列トレンド")

    if df.empty:
        st.info("データがありません")
        return

    # 時間ごとに集計
    df_copy = df.copy()
    df_copy["hour"] = df_copy["timestamp"].dt.floor("H")

    timeline = df_copy.groupby(["hour", "severity"]).size().reset_index(name="count")

    fig = px.line(timeline, x="hour", y="count", color="severity", title="時間別失敗発生数")

    st.plotly_chart(fig, use_container_width=True)


def render_recent_failures(df: pd.DataFrame, limit: int = 10) -> None:
    """最近の失敗一覧"""

    st.subheader("🔍 最近の失敗")

    if df.empty:
        st.info("データがありません")
        return

    recent = df.sort_values("timestamp", ascending=False).head(limit)

    for _, row in recent.iterrows():
        severity_emoji = {
            "P0_CRITICAL": "🔴",
            "P1_HIGH": "🟠",
            "P2_MEDIUM": "🟡",
            "P3_LOW": "🟢",
        }.get(row["severity"], "⚪")

        with st.expander(
            f"{severity_emoji} {row['title']} - {row['timestamp'].strftime('%Y-%m-%d %H:%M')}"
        ):
            st.write(f"**カテゴリー**: {row['category']}")
            st.write(f"**深刻度**: {row['severity']}")
            st.write(f"**説明**: {row['description']}")


def render_ml_insights(project_root: Path) -> None:
    """ML分析インサイト"""

    if not ML_AVAILABLE:
        st.warning("ML分析機能が無効です。`pip install -e '.[rca-ml]'`でインストールしてください。")
        return

    st.subheader("🤖 AI/ML インサイト")

    ml_analyzer = create_ml_analyzer(project_root)

    # インサイト統計を表示
    insight_stats = ml_analyzer.get_insight_stats()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("総インサイト数", insight_stats.get("total_insights", 0))

    with col2:
        avg_confidence = insight_stats.get("avg_confidence", 0.0) * 100
        st.metric("平均信頼度", f"{avg_confidence:.1f}%")

    with col3:
        avg_risk = insight_stats.get("avg_risk_score", 0.0)
        st.metric("平均リスクスコア", f"{avg_risk:.1f}/10.0")


def render_knowledge_graph_stats(project_root: Path) -> None:
    """知識グラフ統計"""

    if not KNOWLEDGE_GRAPH_AVAILABLE:
        st.warning(
            "知識グラフ機能が無効です。`pip install -e '.[rca-ml]'`でインストールしてください。"
        )
        return

    st.subheader("🕸️ 知識グラフ")

    try:
        kg = create_knowledge_graph(project_root)
        stats = kg.get_graph_stats()

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("ノード数", stats.get("total_nodes", 0))

        with col2:
            st.metric("エッジ数", stats.get("total_edges", 0))

        with col3:
            st.metric("失敗パターン", stats.get("failures", 0))

        with col4:
            density = stats.get("density", 0.0) * 100
            st.metric("グラフ密度", f"{density:.2f}%")

        # パターン検出
        st.write("**検出されたパターン**")
        patterns = kg.detect_patterns()

        if patterns:
            for pattern in patterns[:5]:
                st.write(f"- {pattern.get('pattern_id', 'N/A')}: {pattern.get('size', 0)} 件の失敗")
        else:
            st.info("パターンが検出されませんでした")

    except Exception as e:
        st.error(f"知識グラフの読み込みに失敗: {e}")


def render_system_status(project_root: Path) -> None:
    """システムステータス"""

    st.subheader("⚙️ システムステータス")

    status_items = [
        ("Core", True, "✅"),
        ("ML Analysis", ML_AVAILABLE, "✅" if ML_AVAILABLE else "❌"),
        ("Proactive Monitoring", PROACTIVE_AVAILABLE, "✅" if PROACTIVE_AVAILABLE else "❌"),
        ("Knowledge Graph", KNOWLEDGE_GRAPH_AVAILABLE, "✅" if KNOWLEDGE_GRAPH_AVAILABLE else "❌"),
    ]

    status_df = pd.DataFrame(status_items, columns=["機能", "有効", "ステータス"])
    st.table(status_df)


def main() -> None:
    """メイン関数"""

    check_dependencies()

    st.set_page_config(page_title="RCA-Kaizen Dashboard", page_icon="📊", layout="wide")

    project_root = Path.cwd()

    # サイドバー
    with st.sidebar:
        st.title("⚙️ 設定")

        time_range = st.selectbox(
            "表示期間",
            options=[6, 12, 24, 48, 168],
            index=2,
            format_func=lambda x: f"過去 {x} 時間",
        )

        auto_refresh = st.checkbox("自動更新", value=False)

        if auto_refresh:
            st.info("30秒ごとに自動更新")
            import time

            time.sleep(30)
            st.rerun()

    # データ読み込み
    df = load_detection_log(project_root, hours=time_range)

    # 概要
    render_overview(df)

    st.divider()

    # グラフ
    col1, col2 = st.columns(2)

    with col1:
        render_severity_chart(df)

    with col2:
        render_category_chart(df)

    # 時系列
    render_timeline(df)

    st.divider()

    # AI/MLインサイト
    col1, col2 = st.columns(2)

    with col1:
        render_ml_insights(project_root)

    with col2:
        render_knowledge_graph_stats(project_root)

    st.divider()

    # 最近の失敗
    render_recent_failures(df, limit=10)

    st.divider()

    # システムステータス
    render_system_status(project_root)


if __name__ == "__main__":
    main()
