#!/usr/bin/env python3
"""
KAIROS Dashboard
Streamlitベースのインタラクティブダッシュボード
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .dashboard_manager import DashboardManager


def main() -> None:
    """ダッシュボードメイン"""
    st.set_page_config(
        page_title="KAIROS Dashboard",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # タイトル
    st.title("🎯 KAIROS Dashboard")
    st.markdown(
        "**K**aizen **A**utomated **I**ntelligent **R**oot-cause **O**rchestration **S**ystem"
    )

    # プロジェクトルート取得
    project_root = st.sidebar.text_input(
        "Project Root",
        value=str(Path.cwd()),
        help="KAIROSプロジェクトのルートディレクトリ",
    )

    # DashboardManager初期化
    dashboard_manager = DashboardManager(project_root)

    # サイドバー
    st.sidebar.header("📊 Navigation")
    page = st.sidebar.radio(
        "Select Page",
        ["Overview", "Sessions", "Phase Statistics", "Integration Status", "Reports"],
    )

    # ページルーティング
    if page == "Overview":
        show_overview(dashboard_manager)
    elif page == "Sessions":
        show_sessions(dashboard_manager)
    elif page == "Phase Statistics":
        show_phase_statistics(dashboard_manager)
    elif page == "Integration Status":
        show_integration_status(dashboard_manager)
    elif page == "Reports":
        show_reports(dashboard_manager)


def show_overview(dashboard_manager: DashboardManager) -> None:
    """概要ページ"""
    st.header("📈 Overview")

    # 集計統計取得
    stats = dashboard_manager.get_aggregate_statistics()

    # メトリクスカード
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Sessions", stats["total_sessions"])

    with col2:
        st.metric("Total Tasks", stats["total_tasks"])

    with col3:
        st.metric("Duplicates Detected", stats["total_duplicates"])

    with col4:
        duplicate_rate = stats.get("duplicate_rate", 0)
        st.metric("Duplicate Rate", f"{duplicate_rate:.1%}")

    st.divider()

    # Phase別統計
    st.subheader("Phase Statistics")

    phase_stats = stats.get("phase_stats", {})

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Phase 1-2: Foundation & Orchestration")
        st.metric(
            "Tasks Analyzed",
            phase_stats.get("phase1_2", {}).get("tasks_analyzed", 0),
        )

        st.markdown("### Phase 3: Memory & Learning")
        phase3 = phase_stats.get("phase3", {})
        st.metric("Duplicates Detected", phase3.get("duplicates_detected", 0))
        st.metric("Failures Learned", phase3.get("failures_learned", 0))
        st.metric("History Size", phase3.get("history_size", 0))

    with col2:
        st.markdown("### Phase 4: Proactive Prevention")
        phase4 = phase_stats.get("phase4", {})
        st.metric("Risk Assessments", phase4.get("assessments_performed", 0))
        st.metric("Warnings Issued", phase4.get("warnings_issued", 0))
        st.metric("Executions Prevented", phase4.get("executions_prevented", 0))

        st.markdown("### Phase 5: System Integration")
        phase5 = phase_stats.get("phase5", {})
        st.metric("Serena Saves", phase5.get("serena_saves", 0))
        st.metric("PDCA Registrations", phase5.get("pdca_registrations", 0))
        st.metric("RCA-Kaizen Records", phase5.get("rca_kaizen_records", 0))


def show_sessions(dashboard_manager: DashboardManager) -> None:
    """セッション一覧ページ"""
    st.header("📝 Sessions")

    # セッション取得
    sessions = dashboard_manager.get_all_sessions()

    if not sessions:
        st.warning("No sessions found. Run KAIROS to create sessions.")
        return

    # セッション数表示
    st.info(f"Found {len(sessions)} sessions")

    # 最近のセッション
    days = st.slider("Show sessions from last N days", 1, 30, 7)
    recent_sessions = dashboard_manager.get_recent_sessions(days)

    st.subheader(f"Recent Sessions (Last {days} days)")
    st.write(f"Showing {len(recent_sessions)} sessions")

    # セッションテーブル
    if recent_sessions:
        session_data = []
        for session in recent_sessions:
            session_id = session.get("session_id", "unknown")
            duration = session.get("duration_seconds", 0)
            metrics = session.get("metrics", {})

            session_data.append(
                {
                    "Session ID": session_id,
                    "Duration (s)": f"{duration:.2f}",
                    "Tasks": metrics.get("total_tasks_analyzed", 0),
                    "Delegations": metrics.get("total_delegations", 0),
                }
            )

        df = pd.DataFrame(session_data)
        st.dataframe(df, use_container_width=True)

    st.divider()

    # セッション詳細
    st.subheader("Session Details")

    session_ids = [s.get("session_id", "unknown") for s in sessions]
    selected_session_id = st.selectbox("Select Session", session_ids)

    if selected_session_id:
        session = dashboard_manager.get_session_by_id(selected_session_id)

        if session:
            # セッション情報
            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**Session ID**")
                st.code(session.get("session_id", "unknown"))

                st.markdown("**Duration**")
                duration = session.get("duration_seconds", 0)
                st.write(f"{duration:.2f} seconds")

            with col2:
                st.markdown("**Metrics**")
                metrics = session.get("metrics", {})
                st.json(metrics)

            # Phase別統計（タブ）
            tab1, tab2, tab3, tab4 = st.tabs(["Phase 1-2", "Phase 3", "Phase 4", "Phase 5"])

            with tab1:
                st.markdown("### Foundation & Orchestration")
                st.json(session.get("metrics", {}))
                st.json(session.get("context_stats", {}))

            with tab2:
                st.markdown("### Memory & Learning")
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.markdown("**Duplicate Detection**")
                    st.json(session.get("duplicate_detector_stats", {}))

                with col2:
                    st.markdown("**Memory Manager**")
                    st.json(session.get("memory_manager_stats", {}))

                with col3:
                    st.markdown("**Learning Engine**")
                    st.json(session.get("learning_engine_stats", {}))

            with tab3:
                st.markdown("### Proactive Prevention")
                st.json(session.get("prevention_engine_stats", {}))

            with tab4:
                st.markdown("### System Integration")
                st.json(session.get("integration_stats", {}))


def show_phase_statistics(dashboard_manager: DashboardManager) -> None:
    """Phase別統計ページ"""
    st.header("📊 Phase Statistics")

    stats = dashboard_manager.get_aggregate_statistics()
    phase_stats = stats.get("phase_stats", {})

    # Phase 1-2
    st.subheader("Phase 1-2: Foundation & Orchestration")
    phase1_2 = phase_stats.get("phase1_2", {})

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Tasks Analyzed", phase1_2.get("tasks_analyzed", 0))

    # Phase 3
    st.subheader("Phase 3: Memory & Learning")
    phase3 = phase_stats.get("phase3", {})

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Duplicates Detected", phase3.get("duplicates_detected", 0))
    with col2:
        st.metric("Failures Learned", phase3.get("failures_learned", 0))
    with col3:
        st.metric("History Size", phase3.get("history_size", 0))

    # Phase 4
    st.subheader("Phase 4: Proactive Prevention")
    phase4 = phase_stats.get("phase4", {})

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Risk Assessments", phase4.get("assessments_performed", 0))
    with col2:
        st.metric("Warnings Issued", phase4.get("warnings_issued", 0))
    with col3:
        st.metric("Executions Prevented", phase4.get("executions_prevented", 0))

    # グラフ
    if phase4.get("assessments_performed", 0) > 0:
        warnings = phase4.get("warnings_issued", 0)
        prevented = phase4.get("executions_prevented", 0)
        safe = phase4.get("assessments_performed", 0) - warnings - prevented

        fig = go.Figure(
            data=[
                go.Pie(
                    labels=["Safe", "Warnings", "Prevented"],
                    values=[safe, warnings, prevented],
                    hole=0.3,
                )
            ]
        )
        fig.update_layout(title="Risk Assessment Distribution")
        st.plotly_chart(fig, use_container_width=True)

    # Phase 5
    st.subheader("Phase 5: System Integration")
    phase5 = phase_stats.get("phase5", {})

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Serena Saves", phase5.get("serena_saves", 0))
    with col2:
        st.metric("PDCA Registrations", phase5.get("pdca_registrations", 0))
    with col3:
        st.metric("RCA-Kaizen Records", phase5.get("rca_kaizen_records", 0))


def show_integration_status(dashboard_manager: DashboardManager) -> None:
    """統合ステータスページ"""
    st.header("🔗 Integration Status")

    integration_status = dashboard_manager.get_integration_status()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### Serena MCP")
        if integration_status.get("serena_enabled"):
            st.success("✅ Enabled")
        else:
            st.error("❌ Disabled")

        if integration_status.get("serena_available"):
            st.success("✅ Available")
        else:
            st.warning("⚠️ Unavailable")

    with col2:
        st.markdown("### PDCA Guardian")
        if integration_status.get("pdca_enabled"):
            st.success("✅ Enabled")
        else:
            st.error("❌ Disabled")

        if integration_status.get("pdca_available"):
            st.success("✅ Available")
        else:
            st.warning("⚠️ Unavailable")

    with col3:
        st.markdown("### RCA-Kaizen")
        if integration_status.get("rca_kaizen_enabled"):
            st.success("✅ Enabled")
        else:
            st.error("❌ Disabled")

    st.divider()

    st.info(
        """
        **Integration Status Legend:**
        - **Enabled**: システムが統合を試みる設定
        - **Available**: システムが実際に利用可能
        - **Disabled**: システムが統合を試みない設定
        - **Unavailable**: システムが利用不可（サーバー未起動など）
        """
    )


def show_reports(dashboard_manager: DashboardManager) -> None:
    """レポート生成ページ"""
    st.header("📄 Reports")

    # セッション選択
    sessions = dashboard_manager.get_all_sessions()

    if not sessions:
        st.warning("No sessions found. Run KAIROS to create sessions.")
        return

    session_ids = [s.get("session_id", "unknown") for s in sessions]
    selected_session_id = st.selectbox("Select Session", session_ids)

    # レポート形式選択
    format = st.radio("Report Format", ["Markdown", "HTML"], horizontal=True)

    # レポート生成ボタン
    if st.button("Generate Report", type="primary"):
        with st.spinner("Generating report..."):
            report = dashboard_manager.generate_session_report(selected_session_id, format.lower())

        st.success("Report generated!")

        if format == "Markdown":
            st.markdown("### Report Preview")
            st.markdown(report)

            # ダウンロードボタン
            st.download_button(
                label="Download Markdown Report",
                data=report,
                file_name=f"kairos_report_{selected_session_id}.md",
                mime="text/markdown",
            )

        elif format == "HTML":
            st.markdown("### Report Preview")
            st.components.v1.html(report, height=600, scrolling=True)

            # ダウンロードボタン
            st.download_button(
                label="Download HTML Report",
                data=report,
                file_name=f"kairos_report_{selected_session_id}.html",
                mime="text/html",
            )


if __name__ == "__main__":
    main()
