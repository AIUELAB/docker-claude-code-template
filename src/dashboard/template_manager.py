"""
Phase 13: 通知テンプレート管理システム

テンプレートのCRUD操作、永続化、プリセット管理
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

from .template_engine import TemplateEngine

logger = logging.getLogger(__name__)


class TemplateManager:
    """テンプレート管理システム"""

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.templates_file = cache_dir / "notification_templates.json"
        self.engine = TemplateEngine()
        self.templates: Dict[str, Dict] = {}
        self.presets: Dict[str, str] = {}
        self.load_templates()

    def load_templates(self):
        """テンプレートを読み込み"""
        try:
            if self.templates_file.exists():
                with open(self.templates_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.templates = data.get('templates', {})
                    self.presets = data.get('presets', {})
                    logger.info(f"Loaded {len(self.templates)} templates")
            else:
                # 初回起動時：デフォルトテンプレートを作成
                self._create_default_templates()
                self.save_templates()
        except Exception as e:
            logger.error(f"Failed to load templates: {e}")
            self.templates = {}
            self.presets = {}

    def save_templates(self):
        """テンプレートを保存"""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

            data = {
                'templates': self.templates,
                'presets': self.presets,
                'updated_at': datetime.now().isoformat()
            }

            with open(self.templates_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.info(f"Saved {len(self.templates)} templates")
        except Exception as e:
            logger.error(f"Failed to save templates: {e}")

    def _create_default_templates(self):
        """デフォルトテンプレートを作成"""
        # Slack標準テンプレート
        self.templates['slack_standard'] = {
            'id': 'slack_standard',
            'name': 'Slack 標準',
            'provider': 'slack',
            'format': 'markdown',
            'template': '''{{alert.severity|severity_emoji}} *{{rule.name}}*

> {{alert.message}}

*発生時刻:* {{alert.timestamp|datetime('%Y-%m-%d %H:%M:%S')}}
*アラートタイプ:* {{alert.type}}
*深刻度:* {{alert.severity|upper}}''',
            'variables': ['alert', 'rule'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        # Slack詳細テンプレート
        self.templates['slack_detailed'] = {
            'id': 'slack_detailed',
            'name': 'Slack 詳細',
            'provider': 'slack',
            'format': 'markdown',
            'template': '''{{alert.severity|severity_emoji}} *{{rule.name}}*

{% if alert.severity == 'critical' %}
🚨 *緊急対応が必要です* 🚨
{% endif %}

*詳細情報:*
• メッセージ: {{alert.message}}
• 発生時刻: {{alert.timestamp|datetime('%Y-%m-%d %H:%M:%S')}}
• アラートタイプ: {{alert.type}}
• 深刻度: {{alert.severity|upper}}
• 発生源: {{alert.source|default('Unknown')}}

{% if counter.count %}
*カウンター情報:*
• 発生回数: {{counter.count}}/{{counter.threshold}}
{% endif %}

_自動通知 by {{rule.name}}_''',
            'variables': ['alert', 'rule', 'counter'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        # Discord標準テンプレート
        self.templates['discord_standard'] = {
            'id': 'discord_standard',
            'name': 'Discord 標準',
            'provider': 'discord',
            'format': 'embed',
            'template': '''{
  "embeds": [{
    "title": "{{rule.name}}",
    "description": "{{alert.message}}",
    "color": {{alert.severity|severity_color}},
    "fields": [
      {
        "name": "深刻度",
        "value": "{{alert.severity|upper}}",
        "inline": true
      },
      {
        "name": "タイプ",
        "value": "{{alert.type}}",
        "inline": true
      },
      {
        "name": "発生時刻",
        "value": "{{alert.timestamp|datetime('%Y-%m-%d %H:%M:%S')}}",
        "inline": false
      }
    ],
    "timestamp": "{{alert.timestamp}}"
  }]
}''',
            'variables': ['alert', 'rule'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        # シンプルテキストテンプレート
        self.templates['simple_text'] = {
            'id': 'simple_text',
            'name': 'シンプルテキスト',
            'provider': 'generic',
            'format': 'text',
            'template': '''[{{alert.severity|upper}}] {{rule.name}}

{{alert.message}}

発生時刻: {{alert.timestamp|datetime('%Y-%m-%d %H:%M:%S')}}''',
            'variables': ['alert', 'rule'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }

        # プリセット設定
        self.presets = {
            'slack_default': 'slack_standard',
            'discord_default': 'discord_standard',
            'generic_default': 'simple_text'
        }

    def get_template(self, template_id: str) -> Optional[Dict]:
        """テンプレートを取得"""
        return self.templates.get(template_id)

    def list_templates(self, provider: Optional[str] = None) -> List[Dict]:
        """テンプレート一覧を取得"""
        templates = list(self.templates.values())

        if provider:
            templates = [t for t in templates if t.get('provider') == provider]

        return sorted(templates, key=lambda x: x.get('name', ''))

    def create_template(self, template: Dict) -> bool:
        """テンプレートを作成"""
        try:
            # 必須フィールドチェック
            required_fields = ['id', 'name', 'template']
            for field in required_fields:
                if field not in template:
                    raise ValueError(f"Missing required field: {field}")

            # IDの重複チェック
            if template['id'] in self.templates:
                raise ValueError(f"Template ID already exists: {template['id']}")

            # デフォルト値設定
            template.setdefault('provider', 'generic')
            template.setdefault('format', 'text')
            template.setdefault('variables', ['alert', 'rule'])
            template['created_at'] = datetime.now().isoformat()
            template['updated_at'] = datetime.now().isoformat()

            # テンプレート構文の検証
            self._validate_template(template['template'])

            # 保存
            self.templates[template['id']] = template
            self.save_templates()

            logger.info(f"Created template: {template['id']}")
            return True
        except Exception as e:
            logger.error(f"Failed to create template: {e}")
            return False

    def update_template(self, template_id: str, updates: Dict) -> bool:
        """テンプレートを更新"""
        try:
            if template_id not in self.templates:
                raise ValueError(f"Template not found: {template_id}")

            # 更新
            template = self.templates[template_id]

            # IDは変更不可
            if 'id' in updates and updates['id'] != template_id:
                raise ValueError("Cannot change template ID")

            # テンプレート構文の検証
            if 'template' in updates:
                self._validate_template(updates['template'])

            # 更新適用
            template.update(updates)
            template['updated_at'] = datetime.now().isoformat()

            self.save_templates()

            logger.info(f"Updated template: {template_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update template: {e}")
            return False

    def delete_template(self, template_id: str) -> bool:
        """テンプレートを削除"""
        try:
            if template_id not in self.templates:
                raise ValueError(f"Template not found: {template_id}")

            # プリセットで使用されているか確認
            for preset_name, preset_id in self.presets.items():
                if preset_id == template_id:
                    raise ValueError(f"Template is used in preset: {preset_name}")

            # 削除
            del self.templates[template_id]
            self.save_templates()

            logger.info(f"Deleted template: {template_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete template: {e}")
            return False

    def _validate_template(self, template_str: str):
        """テンプレート構文を検証"""
        try:
            # テスト用コンテキスト
            test_context = {
                'alert': {
                    'type': 'test',
                    'severity': 'info',
                    'message': 'Test message',
                    'timestamp': datetime.now().isoformat(),
                    'source': 'test'
                },
                'rule': {
                    'id': 'test_rule',
                    'name': 'Test Rule',
                    'description': 'Test'
                },
                'counter': {
                    'count': 1,
                    'threshold': 3
                }
            }

            # レンダリングテスト
            self.engine.render(template_str, test_context)
        except Exception as e:
            raise ValueError(f"Invalid template syntax: {e}")

    def render_notification(
        self,
        template_id: str,
        context: Dict[str, Any]
    ) -> str:
        """通知メッセージをレンダリング"""
        try:
            template = self.get_template(template_id)
            if not template:
                raise ValueError(f"Template not found: {template_id}")

            template_str = template['template']
            return self.engine.render(template_str, context)
        except Exception as e:
            logger.error(f"Failed to render notification: {e}")
            # フォールバック：シンプルなメッセージ
            return f"[{context.get('alert', {}).get('severity', 'INFO')}] {context.get('alert', {}).get('message', 'Alert')}"

    def get_preset_template(self, provider: str) -> Optional[str]:
        """プロバイダーのプリセットテンプレートIDを取得"""
        preset_key = f"{provider}_default"
        return self.presets.get(preset_key)

    def set_preset(self, provider: str, template_id: str) -> bool:
        """プリセットを設定"""
        try:
            if template_id not in self.templates:
                raise ValueError(f"Template not found: {template_id}")

            preset_key = f"{provider}_default"
            self.presets[preset_key] = template_id
            self.save_templates()

            logger.info(f"Set preset for {provider}: {template_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to set preset: {e}")
            return False
