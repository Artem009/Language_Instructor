# Продакшн-образ фронтенду: збираємо Vite, роздаємо через nginx.
# nginx також проксює /api/ на бекенд, тож фронт і API на одному домені (без CORS).

# ===================== BUILD =====================
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Відносний шлях: браузер ходить на той самий домен, nginx віддає запит бекенду
ENV VITE_API_URL=/api
RUN npm run build

# ===================== SERVE =====================
FROM nginx:1.29-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
