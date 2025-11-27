import type { Meta, StoryObj } from '@storybook/react';
import { RepositoryChangeTimeline } from './RepositoryChangeTimeline';
import type { RepositoryUpdate } from '../../types/updates';

const meta: Meta<typeof RepositoryChangeTimeline> = {
  title: 'Updates/RepositoryChangeTimeline',
  component: RepositoryChangeTimeline,
  tags: ['autodocs'],
  parameters: {
    layout: 'fullscreen',
  },
};

export default meta;

type Story = StoryObj<typeof RepositoryChangeTimeline>;

const mockTimelineUpdates: RepositoryUpdate[] = [
  {
    repository: 'anthropics/claude-code',
    timestamp: new Date(Date.now() - 3600000).toISOString(), // 1時間前
    changes: [
      {
        field: 'stars',
        old_value: 15000,
        new_value: 15420,
        diff: 420,
        severity: 'high',
        reason: 'Claude Code正式リリースによりスター急増',
      },
    ],
    total_severity: 'high',
  },
  {
    repository: 'anthropics/claude-code',
    timestamp: new Date(Date.now() - 86400000).toISOString(), // 1日前
    changes: [
      {
        field: 'version',
        old_value: '0.9.5',
        new_value: '1.0.0',
        diff: null,
        severity: 'high',
        reason: 'v1.0.0正式リリース',
      },
      {
        field: 'documentation',
        old_value: 'beta',
        new_value: 'stable',
        diff: null,
        severity: 'medium',
        reason: 'ドキュメントが正式版に移行',
      },
    ],
    total_severity: 'high',
  },
  {
    repository: 'anthropics/claude-code',
    timestamp: new Date(Date.now() - 172800000).toISOString(), // 2日前
    changes: [
      {
        field: 'contributors',
        old_value: 45,
        new_value: 52,
        diff: 7,
        severity: 'medium',
        reason: 'コントリビューター増加',
      },
    ],
    total_severity: 'medium',
  },
  {
    repository: 'anthropics/claude-code',
    timestamp: new Date(Date.now() - 259200000).toISOString(), // 3日前
    changes: [
      {
        field: 'forks',
        old_value: 1100,
        new_value: 1200,
        diff: 100,
        severity: 'medium',
        reason: 'フォーク数が増加',
      },
    ],
    total_severity: 'medium',
  },
  {
    repository: 'anthropics/claude-code',
    timestamp: new Date(Date.now() - 604800000).toISOString(), // 7日前
    changes: [
      {
        field: 'open_issues',
        old_value: 38,
        new_value: 25,
        diff: -13,
        severity: 'high',
        reason: 'バグ修正により未解決イシューが大幅減少',
      },
    ],
    total_severity: 'high',
  },
];

/**
 * デフォルト表示（タイムラインあり）
 */
export const Default: Story = {
  args: {
    repository: 'anthropics/claude-code',
    updates: mockTimelineUpdates,
    loading: false,
  },
};

/**
 * 短期間の変化（3件）
 */
export const ShortTimeline: Story = {
  args: {
    repository: 'anthropics/claude-code',
    updates: mockTimelineUpdates.slice(0, 3),
    loading: false,
  },
};

/**
 * 単一イベント
 */
export const SingleEvent: Story = {
  args: {
    repository: 'anthropics/claude-code',
    updates: [mockTimelineUpdates[0]],
    loading: false,
  },
};

/**
 * ローディング状態
 */
export const Loading: Story = {
  args: {
    repository: 'anthropics/claude-code',
    updates: [],
    loading: true,
  },
};

/**
 * データなし状態
 */
export const Empty: Story = {
  args: {
    repository: 'anthropics/claude-code',
    updates: [],
    loading: false,
  },
};

/**
 * 別リポジトリ（OpenAI GPT-4）
 */
export const DifferentRepo: Story = {
  args: {
    repository: 'openai/gpt-4',
    updates: [
      {
        repository: 'openai/gpt-4',
        timestamp: new Date(Date.now() - 3600000).toISOString(),
        changes: [
          {
            field: 'api_version',
            old_value: '0613',
            new_value: '1106',
            diff: null,
            severity: 'high',
            reason: 'GPT-4 Turboリリース',
          },
        ],
        total_severity: 'high',
      },
      {
        repository: 'openai/gpt-4',
        timestamp: new Date(Date.now() - 86400000).toISOString(),
        changes: [
          {
            field: 'context_window',
            old_value: 8192,
            new_value: 128000,
            diff: 119808,
            severity: 'high',
            reason: 'コンテキストウィンドウ大幅拡張',
          },
        ],
        total_severity: 'high',
      },
    ],
    loading: false,
  },
};

/**
 * 複数の重要な変化を含むタイムライン
 */
export const MultipleHighSeverity: Story = {
  args: {
    repository: 'cursor/cursor',
    updates: [
      {
        repository: 'cursor/cursor',
        timestamp: new Date(Date.now() - 3600000).toISOString(),
        changes: [
          {
            field: 'stars',
            old_value: 8000,
            new_value: 9500,
            diff: 1500,
            severity: 'high',
            reason: 'Cursor AI大幅アップデートによりバイラル拡散',
          },
          {
            field: 'downloads',
            old_value: 50000,
            new_value: 75000,
            diff: 25000,
            severity: 'high',
            reason: 'ダウンロード数急増',
          },
        ],
        total_severity: 'high',
      },
      {
        repository: 'cursor/cursor',
        timestamp: new Date(Date.now() - 86400000).toISOString(),
        changes: [
          {
            field: 'pricing',
            old_value: 'free',
            new_value: '$20/month',
            diff: null,
            severity: 'high',
            reason: '有料プラン導入',
          },
        ],
        total_severity: 'high',
      },
      {
        repository: 'cursor/cursor',
        timestamp: new Date(Date.now() - 172800000).toISOString(),
        changes: [
          {
            field: 'ai_model',
            old_value: 'GPT-3.5',
            new_value: 'GPT-4',
            diff: null,
            severity: 'high',
            reason: 'AIモデルアップグレード',
          },
        ],
        total_severity: 'high',
      },
    ],
    loading: false,
  },
};
