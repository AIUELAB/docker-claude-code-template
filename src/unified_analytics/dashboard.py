#!/usr/bin/env python3
"""
Unified Analytics Dashboard

RCA-Kaizen、KAIROS、OpenAI Costの3システムを統合したStreamlitダッシュボード

7ページ構成:
1. Unified Overview - 全システムのKPI統合ビュー
2. RCA-Kaizen Analytics - 失敗パターン分析
3. KAIROS Analytics - タスク複雑度分析
4. OpenAI Cost Analytics - コスト追跡
5. Cross-System Correlation - 横断分析
6. ML Predictions & Forecasts - 機械学習予測分析（Phase 7.1）
7. Unified Reports - 統合レポート生成

実行方法:
    streamlit run src/unified_analytics/dashboard.py --server.port=8500
"""

import sys
from pathlib import Path

import streamlit as st

# プロジェクトルートをsys.pathに追加
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.unified_analytics import UnifiedDashboardManager


def main() -> None:
    """ダッシュボードメイン"""
    st.set_page_config(
        page_title="Unified Analytics Platform",
        page_icon="🌐",
        layout="wide",
    )

    st.title("🌐 Unified Analytics Platform")
    st.markdown("**RCA-Kaizen × KAIROS × OpenAI Cost 統合分析**")

    # ダッシュボードマネージャー初期化
    project_root_path = st.sidebar.text_input(
        "Project Root", value=".", help="プロジェクトルートディレクトリ"
    )

    try:
        dashboard_manager = UnifiedDashboardManager(project_root_path)
    except Exception as e:
        st.error(f"Failed to initialize dashboard manager: {e}")
        return

    # ページ選択
    page = st.sidebar.radio(
        "Select Page",
        [
            "Unified Overview",
            "RCA-Kaizen Analytics",
            "KAIROS Analytics",
            "OpenAI Cost Analytics",
            "Cross-System Correlation",
            "ML Predictions",
            "Unified Reports",
        ],
    )

    # ページ表示
    if page == "Unified Overview":
        show_unified_overview(dashboard_manager)
    elif page == "RCA-Kaizen Analytics":
        show_rca_kaizen_analytics(dashboard_manager)
    elif page == "KAIROS Analytics":
        show_kairos_analytics(dashboard_manager)
    elif page == "OpenAI Cost Analytics":
        show_openai_cost_analytics(dashboard_manager)
    elif page == "Cross-System Correlation":
        show_cross_system_correlation(dashboard_manager)
    elif page == "ML Predictions":
        show_ml_predictions(dashboard_manager)
    elif page == "Unified Reports":
        show_unified_reports(dashboard_manager)


# ========================================
# Page 1: Unified Overview
# ========================================


def show_unified_overview(dashboard_manager: UnifiedDashboardManager) -> None:
    """統合概要ページ"""
    st.header("📊 Unified Overview")
    st.markdown("全システムの統合KPIビュー")

    summary = dashboard_manager.get_unified_summary()

    # システムステータス
    st.subheader("🔧 System Status")
    col1, col2, col3 = st.columns(3)

    with col1:
        status = summary["health"]["rca_kaizen"]
        emoji = "✅" if status == "healthy" else "❌"
        st.metric("RCA-Kaizen", f"{emoji} {status}")

    with col2:
        status = summary["health"]["kairos"]
        emoji = "✅" if status == "healthy" else "❌"
        st.metric("KAIROS", f"{emoji} {status}")

    with col3:
        status = summary["health"]["openai_cost"]
        emoji = "✅" if status == "healthy" else "❌"
        st.metric("OpenAI Cost", f"{emoji} {status}")

    # 統合KPI
    st.subheader("📈 統合KPI")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Postmortems", summary["totals"]["postmortems"])
        st.metric("Regression Tests", summary["totals"]["regressions"])

    with col2:
        st.metric("KAIROS Sessions", summary["totals"]["kairos_sessions"])
        st.metric("Tasks Analyzed", summary["totals"]["kairos_tasks"])

    with col3:
        st.metric("Duplicates Prevented", summary["totals"]["duplicates_prevented"])
        duplicate_rate = (
            summary["totals"]["duplicates_prevented"] / summary["totals"]["kairos_tasks"]
            if summary["totals"]["kairos_tasks"] > 0
            else 0
        )
        st.metric("Duplicate Rate", f"{duplicate_rate:.1%}")

    with col4:
        st.metric("OpenAI Requests", summary["totals"]["openai_requests"])
        st.metric("Total Cost (USD)", f"${summary['totals']['openai_cost_usd']:.2f}")

    # 全体ヘルス
    st.subheader("🏥 Overall Health")

    overall_health = summary["overall_health"]
    if overall_health == "healthy":
        st.success("✅ All systems operational")
    else:
        st.warning("⚠️ Some systems degraded")

    # ダッシュボードリンク
    st.subheader("🔗 Individual Dashboards")

    dashboards = dashboard_manager.get_all_dashboards_status()

    for name, info in dashboards.items():
        if info.get("status") == "active" or info.get("data_available"):
            conflict_warning = " ⚠️ Port Conflict" if info.get("port_conflict") else ""
            st.markdown(
                f"- **{name.replace('_', ' ').title()}**: [http://localhost:{info['port']}]({info['url']}) "
                f"(`{info['command']}`){conflict_warning}"
            )


# ========================================
# Page 2: RCA-Kaizen Analytics
# ========================================


def show_rca_kaizen_analytics(dashboard_manager: UnifiedDashboardManager) -> None:
    """RCA-Kaizen分析ページ"""
    st.header("🔄 RCA-Kaizen Analytics")
    st.markdown("失敗パターン分析と学習")

    rca = dashboard_manager.get_rca_kaizen_metrics()

    if not rca["available"]:
        st.warning("⚠️ RCA-Kaizen data not available")
        st.info("Run `./bin/rca-analyze` or `./bin/new-postmortem` to create data")
        return

    # メトリクスカード
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Postmortems", rca["total_postmortems"])

    with col2:
        st.metric("Regression Tests", rca["total_regressions"])

    with col3:
        st.metric("ML Detection Accuracy", f"{rca['ml_accuracy']:.1%}")

    # 失敗カテゴリー
    if rca["failure_categories"]:
        st.subheader("📊 Failure Categories")

        import pandas as pd

        categories_df = pd.DataFrame(
            [{"Category": cat, "Count": count} for cat, count in rca["failure_categories"].items()]
        )
        st.dataframe(categories_df, use_container_width=True)

        # カテゴリー分布グラフ
        try:
            import plotly.express as px

            fig = px.pie(
                categories_df,
                values="Count",
                names="Category",
                title="Failure Category Distribution",
            )
            st.plotly_chart(fig, use_container_width=True)
        except ImportError:
            st.info("Install plotly for visualizations: `pip install plotly`")

    st.markdown("---")
    st.markdown("**詳細**: `./bin/rca-dashboard` で完全なRCA-Kaizenダッシュボードを起動")


# ========================================
# Page 3: KAIROS Analytics
# ========================================


def show_kairos_analytics(dashboard_manager: UnifiedDashboardManager) -> None:
    """KAIROS分析ページ"""
    st.header("🎯 KAIROS Analytics")
    st.markdown("タスク複雑度とエージェントオーケストレーション")

    kairos = dashboard_manager.get_kairos_metrics()

    if not kairos["available"]:
        st.warning("⚠️ KAIROS data not available")
        st.info("Use KairosEngine to create sessions")
        return

    # メトリクスカード
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Sessions", kairos["total_sessions"])

    with col2:
        st.metric("Tasks Analyzed", kairos["total_tasks"])

    with col3:
        st.metric("Duplicates Detected", kairos["duplicates_detected"])

    with col4:
        st.metric("Duplicate Rate", f"{kairos['duplicate_rate']:.1%}")

    # リスク評価分布
    st.subheader("🛡️ Risk Assessment Distribution")

    risk_data = kairos["risk_assessments"]

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("SAFE", risk_data["safe"], delta_color="normal")

    with col2:
        st.metric("LOW", risk_data["low"], delta_color="normal")

    with col3:
        st.metric("MEDIUM", risk_data["medium"], delta_color="inverse")

    with col4:
        st.metric("HIGH", risk_data["high"], delta_color="inverse")

    with col5:
        st.metric("CRITICAL", risk_data["critical"], delta_color="inverse")

    # リスク分布グラフ
    try:
        import pandas as pd
        import plotly.express as px

        risk_df = pd.DataFrame(
            [{"Risk Level": level.upper(), "Count": count} for level, count in risk_data.items()]
        )

        fig = px.bar(
            risk_df,
            x="Risk Level",
            y="Count",
            title="Risk Assessment Distribution",
            color="Risk Level",
            color_discrete_map={
                "SAFE": "green",
                "LOW": "lightgreen",
                "MEDIUM": "yellow",
                "HIGH": "orange",
                "CRITICAL": "red",
            },
        )
        st.plotly_chart(fig, use_container_width=True)
    except ImportError:
        pass

    st.markdown("---")
    st.markdown("**詳細**: `./bin/kairos-dashboard` で完全なKAIROSダッシュボードを起動")


# ========================================
# Page 4: OpenAI Cost Analytics
# ========================================


def show_openai_cost_analytics(dashboard_manager: UnifiedDashboardManager) -> None:
    """OpenAI Cost分析ページ"""
    st.header("💰 OpenAI Cost Analytics")
    st.markdown("API使用状況とコスト追跡")

    openai = dashboard_manager.get_openai_cost_metrics()

    if not openai["available"]:
        st.warning("⚠️ OpenAI Cost data not available")
        st.info("Use OpenAI integration to track costs")
        return

    # メトリクスカード
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Requests", openai["total_requests"])

    with col2:
        st.metric("Total Cost (USD)", f"${openai['total_cost_usd']:.2f}")

    with col3:
        st.metric("Total Cost (JPY)", f"¥{openai['total_cost_jpy']:.2f}")

    # モデル別統計
    if openai["models"]:
        st.subheader("📊 Cost by Model")

        import pandas as pd

        models_df = pd.DataFrame(
            [
                {
                    "Model": model,
                    "Requests": stats["count"],
                    "Cost (USD)": f"${stats['cost_usd']:.4f}",
                }
                for model, stats in openai["models"].items()
            ]
        )
        st.dataframe(models_df, use_container_width=True)

        # モデル別コストグラフ
        try:
            import plotly.express as px

            models_chart_df = pd.DataFrame(
                [
                    {"Model": model, "Cost (USD)": stats["cost_usd"]}
                    for model, stats in openai["models"].items()
                ]
            )

            fig = px.pie(
                models_chart_df,
                values="Cost (USD)",
                names="Model",
                title="Cost Distribution by Model",
            )
            st.plotly_chart(fig, use_container_width=True)
        except ImportError:
            pass

    # プロジェクト別統計
    if openai["projects"]:
        st.subheader("📁 Cost by Project")

        import pandas as pd

        projects_df = pd.DataFrame(
            [
                {
                    "Project": project,
                    "Requests": stats["count"],
                    "Cost (USD)": f"${stats['cost_usd']:.4f}",
                }
                for project, stats in openai["projects"].items()
            ]
        )
        st.dataframe(projects_df, use_container_width=True)

    st.markdown("---")
    st.markdown("**詳細**: `./bin/openai-cost-dashboard` で完全なOpenAI Costダッシュボードを起動")


# ========================================
# Page 5: Cross-System Correlation
# ========================================


def show_cross_system_correlation(dashboard_manager: UnifiedDashboardManager) -> None:
    """クロスシステム相関分析ページ"""
    st.header("🔗 Cross-System Correlation")
    st.markdown("失敗パターン × タスク複雑度 × APIコストの相関分析")

    correlation = dashboard_manager.get_correlation_analysis()

    st.subheader("💡 インサイト")

    if not correlation["insights"]:
        st.info("十分なデータが揃っていないため、インサイトを生成できません。")
        st.markdown(
            """
データ収集のため、以下を実行してください：
- `./bin/rca-analyze` - RCA-Kaizenデータ生成
- `./bin/kairos-analyze` - KAIROSセッション作成
- OpenAI統合を使用してAPIコストを記録
"""
        )
        return

    for i, insight in enumerate(correlation["insights"], 1):
        severity_emoji = {
            "warning": "⚠️",
            "info": "ℹ️",
            "error": "❌",
        }.get(insight["severity"], "📌")

        with st.expander(f"{severity_emoji} Insight {i}: {insight['type']}", expanded=True):
            st.markdown(f"**メッセージ**: {insight['message']}")
            st.markdown(f"**推奨アクション**: {insight['recommendation']}")

    # 相関分析チャート（今後の実装）
    st.subheader("📊 相関分析チャート")
    st.info("Phase 7.1では基本的なインサイトを提供。詳細なグラフ化は今後のアップデートで実装予定。")


# ========================================
# Page 6: ML Predictions & Forecasts
# ========================================


def show_ml_predictions(dashboard_manager: UnifiedDashboardManager) -> None:
    """機械学習予測分析ページ"""
    st.header("🤖 ML Predictions & Forecasts")
    st.markdown("機械学習による失敗・コスト・リスク予測（Phase 7.1）")

    # 予測期間設定
    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader("予測設定")
    with col2:
        forecast_days = st.selectbox(
            "Forecast Days",
            options=[7, 14, 30],
            index=0,
            help="予測日数を選択",
        )

    # タブで予測種類を分ける
    tab1, tab2, tab3, tab4 = st.tabs(
        ["🔄 Failure Prediction", "💰 Cost Prediction", "🛡️ Risk Prediction", "⚠️ Anomaly Detection"]
    )

    # Tab 1: 失敗パターン予測
    with tab1:
        st.subheader("失敗パターン予測")

        try:
            from src.unified_analytics.ml import FailurePredictor

            predictor = FailurePredictor(dashboard_manager.project_root)

            # モデル学習
            with st.spinner("Training failure prediction model..."):
                metrics = predictor.train()

            # メトリクス表示
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Training Samples", len(predictor.training_data))
            with col2:
                st.metric("MAE", f"{metrics.get('mae', 0):.2f}")
            with col3:
                st.metric("RMSE", f"{metrics.get('rmse', 0):.2f}")
            with col4:
                st.metric("MAPE", f"{metrics.get('mape', 0):.1f}%")

            # 予測実行
            result = predictor.predict(steps=forecast_days)

            # 予測グラフ
            st.subheader("予測グラフ")

            try:
                import plotly.graph_objects as go

                fig = go.Figure()

                # 予測値
                fig.add_trace(
                    go.Scatter(
                        x=result.timestamps,
                        y=result.predictions,
                        mode="lines+markers",
                        name="Predicted Failures",
                        line=dict(color="blue", width=2),
                    )
                )

                # 信頼区間
                if result.confidence_lower and result.confidence_upper:
                    fig.add_trace(
                        go.Scatter(
                            x=result.timestamps + result.timestamps[::-1],
                            y=result.confidence_upper + result.confidence_lower[::-1],
                            fill="toself",
                            fillcolor="rgba(0,100,200,0.2)",
                            line=dict(color="rgba(255,255,255,0)"),
                            name="95% Confidence Interval",
                        )
                    )

                fig.update_layout(
                    title="Failure Pattern Forecast",
                    xaxis_title="Date",
                    yaxis_title="Predicted Failures",
                    hovermode="x unified",
                )

                st.plotly_chart(fig, use_container_width=True)

            except ImportError:
                st.warning("Install plotly for visualizations: `pip install plotly`")

            # 予測データテーブル
            st.subheader("予測データ")
            st.dataframe(result.to_dataframe(), use_container_width=True)

        except Exception as e:
            st.error(f"Failure prediction error: {e}")
            st.info("Ensure data is available: `./bin/rca-analyze` or `./bin/new-postmortem`")

    # Tab 2: コスト予測
    with tab2:
        st.subheader("OpenAI API コスト予測")

        try:
            from src.unified_analytics.ml import CostPredictor

            predictor = CostPredictor(dashboard_manager.project_root)

            # モデル学習
            with st.spinner("Training cost prediction model..."):
                metrics = predictor.train()

            # メトリクス表示
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Training Samples", len(predictor.training_data))
            with col2:
                st.metric("MAE (USD)", f"${metrics.get('mae', 0):.2f}")
            with col3:
                st.metric("RMSE (USD)", f"${metrics.get('rmse', 0):.2f}")
            with col4:
                st.metric("MAPE", f"{metrics.get('mape', 0):.1f}%")

            # 予測実行
            result = predictor.predict(steps=forecast_days)

            # 総コスト予測
            total_pred = predictor.predict_total_cost(steps=forecast_days)

            st.subheader("予測サマリー")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric(
                    f"Total Cost ({forecast_days} days)",
                    f"${total_pred['total_predicted_cost_usd']:.2f}",
                )
            with col2:
                st.metric("Lower Bound (95%)", f"${total_pred['confidence_lower_usd']:.2f}")
            with col3:
                st.metric("Upper Bound (95%)", f"${total_pred['confidence_upper_usd']:.2f}")

            # 予測グラフ
            st.subheader("予測グラフ")

            try:
                import plotly.graph_objects as go

                fig = go.Figure()

                # 予測値
                fig.add_trace(
                    go.Scatter(
                        x=result.timestamps,
                        y=result.predictions,
                        mode="lines+markers",
                        name="Predicted Cost (USD)",
                        line=dict(color="green", width=2),
                    )
                )

                # 信頼区間
                if result.confidence_lower and result.confidence_upper:
                    fig.add_trace(
                        go.Scatter(
                            x=result.timestamps + result.timestamps[::-1],
                            y=result.confidence_upper + result.confidence_lower[::-1],
                            fill="toself",
                            fillcolor="rgba(0,200,100,0.2)",
                            line=dict(color="rgba(255,255,255,0)"),
                            name="95% Confidence Interval",
                        )
                    )

                fig.update_layout(
                    title="Cost Forecast",
                    xaxis_title="Date",
                    yaxis_title="Predicted Cost (USD)",
                    hovermode="x unified",
                )

                st.plotly_chart(fig, use_container_width=True)

            except ImportError:
                st.warning("Install plotly for visualizations")

            # 予測データテーブル
            st.subheader("予測データ")
            st.dataframe(result.to_dataframe(), use_container_width=True)

        except Exception as e:
            st.error(f"Cost prediction error: {e}")
            st.info("Ensure OpenAI cost data is available")

    # Tab 3: リスク予測
    with tab3:
        st.subheader("タスクリスク予測")

        try:
            import pandas as pd

            from src.unified_analytics.ml import RiskPredictor

            predictor = RiskPredictor(dashboard_manager.project_root)

            # モデル学習
            with st.spinner("Training risk prediction model..."):
                metrics = predictor.train()

            # メトリクス表示
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Training Samples", len(predictor.training_data))
            with col2:
                st.metric("Accuracy", f"{metrics.get('accuracy', 0):.1%}")
            with col3:
                st.metric("Precision", f"{metrics.get('precision', 0):.1%}")
            with col4:
                st.metric("Recall", f"{metrics.get('recall', 0):.1%}")

            # リスク分布予測
            result = predictor.predict()

            st.subheader("予測リスク分布")

            # 横棒グラフ
            try:
                import plotly.express as px

                risk_df = pd.DataFrame(
                    {
                        "Risk Level": predictor.risk_levels,
                        "Percentage": result.predictions,
                    }
                )

                fig = px.bar(
                    risk_df,
                    x="Percentage",
                    y="Risk Level",
                    orientation="h",
                    title="Predicted Risk Distribution",
                    color="Risk Level",
                    color_discrete_map={
                        "SAFE": "green",
                        "LOW": "lightgreen",
                        "MEDIUM": "yellow",
                        "HIGH": "orange",
                        "CRITICAL": "red",
                    },
                )

                st.plotly_chart(fig, use_container_width=True)

            except ImportError:
                st.warning("Install plotly for visualizations")

            # 個別タスクリスク予測ツール
            st.subheader("個別タスクリスク予測")

            col1, col2, col3 = st.columns(3)
            with col1:
                file_count = st.number_input("File Count", min_value=1, max_value=100, value=5)
            with col2:
                dir_count = st.number_input("Directory Count", min_value=1, max_value=20, value=2)
            with col3:
                is_duplicate = st.checkbox("Is Duplicate")

            if st.button("Predict Risk"):
                task_risk = predictor.predict_task_risk(file_count, dir_count, is_duplicate)

                st.metric("Predicted Risk Level", task_risk["risk_level"])

                if task_risk.get("probabilities"):
                    st.subheader("Risk Probabilities")
                    prob_df = pd.DataFrame(
                        [
                            {"Risk Level": level, "Probability": prob}
                            for level, prob in task_risk["probabilities"].items()
                        ]
                    )
                    st.dataframe(prob_df, use_container_width=True)

        except Exception as e:
            st.error(f"Risk prediction error: {e}")
            st.info("Ensure KAIROS session data is available")

    # Tab 4: 異常検知
    with tab4:
        st.subheader("異常検知システム")

        try:
            import numpy as np

            from src.unified_analytics.ml import AnomalyDetector

            # 異常検知手法選択
            method = st.selectbox(
                "Detection Method",
                options=["iqr", "zscore", "isolation_forest"],
                format_func=lambda x: {
                    "iqr": "IQR (四分位範囲)",
                    "zscore": "Z-score",
                    "isolation_forest": "Isolation Forest (ML)",
                }[x],
            )

            detector = AnomalyDetector(dashboard_manager.project_root, method=method)

            # サンプルデータ（コストデータを使用）
            try:
                from src.unified_analytics.ml import CostPredictor

                cost_predictor = CostPredictor(dashboard_manager.project_root)
                cost_data = cost_predictor.load_cost_data(days=30)

                # 異常検知学習
                with st.spinner(f"Detecting anomalies using {method}..."):
                    stats = detector.train(cost_data)

                # 統計情報
                st.subheader("Detection Statistics")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Method", stats["method"])
                with col2:
                    st.metric("Samples Analyzed", stats["training_samples"])
                with col3:
                    st.metric("Features", stats["n_features"])

                # 異常検知実行
                anomaly_scores = detector.detect_anomalies(cost_data)

                # 異常カウント
                anomaly_count = int(np.sum(anomaly_scores > 0.5))
                anomaly_rate = (anomaly_count / len(anomaly_scores)) * 100

                st.metric(
                    "Anomalies Detected",
                    f"{anomaly_count} / {len(anomaly_scores)} ({anomaly_rate:.1f}%)",
                )

                # 異常スコアグラフ
                st.subheader("Anomaly Scores")

                try:
                    import plotly.express as px

                    cost_data["anomaly_score"] = anomaly_scores

                    fig = px.scatter(
                        cost_data,
                        x="timestamp",
                        y="cost_usd",
                        color="anomaly_score",
                        title="Cost with Anomaly Scores",
                        color_continuous_scale="Reds",
                    )

                    st.plotly_chart(fig, use_container_width=True)

                except ImportError:
                    st.warning("Install plotly for visualizations")

                # 異常アラート
                alerts = detector.get_anomaly_alerts(cost_data, top_n=5)

                if alerts:
                    st.subheader("⚠️ Anomaly Alerts")

                    for i, alert in enumerate(alerts, 1):
                        severity_emoji = "🔴" if alert["severity"] == "high" else "🟡"
                        with st.expander(
                            f"{severity_emoji} Alert {i}: Anomaly Score {alert['score']:.2f}"
                        ):
                            st.json(alert["data"])

            except Exception as e:
                st.error(f"Anomaly detection error: {e}")

        except Exception as e:
            st.error(f"Anomaly detector initialization error: {e}")


# ========================================
# Page 7: Unified Reports
# ========================================


def show_unified_reports(dashboard_manager: UnifiedDashboardManager) -> None:
    """統合レポート生成ページ"""
    st.header("📄 Unified Reports")
    st.markdown("3システムの統合レポート生成")

    # レポート形式選択
    report_format = st.radio(
        "Report Format",
        ["Markdown", "HTML"],
        horizontal=True,
    )

    # レポート生成ボタン
    if st.button("Generate Unified Report", type="primary"):
        with st.spinner("Generating report..."):
            try:
                report = dashboard_manager.generate_unified_report(format=report_format.lower())

                st.success("✅ Report generated successfully!")

                # プレビュー
                st.subheader("📋 Preview")

                if report_format == "Markdown":
                    st.markdown(report)
                else:
                    import streamlit.components.v1 as components

                    components.html(report, height=800, scrolling=True)

                # ダウンロードボタン
                st.download_button(
                    label=f"Download {report_format} Report",
                    data=report,
                    file_name=f"unified_report_{dashboard_manager.get_unified_summary()['timestamp'][:10]}.{report_format.lower()}",
                    mime="text/html" if report_format == "HTML" else "text/markdown",
                )

            except Exception as e:
                st.error(f"Failed to generate report: {e}")


if __name__ == "__main__":
    main()
