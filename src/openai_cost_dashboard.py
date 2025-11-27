"""
OpenAI API コスト可視化ダッシュボード

Streamlit + Plotlyによるリアルタイムコスト監視
"""

import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from .openai_cost_exporter import ExportOptions, OpenAICostExporter
from .openai_cost_tracker import PRICING, OpenAICostTracker, get_cost_tracker


def create_cost_trend_chart(tracker: OpenAICostTracker, hours: int = 24) -> go.Figure:
    """
    コスト推移グラフ作成

    Args:
        tracker: コストトラッカー
        hours: 期間（時間）

    Returns:
        Plotlyグラフオブジェクト
    """
    # データ取得
    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()

    import sqlite3

    with sqlite3.connect(str(tracker.db_path)) as conn:
        query = """
            SELECT
                timestamp,
                model,
                total_cost_usd
            FROM usage
            WHERE timestamp >= ? AND project_id = ?
            ORDER BY timestamp
        """
        df = pd.read_sql_query(query, conn, params=(cutoff, tracker.project_id))

    if df.empty:
        # データなしの場合
        fig = go.Figure()
        fig.add_annotation(
            text="データがありません",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=20, color="gray"),
        )
        return fig

    # タイムスタンプをdatetimeに変換
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # 累積コスト計算
    df["cumulative_cost"] = df["total_cost_usd"].cumsum()

    # グラフ作成
    fig = go.Figure()

    # 累積コストライン
    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["cumulative_cost"],
            mode="lines+markers",
            name="累積コスト",
            line=dict(color="#1f77b4", width=2),
            marker=dict(size=6),
            hovertemplate="<b>%{x}</b><br>累積: $%{y:.4f}<extra></extra>",
        )
    )

    # レイアウト設定
    fig.update_layout(
        title=f"コスト推移（過去{hours}時間）",
        xaxis_title="時刻",
        yaxis_title="累積コスト (USD)",
        hovermode="x unified",
        template="plotly_white",
        height=400,
    )

    return fig


def create_model_breakdown_chart(tracker: OpenAICostTracker, hours: int | None = 24) -> go.Figure:
    """
    モデル別コスト内訳グラフ

    Args:
        tracker: コストトラッカー
        hours: 期間（Noneの場合は全期間）

    Returns:
        Plotlyグラフオブジェクト
    """
    summary = tracker.get_summary(hours=hours)

    if not summary.by_model:
        # データなしの場合
        fig = go.Figure()
        fig.add_annotation(
            text="データがありません",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=20, color="gray"),
        )
        return fig

    # データ準備
    models = list(summary.by_model.keys())
    costs_usd = [summary.by_model[m]["cost_usd"] for m in models]
    [summary.by_model[m]["cost_jpy"] for m in models]
    [summary.by_model[m]["requests"] for m in models]

    # カラーマップ
    colors = px.colors.qualitative.Plotly[: len(models)]

    # 円グラフ作成
    fig = go.Figure(
        data=[
            go.Pie(
                labels=models,
                values=costs_usd,
                marker=dict(colors=colors),
                hovertemplate="<b>%{label}</b><br>"
                + "コスト: $%{value:.4f}<br>"
                + "割合: %{percent}<extra></extra>",
                textposition="inside",
                textinfo="percent+label",
            )
        ]
    )

    # レイアウト設定
    period_text = f"過去{hours}時間" if hours else "全期間"
    fig.update_layout(
        title=f"モデル別コスト内訳（{period_text}）", template="plotly_white", height=400
    )

    return fig


def create_hourly_cost_chart(tracker: OpenAICostTracker, hours: int = 24) -> go.Figure:
    """
    時間別コストグラフ

    Args:
        tracker: コストトラッカー
        hours: 期間（時間）

    Returns:
        Plotlyグラフオブジェクト
    """
    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()

    import sqlite3

    with sqlite3.connect(str(tracker.db_path)) as conn:
        query = """
            SELECT
                timestamp,
                total_cost_usd
            FROM usage
            WHERE timestamp >= ? AND project_id = ?
            ORDER BY timestamp
        """
        df = pd.read_sql_query(query, conn, params=(cutoff, tracker.project_id))

    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="データがありません",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=20, color="gray"),
        )
        return fig

    # タイムスタンプをdatetimeに変換
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # 1時間ごとにグループ化
    df["hour"] = df["timestamp"].dt.floor("H")
    hourly_costs = df.groupby("hour")["total_cost_usd"].sum().reset_index()

    # 棒グラフ作成
    fig = go.Figure(
        data=[
            go.Bar(
                x=hourly_costs["hour"],
                y=hourly_costs["total_cost_usd"],
                marker_color="#2ca02c",
                hovertemplate="<b>%{x}</b><br>コスト: $%{y:.4f}<extra></extra>",
            )
        ]
    )

    # レイアウト設定
    fig.update_layout(
        title=f"時間別コスト（過去{hours}時間）",
        xaxis_title="時刻",
        yaxis_title="コスト (USD)",
        template="plotly_white",
        height=400,
    )

    return fig


def create_request_count_chart(tracker: OpenAICostTracker, hours: int = 24) -> go.Figure:
    """
    リクエスト数推移グラフ

    Args:
        tracker: コストトラッカー
        hours: 期間（時間）

    Returns:
        Plotlyグラフオブジェクト
    """
    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()

    import sqlite3

    with sqlite3.connect(str(tracker.db_path)) as conn:
        query = """
            SELECT
                timestamp,
                model
            FROM usage
            WHERE timestamp >= ? AND project_id = ?
            ORDER BY timestamp
        """
        df = pd.read_sql_query(query, conn, params=(cutoff, tracker.project_id))

    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="データがありません",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=20, color="gray"),
        )
        return fig

    # タイムスタンプをdatetimeに変換
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # 1時間ごとにグループ化
    df["hour"] = df["timestamp"].dt.floor("H")
    hourly_requests = df.groupby(["hour", "model"]).size().reset_index(name="count")

    # モデル別に色分け
    fig = go.Figure()

    for model in hourly_requests["model"].unique():
        model_data = hourly_requests[hourly_requests["model"] == model]
        fig.add_trace(
            go.Scatter(
                x=model_data["hour"],
                y=model_data["count"],
                mode="lines+markers",
                name=model,
                line=dict(width=2),
                marker=dict(size=6),
                hovertemplate="<b>%{fullData.name}</b><br>%{x}<br>リクエスト: %{y}<extra></extra>",
            )
        )

    # レイアウト設定
    fig.update_layout(
        title=f"リクエスト数推移（過去{hours}時間）",
        xaxis_title="時刻",
        yaxis_title="リクエスト数",
        template="plotly_white",
        height=400,
        hovermode="x unified",
    )

    return fig


def display_budget_status(tracker: OpenAICostTracker, monthly_budget_usd: float) -> None:
    """
    予算状況表示

    Args:
        tracker: コストトラッカー
        monthly_budget_usd: 月間予算（USD）
    """
    status = tracker.get_budget_status(monthly_budget_usd)

    # メトリクス表示
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("月間予算", f"${status['budget_usd']:.2f}", f"¥{status['budget_usd'] * 150:.0f}")

    with col2:
        st.metric("使用額", f"${status['used_usd']:.4f}", f"¥{status['used_jpy']:.2f}")

    with col3:
        st.metric("残額", f"${status['remaining_usd']:.4f}", f"¥{status['remaining_jpy']:.2f}")

    with col4:
        delta_color = "normal" if status["used_percentage"] < 75 else "inverse"
        st.metric(
            "使用率",
            f"{status['used_percentage']:.1f}%",
            status["warning_level"],
            delta_color=delta_color,
        )

    # プログレスバー
    if status["used_percentage"] >= 100:
        st.error(f"🚨 予算超過！（{status['used_percentage']:.1f}%）")
    elif status["used_percentage"] >= 90:
        st.warning(f"⚠️ 予算の90%以上を使用しています（{status['used_percentage']:.1f}%）")
    elif status["used_percentage"] >= 75:
        st.info(f"⚡ 予算の75%以上を使用しています（{status['used_percentage']:.1f}%）")
    else:
        st.success(f"✅ 予算内です（{status['used_percentage']:.1f}%）")

    st.progress(min(status["used_percentage"] / 100, 1.0))


def display_pricing_table() -> None:
    """料金表表示"""
    st.subheader("📊 OpenAI API 料金表（推定値）")

    pricing_data = []
    for model, pricing in PRICING.items():
        if "input" in pricing:
            # テキストモデル
            pricing_data.append(
                {
                    "モデル": model.value,
                    "入力（1Kトークン）": f"${pricing['input']:.6f}",
                    "出力（1Kトークン）": f"${pricing['output']:.6f}",
                    "タイプ": "テキスト",
                }
            )
        elif "per_second" in pricing:
            # 動画モデル
            pricing_data.append(
                {
                    "モデル": model.value,
                    "入力（1Kトークン）": "-",
                    "出力（1Kトークン）": f"${pricing['per_second']:.2f}/秒",
                    "タイプ": "動画",
                }
            )
        elif "per_minute" in pricing:
            # 音声モデル
            pricing_data.append(
                {
                    "モデル": model.value,
                    "入力（1Kトークン）": "-",
                    "出力（1Kトークン）": f"${pricing['per_minute']:.3f}/分",
                    "タイプ": "音声",
                }
            )
        elif "per_1m_chars" in pricing:
            # TTS
            pricing_data.append(
                {
                    "モデル": model.value,
                    "入力（1Kトークン）": "-",
                    "出力（1Kトークン）": f"${pricing['per_1m_chars']:.2f}/1M文字",
                    "タイプ": "TTS",
                }
            )

    df = pd.DataFrame(pricing_data)
    st.dataframe(df, use_container_width=True)

    st.caption(
        "※ 2025年10月時点の推定値です。最新の料金は[OpenAI公式サイト](https://openai.com/pricing)でご確認ください。"
    )


def main() -> None:
    """メインダッシュボード"""
    st.set_page_config(page_title="OpenAI API コストダッシュボード", page_icon="💰", layout="wide")

    st.title("💰 OpenAI API コストダッシュボード")
    st.markdown("リアルタイムでOpenAI APIの使用コストを監視")

    # サイドバー設定
    with st.sidebar:
        st.header("⚙️ 設定")

        # プロジェクトルート
        project_root = st.text_input(
            "プロジェクトルート", value=str(Path.cwd()), help="コストデータベースの場所"
        )

        # トラッカー初期化（プロジェクト一覧取得のため）
        temp_tracker = get_cost_tracker(Path(project_root))
        projects = temp_tracker.list_projects()

        # プロジェクト選択
        project_options = ["全プロジェクト"] + [p["project_id"] for p in projects]
        selected_project = st.selectbox(
            "プロジェクト", options=project_options, help="表示するプロジェクトを選択"
        )

        # 選択されたプロジェクトIDを決定
        display_project_id = None if selected_project == "全プロジェクト" else selected_project

        # 日付範囲フィルタ
        st.subheader("📅 日付範囲")
        use_date_range = st.checkbox("日付範囲でフィルタ", value=False)

        if use_date_range:
            start_date = st.date_input("開始日", value=datetime.now() - timedelta(days=7))
            end_date = st.date_input("終了日", value=datetime.now())
            start_datetime = datetime.combine(start_date, datetime.min.time()).isoformat()
            end_datetime = datetime.combine(end_date, datetime.max.time()).isoformat()
            hours = None  # 日付範囲使用時はhoursを無効化
        else:
            # 表示期間
            hours = st.selectbox(
                "表示期間",
                options=[1, 6, 12, 24, 48, 72, 168],  # 168=1週間
                index=3,  # デフォルト24時間
                format_func=lambda x: f"過去{x}時間" if x < 168 else "過去1週間",
            )
            start_datetime = None
            end_datetime = None

        # 月間予算
        monthly_budget = st.number_input(
            "月間予算（USD）", min_value=0.0, value=100.0, step=10.0, help="月間のOpenAI API予算"
        )

        # 自動更新
        auto_refresh = st.checkbox("自動更新（30秒）", value=False)
        if auto_refresh:
            st.rerun()

        st.divider()

        # データエクスポート
        st.header("📤 データエクスポート")

        export_format = st.radio("形式", ["CSV", "JSON"], horizontal=True)

        if st.button("エクスポート", use_container_width=True):
            exporter = OpenAICostExporter(temp_tracker)

            with tempfile.NamedTemporaryFile(
                delete=False, suffix=f".{export_format.lower()}"
            ) as tmp:
                options = ExportOptions(
                    format="json_pretty" if export_format == "JSON" else "csv",
                    start_date=start_datetime.split("T")[0] if use_date_range else None,
                    end_date=end_datetime.split("T")[0] if use_date_range else None,
                )

                result = exporter.export(Path(tmp.name), options)

                if result["success"]:
                    with open(tmp.name, "rb") as f:
                        st.download_button(
                            label=f"📥 {export_format}ダウンロード",
                            data=f,
                            file_name=f"openai_costs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{export_format.lower()}",
                            mime="text/csv" if export_format == "CSV" else "application/json",
                            use_container_width=True,
                        )
                    st.success(f"✅ {result['records']}件エクスポート完了")
                    os.unlink(tmp.name)
                else:
                    st.error("❌ エクスポート失敗")

        st.divider()

        # 統計情報
        st.header("📊 統計情報")

        # プロジェクト指定でsummary取得
        if display_project_id:
            tracker_for_stats = OpenAICostTracker(
                project_root=Path(project_root), project_id=display_project_id
            )
        else:
            tracker_for_stats = temp_tracker

        summary = tracker_for_stats.get_summary(hours=hours)

        st.metric("総リクエスト数", f"{summary.total_requests:,}")
        st.metric("総トークン数", f"{summary.total_tokens:,}")
        st.metric("総コスト (USD)", f"${summary.total_cost_usd:.4f}")
        st.metric("総コスト (JPY)", f"¥{summary.total_cost_jpy:.2f}")

    # トラッカー初期化（プロジェクト指定）
    if display_project_id:
        tracker = OpenAICostTracker(project_root=Path(project_root), project_id=display_project_id)
    else:
        tracker = get_cost_tracker(Path(project_root))

    # プロジェクト情報表示
    if display_project_id and display_project_id != "default":
        st.info(f"📂 プロジェクト: **{display_project_id}**")

    # プロジェクト一覧表示（全プロジェクト選択時のみ）
    if not display_project_id and len(projects) > 1:
        st.header("📊 プロジェクト一覧")

        project_data = []
        for project in projects:
            project_data.append(
                {
                    "プロジェクトID": project["project_id"],
                    "リクエスト数": f"{project['total_requests']:,}",
                    "トークン数": f"{project['total_tokens']:,}",
                    "コスト (USD)": f"${project['total_cost_usd']:.4f}",
                    "コスト (JPY)": f"¥{project['total_cost_jpy']:.2f}",
                    "期間": f"{project['first_request'][:10]} 〜 {project['last_request'][:10]}",
                }
            )

        df_projects = pd.DataFrame(project_data)
        st.dataframe(df_projects, use_container_width=True, hide_index=True)

        st.divider()

    # 予算状況
    st.header("💳 予算状況")
    display_budget_status(tracker, monthly_budget)

    st.divider()

    # グラフ表示
    st.header("📈 コスト分析")

    # 1行目: コスト推移 + モデル別内訳
    col1, col2 = st.columns(2)

    with col1:
        st.plotly_chart(create_cost_trend_chart(tracker, hours), use_container_width=True)

    with col2:
        st.plotly_chart(create_model_breakdown_chart(tracker, hours), use_container_width=True)

    # 2行目: 時間別コスト + リクエスト数推移
    col3, col4 = st.columns(2)

    with col3:
        st.plotly_chart(create_hourly_cost_chart(tracker, hours), use_container_width=True)

    with col4:
        st.plotly_chart(create_request_count_chart(tracker, hours), use_container_width=True)

    st.divider()

    # 料金表
    display_pricing_table()

    st.divider()

    # 使用履歴テーブル
    st.header("📋 使用履歴")

    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()

    import sqlite3

    with sqlite3.connect(str(tracker.db_path)) as conn:
        query = """
            SELECT
                timestamp,
                model,
                input_tokens,
                output_tokens,
                total_tokens,
                total_cost_usd,
                purpose
            FROM usage
            WHERE timestamp >= ?
            ORDER BY timestamp DESC
            LIMIT 100
        """
        df = pd.read_sql_query(query, conn, params=(cutoff,))

    if not df.empty:
        df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
        df["total_cost_jpy"] = df["total_cost_usd"] * 150

        # カラム名を日本語に
        df_display = df.rename(
            columns={
                "timestamp": "時刻",
                "model": "モデル",
                "input_tokens": "入力トークン",
                "output_tokens": "出力トークン",
                "total_tokens": "総トークン",
                "total_cost_usd": "コスト (USD)",
                "total_cost_jpy": "コスト (JPY)",
                "purpose": "用途",
            }
        )

        st.dataframe(df_display, use_container_width=True, hide_index=True)
    else:
        st.info("表示する履歴がありません")

    # フッター
    st.divider()
    st.caption("💡 データは `.openai_cost/usage.db` に保存されています")


if __name__ == "__main__":
    main()
