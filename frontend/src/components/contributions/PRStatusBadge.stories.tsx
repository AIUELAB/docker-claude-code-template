import type { Meta, StoryObj } from '@storybook/react';
import { PRStatusBadge } from './PRStatusBadge';

const meta: Meta<typeof PRStatusBadge> = {
  title: 'Contributions/PRStatusBadge',
  component: PRStatusBadge,
  tags: ['autodocs'],
  parameters: {
    layout: 'centered',
  },
};

export default meta;

type Story = StoryObj<typeof PRStatusBadge>;

/**
 * オープン状態 - 中サイズ
 */
export const Open: Story = {
  args: {
    status: 'open',
    size: 'md',
  },
};

/**
 * クローズ状態 - 中サイズ
 */
export const Closed: Story = {
  args: {
    status: 'closed',
    size: 'md',
  },
};

/**
 * マージ済み状態 - 中サイズ
 */
export const Merged: Story = {
  args: {
    status: 'merged',
    size: 'md',
  },
};

/**
 * 小サイズ - オープン
 */
export const SmallOpen: Story = {
  args: {
    status: 'open',
    size: 'sm',
  },
};

/**
 * 大サイズ - マージ済み
 */
export const LargeMerged: Story = {
  args: {
    status: 'merged',
    size: 'lg',
  },
};

/**
 * すべてのサイズバリエーション
 */
export const AllSizes: Story = {
  render: () => (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <span className="text-sm text-gray-600 w-24">Small:</span>
        <PRStatusBadge status="open" size="sm" />
        <PRStatusBadge status="closed" size="sm" />
        <PRStatusBadge status="merged" size="sm" />
      </div>
      <div className="flex items-center gap-3">
        <span className="text-sm text-gray-600 w-24">Medium:</span>
        <PRStatusBadge status="open" size="md" />
        <PRStatusBadge status="closed" size="md" />
        <PRStatusBadge status="merged" size="md" />
      </div>
      <div className="flex items-center gap-3">
        <span className="text-sm text-gray-600 w-24">Large:</span>
        <PRStatusBadge status="open" size="lg" />
        <PRStatusBadge status="closed" size="lg" />
        <PRStatusBadge status="merged" size="lg" />
      </div>
    </div>
  ),
};

/**
 * 実際の使用例（リスト内）
 */
export const InList: Story = {
  render: () => (
    <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-3 w-96">
      {[
        { title: 'Fix authentication bug', status: 'merged' as const },
        { title: 'Add dark mode support', status: 'open' as const },
        { title: 'Update dependencies', status: 'closed' as const },
      ].map((item, i) => (
        <div key={i} className="flex items-center justify-between border-b border-gray-100 pb-3 last:border-b-0">
          <span className="text-sm text-gray-700">{item.title}</span>
          <PRStatusBadge status={item.status} size="sm" />
        </div>
      ))}
    </div>
  ),
};
