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
ARG NEXT_PUBLIC_DEFAULT_AVATAR="vrm:default_avatar"
ARG NEXT_PUBLIC_MEDIASOUP_URL="/mediasoup/ws"
ENV NEXT_PUBLIC_INTERNAL_TOKEN=${NEXT_PUBLIC_INTERNAL_TOKEN}
ENV NEXT_PUBLIC_DEFAULT_AVATAR=${NEXT_PUBLIC_DEFAULT_AVATAR}
ENV NEXT_PUBLIC_MEDIASOUP_URL=${NEXT_PUBLIC_MEDIASOUP_URL}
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
