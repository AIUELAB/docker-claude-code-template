import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import viteCompression from 'vite-plugin-compression'
import { visualizer } from 'rollup-plugin-visualizer'

/**
 * Vite設定 - Phase 20A.3パフォーマンス最適化版
 *
 * 目標:
 * - バンドルサイズ30%削減
 * - 初期ロード時間50%削減
 * - Tree Shaking最適化
 * - コード分割
 */
export default defineConfig({
  plugins: [
    react(),
    // Gzip圧縮
    viteCompression({
      algorithm: 'gzip',
      ext: '.gz',
      threshold: 10240, // 10KB以上のファイルを圧縮
      deleteOriginFile: false,
    }),
    // Brotli圧縮（より高圧縮率）
    viteCompression({
      algorithm: 'brotliCompress',
      ext: '.br',
      threshold: 10240,
      deleteOriginFile: false,
    }),
    // バンドル分析（開発時のみ）
    visualizer({
      filename: './dist/stats.html',
      open: false,
      gzipSize: true,
      brotliSize: true,
    }),
  ],

  server: {
    port: 5173,
    hmr: {
      overlay: false, // ホットリロード通知を無効化
    },
    proxy: {
      '/api': {
        target: 'http://localhost:8100',
        changeOrigin: true,
      },
      '/ws': {
        target: 'ws://localhost:8100',
        ws: true,
      },
    },
  },

  build: {
    // ビルド最適化
    target: 'esnext',
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true, // 本番環境ではconsole.logを削除
        drop_debugger: true,
        pure_funcs: ['console.log', 'console.info'], // 特定の関数を削除
      },
    },

    // チャンク分割戦略
    rollupOptions: {
      output: {
        manualChunks(id) {
          // ノードモジュールを適切に分割
          if (id.includes('node_modules')) {
            // Reactコア
            if (id.includes('react') || id.includes('react-dom') || id.includes('react-router')) {
              return 'vendor-react';
            }
            // TanStack（Query + Virtual）
            if (id.includes('@tanstack')) {
              return 'vendor-query';
            }
            // Recharts（グラフライブラリ）
            if (id.includes('recharts')) {
              return 'vendor-charts';
            }
            // Axios（HTTP client）
            if (id.includes('axios')) {
              return 'vendor-http';
            }
            // その他の小さなライブラリは自動分割に任せる
          }
        },
        // チャンクファイル名
        chunkFileNames: 'assets/js/[name]-[hash].js',
        entryFileNames: 'assets/js/[name]-[hash].js',
        assetFileNames: 'assets/[ext]/[name]-[hash].[ext]',
      },
    },

    // チャンクサイズ警告しきい値
    chunkSizeWarningLimit: 1000, // 1MB

    // ソースマップ（本番環境では無効推奨）
    sourcemap: process.env.NODE_ENV === 'development',

    // CSSコード分割
    cssCodeSplit: true,
  },

  // 依存関係の最適化
  optimizeDeps: {
    include: [
      'react',
      'react-dom',
      'react-router-dom',
      '@tanstack/react-query',
      '@tanstack/react-virtual',
      'recharts',
    ],
    exclude: ['@tanstack/react-query-devtools'], // 開発ツールは除外
  },

  // エイリアス設定（パス短縮）
  resolve: {
    alias: {
      '@': '/src',
      '@components': '/src/components',
      '@pages': '/src/pages',
      '@hooks': '/src/hooks',
      '@utils': '/src/utils',
      '@config': '/src/config',
      '@types': '/src/types',
    },
  },
})
