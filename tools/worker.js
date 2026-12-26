// Cloudflare Worker for dynamic Open Graph / Twitter link previews on clean SPA paths.
// Static assets (media/, data/, map/, og-default.jpg, favicon.svg, /) are served directly
// from Cloudflare's edge; clean routes (/person/P0001, /source/S0001, /article/A0001, etc.)
// receive index.html with page-specific <title>, og:*, and twitter:* metadata.

let cachedHtml = null;
let cachedMeta = null;

function esc(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function resolveMeta(pathname, origin, meta) {
  const siteName = (meta && meta.site_name) || 'Family Archive';
  const def = (meta && meta.default) || {
    t: siteName,
    d: 'A family history archive with documented biographies, cited primary sources, family trees, and historic photographs.',
    i: 'og-default.jpg',
  };
  const parts = pathname.replace(/^\/+|\/+$/g, '').split('/').map(p => {
    try { return decodeURIComponent(p); } catch { return p; }
  });
  const kind = parts[0] || '';
  const arg = parts[1] || '';
  const arg2 = parts[2] || '';

  let title = def.t;
  let desc = def.d;
  let img = def.i || 'og-default.jpg';
  let type = 'website';

  if (kind === 'person' && arg && meta.p && meta.p[arg]) {
    const p = meta.p[arg];
    title = `${p.t} – ${siteName}`;
    desc = p.d || def.d;
    if (p.i) img = p.i;
    type = 'profile';
  } else if (kind === 'source' && arg && meta.s && meta.s[arg]) {
    const s = meta.s[arg];
    title = `${s.t} – ${siteName}`;
    desc = s.d || def.d;
    if (s.i) img = s.i;
    type = 'article';
  } else if (kind === 'article' && arg && meta.a && meta.a[arg]) {
    const a = meta.a[arg];
    title = `${a.t} – ${siteName}`;
    desc = a.d || def.d;
    if (a.i) img = a.i;
    type = 'article';
  } else if (kind === 'family' && arg && meta.f && meta.f[arg]) {
    const f = meta.f[arg];
    title = `${f.t} – ${siteName}`;
    desc = f.d || def.d;
  } else if (kind === 'tree' && arg && meta.p && meta.p[arg]) {
    const p = meta.p[arg];
    title = `Family tree of ${p.t} – ${siteName}`;
    desc = p.d ? `Interactive pedigree & descendant tree for ${p.t}. ${p.d}` : `Interactive pedigree & descendant tree for ${p.t}.`;
    if (p.i) img = p.i;
  } else if (kind === 'map' && arg && meta.p && meta.p[arg]) {
    const p = meta.p[arg];
    title = `Ancestor map of ${p.t} – ${siteName}`;
    desc = `Geographic journey of ${p.t}'s ancestors across generations.`;
    if (p.i) img = p.i;
  } else if (kind === 'relate' && arg && arg2 && meta.p) {
    const a = meta.p[arg], b = meta.p[arg2];
    if (a && b) {
      title = `How ${a.t} & ${b.t} are related – ${siteName}`;
      desc = `Relationship path between ${a.t} and ${b.t} in ${siteName}.`;
      if (b.i) img = b.i;
      else if (a.i) img = a.i;
    } else {
      title = `Relationship calculator – ${siteName}`;
    }
  } else if (kind === 'media') {
    title = `Photographs & Media – ${siteName}`;
    desc = `Browse ${meta.stats ? meta.stats.media.toLocaleString() : ''} historic portraits, family photographs, and primary record images.`;
  } else if (kind === 'articles') {
    title = `Family Stories – ${siteName}`;
    desc = 'Long-form family histories written directly from cited primary records.';
  } else if (kind === 'people') {
    title = `All People – ${siteName}`;
  } else if (kind === 'surname' && arg) {
    title = `${arg} Family – ${siteName}`;
    desc = `People with the ${arg} surname in ${siteName}.`;
  } else if (kind === 'surnames') {
    title = `Surnames – ${siteName}`;
  } else if (kind === 'sources') {
    title = `Sources – ${siteName}`;
  } else if (kind === 'military') {
    title = `Military Service – ${siteName}`;
  } else if (kind === 'recent') {
    title = `Recent Additions & Updates – ${siteName}`;
  } else if (kind === 'queue') {
    title = `Research Queue – ${siteName}`;
  }

  const imageUrl = /^https?:\/\//i.test(img)
    ? img
    : `${origin}/${img.replace(/^\/+/, '')}`;
  const pageUrl = `${origin}${pathname === '/' ? '/' : pathname}`;
  return { siteName, title, desc, imageUrl, pageUrl, type };
}

function buildMetaBlock({ siteName, title, desc, imageUrl, pageUrl, type }) {
  return [
    `<title>${esc(title)}</title>`,
    `<meta name="description" content="${esc(desc)}">`,
    `<link rel="icon" type="image/svg+xml" href="/favicon.svg">`,
    `<meta property="og:type" content="${esc(type)}">`,
    `<meta property="og:site_name" content="${esc(siteName)}">`,
    `<meta property="og:title" content="${esc(title)}">`,
    `<meta property="og:description" content="${esc(desc)}">`,
    `<meta property="og:url" content="${esc(pageUrl)}">`,
    `<meta property="og:image" content="${esc(imageUrl)}">`,
    `<meta name="twitter:card" content="summary_large_image">`,
    `<meta name="twitter:title" content="${esc(title)}">`,
    `<meta name="twitter:description" content="${esc(desc)}">`,
    `<meta name="twitter:image" content="${esc(imageUrl)}">`,
  ].join('\n');
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return env.ASSETS.fetch(request);
    }
    const lastSeg = url.pathname.split('/').pop() || '';
    if (lastSeg.includes('.')) {
      return env.ASSETS.fetch(request);
    }

    if (!cachedHtml) {
      const idxRes = await env.ASSETS.fetch(new Request(new URL('/index.html', url.origin)));
      if (!idxRes.ok) return idxRes;
      cachedHtml = await idxRes.text();
    }
    if (!cachedMeta) {
      try {
        const metaRes = await env.ASSETS.fetch(new Request(new URL('/meta.json', url.origin)));
        if (metaRes.ok) cachedMeta = await metaRes.json();
      } catch {
        cachedMeta = {};
      }
    }

    const info = resolveMeta(url.pathname, url.origin, cachedMeta || {});
    const metaBlock = buildMetaBlock(info);
    const html = cachedHtml.replace(
      /<!--__OG_START__-->[\s\S]*?<!--__OG_END__-->/,
      `<!--__OG_START__-->\n${metaBlock}\n<!--__OG_END__-->`
    );

    return new Response(request.method === 'HEAD' ? null : html, {
      status: 200,
      headers: {
        'content-type': 'text/html; charset=utf-8',
        'cache-control': 'public, max-age=300',
        'referrer-policy': 'no-referrer',
        'x-robots-tag': 'noindex',
      },
    });
  },
};
