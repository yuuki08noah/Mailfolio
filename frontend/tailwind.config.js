/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{svelte,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'toss-black': '#191f28',
        'toss-gray': '#4e5968',
        'toss-light-gray': '#f2f4f6',
        'toss-blue': '#3182f6',
      },
      borderRadius: {
        'toss': '16px',
        'xl': '24px',
      },
      fontFamily: {
        sans: ['Pretendard Variant', 'Pretendard', '-apple-system', 'BlinkMacSystemFont', 'system-ui', 'Roboto', 'Helvetica Neue', 'Segoe UI', 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', 'Apple Color Emoji', 'Segoe UI Emoji', 'Segoe UI Symbol', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
