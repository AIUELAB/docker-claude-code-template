import React from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts';

interface ScoreDistributionChartProps {
  data: {
    openai: number;
    anthropic: number;
    cursor: number;
  };
}

export const ScoreDistributionChart: React.FC<ScoreDistributionChartProps> = ({ data }) => {
  const chartData = [
    { name: 'OpenAI', value: data.openai, color: '#10b981' },
    { name: 'Anthropic', value: data.anthropic, color: '#8b5cf6' },
    { name: 'Cursor', value: data.cursor, color: '#3b82f6' },
  ];

  const total = data.openai + data.anthropic + data.cursor;

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4">🍰 ソース別記事割合</h3>
      <ResponsiveContainer width="100%" height={300}>
        <PieChart>
          <Pie
            data={chartData}
            cx="50%"
            cy="50%"
            labelLine={false}
            label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
            outerRadius={80}
            fill="#8884d8"
            dataKey="value"
          >
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip
            formatter={(value: number) => [
              `${value.toLocaleString()}件 (${((value / total) * 100).toFixed(1)}%)`,
              '',
            ]}
          />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
      <div className="mt-4 grid grid-cols-3 gap-4 text-center">
        {chartData.map((item) => (
          <div key={item.name} className="border-t pt-2">
            <p className="text-xs text-gray-500">{item.name}</p>
            <p className="text-lg font-semibold" style={{ color: item.color }}>
              {item.value.toLocaleString()}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
};
