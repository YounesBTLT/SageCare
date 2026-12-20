FROM node:22-bookworm-slim AS build
WORKDIR /app
RUN corepack enable && corepack prepare pnpm@10.9.0 --activate
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile \
    && pnpm add --ignore-workspace-root-check --save-dev \
       @rollup/rollup-linux-x64-gnu@4.62.2 \
       @esbuild/linux-x64@0.25.12 \
       lightningcss-linux-x64-gnu@1.30.1 \
       @tailwindcss/oxide-linux-x64-gnu@4.1.12
COPY . .
ARG VITE_API_URL=
ARG VITE_API_PREFIX=/api/v1
ENV VITE_API_URL=$VITE_API_URL VITE_API_PREFIX=$VITE_API_PREFIX
RUN pnpm typecheck && pnpm test && pnpm build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1
