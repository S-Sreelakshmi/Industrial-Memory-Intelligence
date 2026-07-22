/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        mono: ["'JetBrains Mono'", "'Fira Code'", "'Consolas'", 'monospace'],
        sans: ["'Inter'", 'system-ui', 'sans-serif'],
      },

      colors: {
        // Base backgrounds
        zinc: {
          950: '#030712',
        },
        // Status semantic colors (used as text-emerald-*, text-amber-*, text-red-*)
        // These extend Tailwind's built-in palette — just add any custom shades needed
      },

      keyframes: {
        // Reusable keyframe for critical zone pulse
        critZonePulse: {
          '0%, 100%': { opacity: '0.2', transform: 'scale(1)' },
          '50%':       { opacity: '0.5', transform: 'scale(1.08)' },
        },
        warnZonePulse: {
          '0%, 100%': { opacity: '0.15' },
          '50%':       { opacity: '0.38' },
        },
        fadeSlideIn: {
          from: { opacity: '0', transform: 'translateY(6px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
        scrollIn: {
          from: { opacity: '0', transform: 'translateX(-6px)' },
          to:   { opacity: '1', transform: 'translateX(0)' },
        },
        badgePulse: {
          '0%, 100%': { transform: 'scale(1)' },
          '50%':       { transform: 'scale(1.04)' },
        },
      },

      animation: {
        'crit-pulse': 'critZonePulse 1.6s ease-in-out infinite',
        'warn-pulse': 'warnZonePulse 2.5s ease-in-out infinite',
        'fade-in':    'fadeSlideIn 0.4s ease-out forwards',
        'scroll-in':  'scrollIn 0.2s ease-out',
        'badge-pulse': 'badgePulse 2s ease-in-out infinite',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      },

      boxShadow: {
        'crit': '0 0 24px rgba(239,68,68,0.20)',
        'warn': '0 0 20px rgba(245,158,11,0.15)',
        'safe': '0 0 16px rgba(16,185,129,0.10)',
        'indigo-glow': '0 0 20px rgba(99,102,241,0.20)',
      },
    },
  },
  plugins: [],
}
