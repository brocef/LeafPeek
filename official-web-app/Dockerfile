# The app's image: Next.js and the session program, which container/start.ts runs. It is built from the repository's root, since
# the app takes the library as a copy; Dockerfile.dockerignore says which files are let in. compose.yaml builds it.

FROM node:24.24.0-trixie-slim AS build
ENV NEXT_TELEMETRY_DISABLED=1

# The library first, with the root's own packages.
WORKDIR /leafpeek
COPY package.json package-lock.json ./
COPY web ./web
RUN npm ci --ignore-scripts && npm run build

WORKDIR /leafpeek/official-web-app
COPY official-web-app/package.json official-web-app/package-lock.json official-web-app/.npmrc ./
RUN npm ci --ignore-scripts
COPY official-web-app ./
RUN npm run build && rm -rf .next/cache
# Only what the programs need to run. Next.js names Playwright and sharp, a picture library in C, as optional: neither comes in.
RUN npm ci --ignore-scripts --omit=dev --omit=optional
RUN mkdir /app && mv .next node_modules package.json next.config.mjs container database session shared /app/

FROM node:24.24.0-trixie-slim
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1
RUN useradd --system --no-create-home leafpeek-app
COPY --from=build /app /app
WORKDIR /app
USER leafpeek-app
CMD ["node", "container/start.ts"]
