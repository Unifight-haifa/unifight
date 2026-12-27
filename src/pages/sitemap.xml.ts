import type { APIRoute } from 'astro';
import { getRelativeLocaleUrl } from 'astro:i18n';
import { LANGS } from '../i18n/ui';
import { tournaments } from '../lib/club';
import { schedules } from '../lib/changes';
import { getPosts } from '../lib/news';

// indexable pages only; test/seo.test.mjs fails if a built page is missing or a noindex one sneaks in
export const GET: APIRoute = async ({ site }) => {
  const abs = (path: string) => new URL(path, site).href;
  const club = ['about/', 'history/', 'achievements/', 'tournaments/', 'nivheret/', 'belts/', 'techniques/', ...tournaments.map((t) => `tournaments/${t.slug}/`)];
  const halls = [...new Set(Object.values(schedules).flatMap((sd) => sd.sessions.map((x: any) => x.venue)))].map((v) => `venues/${v}/`);
  const paths = ['', 'news/', 'video/', 'gallery/', 'contact/', 'privacy/', 'accessibility/', ...club, ...halls, ...(await getPosts()).map((p) => `news/${p.slug}/`)];
  const urls = paths.flatMap((path) => {
    const alts = LANGS.map((l) => `<xhtml:link rel="alternate" hreflang="${l}" href="${abs(getRelativeLocaleUrl(l, path))}"/>`);
    if (!path) alts.push(`<xhtml:link rel="alternate" hreflang="x-default" href="${abs(import.meta.env.BASE_URL)}"/>`);
    return LANGS.map((l) => `<url><loc>${abs(getRelativeLocaleUrl(l, path))}</loc>${alts.join('')}</url>`);
  });
  // the bare domain is the x-default language picker, outside the locales
  const root = abs(import.meta.env.BASE_URL);
  const rootAlts = LANGS.map((l) => `<xhtml:link rel="alternate" hreflang="${l}" href="${abs(getRelativeLocaleUrl(l))}"/>`);
  urls.unshift(`<url><loc>${root}</loc>${rootAlts.join('')}<xhtml:link rel="alternate" hreflang="x-default" href="${root}"/></url>`);
  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n${urls.join('\n')}\n</urlset>\n`;
  return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
};
