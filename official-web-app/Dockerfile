# The app's two images, which compose.app.yaml builds: the proxy, and the server, that is Next.js and the session program, which
# container/start.ts runs. They are built from the repository's root, since the app takes the library as a copy;
# Dockerfile.dockerignore says which files are let in.

# What changes rarely stands in stages of its own, so that a new version of the app leaves little behind in Docker's cache.

# The library first, with the root's own packages.
FROM node:24.24.0-trixie-slim AS library
WORKDIR /leafpeek
COPY package.json package-lock.json ./
COPY web ./web
RUN npm ci --ignore-scripts && npm run build
WORKDIR /leafpeek/official-web-app
COPY official-web-app/package.json official-web-app/package-lock.json official-web-app/.npmrc ./

# The files bring the modes that they have in the clone, where perhaps only its owner may read them, or everybody may change them. So
# both stages that the server is made of set them.

# Only what the programs need to run. Next.js names Playwright and sharp, a picture library in C, as optional: neither comes in.
FROM library AS packages
RUN npm ci --ignore-scripts --omit=dev --omit=optional && chmod -R u=rwX,go=rX node_modules

FROM library AS build
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm ci --ignore-scripts
COPY official-web-app ./
RUN npm run build && rm -rf .next/cache && mkdir -p /app/reader && mv .next package.json next.config.mjs container database session shared /app/ && chmod -R u=rwX,go=rX /app

# Caddy with its rules inside. If compose.app.yaml lent it the file instead, it would go on with the old rules after they changed. Rules
# that Caddy refuses end the build, while the proxy of before still runs. Looking at them makes keys, which must not stay in the image.
FROM caddy:2.11.9 AS proxy
COPY official-web-app/Caddyfile /etc/caddy/Caddyfile
RUN LEAFPEEK_DOMAIN=localhost XDG_DATA_HOME=/tmp/look caddy validate --config /etc/caddy/Caddyfile && rm -r /tmp/look

FROM node:24.24.0-trixie-slim AS server
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1
RUN useradd --system --no-create-home leafpeek-app
COPY --from=packages /leafpeek/official-web-app/node_modules /app/node_modules
COPY --from=build /app /app
WORKDIR /app
USER leafpeek-app
CMD ["node", "container/start.ts"]
