# syntax=docker/dockerfile:1
# Unclaimed web. Build from the repository root (like services/Dockerfile):
#   docker build -f apps/web/Dockerfile --build-arg UNCLAIMED_API_URL=http://api:8000 .
# next build writes the /api/v1 rewrite into its output, so UNCLAIMED_API_URL must be the
# API origin as reached from this container at runtime. The browser never calls it directly.
FROM node:24-slim AS deps
WORKDIR /app
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci

FROM node:24-slim AS build
WORKDIR /app
ARG UNCLAIMED_API_URL
ENV UNCLAIMED_API_URL=$UNCLAIMED_API_URL \
    NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY apps/web/ ./
RUN npm run build

FROM node:24-slim
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
EXPOSE 3000
CMD ["node", "server.js"]
