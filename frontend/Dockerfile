# ============================================
# Frontend Dockerfile - Vue.js (Lightweight)
# Multi-stage build for minimal image size
# ============================================

# Stage 1: Build stage
FROM node:16-alpine AS builder

WORKDIR /app

# Copy package files first for better caching
COPY package*.json ./

# Install dependencies
RUN npm install --registry https://registry.npmmirror.com --prefer-online

# Copy source code
COPY . .

# Build production version
RUN npm run build

# Stage 2: Production stage (nginx:alpine ~7MB)
FROM nginx:alpine

# Copy build artifacts
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 80

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
