/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/**/*.{js,jsx,ts,tsx}',
    './public/index.html'
  ],
  theme: {
    extend: {
      keyframes: {
        first: {
          '0%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(-120px,30px,0) scale(1.05)' },
          '100%': { transform: 'translate3d(0,0,0) scale(1)' }
        },
        second: {
          '0%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(0,-90px,0) scale(1.05)' },
          '100%': { transform: 'translate3d(0,0,0) scale(1)' }
        },
        third: {
          '0%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(160px,-40px,0) scale(1.05)' },
          '100%': { transform: 'translate3d(0,0,0) scale(1)' }
        },
        fourth: {
          '0%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(-240px,90px,0) scale(1.06)' },
          '100%': { transform: 'translate3d(0,0,0) scale(1)' }
        },
        fifth: {
          '0%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(0,-240px,0) scale(1.06)' },
          '100%': { transform: 'translate3d(0,0,0) scale(1)' }
        }
      },
      animation: {
        'first': 'first 18s linear infinite',
        'second': 'second 26s linear infinite',
        'third': 'third 23s linear infinite',
        'fourth': 'fourth 20s linear infinite',
        'fifth': 'fifth 24s linear infinite'
      }
    }
  },
  plugins: []
}
