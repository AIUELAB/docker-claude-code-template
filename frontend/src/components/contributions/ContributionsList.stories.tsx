import type { Meta, StoryObj } from '@storybook/react';
import { ContributionsList } from './ContributionsList';
import type { Contribution } from '../../types/contributions';

const meta: Meta<typeof ContributionsList> = {
  title: 'Contributions/ContributionsList',
  component: ContributionsList,
  tags: ['autodocs'],
  parameters: {
    layout: 'fullscreen',
  },
};

export default meta;

type Story = StoryObj<typeof ContributionsList>;

const mockContributions: Contribution[] = [
  {
    contribution_id: 'pr-001',
    type: 'pull_request',
    repository: 'anthropics/claude-code',
    number: 123,
    title: 'feat: Add new AI code review feature',
    url: 'https://github.com/anthropics/claude-code/pull/123',
    status: 'merged',
    created_at: new Date(Date.now() - 172800000).toISOString(),
    updated_at: new Date(Date.now() - 86400000).toISOString(),
    closed_at: new Date(Date.now() - 86400000).toISOString(),
    merged_at: new Date(Date.now() - 86400000).toISOString(),
    labels: ['enhancement', 'ai'],
    metadata: { milestone: 'v1.5.0' },
  },
  {
    contribution_id: 'issue-001',
    type: 'issue',
    repository: 'openai/gpt-4',
    number: 456,
    title: '[Bug] Authentication timeout issue',
    url: 'https://github.com/openai/gpt-4/issues/456',
    status: 'open',
    created_at: new Date(Date.now() - 86400000).toISOString(),
    updated_at: new Date(Date.now() - 43200000).toISOString(),
    closed_at: null,
    merged_at: null,
    labels: ['bug', 'high-priority'],
    metadata: {},
  },
  {
    contribution_id: 'pr-002',
    type: 'pull_request',
    repository: 'cursor/cursor',
    number: 789,
    title: 'fix: Resolve memory leak in editor',
    url: 'https://github.com/cursor/cursor/pull/789',
    status: 'merged',
    created_at: new Date(Date.now() - 259200000).toISOString(),
    updated_at: new Date(Date.now() - 172800000).toISOString(),
    closed_at: new Date(Date.now() - 172800000).toISOString(),
    merged_at: new Date(Date.now() - 172800000).toISOString(),
    labels: ['bug', 'performance'],
    metadata: { files_changed: 8 },
  },
  {
    contribution_id: 'issue-002',
    type: 'issue',
    repository: 'microsoft/copilot',
    number: 101,
    title: '[Feature] Multi-line suggestions',
    url: 'https://github.com/microsoft/copilot/issues/101',
    status: 'closed',
    created_at: new Date(Date.now() - 345600000).toISOString(),
    updated_at: new Date(Date.now() - 259200000).toISOString(),
    closed_at: new Date(Date.now() - 259200000).toISOString(),
    merged_at: null,
    labels: ['enhancement'],
    metadata: {},
  },
  {
    contribution_id: 'pr-003',
    type: 'pull_request',
    repository: 'anthropics/claude-code',
    number: 124,
    title: 'docs: Update installation guide',
    url: 'https://github.com/anthropics/claude-code/pull/124',
    status: 'open',
    created_at: new Date(Date.now() - 43200000).toISOString(),
    updated_at: new Date(Date.now() - 21600000).toISOString(),
    closed_at: null,
    merged_at: null,
    labels: ['documentation'],
    metadata: {},
  },
];

/**
 * デフォルト表示（全タイプ・全ステータス）
 */
export const Default: Story = {
  args: {
    contributions: mockContributions,
    loading: false,
    limit: 10,
    filterType: 'all',
    filterStatus: 'all',
  },
};

/**
 * Pull Requestのみフィルタ
 */
export const PullRequestsOnly: Story = {
  args: {
    contributions: mockContributions,
    loading: false,
    filterType: 'pull_request',
    filterStatus: 'all',
  },
};

/**
 * Issueのみフィルタ
 */
export const IssuesOnly: Story = {
  args: {
    contributions: mockContributions,
    loading: false,
    filterType: 'issue',
    filterStatus: 'all',
  },
};

/**
 * オープンステータスのみ
 */
export const OpenOnly: Story = {
  args: {
    contributions: mockContributions,
    loading: false,
    filterType: 'all',
    filterStatus: 'open',
  },
};

/**
 * マージ済みのみ
 */
export const MergedOnly: Story = {
  args: {
    contributions: mockContributions,
    loading: false,
    filterType: 'pull_request',
    filterStatus: 'merged',
  },
};

/**
 * 上位3件のみ表示
 */
export const LimitedToThree: Story = {
  args: {
    contributions: mockContributions,
    loading: false,
    limit: 3,
    filterType: 'all',
    filterStatus: 'all',
  },
};

/**
 * ローディング状態
 */
export const Loading: Story = {
  args: {
    contributions: [],
    loading: true,
  },
};

/**
 * データなし状態
 */
export const Empty: Story = {
  args: {
    contributions: [],
    loading: false,
  },
};

/**
 * フィルタ適用後に空
 */
export const EmptyAfterFilter: Story = {
  args: {
    contributions: mockContributions.filter((c) => c.type === 'issue'),
    loading: false,
    filterType: 'pull_request', // PRのみフィルタだが、データはIssueのみ
    filterStatus: 'all',
  },
};

/**
 * 大量のデータ（15件）
 */
export const ManyContributions: Story = {
  args: {
    contributions: [
      ...mockContributions,
      ...mockContributions.map((c, i) => ({
        ...c,
        contribution_id: `${c.contribution_id}-copy-${i}`,
        number: c.number + 100 * (i + 1),
      })),
    ],
    loading: false,
    limit: 10,
    filterType: 'all',
    filterStatus: 'all',
  },
};
