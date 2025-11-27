"""
Phase 13: 通知テンプレートエンジン

軽量なテンプレートエンジン実装
- 変数展開: {{variable}}
- 条件分岐: {% if condition %}...{% endif %}
- フィルター: {{variable|filter}}
"""

import re
import json
from typing import Dict, Any, Callable, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class TemplateEngine:
    """軽量テンプレートエンジン"""

    def __init__(self):
        self.filters: Dict[str, Callable] = {}
        self._register_default_filters()

    def _register_default_filters(self):
        """デフォルトフィルターを登録"""
        self.filters['upper'] = lambda x: str(x).upper()
        self.filters['lower'] = lambda x: str(x).lower()
        self.filters['title'] = lambda x: str(x).title()
        self.filters['default'] = lambda x, default='': x if x else default
        self.filters['truncate'] = lambda x, length=50: str(x)[:length] + '...' if len(str(x)) > length else str(x)
        self.filters['escape'] = lambda x: str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        self.filters['datetime'] = self._datetime_filter
        self.filters['severity_emoji'] = self._severity_emoji_filter
        self.filters['severity_color'] = self._severity_color_filter

    def _datetime_filter(self, timestamp: str, format_str: str = '%Y-%m-%d %H:%M:%S') -> str:
        """日時フォーマットフィルター"""
        try:
            if isinstance(timestamp, str):
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            else:
                dt = timestamp
            return dt.strftime(format_str)
        except Exception as e:
            logger.warning(f"Failed to format datetime: {e}")
            return str(timestamp)

    def _severity_emoji_filter(self, severity: str) -> str:
        """深刻度に対応する絵文字"""
        emoji_map = {
            'critical': '🔴',
            'warning': '⚠️',
            'info': 'ℹ️',
            'error': '❌',
            'success': '✅'
        }
        return emoji_map.get(severity.lower(), '📌')

    def _severity_color_filter(self, severity: str) -> int:
        """深刻度に対応するDiscord色コード"""
        color_map = {
            'critical': 16711680,  # 赤
            'warning': 16753920,   # オレンジ
            'info': 3447003,       # 青
            'error': 15158332,     # ダークレッド
            'success': 3066993     # 緑
        }
        return color_map.get(severity.lower(), 9807270)  # グレー

    def register_filter(self, name: str, func: Callable):
        """カスタムフィルターを登録"""
        self.filters[name] = func

    def render(self, template_str: str, context: Dict[str, Any]) -> str:
        """
        テンプレートをレンダリング

        Args:
            template_str: テンプレート文字列
            context: 変数コンテキスト

        Returns:
            レンダリングされた文字列
        """
        try:
            # 条件分岐を処理
            result = self._process_conditionals(template_str, context)

            # 変数展開を処理
            result = self._process_variables(result, context)

            return result
        except Exception as e:
            logger.error(f"Template rendering failed: {e}")
            return f"[Template Error: {str(e)}]"

    def _process_conditionals(self, template: str, context: Dict[str, Any]) -> str:
        """条件分岐を処理"""
        # {% if condition %}...{% endif %} パターン
        pattern = r'\{%\s*if\s+(.+?)\s*%\}(.*?)\{%\s*endif\s*%\}'

        def replace_conditional(match):
            condition = match.group(1).strip()
            content = match.group(2)

            try:
                # 条件を評価（安全な評価）
                if self._evaluate_condition(condition, context):
                    return content
                else:
                    return ''
            except Exception as e:
                logger.warning(f"Condition evaluation failed: {e}")
                return content  # エラー時はコンテンツをそのまま返す

        # 再帰的に処理（ネストされた条件分岐対応）
        while re.search(pattern, template, re.DOTALL):
            template = re.sub(pattern, replace_conditional, template, flags=re.DOTALL)

        return template

    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """条件を評価（安全な評価）"""
        # 変数を展開
        for key, value in self._flatten_context(context).items():
            condition = condition.replace(key, repr(value))

        # 安全な演算子のみ許可
        allowed_operators = ['==', '!=', '>', '<', '>=', '<=', 'and', 'or', 'not', 'in']

        # 危険な文字列をチェック
        dangerous_patterns = ['import', '__', 'exec', 'eval', 'compile', 'open', 'file']
        for pattern in dangerous_patterns:
            if pattern in condition.lower():
                raise ValueError(f"Dangerous pattern detected: {pattern}")

        try:
            # evalを使用（制限された環境で）
            return eval(condition, {"__builtins__": {}}, {})
        except Exception as e:
            logger.warning(f"Condition evaluation error: {e}")
            return False

    def _process_variables(self, template: str, context: Dict[str, Any]) -> str:
        """変数展開を処理"""
        # {{variable}} または {{variable|filter}} パターン
        pattern = r'\{\{\s*([^\}]+?)\s*\}\}'

        def replace_variable(match):
            expr = match.group(1).strip()

            # フィルターがあるか確認
            if '|' in expr:
                parts = expr.split('|')
                var_name = parts[0].strip()
                filters = [f.strip() for f in parts[1:]]
            else:
                var_name = expr
                filters = []

            # 変数を取得
            value = self._get_nested_value(context, var_name)

            # フィルターを適用
            for filter_expr in filters:
                value = self._apply_filter(value, filter_expr)

            return str(value) if value is not None else ''

        return re.sub(pattern, replace_variable, template)

    def _get_nested_value(self, context: Dict[str, Any], path: str) -> Any:
        """ネストされた値を取得（例: alert.severity）"""
        keys = path.split('.')
        value = context

        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return None

            if value is None:
                return None

        return value

    def _apply_filter(self, value: Any, filter_expr: str) -> Any:
        """フィルターを適用"""
        # フィルター名と引数を分離
        if '(' in filter_expr:
            match = re.match(r'(\w+)\((.*?)\)', filter_expr)
            if match:
                filter_name = match.group(1)
                args_str = match.group(2)

                # 引数をパース
                try:
                    # JSON形式で引数をパース
                    args_str = args_str.replace("'", '"')
                    args = json.loads(f'[{args_str}]') if args_str else []
                except:
                    args = [args_str] if args_str else []
            else:
                filter_name = filter_expr
                args = []
        else:
            filter_name = filter_expr
            args = []

        # フィルターを適用
        if filter_name in self.filters:
            try:
                return self.filters[filter_name](value, *args)
            except Exception as e:
                logger.warning(f"Filter application failed: {filter_name} - {e}")
                return value
        else:
            logger.warning(f"Unknown filter: {filter_name}")
            return value

    def _flatten_context(self, context: Dict[str, Any], prefix: str = '') -> Dict[str, Any]:
        """コンテキストをフラット化（条件評価用）"""
        flattened = {}

        for key, value in context.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                flattened.update(self._flatten_context(value, full_key))
            else:
                flattened[full_key] = value

        return flattened
