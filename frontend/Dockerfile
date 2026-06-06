FROM node:22-alpine AS base
WORKDIR /app

# Install ALL dependencies (including devDeps needed for the build)
FROM base AS deps
COPY package.json ./
RUN npm install --legacy-peer-deps

# Build — NODE_ENV must NOT be production so devDeps (tailwindcss, postcss) are available
FROM base AS builder
ENV NODE_ENV=development
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# Production runner — now set production
FROM base AS runner
WORKDIR /app
ENV NODE_ENV=production

RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
RUN mkdir .next && chown nextjs:nodejs .next

COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs
EXPOSE 3000
ENV PORT=3000 HOSTNAME=0.0.0.0

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD wget -qO- http://127.0.0.1:3000 > /dev/null 2>&1 || exit 1

CMD ["node", "server.js"]
