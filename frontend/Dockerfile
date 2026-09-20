# Frontend Dockerfile - Next.js 14 standalone build
# Hadolint-compliant: pinned node version

FROM node:20.18.0-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
# Use npm install (not npm ci) since package-lock.json may not exist
# in the repo. Once lockfile is committed, switch to npm ci for
# reproducible builds.
# hadolint ignore=DL3016 - versions are in package.json
RUN npm install --ignore-scripts --legacy-peer-deps --no-audit --no-fund

FROM node:20.18.0-alpine AS builder
WORKDIR /app
ARG NEXT_PUBLIC_INTERNAL_TOKEN=""
ARG NEXT_PUBLIC_DEFAULT_AVATAR="vrm:brunette"
ARG NEXT_PUBLIC_MEDIASOUP_URL="/mediasoup/ws"
ARG AVATAR_SERVICE_URL="http://localhost:8001"
ARG BACKEND_URL="http://localhost:8000"
ARG STT_SERVICE_URL="http://localhost:8002"
ARG TTS_SERVICE_URL="http://localhost:8003"
ARG MEDIASOUP_SERVICE_URL="http://localhost:4000"
ENV NEXT_PUBLIC_INTERNAL_TOKEN=${NEXT_PUBLIC_INTERNAL_TOKEN}
ENV NEXT_PUBLIC_DEFAULT_AVATAR=${NEXT_PUBLIC_DEFAULT_AVATAR}
ENV NEXT_PUBLIC_MEDIASOUP_URL=${NEXT_PUBLIC_MEDIASOUP_URL}
ENV AVATAR_SERVICE_URL=${AVATAR_SERVICE_URL}
ENV BACKEND_URL=${BACKEND_URL}
ENV STT_SERVICE_URL=${STT_SERVICE_URL}
ENV TTS_SERVICE_URL=${TTS_SERVICE_URL}
ENV MEDIASOUP_SERVICE_URL=${MEDIASOUP_SERVICE_URL}
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:20.18.0-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ARG BUILD_ID
ENV NEXT_PUBLIC_BUILD_ID=${BUILD_ID}

RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs
EXPOSE 3000
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
