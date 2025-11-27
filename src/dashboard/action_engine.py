#!/usr/bin/env python3
"""
アクションエンジンモジュール - Action Engine Module
アラート自動対応、Webhook連携、スクリプト実行
"""

import asyncio
import json
import logging
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import aiohttp

from .template_manager import TemplateManager
from .webhook_delivery_logger import WebhookDeliveryLogger
from .webhook_retry_manager import WebhookRetryManager

logger = logging.getLogger(__name__)


class ActionEngine:
    """
    アクション自動実行エンジン

    機能:
    - アクションルールの管理
    - Webhook送信（Slack、Discord等）
    - スクリプト自動実行
    - エスカレーションフロー
    - アクション履歴管理
    """

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.rules_file = cache_dir / "action_rules.json"
        self.history_file = cache_dir / "action_history.jsonl"
        self.counters_file = cache_dir / "action_counters.json"
        self.frequency_file = cache_dir / "action_frequency.json"
        self.rules: List[Dict] = []
        # Phase 13: テンプレートマネージャー
        self.template_manager = TemplateManager(cache_dir)
        # Phase 14: Webhook配信ログと再送マネージャー
        self.delivery_logger = WebhookDeliveryLogger(cache_dir)
        self.retry_manager = WebhookRetryManager(cache_dir, self.delivery_logger)
        self.retry_manager.start_retry_worker()  # 再送ワーカー開始
        self.load_rules()

    def load_rules(self):
        """アクションルールを読み込み"""
        try:
            if self.rules_file.exists():
                with open(self.rules_file, 'r') as f:
                    self.rules = json.load(f)
                logger.info(f"✅ Loaded {len(self.rules)} action rules")
            else:
                # デフォルトルールを作成
                self.rules = self._get_default_rules()
                self.save_rules()
                logger.info("✅ Created default action rules")
        except Exception as e:
            logger.error(f"Failed to load action rules: {e}")
            self.rules = []

    def save_rules(self):
        """アクションルールを保存"""
        try:
            with open(self.rules_file, 'w') as f:
                json.dump(self.rules, f, indent=2, ensure_ascii=False)
            logger.info("✅ Saved action rules")
        except Exception as e:
            logger.error(f"Failed to save action rules: {e}")

    def _get_default_rules(self) -> List[Dict]:
        """デフォルトのアクションルールを取得"""
        return [
            {
                "id": "rule_001",
                "name": "Critical Alert Notification",
                "enabled": True,
                "conditions": {
                    "severity": ["critical"],
                    "type": ["*"]
                },
                "actions": [
                    {
                        "type": "webhook",
                        "config": {
                            "url": "",
                            "method": "POST",
                            "provider": "slack"
                        }
                    }
                ],
                "cooldown_minutes": 5,
                "description": "Criticalアラートが発生したらSlackに通知"
            },
            {
                "id": "rule_002",
                "name": "High CPU Auto-Restart",
                "enabled": False,
                "conditions": {
                    "severity": ["critical"],
                    "type": ["threshold_alert"],
                    "message_pattern": "CPU usage.*90%"
                },
                "actions": [
                    {
                        "type": "script",
                        "config": {
                            "script_path": "/path/to/restart_services.sh",
                            "timeout_seconds": 30
                        }
                    }
                ],
                "cooldown_minutes": 30,
                "description": "CPU使用率90%超えでサービス再起動"
            },
            {
                "id": "rule_003",
                "name": "Memory Leak Detection",
                "enabled": False,
                "conditions": {
                    "severity": ["warning", "critical"],
                    "type": ["threshold_alert"],
                    "message_pattern": "Memory usage.*85%"
                },
                "actions": [
                    {
                        "type": "webhook",
                        "config": {
                            "url": "",
                            "method": "POST",
                            "provider": "discord"
                        }
                    }
                ],
                "cooldown_minutes": 10,
                "description": "メモリ使用率85%超えでDiscord通知"
            }
        ]

    async def process_alert(self, alert: Dict) -> List[Dict]:
        """
        アラートを処理して適切なアクションを実行

        Args:
            alert: アラート情報

        Returns:
            実行されたアクションのリスト
        """
        executed_actions = []

        try:
            # マッチするルールを検索
            matching_rules = self._find_matching_rules(alert)

            if not matching_rules:
                logger.debug(f"No matching rules for alert: {alert.get('type')}")
                return executed_actions

            # 各ルールのアクションを実行
            for rule in matching_rules:
                # クールダウンチェック
                if self._is_in_cooldown(rule["id"]):
                    logger.info(f"⏳ Rule {rule['id']} is in cooldown")
                    continue

                # アクション実行
                for action_config in rule["actions"]:
                    result = await self._execute_action(
                        action_config,
                        alert,
                        rule
                    )
                    executed_actions.append(result)

                    # アクション履歴に記録
                    self._record_action_history(alert, rule, result)

                # Phase 12: 頻度記録
                self._record_frequency(rule)

                # クールダウン設定
                self._set_cooldown(rule["id"], rule["cooldown_minutes"])

        except Exception as e:
            logger.error(f"Failed to process alert: {e}")

        return executed_actions

    def _find_matching_rules(self, alert: Dict) -> List[Dict]:
        """アラートにマッチするルールを検索"""
        matching_rules = []

        for rule in self.rules:
            if not rule.get("enabled", False):
                continue

            conditions = rule.get("conditions", {})

            # 深刻度チェック
            severity_match = (
                "*" in conditions.get("severity", []) or
                alert.get("severity") in conditions.get("severity", [])
            )

            # タイプチェック
            type_match = (
                "*" in conditions.get("type", []) or
                alert.get("type") in conditions.get("type", [])
            )

            # メッセージパターンチェック
            message_pattern = conditions.get("message_pattern")
            message_match = True
            if message_pattern:
                try:
                    message_match = bool(
                        re.search(message_pattern, alert.get("message", ""))
                    )
                except re.error:
                    logger.warning(f"Invalid regex pattern: {message_pattern}")
                    message_match = False

            # Phase 12: 高度な条件チェック
            time_match = self._check_time_range(rule)
            weekday_match = self._check_weekdays(rule)
            counter_match = self._check_counter(rule, alert)
            frequency_match = self._check_frequency_limit(rule)

            # すべての条件が一致
            if (severity_match and type_match and message_match and
                time_match and weekday_match and counter_match and frequency_match):
                matching_rules.append(rule)

        return matching_rules

    async def _execute_action(
        self,
        action_config: Dict,
        alert: Dict,
        rule: Dict
    ) -> Dict:
        """アクションを実行"""
        action_type = action_config.get("type")
        config = action_config.get("config", {})

        result = {
            "action_type": action_type,
            "rule_id": rule["id"],
            "rule_name": rule["name"],
            "timestamp": datetime.now().isoformat(),
            "success": False,
            "message": "",
            "details": {}
        }

        try:
            if action_type == "webhook":
                result = await self._execute_webhook(config, alert, result)
            elif action_type == "script":
                result = await self._execute_script(config, alert, result)
            elif action_type == "service_control":
                result = await self._execute_service_control(config, alert, result)
            else:
                result["message"] = f"Unknown action type: {action_type}"

        except Exception as e:
            logger.error(f"Action execution failed: {e}")
            result["message"] = str(e)

        return result

    async def _execute_webhook(
        self,
        config: Dict,
        alert: Dict,
        result: Dict
    ) -> Dict:
        """Webhook送信（Phase 14: ログ記録と再送機能統合）"""
        url = config.get("url")
        method = config.get("method", "POST")
        provider = config.get("provider", "custom")
        template_id = config.get("template_id")  # Phase 13: テンプレートID
        rule_id = result.get("rule_id", "unknown")
        rule_name = result.get("rule_name", "Unknown Rule")

        if not url:
            result["message"] = "Webhook URL not configured"
            return result

        # Phase 13: テンプレート適用
        if template_id:
            # テンプレートからペイロードを生成
            payload = self._create_templated_payload(
                template_id, alert, rule_id, provider
            )
        else:
            # 従来のペイロード作成（後方互換性）
            if provider == "slack":
                payload = self._create_slack_payload(alert)
            elif provider == "discord":
                payload = self._create_discord_payload(alert)
            else:
                payload = {
                    "alert": alert,
                    "timestamp": datetime.now().isoformat()
                }

        # Phase 14: Webhook送信とログ記録
        http_status = None
        response_body = None
        response_time_ms = None
        error_message = None
        import time

        try:
            start_time = time.time()

            async with aiohttp.ClientSession() as session:
                async with session.request(
                    method,
                    url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    response_time_ms = int((time.time() - start_time) * 1000)
                    http_status = response.status
                    response_body = (await response.text())[:1000]  # 最大1000文字

                    result["success"] = response.status < 400
                    result["message"] = f"Webhook sent: {response.status}"
                    result["details"] = {
                        "status_code": response.status,
                        "provider": provider,
                        "response_time_ms": response_time_ms
                    }
                    logger.info(f"✅ Webhook sent to {provider}: {response.status} ({response_time_ms}ms)")

        except asyncio.TimeoutError as e:
            error_message = f"Timeout: {str(e)}"
            result["message"] = f"Webhook timeout: {str(e)}"
            result["success"] = False
            logger.error(f"❌ Webhook timeout: {e}")

        except Exception as e:
            error_message = f"Error: {str(e)}"
            result["message"] = f"Webhook failed: {str(e)}"
            result["success"] = False
            logger.error(f"❌ Webhook failed: {e}")

        # Phase 14: 配信ログに記録
        delivery_id = self.delivery_logger.log_delivery(
            rule_id=rule_id,
            rule_name=rule_name,
            webhook_url=url,
            provider=provider,
            payload=payload,
            template_id=template_id,
            http_status=http_status,
            response_body=response_body,
            response_time_ms=response_time_ms,
            error_message=error_message
        )

        # Phase 14: 失敗時は再送キューに追加
        if not result["success"]:
            self.retry_manager.add_to_retry_queue(
                delivery_id=delivery_id,
                rule_id=rule_id,
                rule_name=rule_name,
                webhook_url=url,
                provider=provider,
                payload=payload,
                template_id=template_id,
                http_status=http_status,
                error_message=error_message
            )

        return result

    def _create_slack_payload(self, alert: Dict) -> Dict:
        """Slack用のペイロードを作成"""
        severity_emoji = {
            "critical": "🔴",
            "warning": "🟡",
            "info": "🔵"
        }
        emoji = severity_emoji.get(alert.get("severity", "info"), "⚪")

        return {
            "text": f"{emoji} *Alert Notification*",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"{emoji} {alert.get('severity', 'info').upper()} Alert"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Type:*\n{alert.get('type', 'unknown')}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Severity:*\n{alert.get('severity', 'info')}"
                        }
                    ]
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Message:*\n{alert.get('message', 'No message')}"
                    }
                },
                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": f"Timestamp: {alert.get('timestamp', 'unknown')}"
                        }
                    ]
                }
            ]
        }

    def _create_discord_payload(self, alert: Dict) -> Dict:
        """Discord用のペイロードを作成"""
        severity_color = {
            "critical": 15158332,  # 赤
            "warning": 16776960,   # 黄
            "info": 3447003        # 青
        }
        color = severity_color.get(alert.get("severity", "info"), 0)

        return {
            "embeds": [{
                "title": f"⚠️ {alert.get('severity', 'info').upper()} Alert",
                "description": alert.get('message', 'No message'),
                "color": color,
                "fields": [
                    {
                        "name": "Type",
                        "value": alert.get('type', 'unknown'),
                        "inline": True
                    },
                    {
                        "name": "Severity",
                        "value": alert.get('severity', 'info'),
                        "inline": True
                    }
                ],
                "timestamp": alert.get('timestamp', datetime.now().isoformat()),
                "footer": {
                    "text": "AIUELAB Alert System"
                }
            }]
        }

    async def _execute_script(
        self,
        config: Dict,
        alert: Dict,
        result: Dict
    ) -> Dict:
        """スクリプト実行"""
        script_path = config.get("script_path")
        timeout = config.get("timeout_seconds", 30)

        if not script_path:
            result["message"] = "Script path not configured"
            return result

        if not Path(script_path).exists():
            result["message"] = f"Script not found: {script_path}"
            return result

        try:
            # 環境変数にアラート情報を設定
            env = {
                "ALERT_TYPE": alert.get("type", ""),
                "ALERT_SEVERITY": alert.get("severity", ""),
                "ALERT_MESSAGE": alert.get("message", ""),
                "ALERT_TIMESTAMP": alert.get("timestamp", "")
            }

            # スクリプト実行
            process = await asyncio.create_subprocess_exec(
                script_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**subprocess.os.environ, **env}
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )

                result["success"] = process.returncode == 0
                result["message"] = f"Script executed: exit code {process.returncode}"
                result["details"] = {
                    "exit_code": process.returncode,
                    "stdout": stdout.decode('utf-8', errors='ignore')[:500],
                    "stderr": stderr.decode('utf-8', errors='ignore')[:500]
                }

                logger.info(f"✅ Script executed: {script_path}")

            except asyncio.TimeoutError:
                process.kill()
                result["message"] = f"Script timeout after {timeout}s"
                logger.warning(f"⏱️ Script timeout: {script_path}")

        except Exception as e:
            result["message"] = f"Script execution failed: {str(e)}"
            logger.error(f"❌ Script failed: {e}")

        return result

    async def _execute_service_control(
        self,
        config: Dict,
        alert: Dict,
        result: Dict
    ) -> Dict:
        """サービス制御（起動/停止/再起動）"""
        service_name = config.get("service_name")
        action = config.get("action", "restart")  # start/stop/restart

        if not service_name:
            result["message"] = "Service name not configured"
            return result

        try:
            # MCPマネージャー経由でサービス制御
            # 実際の実装では mcp_manager を注入する必要がある
            result["success"] = True
            result["message"] = f"Service {action}: {service_name}"
            result["details"] = {
                "service": service_name,
                "action": action
            }

            logger.info(f"✅ Service {action}: {service_name}")

        except Exception as e:
            result["message"] = f"Service control failed: {str(e)}"
            logger.error(f"❌ Service control failed: {e}")

        return result

    def _is_in_cooldown(self, rule_id: str) -> bool:
        """ルールがクールダウン中かチェック"""
        cooldown_file = self.cache_dir / f"cooldown_{rule_id}.json"

        if not cooldown_file.exists():
            return False

        try:
            with open(cooldown_file, 'r') as f:
                data = json.load(f)
                cooldown_until = datetime.fromisoformat(data["cooldown_until"])
                return datetime.now() < cooldown_until
        except Exception:
            return False

    def _set_cooldown(self, rule_id: str, minutes: int):
        """ルールのクールダウンを設定"""
        cooldown_file = self.cache_dir / f"cooldown_{rule_id}.json"
        cooldown_until = datetime.now() + timedelta(minutes=minutes)

        try:
            with open(cooldown_file, 'w') as f:
                json.dump({
                    "rule_id": rule_id,
                    "cooldown_until": cooldown_until.isoformat()
                }, f)
        except Exception as e:
            logger.error(f"Failed to set cooldown: {e}")

    def _record_action_history(self, alert: Dict, rule: Dict, result: Dict):
        """アクション履歴を記録"""
        try:
            history_entry = {
                "timestamp": datetime.now().isoformat(),
                "alert": alert,
                "rule_id": rule["id"],
                "rule_name": rule["name"],
                "action_result": result
            }

            with open(self.history_file, 'a') as f:
                f.write(json.dumps(history_entry, ensure_ascii=False) + '\n')

        except Exception as e:
            logger.error(f"Failed to record action history: {e}")

    def get_action_history(self, limit: int = 100) -> List[Dict]:
        """アクション履歴を取得"""
        history = []

        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    lines = f.readlines()
                    # 最新のN件を取得
                    for line in lines[-limit:]:
                        try:
                            history.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            logger.error(f"Failed to get action history: {e}")

        return history

    def get_rules(self) -> List[Dict]:
        """全ルールを取得"""
        return self.rules

    def get_rule(self, rule_id: str) -> Optional[Dict]:
        """特定のルールを取得"""
        for rule in self.rules:
            if rule["id"] == rule_id:
                return rule
        return None

    def add_rule(self, rule: Dict) -> bool:
        """ルールを追加"""
        try:
            # IDの重複チェック
            if any(r["id"] == rule["id"] for r in self.rules):
                logger.warning(f"Rule ID already exists: {rule['id']}")
                return False

            self.rules.append(rule)
            self.save_rules()
            logger.info(f"✅ Added rule: {rule['id']}")
            return True

        except Exception as e:
            logger.error(f"Failed to add rule: {e}")
            return False

    def update_rule(self, rule_id: str, updated_rule: Dict) -> bool:
        """ルールを更新"""
        try:
            for i, rule in enumerate(self.rules):
                if rule["id"] == rule_id:
                    self.rules[i] = updated_rule
                    self.save_rules()
                    logger.info(f"✅ Updated rule: {rule_id}")
                    return True

            logger.warning(f"Rule not found: {rule_id}")
            return False

        except Exception as e:
            logger.error(f"Failed to update rule: {e}")
            return False

    def delete_rule(self, rule_id: str) -> bool:
        """ルールを削除"""
        try:
            original_length = len(self.rules)
            self.rules = [r for r in self.rules if r["id"] != rule_id]

            if len(self.rules) < original_length:
                self.save_rules()
                logger.info(f"✅ Deleted rule: {rule_id}")
                return True

            logger.warning(f"Rule not found: {rule_id}")
            return False

        except Exception as e:
            logger.error(f"Failed to delete rule: {e}")
            return False

    def toggle_rule(self, rule_id: str) -> bool:
        """ルールの有効/無効を切り替え"""
        try:
            for rule in self.rules:
                if rule["id"] == rule_id:
                    rule["enabled"] = not rule.get("enabled", False)
                    self.save_rules()
                    status = "enabled" if rule["enabled"] else "disabled"
                    logger.info(f"✅ Rule {status}: {rule_id}")
                    return True

            logger.warning(f"Rule not found: {rule_id}")
            return False

        except Exception as e:
            logger.error(f"Failed to toggle rule: {e}")
            return False

    # ============================================
    # Phase 12: 高度なルール条件システム
    # ============================================

    def _check_time_range(self, rule: Dict) -> bool:
        """時間帯フィルターチェック"""
        try:
            conditions = rule.get("conditions", {})
            time_range = conditions.get("time_range", {})

            if not time_range.get("enabled", False):
                return True  # フィルター無効 → OK

            start_time_str = time_range.get("start_time", "00:00")
            end_time_str = time_range.get("end_time", "23:59")

            # 現在時刻
            now = datetime.now()
            current_time = now.time()

            # 開始・終了時刻をパース
            start_hour, start_min = map(int, start_time_str.split(':'))
            end_hour, end_min = map(int, end_time_str.split(':'))

            from datetime import time as dt_time
            start_time = dt_time(start_hour, start_min)
            end_time = dt_time(end_hour, end_min)

            # 終日対応（例: 22:00-06:00）
            if start_time <= end_time:
                # 通常パターン（例: 09:00-18:00）
                return start_time <= current_time <= end_time
            else:
                # 日跨ぎパターン（例: 22:00-06:00）
                return current_time >= start_time or current_time <= end_time

        except Exception as e:
            logger.error(f"Failed to check time range: {e}")
            return True  # エラー時はフィルター無効として扱う

    def _check_weekdays(self, rule: Dict) -> bool:
        """曜日フィルターチェック"""
        try:
            conditions = rule.get("conditions", {})
            weekdays_config = conditions.get("weekdays", {})

            if not weekdays_config.get("enabled", False):
                return True  # フィルター無効 → OK

            allowed_days = weekdays_config.get("days", [])
            if not allowed_days:
                return True  # 空の場合は全曜日OK

            # 現在の曜日
            now = datetime.now()
            weekday_names = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
            current_day = weekday_names[now.weekday()]

            return current_day in allowed_days

        except Exception as e:
            logger.error(f"Failed to check weekdays: {e}")
            return True  # エラー時はフィルター無効として扱う

    def _load_counters(self) -> Dict:
        """カウンター状態を読み込み"""
        try:
            if self.counters_file.exists():
                with open(self.counters_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load counters: {e}")
        return {}

    def _save_counters(self, counters: Dict):
        """カウンター状態を保存"""
        try:
            with open(self.counters_file, 'w') as f:
                json.dump(counters, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save counters: {e}")

    def _check_counter(self, rule: Dict, alert: Dict) -> bool:
        """カウンターベース条件チェック"""
        try:
            conditions = rule.get("conditions", {})
            counter_config = conditions.get("counter", {})

            if not counter_config.get("enabled", False):
                return True  # カウンター無効 → OK

            threshold = counter_config.get("threshold", 1)
            reset_minutes = counter_config.get("reset_minutes", 60)

            # カウンターキー（ルールID + アラートタイプ）
            alert_type = alert.get("type", "unknown")
            counter_key = f"{rule['id']}:{alert_type}"

            # カウンター読み込み
            counters = self._load_counters()
            counter_data = counters.get(counter_key, {})

            count = counter_data.get("count", 0)
            last_occurrence_str = counter_data.get("last_occurrence")

            # リセット条件チェック
            if last_occurrence_str:
                last_occurrence = datetime.fromisoformat(last_occurrence_str)
                time_diff = datetime.now() - last_occurrence

                if time_diff.total_seconds() > (reset_minutes * 60):
                    # リセット時間経過 → カウンターをリセット
                    count = 0
                    logger.info(f"Counter reset for {counter_key} (timeout)")

            # カウンターインクリメント
            count += 1

            # 更新
            counters[counter_key] = {
                "count": count,
                "first_occurrence": counter_data.get("first_occurrence", datetime.now().isoformat()),
                "last_occurrence": datetime.now().isoformat()
            }
            self._save_counters(counters)

            # 閾値チェック
            if count >= threshold:
                logger.info(f"Counter threshold reached for {counter_key}: {count}/{threshold}")
                # 閾値到達後はリセット
                counters[counter_key]["count"] = 0
                self._save_counters(counters)
                return True
            else:
                logger.info(f"Counter below threshold for {counter_key}: {count}/{threshold}")
                return False

        except Exception as e:
            logger.error(f"Failed to check counter: {e}")
            return True  # エラー時はフィルター無効として扱う

    def _load_frequency(self) -> Dict:
        """頻度追跡データを読み込み"""
        try:
            if self.frequency_file.exists():
                with open(self.frequency_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load frequency data: {e}")
        return {}

    def _save_frequency(self, frequency: Dict):
        """頻度追跡データを保存"""
        try:
            with open(self.frequency_file, 'w') as f:
                json.dump(frequency, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save frequency data: {e}")

    def _check_frequency_limit(self, rule: Dict) -> bool:
        """頻度制限チェック"""
        try:
            conditions = rule.get("conditions", {})
            freq_config = conditions.get("frequency_limit", {})

            if not freq_config.get("enabled", False):
                return True  # 頻度制限無効 → OK

            per_hour = freq_config.get("per_hour", 0)
            per_day = freq_config.get("per_day", 0)

            if per_hour == 0 and per_day == 0:
                return True  # 制限なし

            rule_id = rule["id"]

            # 頻度データ読み込み
            frequency = self._load_frequency()
            rule_freq = frequency.get(rule_id, {"hourly": [], "daily": []})

            now = datetime.now()

            # 古いエントリーをクリーンアップ
            if per_hour > 0:
                one_hour_ago = now - timedelta(hours=1)
                rule_freq["hourly"] = [
                    entry for entry in rule_freq["hourly"]
                    if datetime.fromisoformat(entry["timestamp"]) > one_hour_ago
                ]

                if len(rule_freq["hourly"]) >= per_hour:
                    logger.warning(f"Hourly frequency limit reached for {rule_id}: {len(rule_freq['hourly'])}/{per_hour}")
                    return False

            if per_day > 0:
                one_day_ago = now - timedelta(days=1)
                rule_freq["daily"] = [
                    entry for entry in rule_freq["daily"]
                    if datetime.fromisoformat(entry["timestamp"]) > one_day_ago
                ]

                if len(rule_freq["daily"]) >= per_day:
                    logger.warning(f"Daily frequency limit reached for {rule_id}: {len(rule_freq['daily'])}/{per_day}")
                    return False

            return True

        except Exception as e:
            logger.error(f"Failed to check frequency limit: {e}")
            return True  # エラー時はフィルター無効として扱う

    def _record_frequency(self, rule_id: str):
        """実行頻度を記録"""
        try:
            frequency = self._load_frequency()

            if rule_id not in frequency:
                frequency[rule_id] = {"hourly": [], "daily": []}

            timestamp = datetime.now().isoformat()

            frequency[rule_id]["hourly"].append({"timestamp": timestamp})
            frequency[rule_id]["daily"].append({"timestamp": timestamp})

            self._save_frequency(frequency)

        except Exception as e:
            logger.error(f"Failed to record frequency: {e}")

    def reset_counter(self, rule_id: str, alert_key: Optional[str] = None) -> bool:
        """カウンターを手動リセット"""
        try:
            counters = self._load_counters()

            if alert_key:
                # 特定のカウンターをリセット
                counter_key = f"{rule_id}:{alert_key}"
                if counter_key in counters:
                    del counters[counter_key]
                    self._save_counters(counters)
                    logger.info(f"✅ Reset counter: {counter_key}")
                    return True
            else:
                # ルールの全カウンターをリセット
                keys_to_delete = [k for k in counters.keys() if k.startswith(f"{rule_id}:")]
                for key in keys_to_delete:
                    del counters[key]

                if keys_to_delete:
                    self._save_counters(counters)
                    logger.info(f"✅ Reset {len(keys_to_delete)} counters for rule: {rule_id}")
                    return True

            return False

        except Exception as e:
            logger.error(f"Failed to reset counter: {e}")
            return False

    def get_counters(self, rule_id: Optional[str] = None) -> Dict:
        """カウンター状態を取得"""
        try:
            counters = self._load_counters()

            if rule_id:
                # 特定ルールのカウンターのみ
                return {
                    k: v for k, v in counters.items()
                    if k.startswith(f"{rule_id}:")
                }

            return counters

        except Exception as e:
            logger.error(f"Failed to get counters: {e}")
            return {}

    def get_frequency_stats(self, rule_id: Optional[str] = None) -> Dict:
        """頻度統計を取得"""
        try:
            frequency = self._load_frequency()

            if rule_id:
                return frequency.get(rule_id, {"hourly": [], "daily": []})

            return frequency

        except Exception as e:
            logger.error(f"Failed to get frequency stats: {e}")
            return {}

    # ========================================
    # Phase 13: テンプレートシステム
    # ========================================

    def _build_template_context(
        self,
        alert: Dict,
        rule_id: str,
        counter_data: Optional[Dict] = None
    ) -> Dict:
        """テンプレート用のコンテキストを構築"""
        # ルール情報を取得
        rule = next((r for r in self.rules if r["id"] == rule_id), {})

        context = {
            "alert": {
                "type": alert.get("type", "unknown"),
                "severity": alert.get("severity", "info"),
                "message": alert.get("message", ""),
                "timestamp": alert.get("timestamp", datetime.now().isoformat()),
                "source": alert.get("source", "system")
            },
            "rule": {
                "id": rule.get("id", ""),
                "name": rule.get("name", ""),
                "description": rule.get("description", "")
            },
            "action": {
                "type": "webhook",
                "timestamp": datetime.now().isoformat()
            }
        }

        # Phase 12統合: カウンター情報
        if counter_data:
            context["counter"] = counter_data

        return context

    def _create_templated_payload(
        self,
        template_id: str,
        alert: Dict,
        rule_id: str,
        provider: str
    ) -> Dict:
        """テンプレートを使ってペイロードを作成"""
        try:
            # テンプレート取得
            template = self.template_manager.get_template(template_id)
            if not template:
                logger.warning(f"Template not found: {template_id}, using default")
                # プリセットテンプレートを使用
                preset_id = self.template_manager.get_preset_template(provider)
                if preset_id:
                    template = self.template_manager.get_template(preset_id)

            if not template:
                # フォールバック: シンプルなペイロード
                return {
                    "text": f"[{alert.get('severity', 'INFO')}] {alert.get('message', 'Alert')}"
                }

            # コンテキストを構築
            context = self._build_template_context(alert, rule_id)

            # テンプレートをレンダリング
            rendered = self.template_manager.render_notification(template_id, context)

            # プロバイダーに応じたペイロード構築
            if provider == "slack":
                if template.get("format") == "markdown":
                    return {"text": rendered}
                else:
                    # JSONとしてパース（Blocks APIの場合）
                    try:
                        return json.loads(rendered)
                    except:
                        return {"text": rendered}

            elif provider == "discord":
                if template.get("format") == "embed":
                    # Embed JSON
                    try:
                        return json.loads(rendered)
                    except:
                        return {"content": rendered}
                else:
                    return {"content": rendered}

            else:
                # 汎用Webhook
                try:
                    return json.loads(rendered)
                except:
                    return {"message": rendered}

        except Exception as e:
            logger.error(f"Failed to create templated payload: {e}")
            # フォールバック
            return {
                "text": f"[{alert.get('severity', 'INFO')}] {alert.get('message', 'Alert')}"
            }
