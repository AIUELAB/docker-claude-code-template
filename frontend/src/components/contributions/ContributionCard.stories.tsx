import type { Meta, StoryObj } from '@storybook/react';
import { ContributionCard } from './ContributionCard';
import type { Contribution } from '../../types/contributions';

const meta: Meta<typeof ContributionCard> = {
  title: 'Contributions/ContributionCard',
  component: ContributionCard,
  tags: ['autodocs'],
  parameters: {
    layout: 'padded',
  },
};

export default meta;

type Story = StoryObj<typeof ContributionCard>;

const mockPRMerged: Contribution = {
  contribution_id: 'pr-001',
  type: 'pull_request',
  repository: 'anthropics/claude-code',
  number: 123,
  title: 'feat: Add new AI code review feature',
  url: 'https://github.com/anthropics/claude-code/pull/123',
  status: 'merged',
  created_at: new Date(Date.now() - 172800000).toISOString(), // 2日前
  updated_at: new Date(Date.now() - 86400000).toISOString(), // 1日前
  closed_at: new Date(Date.now() - 86400000).toISOString(),
  merged_at: new Date(Date.now() - 86400000).toISOString(),
  labels: ['enhancement', 'ai', 'feature'],
  metadata: {
    milestone: 'v1.5.0',
    reviewers: ['user1', 'user2'],
    files_changed: 15,
  },
};

const mockPROpen: Contribution = {
  contribution_id: 'pr-002',
  type: 'pull_request',
  repository: 'openai/gpt-4',
  number: 456,
  title: 'fix: Resolve authentication timeout issue',
  url: 'https://github.com/openai/gpt-4/pull/456',
  status: 'open',
  created_at: new Date(Date.now() - 3600000).toISOString(), // 1時間前
  updated_at: new Date(Date.now() - 1800000).toISOString(), // 30分前
  closed_at: null,
  merged_at: null,
  labels: ['bug', 'high-priority'],
  metadata: {
    milestone: 'v2.0.0',
  },
};

const mockIssueClosed: Contribution = {
  contribution_id: 'issue-001',
  type: 'issue',
  repository: 'cursor/cursor',
  number: 789,
  title: '[Bug] Cursor crashes when opening large files',
  url: 'https://github.com/cursor/cursor/issues/789',
  status: 'closed',
  created_at: new Date(Date.now() - 259200000).toISOString(), // 3日前
  updated_at: new Date(Date.now() - 172800000).toISOString(), // 2日前
  closed_at: new Date(Date.now() - 172800000).toISOString(),
  merged_at: null,
  labels: ['bug', 'performance'],
  metadata: {
    assignees: ['maintainer1'],
  },
};

const mockIssueOpen: Contribution = {
  contribution_id: 'issue-002',
  type: 'issue',
  repository: 'microsoft/copilot',
  number: 101,
  title: '[Feature Request] Support for multi-line suggestions',
  url: 'https://github.com/microsoft/copilot/issues/101',
  status: 'open',
  created_at: new Date(Date.now() - 7200000).toISOString(), // 2時間前
  updated_at: new Date(Date.now() - 3600000).toISOString(), // 1時間前
  closed_at: null,
  merged_at: null,
  labels: ['enhancement', 'feature-request'],
  metadata: {
    reactions: { '+1': 42, 'heart': 15 },
  },
};

const mockPRWithManyLabels: Contribution = {
  ...mockPRMerged,
  contribution_id: 'pr-003',
  labels: ['enhancement', 'ai', 'feature', 'performance', 'ui', 'ux', 'testing'],
};

/**
 * Pull Request - マージ済み
 */
export const PullRequestMerged: Story = {
  args: {
    contribution: mockPRMerged,
    compact: false,
  },
};

/**
 * Pull Request - オープン
 */
export const PullRequestOpen: Story = {
  args: {
    contribution: mockPROpen,
    compact: false,
  },
};

/**
 * Issue - クローズ
 */
export const IssueClosed: Story = {
  args: {
    contribution: mockIssueClosed,
    compact: false,
  },
};

/**
 * Issue - オープン
 */
export const IssueOpen: Story = {
  args: {
    contribution: mockIssueOpen,
    compact: false,
  },
};

/**
 * 多数のラベル付き
 */
export const ManyLabels: Story = {
  args: {
    contribution: mockPRWithManyLabels,
    compact: false,
  },
};

/**
 * コンパクト表示 - PR
 */
export const CompactPR: Story = {
  args: {
    contribution: mockPRMerged,
    compact: true,
  },
};

/**
 * コンパクト表示 - Issue
 */
export const CompactIssue: Story = {
  args: {
    contribution: mockIssueOpen,
    compact: true,
  },
};

/**
 * 複数カード表示
 */
export const MultipleCards: Story = {
  render: () => (
    <div className="space-y-4">
      <ContributionCard contribution={mockPRMerged} />
      <ContributionCard contribution={mockPROpen} />
      <ContributionCard contribution={mockIssueClosed} />
      <ContributionCard contribution={mockIssueOpen} />
    </div>
  ),
};

/**
 * コンパクトリスト（実際の使用例）
 */
export const CompactList: Story = {
  render: () => (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      <h3 className="text-sm font-semibold text-gray-800 mb-3">最近の貢献</h3>
      <div className="space-y-2">
        <ContributionCard contribution={mockPRMerged} compact />
        <ContributionCard contribution={mockPROpen} compact />
        <ContributionCard contribution={mockIssueClosed} compact />
        <ContributionCard contribution={mockIssueOpen} compact />
      </div>
    </div>
  ),
};
