# ==============================================================================
# VocalSense AI Frontend - Production Multi-Stage Dockerfile
# ==============================================================================

# Stage 1: Build Vue 3 SPA
FROM node:20-alpine AS builder

WORKDIR /build

# Copy dependency manifests
COPY package*.json ./

# Install dependencies (use npm install or npm ci depending on lockfile presence)
RUN npm install

# Copy application source
COPY . .

# Build production bundle to /build/dist
RUN npm run build

# Stage 2: Serve via Nginx
FROM nginx:1.27-alpine-slim AS runner

LABEL maintainer="VocalSense AI Engineering Team"
LABEL version="2.0.0"

# Remove default Nginx website
RUN rm -rf /usr/share/nginx/html/*

# Copy built distribution from Stage 1
COPY --from=builder /build/dist /usr/share/nginx/html

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q --spider http://localhost/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
