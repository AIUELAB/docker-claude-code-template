# Tech Auto-Adopter Dashboard

Tech Auto-Adopterシステムの統合ダッシュボード

## 機能

- 技術発見の可視化
- YouTube動画評価結果の表示
- ニュース記事の採用状況
- 拡張機能の管理
- GitHub連携による自動PR作成

## エンドポイント

- **メイン**: http://localhost:8100
- **API Docs**: http://localhost:8100/docs
- **Health Check**: http://localhost:8100/health

## 管理

```bash
# UnifiedMCPManager経由で起動
python3 scripts/mcp-unified-manager.py start tech_dashboard

# 状態確認
python3 scripts/mcp-unified-manager.py status

# 停止
python3 scripts/mcp-unified-manager.py stop tech_dashboard

# 再起動
python3 scripts/mcp-unified-manager.py restart tech_dashboard
```

## ログ

ログは `logs/tech_dashboard.log` に出力されます。
