/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './templates/**/*.html',
    './apps/**/*.py',
    './static/js/**/*.js',
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          white: '#FFFFFF',
          gold: '#C6A15B',
          'gold-hover': '#B08D4A',
          charcoal: '#17191E',
          silver: '#E8E8E8',
          'dark-bg': '#0B0D11',
          'dark-gold': '#D1AE6B',
          'dark-silver': '#C4C6CB',
        },
      },
      fontFamily: {
        heading: ['Sora', 'system-ui', 'sans-serif'],
        body: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
