FROM node:20-bookworm-slim AS deps

WORKDIR /app

# Install build dependencies for mediasoup C++ worker
RUN apt-get update && apt-get install -y \
    python3 \
    make \
    g++ \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY package.json package-lock.json* ./
RUN npm install --ignore-scripts && npm rebuild mediasoup

FROM node:20-bookworm-slim AS runner

WORKDIR /app

RUN apt-get update && apt-get install -y \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=deps /app/node_modules ./node_modules
COPY . .

ENV NODE_ENV=production
ENV MEDIASOUP_LISTEN_IP=0.0.0.0

EXPOSE 4000
EXPOSE 10000-10100/udp

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD ["node", "healthcheck.js"]

CMD ["node", "server.js"]
