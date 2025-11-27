#!/usr/bin/env python3
"""
Alert System API Endpoints

These endpoints will be integrated into the main API server.
"""

# This file contains the alert endpoints to be inserted into api_server.py
# Insert these after the classify_failure endpoint and before WebSocket endpoints

ALERT_ENDPOINTS_CODE = '''

# ============================================
# Alert System Endpoints
# ============================================

@app.get("/api/alerts/rules", response_model=List[AlertRuleResponse])
async def list_alert_rules():
    """
    アラートルール一覧取得

    Returns:
        List[AlertRuleResponse]: アラートルールリスト
    """
    alert_manager = get_alert_manager()
    rules = alert_manager.get_rules()

    return [_rule_to_response(rule) for rule in rules]


@app.post("/api/alerts/rules", response_model=AlertRuleResponse)
async def create_alert_rule(rule_create: AlertRuleCreate):
    """
    アラートルール作成

    Args:
        rule_create: アラートルール作成データ

    Returns:
        AlertRuleResponse: 作成されたアラートルール
    """
    from uuid import uuid4

    alert_manager = get_alert_manager()

    # Parse sources
    sources = None
    if rule_create.sources:
        try:
            sources = [SourceSystem[s.upper()] for s in rule_create.sources]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid source system: {e}")

    # Parse severities
    severities = None
    if rule_create.severities:
        try:
            severities = [FailureSeverity[s.upper()] for s in rule_create.severities]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid severity: {e}")

    # Create rule
    rule = AlertRule(
        id=str(uuid4()),
        name=rule_create.name,
        description=rule_create.description,
        sources=sources,
        severities=severities,
        failure_types=rule_create.failure_types,
        tag_patterns=rule_create.tag_patterns,
        channels=rule_create.channels,
        priority=rule_create.priority,
        enabled=rule_create.enabled,
        cooldown_seconds=rule_create.cooldown_seconds,
    )

    alert_manager.add_rule(rule)

    logger.info(f"Created alert rule: {rule.id}")

    return _rule_to_response(rule)


@app.put("/api/alerts/rules/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(rule_id: str, rule_update: AlertRuleUpdate):
    """
    アラートルール更新

    Args:
        rule_id: ルールID
        rule_update: 更新データ

    Returns:
        AlertRuleResponse: 更新されたアラートルール
    """
    alert_manager = get_alert_manager()

    # Find rule
    rule = None
    for r in alert_manager.rules:
        if r.id == rule_id:
            rule = r
            break

    if not rule:
        raise HTTPException(status_code=404, detail=f"Alert rule {rule_id} not found")

    # Update fields
    if rule_update.name is not None:
        rule.name = rule_update.name
    if rule_update.description is not None:
        rule.description = rule_update.description
    if rule_update.sources is not None:
        try:
            rule.sources = [SourceSystem[s.upper()] for s in rule_update.sources]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid source system: {e}")
    if rule_update.severities is not None:
        try:
            rule.severities = [FailureSeverity[s.upper()] for s in rule_update.severities]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid severity: {e}")
    if rule_update.failure_types is not None:
        rule.failure_types = rule_update.failure_types
    if rule_update.tag_patterns is not None:
        rule.tag_patterns = rule_update.tag_patterns
    if rule_update.channels is not None:
        rule.channels = rule_update.channels
    if rule_update.priority is not None:
        rule.priority = rule_update.priority
    if rule_update.enabled is not None:
        rule.enabled = rule_update.enabled
    if rule_update.cooldown_seconds is not None:
        rule.cooldown_seconds = rule_update.cooldown_seconds

    logger.info(f"Updated alert rule: {rule_id}")

    return _rule_to_response(rule)


@app.delete("/api/alerts/rules/{rule_id}")
async def delete_alert_rule(rule_id: str):
    """
    アラートルール削除

    Args:
        rule_id: ルールID

    Returns:
        Dict: 削除結果
    """
    alert_manager = get_alert_manager()

    success = alert_manager.remove_rule(rule_id)

    if not success:
        raise HTTPException(status_code=404, detail=f"Alert rule {rule_id} not found")

    logger.info(f"Deleted alert rule: {rule_id}")

    return {"message": "Alert rule deleted successfully", "rule_id": rule_id}


@app.patch("/api/alerts/rules/{rule_id}/toggle")
async def toggle_alert_rule(rule_id: str):
    """
    アラートルール有効/無効切り替え

    Args:
        rule_id: ルールID

    Returns:
        AlertRuleResponse: 更新されたアラートルール
    """
    alert_manager = get_alert_manager()

    # Find rule
    rule = None
    for r in alert_manager.rules:
        if r.id == rule_id:
            rule = r
            break

    if not rule:
        raise HTTPException(status_code=404, detail=f"Alert rule {rule_id} not found")

    # Toggle enabled
    rule.enabled = not rule.enabled

    logger.info(f"Toggled alert rule {rule_id}: enabled={rule.enabled}")

    return _rule_to_response(rule)


@app.get("/api/alerts/history", response_model=List[AlertHistoryResponse])
async def get_alert_history(
    limit: int = Query(100, description="最大結果数"),
    failure_id: Optional[str] = Query(None, description="失敗IDフィルタ"),
):
    """
    アラート履歴取得

    Args:
        limit: 最大結果数
        failure_id: 失敗IDフィルタ

    Returns:
        List[AlertHistoryResponse]: アラート履歴リスト
    """
    alert_manager = get_alert_manager()

    # Get all history
    history = alert_manager.alert_history[-limit:]

    # Filter by failure_id if provided
    if failure_id:
        history = [h for h in history if h.get("failure_id") == failure_id]

    return [
        AlertHistoryResponse(
            failure_id=h["failure_id"],
            rule_id=h["rule_id"],
            channels=h["channels"],
            timestamp=h["timestamp"],
            results=h["results"],
        )
        for h in history
    ]


@app.get("/api/alerts/statistics", response_model=AlertStatisticsResponse)
async def get_alert_statistics():
    """
    アラート統計取得

    Returns:
        AlertStatisticsResponse: アラート統計
    """
    alert_manager = get_alert_manager()

    # Calculate statistics
    total_alerts = len(alert_manager.alert_history)

    by_channel = {}
    by_severity = {}
    success_count = 0

    for history_entry in alert_manager.alert_history:
        # Count by channel
        for channel in history_entry.get("channels", []):
            by_channel[channel] = by_channel.get(channel, 0) + 1

        # Count successes
        results = history_entry.get("results", [])
        if any(r.get("success") for r in results):
            success_count += 1

        # Get severity from failure
        failure_id = history_entry.get("failure_id")
        if failure_id:
            db = get_db()
            failure = db.get_failure(failure_id)
            if failure:
                sev = failure.severity.value
                by_severity[sev] = by_severity.get(sev, 0) + 1

    success_rate = (success_count / total_alerts * 100) if total_alerts > 0 else 0.0

    # Recent alerts (last 24 hours)
    from datetime import timedelta
    now = datetime.now()
    recent_start = now - timedelta(days=1)
    recent_alerts = [
        h for h in alert_manager.alert_history
        if datetime.fromisoformat(h["timestamp"]) >= recent_start
    ]

    return AlertStatisticsResponse(
        total_alerts_sent=total_alerts,
        success_rate=success_rate,
        by_channel=by_channel,
        by_severity=by_severity,
        recent_alerts=len(recent_alerts),
    )


@app.post("/api/alerts/test")
async def send_test_alert(request: TestAlertRequest):
    """
    テストアラート送信

    Args:
        request: テストアラートリクエスト

    Returns:
        Dict: 送信結果
    """
    alert_manager = get_alert_manager()

    # Check if channel exists
    if request.channel not in alert_manager.channels:
        raise HTTPException(
            status_code=404,
            detail=f"Channel '{request.channel}' not found. Available channels: {list(alert_manager.channels.keys())}"
        )

    # Create test failure
    db = get_db()
    test_failure_id = db.record_failure(
        source_system=SourceSystem.UNIFIED_MCP,
        failure_type="test_alert",
        description=request.message,
        severity=FailureSeverity.INFO,
        tags=["test"],
    )

    # Get failure
    test_failure = db.get_failure(test_failure_id)
    if not test_failure:
        raise HTTPException(status_code=500, detail="Failed to create test failure")

    # Create test alert
    from uuid import uuid4
    test_alert = Alert(
        id=str(uuid4()),
        failure=test_failure,
        rule=AlertRule(
            id="test-rule",
            name="Test Alert",
            description="Test alert from API",
            channels=[request.channel],
        ),
        severity=FailureSeverity.INFO,
        title="🧪 Test Alert",
        message=request.message,
        timestamp=datetime.now(),
    )

    # Send alert
    try:
        channel = alert_manager.channels[request.channel]
        success = await channel.send(test_alert)

        if success:
            logger.info(f"Test alert sent successfully to {request.channel}")
            return {
                "success": True,
                "message": f"Test alert sent to {request.channel}",
                "channel": request.channel,
            }
        else:
            logger.error(f"Failed to send test alert to {request.channel}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to send test alert to {request.channel}"
            )

    except Exception as e:
        logger.error(f"Error sending test alert: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error sending test alert: {str(e)}"
        )

'''
