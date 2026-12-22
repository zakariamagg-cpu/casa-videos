# Casa Shoes Videos (GitHub + Netlify, bla carte)

GitHub Actions kay-sayeb video kula nhar 3la 9:37 UTC (GitHub y9der yt3ettel chwiya), Netlify fih dashboard, Buffer kay-nezzel. Firebase (fabor): dkhoul w données. Les règles f `firestore.rules` déjà mnchourin.

## 1. GitHub
1. Sayeb repository **Public** smito `casa-videos`, w 7et fih hadchi kamel (7ta dossier `.github`).
2. Settings > Pages > Source: **GitHub Actions**.
3. Actions > "Video dyal lyoum" > Run workflow (lowel test).

Public 7it Buffer khasso y9ra l'video. Ma fih 7ta key sirriya.

## 2. Netlify
1. Add new project > Import from GitHub > `casa-videos`. L'config kat-t9ra men `netlify.toml`.
2. Project configuration > Environment variables: `BUFFER_API_KEY` (publish.buffer.com/settings/api) w `ADMIN_EMAIL`. Men b3d 3awed deploy.
3. Firebase > Authentication > Settings > Authorized domains: zid domaine dyal Netlify.

## Posting automatique (men b3d)
Zid `BUFFER_API_KEY` f GitHub > Settings > Secrets and variables > Actions, w fe3el l'case f dashboard.
