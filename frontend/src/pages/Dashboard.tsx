import React, { useState, useMemo, useEffect, useRef, useCallback } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { getApiBasePath } from '../lib/runtimeConfig';

// Discovery型定義
interface Discovery {
  id: string;
  title: string;
  url: string;
  source: string;
  category: string;
  description: string;
  package_name: string;
  package_version: string | null;
  total_score: number;
  popularity_score: number;
  quality_score: number;
  security_score: number;
  compatibility_score: number;
  github_stars: number;
  github_url: string | null;
  documentation_url: string | null;
  status: string;
  discovered_at: string;
  evaluated_at: string | null;
  // 翻訳キャッシュ（Phase 1-3: コスト削減）
  title_ja: string | null;
  description_ja: string | null;
  description_summary_ja: string | null;
  translated_at: string | null;
}

const API_BASE_PATH = getApiBasePath();

// ソース別マッピング（内部値→表示名）
const SOURCE_LABELS: Record<string, string> = {
  all: 'すべて',
  blog: 'ブログ',
  official: '公式ページ',
  youtube: 'YouTube',
  github: 'GitHub',
};

// ソース別アイコン
const SOURCE_ICONS: Record<string, string> = {
  all: '📚',
  blog: '📝',
  official: '📄',
  youtube: '▶️',
  github: '🔧',
};

// フィルターボタン用の色定義（カテゴリー別）
const FILTER_BUTTON_COLORS: Record<string, { active: string; inactive: string }> = {
  all: {
    active: 'rgba(156, 163, 175, 0.5)', // グレー
    inactive: 'rgba(255, 255, 255, 0.15)',
  },
  blog: {
    active: 'rgba(59, 130, 246, 0.5)', // ブルー系（Zenn + Qiitaの統合色）
    inactive: 'rgba(255, 255, 255, 0.15)',
  },
  official: {
    active: 'rgba(139, 92, 246, 0.5)', // パープル系（Anthropic + OpenAI + Cursorの統合色）
    inactive: 'rgba(255, 255, 255, 0.15)',
  },
  youtube: {
    active: 'rgba(239, 68, 68, 0.5)', // 赤系
    inactive: 'rgba(255, 255, 255, 0.15)',
  },
  github: {
    active: 'rgba(156, 163, 175, 0.5)', // グレー系
    inactive: 'rgba(255, 255, 255, 0.15)',
  },
};

// ソース別バッジ色定義（個別ソース用）
const SOURCE_BADGE_COLORS: Record<string, { bg: string; border: string }> = {
  // Zenn: ブルー系
  zenn: {
    bg: 'rgba(59, 130, 246, 0.3)',
    border: 'rgba(59, 130, 246, 0.5)',
  },
  // Qiita: ライムグリーン系
  qiita: {
    bg: 'rgba(132, 204, 22, 0.3)',
    border: 'rgba(132, 204, 22, 0.5)',
  },
  // YouTube: 赤系
  youtube: {
    bg: 'rgba(239, 68, 68, 0.3)',
    border: 'rgba(239, 68, 68, 0.5)',
  },
  // Anthropic: 紫系
  anthropic: {
    bg: 'rgba(139, 92, 246, 0.3)',
    border: 'rgba(139, 92, 246, 0.5)',
  },
  // Cursor: 青系
  cursor: {
    bg: 'rgba(96, 165, 250, 0.3)',
    border: 'rgba(96, 165, 250, 0.5)',
  },
  // OpenAI: 緑系
  openai_official: {
    bg: 'rgba(16, 185, 129, 0.3)',
    border: 'rgba(16, 185, 129, 0.5)',
  },
  // GitHub系: グレー系
  github: {
    bg: 'rgba(156, 163, 175, 0.3)',
    border: 'rgba(156, 163, 175, 0.5)',
  },
  github_mcp: {
    bg: 'rgba(156, 163, 175, 0.3)',
    border: 'rgba(156, 163, 175, 0.5)',
  },
  github_anthropic: {
    bg: 'rgba(156, 163, 175, 0.3)',
    border: 'rgba(156, 163, 175, 0.5)',
  },
};

// チャンネル名から一貫した色を生成
const getChannelColor = (channelName: string): { bg: string; border: string } => {
  // チャンネル名から安定したハッシュ値を生成
  let hash = 0;
  for (let i = 0; i < channelName.length; i++) {
    hash = channelName.charCodeAt(i) + ((hash << 5) - hash);
  }

  // 色相（Hue）を0-360の範囲で生成
  const hue = Math.abs(hash) % 360;

  return {
    bg: `hsla(${hue}, 70%, 60%, 0.3)`,
    border: `hsla(${hue}, 70%, 60%, 0.5)`,
  };
};

// ステータスラベル
const STATUS_LABELS: Record<string, string> = {
  discovered: '発見',
  evaluated: '評価済み',
  adopted: '採用',
  rejected: '却下',
};

// カテゴリラベル
const CATEGORY_LABELS: Record<string, string> = {
  python: 'Python',
  typescript: 'TypeScript',
  mcp: 'MCP',
  mcp_server: 'MCPサーバー',
  tool: 'ツール',
  best_practice: '推奨パターン',
  tutorial: 'チュートリアル',
  dev_tool: '開発ツール',
  dev_article: '開発記事',
  npm_package: 'NPMパッケージ',
  library: 'ライブラリ',
  framework: 'フレームワーク',
  other: 'その他',
};

/**
 * Dashboard
 * Tech Auto-Adopter のメインダッシュボード
 * - タブナビゲーション（導入済み、発見技術、導入候補）
 * - カテゴリフィルター
 * - 検索・ソート機能
 * - データテーブル表示
 */
export const Dashboard: React.FC = () => {
  const queryClient = useQueryClient();

  // タブ状態
  const [activeTab, setActiveTab] = useState<'adopted' | 'discovered' | 'candidates'>('discovered');

  // フィルター・検索状態
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('discovered_at');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');

  // ページネーション
  const [currentPage, setCurrentPage] = useState<number>(1);
  const itemsPerPage = 20;

  // 翻訳状態
  const [isTranslating, setIsTranslating] = useState<boolean>(false);

  // モーダル状態
  const [selectedDiscovery, setSelectedDiscovery] = useState<Discovery | null>(null);
  const [showFullDescription, setShowFullDescription] = useState<boolean>(false);
  const modalRef = useRef<HTMLDivElement>(null);

  // Escキーでモーダルを閉じる
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && selectedDiscovery) {
        setSelectedDiscovery(null);
        setShowFullDescription(false);
      }
    };

    if (selectedDiscovery) {
      document.addEventListener('keydown', handleEscape);
      // モーダルが開いたらbodyのスクロールを無効化
      document.body.style.overflow = 'hidden';
    }

    return () => {
      document.removeEventListener('keydown', handleEscape);
      document.body.style.overflow = '';
    };
  }, [selectedDiscovery]);

  // モーダル内のフォーカストラップ
  useEffect(() => {
    if (!selectedDiscovery || !modalRef.current) return;

    const modal = modalRef.current;
    const focusableElements = modal.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    const firstFocusable = focusableElements[0];
    const lastFocusable = focusableElements[focusableElements.length - 1];

    // モーダルを開いたら最初のフォーカス可能な要素にフォーカス
    firstFocusable?.focus();

    const handleTabKey = (e: KeyboardEvent) => {
      if (e.key !== 'Tab') return;

      if (e.shiftKey) {
        // Shift + Tab: 逆方向
        if (document.activeElement === firstFocusable) {
          e.preventDefault();
          lastFocusable?.focus();
        }
      } else {
        // Tab: 順方向
        if (document.activeElement === lastFocusable) {
          e.preventDefault();
          firstFocusable?.focus();
        }
      }
    };

    modal.addEventListener('keydown', handleTabKey);
    return () => modal.removeEventListener('keydown', handleTabKey);
  }, [selectedDiscovery]);

  // 発見技術一覧を取得（全件）
  const { data: discoveries = [], isLoading: discoveriesLoading } = useQuery<Discovery[]>({
    queryKey: ['dashboard', 'discoveries', 'v2'], // v2でキャッシュクリア
    queryFn: async () => {
      const params = new URLSearchParams();
      params.append('limit', '5000'); // 全件取得（現在1836件）

      console.log('🔄 [Dashboard] Fetching discoveries...');
      const response = await fetch(`${API_BASE_PATH}/discoveries?${params}`);
      if (!response.ok) throw new Error('発見技術の取得に失敗しました');

      const data = await response.json();
      const items = data.items || [];
      console.log('✅ [Dashboard] Received discoveries:', items.length, 'items');
      console.log('✅ [Dashboard] First item title_ja:', items[0]?.title_ja);
      return items;
    },
    staleTime: 0, // キャッシュを無効化して必ず再取得
    gcTime: 30 * 60 * 1000,
    retry: 2, // リトライ回数を追加
  });

  // 導入可能な技術のみ取得（ライブラリ・ツール・パッケージ）
  const { data: adoptableTechnologies = [], isLoading: adoptableLoading } = useQuery<Discovery[]>({
    queryKey: ['dashboard', 'adoptable-technologies', 'v1'],
    queryFn: async () => {
      const params = new URLSearchParams();
      params.append('limit', '5000');
      params.append('adoptable_only', 'true'); // 導入可能な技術のみ

      console.log('🔄 [Dashboard] Fetching adoptable technologies...');
      const response = await fetch(`${API_BASE_PATH}/discoveries?${params}`);
      if (!response.ok) throw new Error('導入可能技術の取得に失敗しました');

      const data = await response.json();
      const items = data.items || [];
      console.log('✅ [Dashboard] Received adoptable technologies:', items.length, 'items');
      return items;
    },
    staleTime: 0,
    gcTime: 30 * 60 * 1000,
    retry: 2,
  });

  // 翻訳関数
  const handleTranslateAll = async () => {
    if (isTranslating) return;

    setIsTranslating(true);
    try {
      // すべてのdiscoveriesから未翻訳のタイトルを収集
      const untranslatedTitles = discoveries
        .filter((d) => !d.title_ja && d.title)
        .map((d) => d.title);

      if (untranslatedTitles.length === 0) {
        alert('すべて翻訳済みです');
        return;
      }

      console.log(`🌐 翻訳開始: ${untranslatedTitles.length}件`);

      // 最大20件ずつバッチで翻訳
      const batchSize = 20;
      for (let i = 0; i < untranslatedTitles.length; i += batchSize) {
        const batch = untranslatedTitles.slice(i, i + batchSize);

        const requests = batch.map((text) => ({
          text,
          source_lang: 'en',
          target_lang: 'ja',
        }));

        const response = await fetch(`${API_BASE_PATH}/translate/batch`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(requests),
        });

        if (!response.ok) {
          throw new Error('翻訳に失敗しました');
        }

        console.log(`✅ バッチ ${Math.floor(i / batchSize) + 1} 完了`);
      }

      // データを再取得
      await queryClient.invalidateQueries({ queryKey: ['dashboard', 'discoveries'] });
      alert(`${untranslatedTitles.length}件の翻訳が完了しました`);
    } catch (error) {
      console.error('翻訳エラー:', error);
      alert('翻訳中にエラーが発生しました');
    } finally {
      setIsTranslating(false);
    }
  };

  // ソース別カウント（修正: d.category → d.source）
  const categoryCounts = useMemo(() => {
    const counts: Record<string, number> = {
      all: discoveries.length,
      blog: 0,
      official: 0,
      youtube: 0,
      github: 0,
    };

    discoveries.forEach((d) => {
      // ブログ: zenn + qiita
      if (d.source === 'zenn' || d.source === 'qiita') {
        counts.blog++;
      }
      // 公式ページ: openai_official + anthropic + cursor
      else if (d.source === 'openai_official' || d.source === 'anthropic' || d.source === 'cursor') {
        counts.official++;
      }
      // YouTube
      else if (d.source === 'youtube') {
        counts.youtube++;
      }
      // GitHub: github + github_mcp + github_anthropic
      else if (d.source === 'github' || d.source === 'github_mcp' || d.source === 'github_anthropic') {
        counts.github++;
      }
    });

    return counts;
  }, [discoveries]);

  // タブ別カウント
  const tabCounts = useMemo(() => {
    return {
      adopted: discoveries.filter((d) => d.status === 'adopted').length,
      discovered: discoveries.filter((d) => d.status === 'discovered' || d.status === 'evaluated').length,
      // 導入候補は adoptableTechnologies（adoptable_only=true）から未採用のものをカウント
      candidates: adoptableTechnologies.filter((d) => d.status !== 'adopted').length,
    };
  }, [discoveries, adoptableTechnologies]);

  // フィルタリング・ソート処理
  const filteredAndSortedDiscoveries = useMemo(() => {
    // 導入候補タブの場合は adoptableTechnologies を使用、それ以外は discoveries を使用
    let filtered = activeTab === 'candidates' ? [...adoptableTechnologies] : [...discoveries];

    // タブフィルター
    if (activeTab === 'adopted') {
      filtered = filtered.filter((d) => d.status === 'adopted');
    } else if (activeTab === 'discovered') {
      filtered = filtered.filter((d) => d.status === 'discovered' || d.status === 'evaluated');
    } else if (activeTab === 'candidates') {
      // adoptableTechnologies は既に導入可能な技術のみなので、未採用のものだけフィルタ
      filtered = filtered.filter((d) => d.status !== 'adopted');
    }

    // ソースフィルター（修正: d.category → d.source）
    if (selectedCategory !== 'all') {
      if (selectedCategory === 'blog') {
        filtered = filtered.filter((d) => d.source === 'zenn' || d.source === 'qiita');
      } else if (selectedCategory === 'official') {
        filtered = filtered.filter((d) => d.source === 'openai_official' || d.source === 'anthropic' || d.source === 'cursor');
      } else if (selectedCategory === 'youtube') {
        filtered = filtered.filter((d) => d.source === 'youtube');
      } else if (selectedCategory === 'github') {
        filtered = filtered.filter((d) => d.source === 'github' || d.source === 'github_mcp' || d.source === 'github_anthropic');
      }
    }

    // 検索フィルター
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(
        (d) =>
          d.title.toLowerCase().includes(query) ||
          d.description?.toLowerCase().includes(query) ||
          d.package_name?.toLowerCase().includes(query)
      );
    }

    // ソート
    filtered.sort((a, b) => {
      let aVal: any = a[sortBy as keyof Discovery];
      let bVal: any = b[sortBy as keyof Discovery];

      if (sortBy === 'discovered_at') {
        aVal = new Date(aVal).getTime();
        bVal = new Date(bVal).getTime();
      }

      if (sortOrder === 'asc') {
        return aVal > bVal ? 1 : -1;
      } else {
        return aVal < bVal ? 1 : -1;
      }
    });

    return filtered;
  }, [discoveries, adoptableTechnologies, activeTab, selectedCategory, searchQuery, sortBy, sortOrder]);

  // ページネーション処理
  const paginatedDiscoveries = useMemo(() => {
    const startIndex = (currentPage - 1) * itemsPerPage;
    return filteredAndSortedDiscoveries.slice(startIndex, startIndex + itemsPerPage);
  }, [filteredAndSortedDiscoveries, currentPage, itemsPerPage]);

  const totalItems = filteredAndSortedDiscoveries.length;
  const totalPages = Math.ceil(totalItems / itemsPerPage);
  const currentItemStart = totalItems === 0 ? 0 : (currentPage - 1) * itemsPerPage + 1;
  const currentItemEnd = Math.min(currentPage * itemsPerPage, totalItems);

  // 現在のソースラベル（例: YouTube フィルタ中などを明示するため）
  const currentSourceLabel = SOURCE_LABELS[selectedCategory] ?? SOURCE_LABELS.all;
  const currentSourceIcon = SOURCE_ICONS[selectedCategory] ?? SOURCE_ICONS.all;

  // CSV エクスポート
  const handleExportCSV = () => {
    const headers = ['タイトル', 'ソース', 'カテゴリ', '総合スコア', 'GitHubスター', 'ステータス', '発見日時'];
    const csvContent = [
      headers.join(','),
      ...filteredAndSortedDiscoveries.map((d) =>
        [
          `"${d.title}"`,
          d.source,
          d.category,
          d.total_score,
          d.github_stars,
          d.status,
          d.discovered_at,
        ].join(',')
      ),
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `tech_discoveries_${new Date().toISOString().split('T')[0]}.csv`;
    link.click();
  };

  // JSON エクスポート
  const handleExportJSON = () => {
    const jsonContent = JSON.stringify(filteredAndSortedDiscoveries, null, 2);
    const blob = new Blob([jsonContent], { type: 'application/json' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `tech_discoveries_${new Date().toISOString().split('T')[0]}.json`;
    link.click();
  };

  // モーダルを閉じる
  const handleCloseModal = () => {
    setSelectedDiscovery(null);
    setShowFullDescription(false);
  };

  return (
    <div className="min-h-screen" style={{ background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* ヘッダー */}
        <div className="mb-8 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-4xl">🚀</span>
            <h1 className="text-4xl font-bold text-white">Tech Auto-Adopter Dashboard</h1>
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleTranslateAll}
              disabled={isTranslating}
              className="px-4 py-2 rounded-lg text-white transition-all duration-200 hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
              style={{
                background: 'rgba(255, 255, 255, 0.2)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              {isTranslating ? '🔄 翻訳中...' : '☀️ すべて翻訳'}
            </button>
            <button
              className="px-4 py-2 rounded-lg text-white transition-all duration-200 hover:scale-105"
              style={{
                background: 'rgba(255, 255, 255, 0.2)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              ⚙️
            </button>
            <button
              className="px-4 py-2 rounded-lg text-white transition-all duration-200 hover:scale-105"
              style={{
                background: 'rgba(255, 255, 255, 0.2)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
              onClick={() => window.location.reload()}
            >
              🔄 更新
            </button>
          </div>
        </div>

        {/* タブナビゲーション */}
        <div className="mb-6 flex gap-4">
          <button
            onClick={() => setActiveTab('adopted')}
            className={`px-6 py-3 rounded-lg font-semibold transition-all duration-200 ${
              activeTab === 'adopted'
                ? 'text-white scale-105'
                : 'text-white/70 hover:text-white hover:scale-102'
            }`}
            style={{
              background:
                activeTab === 'adopted'
                  ? 'rgba(255, 255, 255, 0.3)'
                  : 'rgba(255, 255, 255, 0.15)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            📦 導入済み一覧 <span className="ml-2 text-sm">({tabCounts.adopted})</span>
          </button>
          <button
            onClick={() => setActiveTab('discovered')}
            className={`px-6 py-3 rounded-lg font-semibold transition-all duration-200 ${
              activeTab === 'discovered'
                ? 'text-white scale-105'
                : 'text-white/70 hover:text-white hover:scale-102'
            }`}
            style={{
              background:
                activeTab === 'discovered'
                  ? 'rgba(139, 92, 246, 0.4)'
                  : 'rgba(255, 255, 255, 0.15)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            🔍 発見技術一覧 <span className="ml-2 text-sm">({tabCounts.discovered})</span>
          </button>
          <button
            onClick={() => setActiveTab('candidates')}
            className={`px-6 py-3 rounded-lg font-semibold transition-all duration-200 ${
              activeTab === 'candidates'
                ? 'text-white scale-105'
                : 'text-white/70 hover:text-white hover:scale-102'
            }`}
            style={{
              background:
                activeTab === 'candidates'
                  ? 'rgba(255, 255, 255, 0.3)'
                  : 'rgba(255, 255, 255, 0.15)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            ⭐ 導入候補一覧 <span className="ml-2 text-sm">({tabCounts.candidates})</span>
          </button>
        </div>

        {/* ソースフィルター */}
        <div className="mb-6 flex gap-3 flex-wrap">
          {Object.entries(SOURCE_LABELS).map(([key, label]) => {
            // カテゴリー別の色を取得（デフォルトはグレー）
            const buttonColor = FILTER_BUTTON_COLORS[key] || FILTER_BUTTON_COLORS.all;

            return (
              <button
                key={key}
                onClick={() => setSelectedCategory(key)}
                className={`px-4 py-2 rounded-lg font-semibold transition-all duration-200 ${
                  selectedCategory === key
                    ? 'text-white scale-105'
                    : 'text-white/70 hover:text-white hover:scale-102'
                }`}
                style={{
                  background:
                    selectedCategory === key
                      ? buttonColor.active
                      : buttonColor.inactive,
                  backdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                {SOURCE_ICONS[key]} {label}{' '}
                <span className="ml-2 text-sm">({categoryCounts[key] || 0})</span>
              </button>
            );
          })}
        </div>

        {/* 検索・ソート・エクスポート */}
        <div
          className="mb-6 p-4 rounded-xl"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
          }}
        >
          <div className="flex gap-4 items-center flex-wrap">
            {/* 検索バー */}
            <div className="flex-1 min-w-[300px]">
              <input
                type="text"
                placeholder="🔍 検索（タイトル、パッケージ名、説明）"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full px-4 py-2 rounded-lg text-white placeholder-white/60"
                style={{
                  background: 'rgba(255, 255, 255, 0.2)',
                  backdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              />
            </div>

            {/* ソート */}
            <div className="flex gap-2 items-center">
              <span className="text-white font-semibold">並び替え:</span>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="px-3 py-2 rounded-lg text-white"
                style={{
                  background: 'rgba(255, 255, 255, 0.2)',
                  backdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                <option value="discovered_at" className="bg-gray-800">
                  発見日時
                </option>
                <option value="total_score" className="bg-gray-800">
                  総合スコア
                </option>
                <option value="github_stars" className="bg-gray-800">
                  GitHubスター
                </option>
              </select>
              <select
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value as 'asc' | 'desc')}
                className="px-3 py-2 rounded-lg text-white"
                style={{
                  background: 'rgba(255, 255, 255, 0.2)',
                  backdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                <option value="desc" className="bg-gray-800">
                  降順
                </option>
                <option value="asc" className="bg-gray-800">
                  昇順
                </option>
              </select>
            </div>

            {/* エクスポートボタン */}
            <button
              onClick={handleExportCSV}
              className="px-4 py-2 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105"
              style={{
                background: 'rgba(59, 130, 246, 0.3)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              📊 CSV
            </button>
            <button
              onClick={handleExportJSON}
              className="px-4 py-2 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105"
              style={{
                background: 'rgba(59, 130, 246, 0.3)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              📄 JSON
            </button>
          </div>
        </div>

        {/* データテーブル */}
        <div
          className="rounded-xl overflow-hidden"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
          }}
        >
          {(discoveriesLoading || (activeTab === 'candidates' && adoptableLoading)) ? (
            <div className="text-center py-12">
              <svg
                className="animate-spin h-12 w-12 text-white mx-auto"
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                ></circle>
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                ></path>
              </svg>
              <p className="text-white text-lg mt-4">読み込み中...</p>
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead
                    style={{
                      background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.3) 0%, rgba(139, 92, 246, 0.3) 100%)',
                    }}
                  >
                    <tr>
                      <th className="px-4 py-3 text-white font-semibold">タイトル ⬆️</th>
                      <th className="px-4 py-3 text-white font-semibold">ソース ⬆️</th>
                      <th className="px-4 py-3 text-white font-semibold">カテゴリ ⬆️</th>
                      <th className="px-4 py-3 text-white font-semibold text-right">総合スコア ⬆️</th>
                      <th className="px-4 py-3 text-white font-semibold text-right">GitHubスター ⬆️</th>
                      <th className="px-4 py-3 text-white font-semibold">ステータス ⬆️</th>
                      <th className="px-4 py-3 text-white font-semibold">発見日時 ⬆️</th>
                      <th className="px-4 py-3 text-white font-semibold">操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    {paginatedDiscoveries.map((discovery, index) => (
                      <React.Fragment key={discovery.id}>
                        {/* 上段: メインデータ行 */}
                        <tr
                          className="border-b-0 hover:bg-white/5 transition-colors"
                          style={{
                            background: index % 2 === 0 ? 'rgba(0, 0, 0, 0.2)' : 'rgba(0, 0, 0, 0.3)',
                          }}
                        >
                          {/* タイトル（説明文除く） */}
                          <td className="px-4 py-3">
                            <a
                              href={discovery.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-white hover:text-blue-300 hover:underline"
                            >
                              <div className="font-semibold whitespace-normal break-words min-w-0" title={discovery.title_ja || discovery.title}>
                                {discovery.title_ja || discovery.title}
                              </div>
                            </a>
                          </td>

                          {/* ソース */}
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-2 min-w-0 flex-wrap">
                              <button
                                className="px-2 py-1 rounded text-xs text-white whitespace-nowrap"
                                style={{
                                  background: 'rgba(219, 39, 119, 0.3)',
                                  border: '1px solid rgba(219, 39, 119, 0.5)',
                                }}
                              >
                                元に戻す
                              </button>
                              <span
                                className="px-2 py-1 rounded text-xs text-white whitespace-nowrap"
                                style={
                                  discovery.source === 'youtube' && discovery.package_name
                                    ? getChannelColor(discovery.package_name)
                                    : {
                                        background: SOURCE_BADGE_COLORS[discovery.source]?.bg || 'rgba(59, 130, 246, 0.3)',
                                        border: `1px solid ${SOURCE_BADGE_COLORS[discovery.source]?.border || 'rgba(59, 130, 246, 0.5)'}`,
                                      }
                                }
                              >
                                {discovery.source === 'youtube' && discovery.package_name
                                  ? discovery.package_name
                                  : discovery.source}
                              </span>
                            </div>
                          </td>

                          {/* カテゴリ */}
                          <td className="px-4 py-3">
                            <span
                              className="px-2 py-1 rounded text-xs text-white whitespace-nowrap"
                              style={{
                                background: 'rgba(16, 185, 129, 0.3)',
                                border: '1px solid rgba(16, 185, 129, 0.5)',
                              }}
                            >
                              {CATEGORY_LABELS[discovery.category] || discovery.category}
                            </span>
                          </td>

                          {/* 総合スコア */}
                          <td className="px-4 py-3 text-right">
                            <div className="flex items-center justify-end gap-2 min-w-0">
                              <span className="text-white font-semibold whitespace-nowrap">{discovery.total_score.toFixed(1)}</span>
                              <div className="w-16 h-2 bg-white/20 rounded-full overflow-hidden flex-shrink-0">
                                <div
                                  className="h-full rounded-full"
                                  style={{
                                    width: `${discovery.total_score}%`,
                                    background: 'linear-gradient(90deg, #f59e0b 0%, #ef4444 100%)',
                                  }}
                                ></div>
                              </div>
                            </div>
                          </td>

                          {/* GitHubスター */}
                          <td className="px-4 py-3 text-right">
                            <span className="text-white whitespace-nowrap">{discovery.github_stars} ⭐</span>
                          </td>

                          {/* ステータス */}
                          <td className="px-4 py-3">
                            <span
                              className="px-2 py-1 rounded text-xs text-white whitespace-nowrap"
                              style={{
                                background: 'rgba(99, 102, 241, 0.3)',
                                border: '1px solid rgba(99, 102, 241, 0.5)',
                              }}
                            >
                              {STATUS_LABELS[discovery.status] || discovery.status}
                            </span>
                          </td>

                          {/* 発見日時 */}
                          <td className="px-4 py-3 text-white text-sm whitespace-nowrap">
                            {new Date(discovery.discovered_at).toLocaleString('ja-JP', {
                              year: 'numeric',
                              month: '2-digit',
                              day: '2-digit',
                              hour: '2-digit',
                              minute: '2-digit',
                            })}
                          </td>

                          {/* 操作 */}
                          <td className="px-4 py-3">
                            <button
                              className="px-3 py-1 rounded text-sm text-white font-semibold transition-all duration-200 hover:scale-105 whitespace-nowrap"
                              style={{
                                background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                                border: '1px solid rgba(255, 255, 255, 0.3)',
                              }}
                              onClick={() => setSelectedDiscovery(discovery)}
                            >
                              詳細
                            </button>
                          </td>
                        </tr>

                        {/* 下段: 説明文行（全幅） */}
                        {(discovery.description_summary_ja || discovery.description_ja || discovery.description) && (
                          <tr
                            className="border-b border-white/10 hover:bg-white/5 transition-colors"
                            style={{
                              background: index % 2 === 0 ? 'rgba(0, 0, 0, 0.2)' : 'rgba(0, 0, 0, 0.3)',
                            }}
                          >
                            <td colSpan={8} className="px-4 py-3">
                              <div className="text-sm text-white/60 whitespace-normal break-words min-w-0 max-w-full">
                                {discovery.description_summary_ja || discovery.description_ja || discovery.description}
                              </div>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* ページネーション */}
              <div
                className="px-6 py-4 flex items-center justify-between border-t border-white/10"
                style={{
                  background: 'rgba(0, 0, 0, 0.2)',
                }}
              >
              <div className="text-white text-sm">
                {/* 現在のソースとページ状況を明示 */}
                <div>
                  {currentSourceIcon} {currentSourceLabel} | 合計 {totalItems} 件中 {currentItemStart}〜
                  {currentItemEnd} 件を表示
                </div>
              </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    disabled={currentPage === 1}
                    className="px-4 py-2 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
                    style={{
                      background: 'rgba(255, 255, 255, 0.2)',
                      backdropFilter: 'blur(10px)',
                      border: '1px solid rgba(255, 255, 255, 0.3)',
                    }}
                  >
                    前へ
                  </button>
                  <span className="px-4 py-2 text-white font-semibold">
                    {currentPage} / {totalPages}
                  </span>
                  <button
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    disabled={currentPage === totalPages}
                    className="px-4 py-2 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
                    style={{
                      background: 'rgba(255, 255, 255, 0.2)',
                      backdropFilter: 'blur(10px)',
                      border: '1px solid rgba(255, 255, 255, 0.3)',
                    }}
                  >
                    次へ
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* 詳細モーダル */}
      {selectedDiscovery && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          style={{
            background: 'rgba(0, 0, 0, 0.7)',
            backdropFilter: 'blur(8px)',
          }}
          onClick={() => setSelectedDiscovery(null)}
        >
          <div
            ref={modalRef}
            className="max-w-3xl w-full max-h-[90vh] overflow-y-auto rounded-2xl"
            role="dialog"
            aria-modal="true"
            aria-labelledby="modal-title"
            style={{
              background: 'linear-gradient(135deg, rgba(102, 126, 234, 0.95) 0%, rgba(118, 75, 162, 0.95) 100%)',
              backdropFilter: 'blur(20px)',
              border: '2px solid rgba(255, 255, 255, 0.3)',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            {/* ヘッダー */}
            <div className="px-6 py-4 border-b border-white/20 flex items-start justify-between">
              <div className="flex-1 pr-4">
                <h2 id="modal-title" className="text-2xl font-bold text-white mb-2">
                  {selectedDiscovery.title_ja || selectedDiscovery.title}
                </h2>
                {selectedDiscovery.package_name && (
                  <p className="text-white/80 text-sm">
                    📦 {selectedDiscovery.package_name}
                    {selectedDiscovery.package_version && (
                      <span className="ml-2">v{selectedDiscovery.package_version}</span>
                    )}
                  </p>
                )}
              </div>
              <button
                onClick={() => setSelectedDiscovery(null)}
                className="text-white hover:text-red-300 transition-colors text-2xl font-bold"
              >
                ✕
              </button>
            </div>

            {/* コンテンツ */}
            <div className="px-6 py-6 space-y-6">
              {/* スコア詳細 */}
              <div>
                <h3 className="text-lg font-bold text-white mb-3 flex items-center gap-2">
                  📊 スコア詳細
                </h3>
                <div className="grid grid-cols-2 gap-4">
                  <div
                    className="p-4 rounded-lg"
                    style={{
                      background: 'rgba(255, 255, 255, 0.1)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                    }}
                  >
                    <div className="text-white/70 text-sm mb-1">総合スコア</div>
                    <div className="text-2xl font-bold text-white">{selectedDiscovery.total_score.toFixed(1)}</div>
                    <div className="w-full h-2 bg-white/20 rounded-full mt-2 overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${selectedDiscovery.total_score}%`,
                          background: 'linear-gradient(90deg, #f59e0b 0%, #ef4444 100%)',
                        }}
                      ></div>
                    </div>
                  </div>

                  <div
                    className="p-4 rounded-lg"
                    style={{
                      background: 'rgba(255, 255, 255, 0.1)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                    }}
                  >
                    <div className="text-white/70 text-sm mb-1">人気度</div>
                    <div className="text-2xl font-bold text-white">{selectedDiscovery.popularity_score.toFixed(1)}</div>
                    <div className="w-full h-2 bg-white/20 rounded-full mt-2 overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${selectedDiscovery.popularity_score}%`,
                          background: 'linear-gradient(90deg, #3b82f6 0%, #8b5cf6 100%)',
                        }}
                      ></div>
                    </div>
                  </div>

                  <div
                    className="p-4 rounded-lg"
                    style={{
                      background: 'rgba(255, 255, 255, 0.1)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                    }}
                  >
                    <div className="text-white/70 text-sm mb-1">品質</div>
                    <div className="text-2xl font-bold text-white">{selectedDiscovery.quality_score.toFixed(1)}</div>
                    <div className="w-full h-2 bg-white/20 rounded-full mt-2 overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${selectedDiscovery.quality_score}%`,
                          background: 'linear-gradient(90deg, #10b981 0%, #14b8a6 100%)',
                        }}
                      ></div>
                    </div>
                  </div>

                  <div
                    className="p-4 rounded-lg"
                    style={{
                      background: 'rgba(255, 255, 255, 0.1)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                    }}
                  >
                    <div className="text-white/70 text-sm mb-1">セキュリティ</div>
                    <div className="text-2xl font-bold text-white">{selectedDiscovery.security_score.toFixed(1)}</div>
                    <div className="w-full h-2 bg-white/20 rounded-full mt-2 overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${selectedDiscovery.security_score}%`,
                          background: 'linear-gradient(90deg, #ef4444 0%, #dc2626 100%)',
                        }}
                      ></div>
                    </div>
                  </div>

                  <div
                    className="p-4 rounded-lg col-span-2"
                    style={{
                      background: 'rgba(255, 255, 255, 0.1)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                    }}
                  >
                    <div className="text-white/70 text-sm mb-1">互換性</div>
                    <div className="text-2xl font-bold text-white">{selectedDiscovery.compatibility_score.toFixed(1)}</div>
                    <div className="w-full h-2 bg-white/20 rounded-full mt-2 overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${selectedDiscovery.compatibility_score}%`,
                          background: 'linear-gradient(90deg, #f59e0b 0%, #f97316 100%)',
                        }}
                      ></div>
                    </div>
                  </div>
                </div>
              </div>

              {/* 説明 */}
              {(selectedDiscovery.description_summary_ja || selectedDiscovery.description_ja || selectedDiscovery.description) && (
                <div>
                  <h3 className="text-lg font-bold text-white mb-3 flex items-center gap-2">
                    📝 説明
                  </h3>
                  <div
                    className="p-4 rounded-lg"
                    style={{
                      background: 'rgba(255, 255, 255, 0.1)',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                    }}
                  >
                    {(() => {
                      const description = selectedDiscovery.description_summary_ja || selectedDiscovery.description_ja || selectedDiscovery.description;
                      const isLongText = description.length > 100;
                      const displayText = showFullDescription || !isLongText
                        ? description
                        : description.substring(0, 80) + '...';

                      return (
                        <>
                          <p className="text-white leading-relaxed whitespace-pre-wrap">
                            {displayText}
                          </p>
                          {isLongText && (
                            <button
                              onClick={() => setShowFullDescription(!showFullDescription)}
                              className="mt-3 px-4 py-2 rounded-lg text-white text-sm font-semibold transition-all duration-200 hover:scale-105"
                              style={{
                                background: 'rgba(99, 102, 241, 0.3)',
                                border: '1px solid rgba(99, 102, 241, 0.5)',
                              }}
                            >
                              {showFullDescription ? '要約を表示 ▲' : '続きを読む ▼'}
                            </button>
                          )}
                        </>
                      );
                    })()}
                  </div>
                </div>
              )}

              {/* リンク */}
              <div>
                <h3 className="text-lg font-bold text-white mb-3 flex items-center gap-2">
                  🔗 リンク
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <a
                    href={selectedDiscovery.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-4 py-3 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105 flex items-center justify-center gap-2"
                    style={{
                      background: 'rgba(59, 130, 246, 0.3)',
                      border: '1px solid rgba(59, 130, 246, 0.5)',
                    }}
                  >
                    🌐 公式サイト
                  </a>
                  {selectedDiscovery.github_url && (
                    <a
                      href={selectedDiscovery.github_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-4 py-3 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105 flex items-center justify-center gap-2"
                      style={{
                        background: 'rgba(16, 185, 129, 0.3)',
                        border: '1px solid rgba(16, 185, 129, 0.5)',
                      }}
                    >
                      🔧 GitHub ({selectedDiscovery.github_stars} ⭐)
                    </a>
                  )}
                  {selectedDiscovery.documentation_url && (
                    <a
                      href={selectedDiscovery.documentation_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-4 py-3 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105 flex items-center justify-center gap-2"
                      style={{
                        background: 'rgba(139, 92, 246, 0.3)',
                        border: '1px solid rgba(139, 92, 246, 0.5)',
                      }}
                    >
                      📚 ドキュメント
                    </a>
                  )}
                </div>
              </div>

              {/* メタ情報 */}
              <div>
                <h3 className="text-lg font-bold text-white mb-3 flex items-center gap-2">
                  ℹ️ メタ情報
                </h3>
                <div
                  className="p-4 rounded-lg space-y-2"
                  style={{
                    background: 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.2)',
                  }}
                >
                  <div className="flex items-center gap-2">
                    <span className="text-white/70">ソース:</span>
                    <span
                      className="px-2 py-1 rounded text-xs text-white"
                      style={{
                        background: 'rgba(59, 130, 246, 0.3)',
                        border: '1px solid rgba(59, 130, 246, 0.5)',
                      }}
                    >
                      {selectedDiscovery.source}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-white/70">カテゴリ:</span>
                    <span
                      className="px-2 py-1 rounded text-xs text-white"
                      style={{
                        background: 'rgba(16, 185, 129, 0.3)',
                        border: '1px solid rgba(16, 185, 129, 0.5)',
                      }}
                    >
                      {CATEGORY_LABELS[selectedDiscovery.category] || selectedDiscovery.category}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-white/70">ステータス:</span>
                    <span
                      className="px-2 py-1 rounded text-xs text-white"
                      style={{
                        background: 'rgba(99, 102, 241, 0.3)',
                        border: '1px solid rgba(99, 102, 241, 0.5)',
                      }}
                    >
                      {STATUS_LABELS[selectedDiscovery.status] || selectedDiscovery.status}
                    </span>
                  </div>
                  <div className="text-white/70">
                    📅 発見日時: {new Date(selectedDiscovery.discovered_at).toLocaleString('ja-JP', {
                      year: 'numeric',
                      month: '2-digit',
                      day: '2-digit',
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </div>
                  {selectedDiscovery.evaluated_at && (
                    <div className="text-white/70">
                      ✅ 評価日時: {new Date(selectedDiscovery.evaluated_at).toLocaleString('ja-JP', {
                        year: 'numeric',
                        month: '2-digit',
                        day: '2-digit',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* フッター（アクションボタン） */}
            <div
              className="px-6 py-4 border-t border-white/20 flex gap-3 justify-end"
              style={{
                background: 'rgba(0, 0, 0, 0.2)',
              }}
            >
              <button
                onClick={() => setSelectedDiscovery(null)}
                className="px-6 py-2 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105"
                style={{
                  background: 'rgba(255, 255, 255, 0.2)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                閉じる
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
