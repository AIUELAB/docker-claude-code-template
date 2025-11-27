import type { Meta, StoryObj } from '@storybook/react';
import { ChangeDetailCard } from './ChangeDetailCard';
import type { ChangeDetail } from '../../types/updates';

const meta: Meta<typeof ChangeDetailCard> = {
  title: 'Updates/ChangeDetailCard',
  component: ChangeDetailCard,
  tags: ['autodocs'],
  parameters: {
    layout: 'padded',
  },
};

export default meta;

type Story = StoryObj<typeof ChangeDetailCard>;

const mockChangeHighSeverity: ChangeDetail = {
  field: 'stars',
  old_value: 10000,
  new_value: 10500,
  diff: 500,
  severity: 'high',
  reason: 'スター数が大幅に増加しました',
};

const mockChangeMediumSeverity: ChangeDetail = {
  field: 'forks',
  old_value: 250,
  new_value: 280,
  diff: 30,
  severity: 'medium',
  reason: 'フォーク数が増加しました',
};

const mockChangeLowSeverity: ChangeDetail = {
  field: 'watchers',
  old_value: 150,
  new_value: 155,
  diff: 5,
  severity: 'low',
  reason: 'ウォッチャー数がわずかに増加しました',
};

const mockChangeNegativeDiff: ChangeDetail = {
  field: 'open_issues',
  old_value: 45,
  new_value: 30,
  diff: -15,
  severity: 'high',
  reason: 'オープンイシュー数が大幅に減少しました（品質改善）',
};

const mockChangeNoDiff: ChangeDetail = {
  field: 'license',
  old_value: 'MIT',
  new_value: 'Apache-2.0',
  diff: null,
  severity: 'medium',
  reason: 'ライセンスが変更されました',
};

/**
 * デフォルト表示 - 高重要度
 */
export const HighSeverity: Story = {
  args: {
    change: mockChangeHighSeverity,
    compact: false,
  },
};

/**
 * 中重要度
 */
export const MediumSeverity: Story = {
  args: {
    change: mockChangeMediumSeverity,
    compact: false,
  },
};

/**
 * 低重要度
 */
export const LowSeverity: Story = {
  args: {
    change: mockChangeLowSeverity,
    compact: false,
  },
};

/**
 * マイナス差分（減少）
 */
export const NegativeDiff: Story = {
  args: {
    change: mockChangeNegativeDiff,
    compact: false,
  },
};

/**
 * 差分なし（文字列の変更）
 */
export const NoDiff: Story = {
  args: {
    change: mockChangeNoDiff,
    compact: false,
  },
};

/**
 * コンパクト表示
 */
export const Compact: Story = {
  args: {
    change: mockChangeHighSeverity,
    compact: true,
  },
};

/**
 * コンパクト表示 - マイナス差分
 */
export const CompactNegativeDiff: Story = {
  args: {
    change: mockChangeNegativeDiff,
    compact: true,
  },
};

/**
 * 複数カード並列表示例（デコレーター使用）
 */
export const MultipleCards: Story = {
  render: () => (
    <div className="space-y-4">
      <ChangeDetailCard change={mockChangeHighSeverity} />
      <ChangeDetailCard change={mockChangeMediumSeverity} />
      <ChangeDetailCard change={mockChangeLowSeverity} />
    </div>
  ),
};

/**
 * コンパクト表示リスト（実際の使用例）
 */
export const CompactList: Story = {
  render: () => (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      <h3 className="text-sm font-semibold text-gray-800 mb-3">変更履歴</h3>
      <div>
        <ChangeDetailCard change={mockChangeHighSeverity} compact />
        <ChangeDetailCard change={mockChangeMediumSeverity} compact />
        <ChangeDetailCard change={mockChangeLowSeverity} compact />
        <ChangeDetailCard change={mockChangeNegativeDiff} compact />
      </div>
    </div>
  ),
};
