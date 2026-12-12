# Stage 1: Build the Create React App production bundle
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies (prefer npm ci; fall back to npm install if lockfile is out of sync)
COPY package.json package-lock.json ./
RUN npm ci || npm install --no-audit --no-fund

# Copy application source
COPY public ./public
COPY src ./src

# Bake production backend URL into CRA bundle at build time
ARG REACT_APP_API_URL=https://campuscare-ai-backend.onrender.com
ENV REACT_APP_API_URL=$REACT_APP_API_URL

RUN npm run build

# Stage 2: Serve static build with Nginx
FROM nginx:1.27-alpine AS production

# Remove default Nginx site config and apply custom SPA config
RUN rm -f /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy CRA build output
COPY --from=builder /app/build /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
