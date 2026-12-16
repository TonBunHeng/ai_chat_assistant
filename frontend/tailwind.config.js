/** @type {import('tailwindcss').Config} */

// Theme colors live in src/index.css as RGB channels, so light and dark mode
// swap them in one place and Tailwind opacity modifiers (bg-accent/10) still work.
const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;

export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: token('paper'),       // page background
        surface: token('surface'),   // raised: input, menus, cards
        sunken: token('sunken'),     // recessed: sidebar, hover fills
        line: token('line'),         // borders and dividers
        ink: token('ink'),           // body text
        muted: token('muted'),       // secondary text
        accent: {                    // Angkor navy: actions, your own messages
          DEFAULT: token('accent'),
          hover: token('accent-hover'),
          on: token('on-accent'),
        },
        saffron: token('saffron'),   // sunrise: the one warm highlight
        mekong: token('mekong'),     // links

        // Tailwind's zinc, retinted toward the navy ink so older components that
        // still use zinc-* (markdown, cards, settings) sit in the same palette.
        zinc: {
          50: '#F3F6F7',
          100: '#E7EDEF',
          200: '#D4DDE2',
          300: '#B7C4CD',
          400: '#8A9AAA',
          500: '#627488',
          600: '#48596E',
          700: '#324358',
          800: '#1E2C3F',
          900: '#132134',
          950: '#0B1420',
        },

        // Kept for components that still reference them.
        primary: {
          DEFAULT: token('accent'),
          hover: token('accent-hover'),
        },
      },
      fontFamily: {
        sans: ['"Kantumruy Pro"', 'system-ui', '-apple-system', 'sans-serif'],
        khmer: ['"Kantumruy Pro"', 'sans-serif'],
        display: ['Koulen', '"Kantumruy Pro"', 'sans-serif'],
      },
      boxShadow: {
        'xs': '0 1px 2px 0 rgb(16 35 63 / 0.06)',
        '2xs': '0 0.5px 1px 0 rgb(16 35 63 / 0.04), 0 0.5px 1.5px 0 rgb(16 35 63 / 0.06)',
        'lift': '0 1px 2px rgb(16 35 63 / 0.05), 0 8px 24px -12px rgb(16 35 63 / 0.18)',
      },
      backdropBlur: {
        'xs': '2px',
      },
    },
  },
  plugins: [],
}
