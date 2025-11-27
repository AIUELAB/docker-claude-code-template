import { useState, useCallback, useMemo } from 'react';
import type { FilterState } from '../components/filters/AdvancedFilter';

const DEFAULT_FILTERS: FilterState = {
  sources: [],
  minScore: 0,
  maxScore: 100,
  category: '',
  search: '',
  dateFrom: '',
  dateTo: '',
  sortBy: 'discovered_at',
  sortOrder: 'desc',
  adoptableOnly: false,
};

export const useDiscoveryFilters = () => {
  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS);

  const handleFilterChange = useCallback((newFilters: FilterState) => {
    setFilters(newFilters);
  }, []);

  const handleReset = useCallback(() => {
    setFilters(DEFAULT_FILTERS);
  }, []);

  // APIパラメータに変換
  const apiParams = useMemo(() => {
    const params: Record<string, string | number> = {
      sort_by: filters.sortBy,
      sort_order: filters.sortOrder,
    };

    // sources（カンマ区切り）
    if (filters.sources.length > 0) {
      params.sources = filters.sources.join(',');
    }

    // スコア範囲
    if (filters.minScore > 0) {
      params.min_score = filters.minScore;
    }
    if (filters.maxScore < 100) {
      params.max_score = filters.maxScore;
    }

    // カテゴリ
    if (filters.category) {
      params.category = filters.category;
    }

    // 検索クエリ
    if (filters.search) {
      params.search = filters.search;
    }

    // 日付範囲
    if (filters.dateFrom) {
      params.date_from = filters.dateFrom;
    }
    if (filters.dateTo) {
      params.date_to = filters.dateTo;
    }

    // 導入可能な技術のみ表示
    if (filters.adoptableOnly) {
      params.adoptable_only = 'true';
    }

    return params;
  }, [filters]);

  // アクティブなフィルター数をカウント
  const activeFilterCount = useMemo(() => {
    let count = 0;
    if (filters.sources.length > 0) count++;
    if (filters.minScore > 0 || filters.maxScore < 100) count++;
    if (filters.category) count++;
    if (filters.search) count++;
    if (filters.dateFrom || filters.dateTo) count++;
    if (filters.adoptableOnly) count++; // 導入可能な技術のみフィルター
    return count;
  }, [filters]);

  return {
    filters,
    setFilters: handleFilterChange,
    resetFilters: handleReset,
    apiParams,
    activeFilterCount,
  };
};
