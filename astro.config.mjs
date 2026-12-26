import { defineConfig, fontProviders } from 'astro/config';

export default defineConfig({
  site: process.env.SITE_URL || 'https://OWNER.github.io',
  // unset Actions variables expand to '', so any falsy value must fall back
  base: process.env.BASE_PATH || '/unifight',
  trailingSlash: 'always',
  // Astro 7 default 'jsx' drops spaces between multi-line inline elements
  compressHTML: true,
  i18n: {
    locales: ['he', 'ru', 'en'],
    defaultLocale: 'he',
    routing: { prefixDefaultLocale: true, redirectToDefaultLocale: false },
  },
  // fallbacks: [] drops Astro's metric-matched Arial: it has no unicode-range, so it would draw what a
  // family lacks (Hebrew in Onest, arrows in Rubik) before the next font in the tokens.css stacks
  fonts: [
    ['Onest', '--font-body', ['400 800'], ['cyrillic', 'latin', 'latin-ext']],
    ['Unbounded', '--font-disp', [900], ['cyrillic', 'latin', 'latin-ext']],
    ['Caveat', '--font-hand', [700], ['cyrillic', 'latin', 'latin-ext']],
    // Hebrew text and display: the three faces above have no Hebrew glyphs
    ['Rubik', '--font-rubik', ['400 900'], ['hebrew', 'latin']],
  ].map(([name, cssVariable, weights, subsets]) => ({
    provider: fontProviders.fontsource(),
    name,
    cssVariable,
    weights,
    styles: ['normal'],
    subsets,
    fallbacks: [],
  })),
});
